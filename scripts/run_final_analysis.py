"""Run the Timbulsloko analysis on the team's local GeoTIFF exports."""
import argparse
from collections import Counter
from datetime import date
import hashlib
import json
from pathlib import Path
import sys

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.features import geometry_mask
from scipy import ndimage
from shapely.geometry import LineString, MultiLineString, Point
from skimage import measure

# The repo is a parameter so the run can be repeated from a clean checkout.
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--repo", type=Path, required=True)
parser.add_argument("--data", type=Path, required=True)
parser.add_argument("--output", type=Path, required=True)
args = parser.parse_args()
sys.path.insert(0, str(args.repo.resolve() / "src"))

from shoreline import change, contour, descriptors, enhance, evaluate, geometry, indices, radiometry, segment, viz

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap

PRIMARY = (
    "2016_sentinel-2_20160613", "2018_landsat-8_20180505", "2020_sentinel-2_20200717",
    "2022_sentinel-2_20220915", "2024_sentinel-2_20240716", "2026_sentinel-2_20260914",
)
PAIRS = (
    ("2020_landsat-8_20200915", "2020_sentinel-2_20200915"),
    ("2024_landsat-9_20240716", "2024_sentinel-2_20240716"),
    ("2026_landsat-9_20260924", "2026_sentinel-2_20260924"),
)
BACKUPS = (
    "2016_landsat-8_20160904", "2018_sentinel-2_20181011", "2022_landsat-9_20220524",
)
PIXEL_M = 30
COAST_BUFFER_M = 1500
# Guard ratios whose green + IR denominator is near zero, in reflectance units.
MIN_DENOMINATOR = 0.005
SENSORS = ["S2", "L8"]

def optical_bands(source, is_landsat):
    """Get calibrated blue, green, red, NIR, SWIR1 and SWIR2 channels."""
    if is_landsat:
        names = ["SR_B2", "SR_B3", "SR_B4", "SR_B5", "SR_B6", "SR_B7"]
    else:
        names = ["B2", "B3", "B4", "B8", "B11", "B12"]
    bands = []
    for name in names:
        digital = source.read(source.descriptions.index(name) + 1)
        if is_landsat:
            refl = digital.astype("float32") * radiometry.LANDSAT_SCALE + radiometry.LANDSAT_OFFSET
            # Signed int16 saturation ceiling, fill, and negative DN cannot be used.
            refl = np.where((digital > 0) & (digital < 32767), refl, np.nan)
        else:
            # Harmonized exports. Zero can be a valid post-harmonization value.
            refl = digital.astype("float32") / radiometry.S2_QUANTIFICATION_VALUE
        bands.append(refl)
    return bands

def load_scene(data, key, affine, inside):
    """Read bands and make independent QA and strict Landsat-screen masks."""
    path = data / (key + ".tif")
    is_landsat = "landsat" in key
    cloud_companion = None
    with rasterio.open(path) as source:
        if source.transform != affine or source.shape != inside.shape or source.crs.to_epsg() != 32749:
            raise ValueError(f"Incompatible input grid: {path}")
        bands = optical_bands(source, is_landsat)
        footprint = source.dataset_mask() > 0
        if is_landsat:
            quality = source.read(source.descriptions.index("QA_PIXEL") + 1)
            bad = radiometry.landsat_qa_mask(quality)
            qa_type = "QA_PIXEL"
        elif "SCL" in source.descriptions:
            scl = source.read(source.descriptions.index("SCL") + 1)
            bad = radiometry.s2_scl_mask(scl, (0, 1, 3, 8, 9, 10, 11))
            qa_type = "SCL"
        else:
            cloud_companion = data / (key + "_cloud_prob.tif")
            with rasterio.open(cloud_companion) as cloud:
                if cloud.transform != affine or cloud.shape != inside.shape or cloud.crs.to_epsg() != 32749:
                    raise ValueError("Mismatched cloud probability raster")
                probability = cloud.read(1)
            quality = source.read(source.descriptions.index("QA60") + 1).astype("uint16")
            cloud_bits = (1 << 10) | (1 << 11)
            bad = (probability > 40) | ((quality & cloud_bits) > 0)
            qa_type = "QA60 + s2cloudless >40%"
        strict = np.ones_like(inside)
        if is_landsat:
            for name in ("SR_B3", "SR_B6"):
                digital = source.read(source.descriptions.index(name) + 1)
                strict &= (digital >= 7273) & (digital < 32767)
    usable = inside & footprint & ~radiometry.dilate_mask(bad, 1)
    return {"bands": bands, "valid": usable, "strict": strict, "qa": qa_type,
            "raw_flag_pct": 100 * np.count_nonzero(bad & inside)/inside.sum(),
            "path": path, "companion": cloud_companion}

