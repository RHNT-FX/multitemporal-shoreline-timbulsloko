"""Measure shoreline change: transects, rates, distances and area. Owner: M3.

Sign rule: distances are measured from a baseline on LAND towards the sea. So a negative
NSM, EPR or LRR means the shoreline moved landward (erosion).
Reference: Thieler et al. (2009), DSAS (Digital Shoreline Analysis System).
"""
import math

import numpy as np
import pandas as pd
from scipy import ndimage
from scipy import spatial
from scipy import stats
from shapely.geometry import LineString
from shapely.geometry import MultiPoint
from shapely.geometry import Point


def make_fallback_baseline(reference_line: LineString, smooth_tolerance_m: float = 200.0,
                           offset_distance_m: float = 1500.0,
                           landward_side: str = "right") -> LineString:
    """Build a fallback landward baseline from a smoothed coastline when QGIS baseline is absent.

    Inputs:
        reference_line: LineString in EPSG:32749 (drawn SW->NE so sea is left, land is right).
        smooth_tolerance_m: Douglas-Peucker smoothing tolerance before offsetting.
        offset_distance_m: distance to shift landward in metres.
        landward_side: "right" (for SW->NE baseline) or "left".

    Returns:
        Smoothed LineString offset to the landward side.
    """
    smoothed = reference_line.simplify(float(smooth_tolerance_m), preserve_topology=False)
    signed_distance = float(offset_distance_m)
    if landward_side == "right":
        signed_distance = -signed_distance
    elif landward_side != "left":
        raise ValueError(f"landward_side must be 'left' or 'right', got '{landward_side}'")

    offset_line = smoothed.offset_curve(signed_distance)
    if offset_line.geom_type == "MultiLineString":
        longest_part = None
        longest_len = -1.0
        for geom_part in offset_line.geoms:
            if geom_part.length > longest_len:
                longest_len = geom_part.length
                longest_part = geom_part
        return longest_part
    return offset_line


def make_transects(baseline: LineString, spacing_m: float = 50, length_m: float = 4000,
                   seaward_side: str = "left") -> list[LineString]:
    """Lines at right angles to the baseline, every spacing_m metres, pointing to the sea.

    Inputs:
        baseline: the transect baseline in EPSG:32749 (drawn south-west to north-east,
            so the sea is on the left).
        spacing_m: distance between transects along the baseline.
        length_m: length of each transect.
        seaward_side: "left" or "right" of the baseline direction.

    Returns:
        List of shapely LineString transects starting on the baseline and extending length_m.

    Steps:
        1. For every distance 0, spacing_m, 2 * spacing_m, ... along the baseline,
           get the point with baseline.interpolate(distance).
        2. Direction of the baseline there: from the point 1 m before to the point 1 m after.
        3. Turn that direction 90 degrees to the seaward side.
        4. Transect = line from the point, length_m long, in that direction.
    """
    if seaward_side not in ("left", "right"):
        raise ValueError(f"seaward_side must be 'left' or 'right', got '{seaward_side}'")

    total_length = float(baseline.length)
    if total_length <= 0.0:
        raise ValueError("baseline must have positive length")

    distances_along = []
    current_dist = 0.0
    while current_dist <= total_length + 1e-6:
        distances_along.append(min(current_dist, total_length))
        current_dist = current_dist + float(spacing_m)

    transects = []
    for dist in distances_along:
        origin_point = baseline.interpolate(dist)
        dist_before = max(0.0, dist - 1.0)
        dist_after = min(total_length, dist + 1.0)
        pt_before = baseline.interpolate(dist_before)
        pt_after = baseline.interpolate(dist_after)

        dx = float(pt_after.x - pt_before.x)
        dy = float(pt_after.y - pt_before.y)
        seg_len = math.hypot(dx, dy)
        if seg_len <= 1e-12:
            continue

        unit_x = dx / seg_len
        unit_y = dy / seg_len
        if seaward_side == "left":
            normal_x = -unit_y
            normal_y = unit_x
        else:
            normal_x = unit_y
            normal_y = -unit_x

        end_x = float(origin_point.x) + float(length_m) * normal_x
        end_y = float(origin_point.y) + float(length_m) * normal_y
        transect_line = LineString([(float(origin_point.x), float(origin_point.y)), (end_x, end_y)])
        transects.append(transect_line)

    return transects


