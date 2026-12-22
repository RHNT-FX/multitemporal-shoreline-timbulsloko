"""Generate 200 stratified random evaluation points per epoch (160 coastal + 40 outer AOI).

Follows data/baseline/BASELINE_PROTOCOL.md (minimum 30 m spacing, seed=2026).

Usage:
    PYTHONPATH=src python scripts/generate_baseline_points.py --year 2026
"""
import argparse
import math
from pathlib import Path

import geopandas as gpd
import numpy as np
from shapely.geometry import Point

from shoreline import config


def _is_far_enough(candidate_x: float, candidate_y: float,
                   existing_points: list[tuple[float, float]],
                   min_spacing_m: float) -> bool:
    """Return True if candidate is at least min_spacing_m from all existing points."""
    min_sq = float(min_spacing_m) * float(min_spacing_m)
    for ex_x, ex_y in existing_points:
        dx = candidate_x - ex_x
        dy = candidate_y - ex_y
        if (dx * dx + dy * dy) < min_sq:
            return False
    return True


def generate_stratified_points(year: int, seed: int = 2026,
                               min_spacing_m: float = 30.0) -> Path:
    """Sample 160 coastal-buffer points and 40 outer-AOI points in EPSG:4326 GeoJSON."""
    params = config.load_params()
    working_crs = params["grid"]["crs"]
    buffer_m = float(params["segmentation"]["coastal_buffer_m"])
    n_coastal = int(params["evaluation"]["coastal_zone_points"])
    n_total = int(params["evaluation"]["baseline_points_per_epoch"])
    n_outer = n_total - n_coastal

    aoi_gdf = gpd.read_file(config.repo_path("aoi")).to_crs(working_crs)
    coast_gdf = gpd.read_file(config.repo_path("osm_coastline")).to_crs(working_crs)

    aoi_poly = aoi_gdf.geometry.unary_union
    coast_geom = coast_gdf.geometry.unary_union
    coastal_zone = aoi_poly.intersection(coast_geom.buffer(buffer_m))
    outer_zone = aoi_poly.difference(coastal_zone)

    rng = np.random.default_rng(int(seed) + int(year))
    selected_xy = []
    records = []

    for zone_name, zone_geom, target_count in [
        ("coastal_zone", coastal_zone, n_coastal),
        ("outer_aoi", outer_zone, n_outer),
    ]:
        min_x, min_y, max_x, max_y = zone_geom.bounds
        added = 0
        attempts = 0
        max_attempts = target_count * 200

        while added < target_count and attempts < max_attempts:
            attempts = attempts + 1
            cand_x = float(rng.uniform(min_x, max_x))
            cand_y = float(rng.uniform(min_y, max_y))
            pt = Point(cand_x, cand_y)
            if not zone_geom.contains(pt):
                continue
            if not _is_far_enough(cand_x, cand_y, selected_xy, min_spacing_m):
                continue

            selected_xy.append((cand_x, cand_y))
            added = added + 1
            records.append({
                "id": len(records) + 1,
                "year": int(year),
                "stratum": zone_name,
                "label": "",
                "subclass": "",
                "confidence": 0,
                "source": "",
                "source_date": "",
                "annotator": "",
                "geometry": pt,
            })

        if added < target_count:
            print(f"Warning: {zone_name} reached only {added}/{target_count} points")

    out_gdf = gpd.GeoDataFrame(records, crs=working_crs).to_crs("EPSG:4326")
    baseline_dir = config.repo_path("baseline_dir")
    baseline_dir.mkdir(parents=True, exist_ok=True)
    out_path = baseline_dir / f"points_{year}_unlabelled.geojson"
    out_gdf.to_file(out_path, driver="GeoJSON")
    print(f"Generated {len(out_gdf)} points -> {out_path}")
    return out_path


# Python fills in __name__ automatically.
# If you run this file directly (python scripts/generate_baseline_points.py), __name__ is "__main__",
# so the block below runs. If another file imports this file, it is skipped.
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate 200 stratified baseline points")
    parser.add_argument("--year", type=int, default=2026)
    args = parser.parse_args()
    generate_stratified_points(year=args.year)