def ratio(visible, infrared):
    """Constrain index support and bound negative-reflectance ratio excursions."""
    denominator = visible + infrared
    value = indices.normalized_difference(visible, infrared)
    return np.where(denominator >= MIN_DENOMINATOR, np.clip(value, -1, 1), np.nan)

def index_images(bands):
    """Compare candidates under a shared finite support when scoring them."""
    blue, green, red, nir, swir1, swir2 = bands
    return {"ndwi": ratio(green, nir), "mndwi": ratio(green, swir1),
            "awei_nsh": indices.awei_nsh(green, nir, swir1, swir2),
            "awei_sh": indices.awei_sh(blue, green, nir, swir1, swir2),
            "ndvi": ratio(red, nir)}

def coast_geometry(repo, affine, inside):
    """Orient the longest OSM segment toward the north and derive a landward baseline."""
    vectors = repo / "data/vectors"
    coast_table = gpd.read_file(vectors / "osm_coastline_ref.geojson").to_crs(32749)
    coast = max(coast_table.geometry, key=lambda line: line.length)
    if coast.coords[0][1] > coast.coords[-1][1]:
        coast = LineString(list(coast.coords)[::-1])
    baseline = change.make_fallback_baseline(coast, smooth_tolerance_m=400, offset_distance_m=1800)
    transects = change.make_transects(baseline, spacing_m=50, length_m=4000)
    coast_band = geometry_mask([coast.buffer(COAST_BUFFER_M)], inside.shape, affine, invert=True)
    seed_point = gpd.read_file(vectors / "sea_seed.geojson").to_crs(32749).geometry.iloc[0]
    village = gpd.read_file(vectors / "timbulsloko_village_point.geojson").to_crs(32749).geometry.iloc[0]
    seed = rasterio.transform.rowcol(affine, seed_point.x, seed_point.y)
    return coast, baseline, transects, coast_band, seed, village

def sea_classification(index, valid, coast_band, seed, method="otsu_buffer", radius=2):
    """Threshold, clean the mask and trace open water from the offshore seed."""
    usable = valid & np.isfinite(index)
    water, thresholds = segment.threshold(index, method, valid_mask=usable, buffer_mask=coast_band)
    water = segment.clean_mask(water, 1, 1, 3) & usable
    # Clouds can mask the fixed seed. Search the western offshore region if needed.
    from skimage.morphology import disk
    core = ndimage.binary_erosion(water, structure=disk(radius))
    seed_row, seed_col = seed
    if not core[seed_row, seed_col]:
        candidate_rows, candidate_cols = np.where(core & ~coast_band)
        distance_sq = (candidate_rows-seed_row)**2 + (candidate_cols-seed_col)**2
        if not len(distance_sq):
            raise ValueError("No valid offshore seed outside the coastal buffer")
        # Only search in the offshore half (west of fixed seed + 600 m).
        distance_sq = np.where(candidate_cols <= seed_col + 20, distance_sq, np.inf)
        if not np.isfinite(distance_sq).any():
            raise ValueError("No valid water core in the offshore seed search region")
        nearest = int(np.argmin(distance_sq))
        seed_row = int(candidate_rows[nearest])
        seed_col = int(candidate_cols[nearest])
        print(f"Offshore seed displaced to ({seed_row}, {seed_col})", flush=True)
    sea = segment.extract_sea(water, seed_row, seed_col, erosion_radius=radius)
    return sea, usable, thresholds

def lines_for_sea(sea, valid, affine):
    """Extract only sea/nonsea edges where the four marching-squares pixels are valid."""
    coordinates = measure.find_contours(sea.astype(float), 0.5, mask=valid)
    lines = []
    for position in coordinates:
        if len(position) >= 4:
            lines.append(contour.to_linestring(position, affine))
    if not lines:
        raise ValueError("No valid shorelines")
    return MultiLineString(lines), coordinates