def _extract_intersection_points(geom) -> list[Point]:
    """Collect shapely Point objects from an intersection geometry."""
    if geom.is_empty:
        return []
    if geom.geom_type == "Point":
        return [geom]
    if geom.geom_type == "MultiPoint":
        return list(geom.geoms)
    if geom.geom_type == "LineString":
        return [Point(geom.coords[0]), Point(geom.coords[-1])]
    if geom.geom_type == "GeometryCollection":
        points = []
        for sub_geom in geom.geoms:
            sub_pts = _extract_intersection_points(sub_geom)
            for pt in sub_pts:
                points.append(pt)
        return points
    return []


def intersect_transects(transects: list[LineString], shoreline: LineString,
                        which_crossing: str = "seaward") -> tuple[np.ndarray, np.ndarray]:
    """Distance from the baseline to the shoreline along every transect.

    Inputs:
        transects: list of LineStrings starting on the landward baseline and pointing seaward.
        shoreline: LineString (or MultiLineString) shoreline in the same CRS.
        which_crossing: "seaward" (largest distance from baseline) or "landward" (smallest).

    Returns:
        distances_m: one distance per transect; NaN where the transect does not cross the shoreline.
        has_several_crossings: True where the transect crosses the shoreline more than once.
    """
    if which_crossing not in ("seaward", "landward"):
        raise ValueError(f"which_crossing must be 'seaward' or 'landward', got '{which_crossing}'")

    n_transects = len(transects)
    distances_m = np.full(n_transects, np.nan, dtype=np.float64)
    has_several_crossings = np.zeros(n_transects, dtype=bool)

    for idx, transect in enumerate(transects):
        intersection_geom = transect.intersection(shoreline)
        crossing_points = _extract_intersection_points(intersection_geom)
        if len(crossing_points) == 0:
            continue

        origin_pt = Point(transect.coords[0])
        crossing_distances = []
        for pt in crossing_points:
            crossing_distances.append(float(origin_pt.distance(pt)))

        if len(crossing_distances) > 1:
            has_several_crossings[idx] = True

        if which_crossing == "seaward":
            distances_m[idx] = max(crossing_distances)
        else:
            distances_m[idx] = min(crossing_distances)

    return distances_m, has_several_crossings


def change_metrics(distances_m: np.ndarray, decimal_years: list[float]) -> pd.DataFrame:
    """Change numbers for every transect (DSAS-style).

    Inputs:
        distances_m: shape (number_of_epochs, number_of_transects), from intersect_transects.
        decimal_years: date of each epoch, e.g. 2016.50 (column decimal_year of the scene table).

    Returns:
        DataFrame with one row per transect and columns:
            transect_id, nsm_m, sce_m, epr_m_per_year, lrr_m_per_year,
            r_squared, standard_error, ci_95_m_per_year, valid_epochs.
    """
    years_array = np.array(decimal_years, dtype=np.float64)
    if distances_m.ndim != 2:
        raise ValueError(f"distances_m must be 2-D (epochs, transects), got {distances_m.shape}")
    if distances_m.shape[0] != len(years_array):
        raise ValueError("Number of rows in distances_m must match len(decimal_years)")

    n_transects = distances_m.shape[1]
    rows = []

    for col_idx in range(n_transects):
        series = distances_m[:, col_idx].astype(np.float64)
        valid_mask = np.isfinite(series)
        valid_years = years_array[valid_mask]
        valid_dists = series[valid_mask]
        valid_count = int(len(valid_dists))

        if valid_count >= 2:
            sort_order = np.argsort(valid_years)
            sorted_years = valid_years[sort_order]
            sorted_dists = valid_dists[sort_order]

            nsm_m = float(sorted_dists[-1] - sorted_dists[0])
            sce_m = float(np.max(sorted_dists) - np.min(sorted_dists))
            delta_t = float(sorted_years[-1] - sorted_years[0])
            if delta_t > 1e-9:
                epr_m_per_year = nsm_m / delta_t
            else:
                epr_m_per_year = np.nan
        else:
            nsm_m = np.nan
            sce_m = np.nan
            epr_m_per_year = np.nan

        if valid_count >= 3:
            # stats.linregress fits ordinary least squares line y = slope * x + intercept
            reg = stats.linregress(valid_years, valid_dists)
            lrr_m_per_year = float(reg.slope)
            r_squared = float(reg.rvalue ** 2)
            standard_error = float(reg.stderr)
            # 95% confidence half-width using Student-t critical value for n - 2 df
            t_crit = float(stats.t.ppf(0.975, df=valid_count - 2))
            ci_95_m_per_year = t_crit * standard_error
        else:
            lrr_m_per_year = np.nan
            r_squared = np.nan
            standard_error = np.nan
            ci_95_m_per_year = np.nan

        rows.append({
            "transect_id": col_idx,
            "nsm_m": nsm_m,
            "sce_m": sce_m,
            "epr_m_per_year": epr_m_per_year,
            "lrr_m_per_year": lrr_m_per_year,
            "r_squared": r_squared,
            "standard_error": standard_error,
            "ci_95_m_per_year": ci_95_m_per_year,
            "valid_epochs": valid_count,
        })

    return pd.DataFrame(rows)