def intersection_distances(transects, shoreline, sea, valid, affine):
    """Use sea/land-supported unambiguous crossings from land to open water."""
    distances, multiple = change.intersect_transects(transects, shoreline)
    checked = distances.copy()
    for number, transect in enumerate(transects):
        distance = distances[number]
        if not np.isfinite(distance) or multiple[number] or distance <= 60 or distance >= 3940:
            checked[number] = np.nan
            continue
        samples = [transect.interpolate(0), transect.interpolate(distance - 45),
                   transect.interpolate(distance + 45), transect.interpolate(transect.length)]
        classes = []
        for point in samples:
            row, col = rasterio.transform.rowcol(affine, point.x, point.y)
            if row < 0 or col < 0 or row >= valid.shape[0] or col >= valid.shape[1]:
                classes.append(None)
            elif not valid[row, col]:
                classes.append(None)
            else:
                classes.append(bool(sea[row, col]))
        # Offshore endpoint can lie beyond the AOI. Its immediate seaward side must be sea.
        if classes[0] is not False or classes[1] is not False or classes[2] is not True or classes[3] is False:
            checked[number] = np.nan
    return checked, multiple

def elapsed(value):
    """Decimal dates using each calendar year's actual day count."""
    moment = date.fromisoformat(value)
    start = date(moment.year, 1, 1)
    end = date(moment.year + 1, 1, 1)
    return moment.year + (moment - start).days / (end - start).days

def metric_summary(values):
    """Summarize a distribution and keep its effective sample size."""
    finite = np.asarray(values)
    finite = finite[np.isfinite(finite)]
    if not len(finite):
        return {"n": 0, "median": None, "q25": None, "q75": None}
    return {"n": len(finite), "median": float(np.median(finite)),
            "q25": float(np.percentile(finite, 25)), "q75": float(np.percentile(finite, 75))}

def area_stats(before, after, spatial_mask):
    """Return gross/net area on shared valid footprint, plus masks for mapping."""
    joint = before["valid"] & after["valid"] & spatial_mask
    result = change.area_change(~before["sea"], before["sea"],
                                ~after["sea"], after["sea"], joint, PIXEL_M)
    numeric = {key: result[key] for key in ("loss_ha", "gain_ha", "net_ha")}
    numeric["shared_ha"] = float(joint.sum() * .09)
    numeric["domain_ha"] = float(spatial_mask.sum() * .09)
    numeric["shared_pct"] = float(100 * joint.sum() / spatial_mask.sum())
    numeric["transition_pixels"] = result["transition_matrix"].tolist()
    return numeric, result, joint

def scene_inventory(data, output, repo=None):
    """Check every delivery raster has the same grid and a documented identity."""
    records = []
    scenes_path = data / "scenes.csv"
    if not scenes_path.is_file() and repo is not None and (repo / "metadata" / "scenes.csv").is_file():
        scenes_path = repo / "metadata" / "scenes.csv"
    metadata = pd.read_csv(scenes_path).set_index("scene_key")
    paths = sorted(data.glob("*.tif"))
    for path in paths:
        with rasterio.open(path) as raster:
            base_key = path.stem.removesuffix("_cloud_prob")
            records.append({"file": path.name, "metadata_match": base_key in metadata.index,
                            "type": raster.descriptions[-1], "crs": str(raster.crs),
                            "rows": raster.height, "cols": raster.width, "pixel_m": raster.res[0],
                            "affine": str(tuple(raster.transform)[:6])})
    audit = pd.DataFrame(records)
    audit.to_csv(output / "tables/inventaris_geotiff.csv", index=False)
    if len(audit["affine"].unique()) != 1 or not audit["metadata_match"].all():
        raise ValueError("Unexpected raster or incompatible grid in folder")
    return metadata, len(paths)

def local_rgb(bands):
    """Contrast stretch for presentation graphics only."""
    rgb_bands = [bands[2], bands[1], bands[0]]
    stretched = []
    for band in rgb_bands:
        scaled = enhance.percentile_stretch(band)
        stretched.append(np.nan_to_num(scaled) ** .75)
    return np.stack(stretched, axis=2)

def save_plot(fig, output, name):
    """Export an attributed exhibit and close the figure."""
    fig.savefig(output / "figures" / name, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)

def evaluate_methods(scene, images, coast_band, seed, labels):
    """Score candidate masks on identical interpretable reference points."""
    support = scene["valid"].copy()
    for name in ("ndwi", "mndwi", "awei_sh", "awei_nsh"):
        support &= np.isfinite(images[name])
    rows = labels["row"].to_numpy()
    cols = labels["col"].to_numpy()
    chosen = support[rows, cols]
    rows = rows[chosen]
    cols = cols[chosen]
    true_labels = labels["label"].to_numpy()[chosen]
    records = []
    methods = [("mndwi", "otsu_buffer"), ("mndwi", "otsu"), ("mndwi", "adaptive"),
               ("mndwi", "multi_otsu"), ("mndwi", "hysteresis"),
               ("ndwi", "otsu_buffer"), ("awei_nsh", "otsu_buffer"), ("awei_sh", "otsu_buffer")]
    for name, method in methods:
        try:
            sea, valid, threshold_value = sea_classification(images[name], scene["valid"], coast_band, seed, method)
        except ValueError as error:
            records.append({"method": name + "/" + method, "n": 0, "status": str(error)})
            continue
        predicted = sea[rows, cols].astype(int)
        matrix = evaluate.confusion(true_labels, predicted)
        true_sea, false_nonsea, false_sea, true_nonsea = [int(count) for count in matrix.ravel()]
        union = true_sea + false_sea + false_nonsea
        record = {"method": name + "/" + method, "status": "scored", "n": len(true_labels),
                  "thresholds": "|".join(f"{value:.6g}" for value in threshold_value),
                  "oa": float(np.mean(predicted == true_labels)),
                  "iou": float(true_sea / union), "f1": float(2*true_sea / (union + true_sea)),
                  "tn": true_nonsea, "fp": false_sea, "fn": false_nonsea, "tp": true_sea}
        records.append(record)
    return records

def plot_results(output, packs, primary, bounds, coast, baseline, transects, village, metrics, masks, joint, pairs):
    """Produce figures used by the report and PowerPoint."""
    extent = [bounds.left, bounds.right, bounds.bottom, bounds.top]
    colors = ["#fde68a", "#ff9f68", "#e05c73", "#9d59dd", "#63a8ed", "#20d7b3"]
    key_before, key_after = PRIMARY[0], PRIMARY[-1]
    fig, axes = plt.subplots(1, 2, figsize=(11.8, 6))
    before = packs[key_before]
    after = packs[key_after]
    for ax, key in zip(axes, (key_before, key_after)):
        scene = packs[key]
        ax.imshow(scene["rgb"], extent=extent)
        for line in scene["line"].geoms:
            ax.plot(*line.xy, color="#2bf2cc", linewidth=1.1)
        ax.set_title(f"{scene['date']} · Sentinel-2")
        ax.set_axis_off()
        viz.add_attribution(ax, ["S2"])
    save_plot(fig, output, "segmentasi.png")

    fig, ax = plt.subplots(figsize=(8.6, 8))
    ax.imshow(after["rgb"] * .61, extent=extent)
    for color, key in zip(colors, PRIMARY):
        for index, line in enumerate(packs[key]["line"].geoms):
            label = None
            if index == 0:
                label = key[:4]
            ax.plot(*line.xy, color=color, linewidth=1, label=label)
    ax.plot(*baseline.xy, "--", color="white", linewidth=1, label="Acuan transek")
    ax.scatter(village.x, village.y, marker="+", c="white", s=80, label="Titik desa (OSM)")
    ax.legend(loc="upper left", fontsize=8, ncol=2)
    ax.set(xlim=extent[:2], ylim=extent[2:], xlabel="Easting (m)", ylabel="Northing (m)")
    ax.ticklabel_format(style="plain", useOffset=False)
    ax.set_title("Batas laut terbuka pada enam tanggal · UTM 49S")
    viz.add_attribution(ax, SENSORS + ["OSM"])
    save_plot(fig, output, "peta_garis_pantai.png")

    fig, ax = plt.subplots(figsize=(8.3, 8))
    ax.imshow(after["rgb"] * .76, extent=extent)
    change_class = np.zeros_like(joint, dtype=float)
    change_class[masks["loss_mask"]] = 1
    change_class[masks["gain_mask"]] = 2
    change_class[~joint] = 3
    masked = np.ma.masked_where(change_class == 0, change_class)
    ax.imshow(masked, extent=extent, cmap=ListedColormap(["#ec5425", "#2edbd3", "#b3aabc"]),
              vmin=1, vmax=3, interpolation="nearest", alpha=.85)
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color="#ec5425", label="Nonlaut → laut"),
                       Patch(color="#2edbd3", label="Laut → nonlaut"),
                       Patch(color="#b3aabc", label="Di luar cakupan bersama")], loc="upper left")
    ax.scatter(village.x, village.y, marker="+", c="white", s=82)
    ax.set(xlabel="Easting (m)", ylabel="Northing (m)", title="Perubahan kelas laut terbuka · 2016–2026")
    ax.ticklabel_format(style="plain", useOffset=False)
    viz.add_attribution(ax, ["S2"])
    save_plot(fig, output, "peta_perubahan.png")

    fig, ax = plt.subplots(figsize=(11, 4.5))
    ax.axhline(0, color="#7f8b97", linewidth=1)
    ax.scatter(metrics["transect_id"] * 50 / 1000, metrics["endpoint_nsm_m"], s=16, color="#207788",
               label="Pergeseran bersih 2016–2026")
    ax.set(xlabel="Jarak sepanjang garis acuan, selatan → utara (km)", ylabel="NSM (m)",
           title="Nilai negatif menunjukkan pergeseran ke darat")
    ax.grid(alpha=.24)
    ax.legend(loc="best")
    viz.add_attribution(ax, ["S2"])
    save_plot(fig, output, "grafik_transek.png")

    fig, axes = plt.subplots(1, 3, figsize=(13, 4.5), sharey=True)
    for ax, (landsat_key, sentinel_key) in zip(axes, PAIRS):
        landsat_distances = packs[landsat_key]["distances"]
        sentinel_distances = packs[sentinel_key]["distances"]
        joint_distances = np.isfinite(landsat_distances) & np.isfinite(sentinel_distances)
        left = landsat_distances[joint_distances]
        right = sentinel_distances[joint_distances]
        pair = pairs[list(axes).index(ax)]
        ax.scatter((left + right) / 2, left - right, s=11, alpha=.75, color="#207788")
        if pair["bias_m"] is not None:
            ax.axhline(pair["bias_m"], color="#e0613d")
            ax.axhline(pair["loa_low_m"], color="#a19b95", linestyle="--")
            ax.axhline(pair["loa_high_m"], color="#a19b95", linestyle="--")
        else:
            ax.text(.5, .5, "Tidak ada pasangan\ntransek yang lolos", ha="center", transform=ax.transAxes)
        ax.set_title(f"{pair['date']} · n={pair['count']}")
        ax.set_xlabel("Posisi rata-rata (m)")
        viz.add_attribution(ax, SENSORS)
    axes[0].set_ylabel("Landsat − Sentinel-2 (m)")
    fig.tight_layout()
    save_plot(fig, output, "kesepakatan_sensor.png")