def edt_displacement(shoreline_before_mask: np.ndarray, shoreline_after_row_col: np.ndarray,
                     land_before_mask: np.ndarray, pixel_size_m: float) -> np.ndarray:
    """How far every point of the later shoreline is from the earlier shoreline (experiment E7).

    Inputs:
        shoreline_before_mask: boolean mask where True marks earlier shoreline pixels.
        shoreline_after_row_col: shape (N, 2) holding (row, col) of later shoreline points.
        land_before_mask: boolean mask where True marks earlier land.
        pixel_size_m: pixel size in metres.

    Returns:
        1-D signed displacement in metres (negative = moved landward / erosion).
    """
    if shoreline_before_mask.dtype != bool:
        raise ValueError("shoreline_before_mask must be boolean")
    if land_before_mask.dtype != bool:
        raise ValueError("land_before_mask must be boolean")

    # ndimage.distance_transform_edt computes Euclidean distance in pixels to nearest True in shoreline_before_mask
    distance_px = ndimage.distance_transform_edt(~shoreline_before_mask)
    rows, cols = shoreline_before_mask.shape

    displacements = []
    for pt in shoreline_after_row_col:
        r_idx = int(round(float(pt[0])))
        c_idx = int(round(float(pt[1])))
        r_clamped = max(0, min(rows - 1, r_idx))
        c_clamped = max(0, min(cols - 1, c_idx))
        dist_m = float(distance_px[r_clamped, c_clamped]) * float(pixel_size_m)
        if land_before_mask[r_clamped, c_clamped]:
            dist_m = -dist_m
        displacements.append(dist_m)

    return np.array(displacements, dtype=np.float64)


def hausdorff(first_points_xy: np.ndarray, second_points_xy: np.ndarray) -> float:
    """Hausdorff distance in metres: the worst-case distance between two shorelines.

    = the larger of scipy.spatial.distance.directed_hausdorff in both directions.
    """
    if len(first_points_xy) == 0 or len(second_points_xy) == 0:
        raise ValueError("Both point arrays must be non-empty for Hausdorff distance")

    # spatial.distance.directed_hausdorff returns (distance, index_1, index_2)
    dist_forward, _, _ = spatial.distance.directed_hausdorff(first_points_xy, second_points_xy)
    dist_backward, _, _ = spatial.distance.directed_hausdorff(second_points_xy, first_points_xy)
    return float(max(dist_forward, dist_backward))


def area_change(land_before_mask: np.ndarray, sea_before_mask: np.ndarray,
                land_after_mask: np.ndarray, sea_after_mask: np.ndarray,
                valid_mask: np.ndarray, pixel_size_m: float) -> dict:
    """Land lost and gained between two dates, in hectares.

    Inputs:
        land_before_mask, sea_before_mask: boolean masks at earlier date.
        land_after_mask, sea_after_mask: boolean masks at later date.
        valid_mask: True where both epochs have usable (non-cloud, non-nodata) pixels.
        pixel_size_m: pixel resolution in metres.

    Returns:
        Dictionary with loss_ha, gain_ha, net_ha (gain - loss), loss_mask, gain_mask,
        and transition_matrix (2 x 2 pixel counts: rows=[land_before, sea_before],
        cols=[land_after, sea_after]).
    """
    loss_mask = land_before_mask & sea_after_mask & valid_mask
    gain_mask = sea_before_mask & land_after_mask & valid_mask

    stable_land = land_before_mask & land_after_mask & valid_mask
    stable_sea = sea_before_mask & sea_after_mask & valid_mask

    pixel_ha = (float(pixel_size_m) * float(pixel_size_m)) / 10000.0
    loss_ha = float(np.sum(loss_mask)) * pixel_ha
    gain_ha = float(np.sum(gain_mask)) * pixel_ha
    net_ha = gain_ha - loss_ha

    transition_matrix = np.array([
        [int(np.sum(stable_land)), int(np.sum(loss_mask))],
        [int(np.sum(gain_mask)), int(np.sum(stable_sea))],
    ], dtype=np.int64)

    return {
        "loss_ha": loss_ha,
        "gain_ha": gain_ha,
        "net_ha": net_ha,
        "loss_mask": loss_mask,
        "gain_mask": gain_mask,
        "transition_matrix": transition_matrix,
    }