def plot_failure(output, results, bounds, scenes):
    """Show the 2026 cross-sensor failure over each source image, including masked pixels."""
    left, right = PAIRS[-1]
    extent = [bounds.left, bounds.right, bounds.bottom, bounds.top]
    by_key = {scene["key"]: scene for scene in scenes}
    fig, axes = plt.subplots(1, 2, figsize=(11, 6))
    for ax, key, sensor, credit in [(axes[0], left, "Landsat 9", "L9"),
                                     (axes[1], right, "Sentinel-2", "S2")]:
        observed = results[key]
        ax.imshow(observed["rgb"], extent=extent)
        sea = np.ma.masked_where(~observed["sea"], observed["sea"])
        ax.imshow(sea, extent=extent, interpolation="nearest", cmap=ListedColormap(["#2adbd6"]), alpha=.42)
        value = by_key[key]["sea_ha"]
        ax.set_title(f"{sensor}, laut terklasifikasi {value:,.1f} ha", fontsize=11)
        ax.set_axis_off()
        viz.add_attribution(ax, [credit])
    fig.suptitle("24 September 2026 · Masker laut terbuka pada grid 30 m")
    save_plot(fig, output, "kasus_gagal_sensor.png")

def annotation_agreement(first, reference_dir, output):
    """Calculate blind interpretation agreement on the coordinates with two labels."""
    path = reference_dir / "referensi_visual_kedua.csv"
    if not path.exists():
        return []
    second = pd.read_csv(path)
    both = first.merge(second, on=["year", "row", "col"], suffixes=("_1", "_2"), validate="one_to_one")
    records = []
    for year, group in both.groupby("year"):
        usable = group.dropna(subset=["label_2"])
        first_values = usable["label_1"].to_numpy(dtype=int)
        second_values = usable["label_2"].to_numpy(dtype=int)
        records.append({"year": int(year), "sampled": len(group), "n": len(usable),
                        "agree": int(np.count_nonzero(first_values == second_values)),
                        "kappa": evaluate.cohen_kappa(first_values, second_values)})
    pd.DataFrame(records).to_csv(output / "tables/kesepakatan_anotator.csv", index=False)
    return records

def shape_analysis(results, village, affine, output):
    """Compare the dominant contour within a fixed northing band around Timbulsloko."""
    descriptions = []
    for key in PRIMARY:
        target_paths = []
        for path in results[key]["paths"]:
            y = affine.f + (path[:, 0] + .5)*affine.e
            within = (y >= village.y-1250) & (y < village.y+1250)
            changes = np.flatnonzero(within[1:] != within[:-1]) + 1
            for piece, usable in zip(np.split(path, changes), np.split(within, changes)):
                if usable[0] and len(piece) >= 6:
                    target_paths.append(piece)
        if not target_paths:
            continue
        coords = max(target_paths, key=len)
        line = contour.to_linestring(coords, affine)
        points_xy = np.asarray(line.coords)
        # Move from half-pixel marching positions to the containing integer cell.
        chain = descriptors.freeman_chain_code(np.floor(coords + .5))
        _, entropy = descriptors.chain_histogram(chain)
        coefficients = descriptors.fourier_descriptors(points_xy)
        signature = descriptors.normalized_fd_magnitudes(coefficients, 16)
        descriptions.append({"year": int(key[:4]), "points": len(coords), "length_m": float(line.length),
                             "north_span_m": float(np.ptp(points_xy[:, 1])), "freeman_entropy": float(entropy),
                             "fd_roughness": float(descriptors.fd_roughness(coefficients)),
                             "fourier_magnitudes": signature.tolist()})
    pd.DataFrame(descriptions).drop(columns="fourier_magnitudes", errors="ignore").to_csv(
        output / "tables/deskriptor.csv", index=False)
    return descriptions

def main(repo, data, output):
    """Execute preprocessing, reference evaluation and change analysis."""
    for folder in ("figures", "tables", "vectors"):
        (output / folder).mkdir(parents=True, exist_ok=True)
    metadata, count = scene_inventory(data, output, repo)
    with rasterio.open(data / (PRIMARY[-1] + ".tif")) as base:
        affine = base.transform
        bounds = base.bounds
        dimensions = base.shape
    aoi = gpd.read_file(repo / "data/aoi/aoi_timbulsloko.geojson").to_crs(32749)
    inside = geometry_mask(aoi.geometry, dimensions, affine, invert=True)
    coast, baseline, transects, coast_band, seed, village = coast_geometry(repo, affine, inside)
    reference_dir = repo / "data/baseline/visual_reference"
    labels_path = reference_dir / "referensi_visual.csv"
    labels = pd.read_csv(labels_path)
    selected_keys = list(dict.fromkeys(list(PRIMARY) + [key for pair in PAIRS for key in pair] + list(BACKUPS)))
    results = {}
    audits = []
    validation = []
    sensitivity = {}
    hashes = []
    for key in selected_keys:
        print(f"Processing {key}", flush=True)
        scene = load_scene(data, key, affine, inside)
        info = metadata.loc[key]
        images = index_images(scene["bands"])
        main_image = images["mndwi"]
        sea, valid, thresholds = sea_classification(main_image, scene["valid"], coast_band, seed)
        line, paths = lines_for_sea(sea, valid, affine)
        distances, multi = intersection_distances(transects, line, sea, valid, affine)
        date_string = str(info["date_utc"])
        sensor = "Sentinel-2"
        if "landsat-8" in key:
            sensor = "Landsat 8"
        if "landsat-9" in key:
            sensor = "Landsat 9"
        scene_record = {"key": key, "date": date_string, "sensor": sensor, "tide_m": float(info["tide_m"]),
                        "utc": str(info["time_utc"]), "product_id": str(info["product_id"]),
                        "catalog_cloud_pct": float(info["cloud_scene_pct"]),
                        "qa": scene["qa"], "raw_flag_pct": scene["raw_flag_pct"],
                        "valid_pct": float(100*valid.sum()/inside.sum()), "threshold": float(thresholds[0]),
                        "sea_ha": float(sea.sum()*.09), "distance_n": int(np.isfinite(distances).sum()),
                        "multiple": int(multi.sum()), "role": "utama" if key in PRIMARY else "pembanding"}
        audits.append(scene_record)
        for source_path in (scene["path"], scene["companion"]):
            if source_path is not None:
                hashes.append({"file": source_path.name,
                               "sha256": hashlib.sha256(source_path.read_bytes()).hexdigest()})
        results[key] = {"sea": sea, "valid": valid, "distances": distances, "line": line,
                        "rgb": local_rgb(scene["bands"]), "date": date_string, "paths": paths,
                        "green": scene["bands"][1], "nir": scene["bands"][3]}
        if key in (PRIMARY[0], PRIMARY[-1]):
            year = int(key[:4])
            for record in evaluate_methods(scene, images, coast_band, seed, labels[labels.year == year]):
                record["year"] = year
                validation.append(record)
        alternatives = {}
        if key in (PRIMARY[0], PRIMARY[-1]):
            for radius in (0, 1):
                alt_sea, alt_valid, _ = sea_classification(main_image, scene["valid"], coast_band, seed, radius=radius)
                alternatives[f"radius_{radius}"] = {"sea": alt_sea, "valid": alt_valid}
            alt_sea, alt_valid, _ = sea_classification(main_image, scene["valid"], coast_band, seed, "otsu")
            alternatives["global_otsu"] = {"sea": alt_sea, "valid": alt_valid}
            denoising = {}
            for method in ("median", "fft"):
                if method == "median":
                    filtered = enhance.denoise(np.where(valid, main_image, np.nan), method="median")
                else:
                    filtered = enhance.fft_lowpass(np.where(valid, main_image, np.nan))
                filtered_sea, filtered_valid, _ = sea_classification(filtered, valid, coast_band, seed)
                shared = filtered_valid & valid
                denoising[method] = {"bias": float(np.mean((filtered-main_image)[shared])),
                                     "changed_pct": float(100*np.mean((filtered_sea != sea)[shared]))}
            sensitivity[f"denoising_{year}"] = denoising
        if "landsat" in key:
            strict_valid = valid & scene["strict"]
            sensitivity[f"strict_{key}"] = {"extra_pct_aoi": float(100*(valid.sum()-strict_valid.sum())/inside.sum())}
        results[key]["alternatives"] = alternatives

    pd.DataFrame(audits).to_csv(output / "tables/citra_terpakai.csv", index=False)
    pd.DataFrame(hashes).to_csv(output / "tables/input_sha256.csv", index=False)
    pd.DataFrame(validation).to_csv(output / "tables/validasi_visual.csv", index=False)
    registration = []
    reference_nir = results[PRIMARY[-1]]["nir"]
    for key in PRIMARY:
        # Stable patch centred southeast of the shoreline. Grid verification is independent.
        patch = np.s_[285:365, 255:350]
        ref_patch = reference_nir[patch]
        moving_patch = results[key]["nir"][patch]
        offset = geometry.phase_correlation(np.nan_to_num(ref_patch), np.nan_to_num(moving_patch))
        registration.append({"key": key, "row_px": float(offset[0]), "col_px": float(offset[1])})
    pd.DataFrame(registration).to_csv(output / "tables/diagnostik_registrasi.csv", index=False)

    when = [elapsed(results[key]["date"]) for key in PRIMARY]
    distance_matrix = np.stack([results[key]["distances"] for key in PRIMARY])
    metrics = change.change_metrics(distance_matrix, when)
    ends = np.isfinite(distance_matrix[0]) & np.isfinite(distance_matrix[-1])
    all_dates = np.isfinite(distance_matrix).all(axis=0)
    metrics["endpoint_nsm_m"] = np.where(ends, distance_matrix[-1]-distance_matrix[0], np.nan)
    metrics["endpoint_epr_m_per_year"] = metrics["endpoint_nsm_m"]/(when[-1]-when[0])
    for index, key in enumerate(PRIMARY):
        metrics[f"jarak_{key[:4]}_m"] = distance_matrix[index]
    metrics.to_csv(output / "tables/transek.csv", index=False)
    before, after = results[PRIMARY[0]], results[PRIMARY[-1]]
    area, masks, joint = area_stats(before, after, inside)
    bands = []
    for name, low, high in (("Selatan", bounds.bottom, village.y-1250),
                            ("Sekitar Timbulsloko", village.y-1250, village.y+1250),
                            ("Utara", village.y+1250, bounds.top)):
        y = affine.f + (np.arange(dimensions[0])+.5)*affine.e
        area_band = inside & ((y >= low) & (y < high))[:, None]
        values, _, _ = area_stats(before, after, area_band)
        values["segment"] = name
        bands.append(values)
    y = affine.f + (np.arange(dimensions[0])+.5)*affine.e
    central = inside & (abs(y-village.y) < 1250)[:, None]
    for option in before["alternatives"]:
        values, _, _ = area_stats(before["alternatives"][option], after["alternatives"][option], inside)
        values_central, _, _ = area_stats(before["alternatives"][option], after["alternatives"][option], central)
        sensitivity[option] = values
        sensitivity[option + "_central"] = values_central
    alternative_area, _, _ = area_stats(results[BACKUPS[0]], after, inside)
    alternative_central, _, _ = area_stats(results[BACKUPS[0]], after, central)
    sensitivity["landsat_2016_endpoint"] = alternative_area
    sensitivity["landsat_2016_endpoint_central"] = alternative_central
    sensitivity["tide_scenarios"] = [
        {"slope": slope, "endpoint_waterline_shift_m": evaluate.tide_error(0.075-0.062, slope)}
        for slope in (.001, .005, .01)
    ]
    plot_failure(output, results, bounds, audits)

    pair_records = []
    for landsat, sentinel in PAIRS:
        first, second = results[landsat], results[sentinel]
        shared_transects = np.isfinite(first["distances"]) & np.isfinite(second["distances"])
        if shared_transects.sum() >= 2:
            agreement = evaluate.cross_sensor_agreement(first["distances"], second["distances"])
            agreement["status"] = "paired"
        else:
            agreement = {"count": int(shared_transects.sum()), "bias_m": None, "rmse_m": None,
                         "loa_low_m": None, "loa_high_m": None,
                         "status": "mask failed: no usable paired shoreline"}
        if agreement["status"] == "paired":
            for field, value in list(agreement.items()):
                if isinstance(value, float) and not np.isfinite(value):
                    agreement[field] = None
        shared = first["valid"] & second["valid"]
        sea_union = (first["sea"] | second["sea"]) & shared
        sea_overlap = (first["sea"] & second["sea"]) & shared
        agreement.update({"date": second["date"], "landsat": landsat, "sentinel": sentinel,
                          "mask_iou": float(sea_overlap.sum()/sea_union.sum()),
                          "shared_pct": float(100*shared.sum()/inside.sum())})
        pair_records.append(agreement)
    pd.DataFrame(pair_records).to_csv(output / "tables/antarsensor.csv", index=False)
    pd.DataFrame(bands).to_csv(output / "tables/perubahan_luas_segmen.csv", index=False)
    for name, records, shapes in [
        ("garis_pantai", audits, [results[item["key"]]["line"] for item in audits]),
        ("transek", metrics.to_dict("records"), transects),
        ("garis_acuan", [{"source": "Offset OSM ke darat"}], [baseline]),
    ]:
        gpd.GeoDataFrame(records, geometry=shapes, crs=32749).to_crs(4326).to_file(
            output / "vectors" / (name + ".geojson"), driver="GeoJSON")
    annotations = annotation_agreement(labels, reference_dir, output)
    shapes = shape_analysis(results, village, affine, output)
    data_summary = {"annotation_agreement": annotations, "shapes": shapes, "n_tif": count, "n_aoi": int(inside.sum()), "n_transects": len(transects),
                    "n_endpoint_transects": int(ends.sum()), "n_all_transects": int(all_dates.sum()),
                    "nsm": metric_summary(metrics["endpoint_nsm_m"]),
                    "epr": metric_summary(metrics["endpoint_epr_m_per_year"]),
                    "lrr": metric_summary(metrics.loc[all_dates, "lrr_m_per_year"]),
                    "sce": metric_summary(metrics.loc[all_dates, "sce_m"]),
                    "area": area, "areas_by_segment": bands, "pairs": pair_records, "validation": validation,
                    "scenes": audits, "sensitivity": sensitivity, "registration": registration}
    (output / "tables/ringkasan.json").write_text(json.dumps(data_summary, indent=2, allow_nan=False), encoding="utf-8")
    plot_results(output, results, PRIMARY, bounds, coast, baseline, transects, village, metrics, masks, joint, pair_records)

# This is an explicit terminal run. The repo modules remain import-only.
main(args.repo, args.data, args.output)
