"""Find the sea-land boundary and turn it into map lines. Owner: M3.

Course topics: Sub-CPMK 7 (edge detection) and Sub-CPMK 9 (representation).
"""
import cv2
import numpy as np
from rasterio import transform as rasterio_transform
from scipy import ndimage
from shapely.geometry import LineString
from skimage import feature
from skimage import measure
from skimage import segmentation


def _sea_boundary_distance(sea_mask: np.ndarray) -> np.ndarray:
    """Euclidean distance in pixels from every pixel to the boundary of sea_mask."""
    # segmentation.find_boundaries finds 1-pixel edges between True and False
    boundary_mask = segmentation.find_boundaries(sea_mask, mode="inner")
    if not boundary_mask.any():
        return np.full(sea_mask.shape, np.inf, dtype=np.float32)
    # ndimage.distance_transform_edt computes pixel distance to the nearest True pixel
    distance_map = ndimage.distance_transform_edt(~boundary_mask)
    return distance_map.astype(np.float32)


def pixel_boundary(sea_mask: np.ndarray) -> list[np.ndarray]:
    """Boundary pixels of the sea mask, in order along the boundary.

    Inputs:
        sea_mask: boolean array (True = open sea).

    Returns:
        A list of arrays, one per boundary piece, each with shape (number_of_points, 2)
        holding (row, col). This is also the input for the Freeman chain code.
    """
    if sea_mask.dtype != bool:
        raise ValueError(f"sea_mask must contain True/False values, got {sea_mask.dtype}")

    mask_uint8 = sea_mask.astype(np.uint8) * 255
    # cv2.findContours returns (x, y) = (col, row) coordinates along external boundaries
    contours_xy, _ = cv2.findContours(mask_uint8, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)

    boundaries = []
    for contour in contours_xy:
        points_xy = contour.reshape(-1, 2)
        # Swap (col, row) to (row, col)
        points_row_col = points_xy[:, ::-1].copy()
        boundaries.append(points_row_col)

    boundaries.sort(key=len, reverse=True)
    return boundaries


def _split_contiguous_runs(points_row_col: np.ndarray, keep_flags: np.ndarray) -> list[np.ndarray]:
    """Split a polyline into contiguous segments where keep_flags is True."""
    segments = []
    current_run = []
    for idx in range(len(points_row_col)):
        if keep_flags[idx]:
            current_run.append(points_row_col[idx])
        else:
            if len(current_run) >= 2:
                segments.append(np.array(current_run, dtype=np.float64))
            current_run = []
    if len(current_run) >= 2:
        segments.append(np.array(current_run, dtype=np.float64))
    return segments


def subpixel_shoreline(index_image: np.ndarray, threshold_value: float, sea_mask: np.ndarray,
                       band_width_px: int = 2, valid_mask: np.ndarray | None = None) -> list[np.ndarray]:
    """Shoreline with sub-pixel precision (marching squares).

    Inputs:
        index_image: 2-D index image (e.g. MNDWI).
        threshold_value: contour level T.
        sea_mask: boolean mask of the open sea.
        band_width_px: keep only contour points within this distance of the sea boundary.
        valid_mask: True where pixel is usable (not cloud/nodata).

    Returns:
        List of (N, 2) float64 arrays holding (row, col) sorted longest first.
    """
    rows, cols = index_image.shape
    distance_to_sea_edge = _sea_boundary_distance(sea_mask)

    safe_index = index_image.astype(np.float64).copy()
    nan_mask = ~np.isfinite(safe_index)
    if nan_mask.any():
        _, nearest_indices = ndimage.distance_transform_edt(
            nan_mask, return_distances=True, return_indices=True
        )
        safe_index = safe_index[nearest_indices[0], nearest_indices[1]]

    # measure.find_contours extracts sub-pixel iso-contours via marching squares
    raw_contours = measure.find_contours(safe_index, level=float(threshold_value))

    kept_segments = []
    for contour in raw_contours:
        n_pts = len(contour)
        if n_pts < 2:
            continue
        keep_flags = np.ones(n_pts, dtype=bool)
        for pt_idx in range(n_pts):
            row_f = float(contour[pt_idx, 0])
            col_f = float(contour[pt_idx, 1])
            row_int = int(round(row_f))
            col_int = int(round(col_f))

            if row_int <= 0 or row_int >= rows - 1 or col_int <= 0 or col_int >= cols - 1:
                keep_flags[pt_idx] = False
                continue

            if distance_to_sea_edge[row_int, col_int] > float(band_width_px):
                keep_flags[pt_idx] = False
                continue

            if valid_mask is not None and not valid_mask[row_int, col_int]:
                keep_flags[pt_idx] = False
                continue

            if nan_mask[row_int, col_int]:
                keep_flags[pt_idx] = False

        pieces = _split_contiguous_runs(contour, keep_flags)
        for piece in pieces:
            kept_segments.append(piece)

    kept_segments.sort(key=len, reverse=True)
    return kept_segments


def sobel_gradient(index_image: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Compute Sobel gradient magnitude and direction in degrees (Sub-CPMK-7).

    Inputs:
        index_image: 2-D float image.

    Returns:
        magnitude: Sobel gradient magnitude M = sqrt(gx^2 + gy^2).
        angle_deg: gradient direction in degrees [-180, 180].
    """
    nan_mask = ~np.isfinite(index_image)
    safe = index_image.astype(np.float32).copy()
    if nan_mask.any():
        _, nearest_indices = ndimage.distance_transform_edt(
            nan_mask, return_distances=True, return_indices=True
        )
        safe = safe[nearest_indices[0], nearest_indices[1]]

    kernel_x = np.array([[-1.0, 0.0, 1.0], [-2.0, 0.0, 2.0], [-1.0, 0.0, 1.0]], dtype=np.float32)
    kernel_y = np.array([[-1.0, -2.0, -1.0], [0.0, 0.0, 0.0], [1.0, 2.0, 1.0]], dtype=np.float32)

    # ndimage.correlate applies a linear spatial filter kernel to the image
    grad_x = ndimage.correlate(safe, kernel_x, mode="reflect")
    grad_y = ndimage.correlate(safe, kernel_y, mode="reflect")
    magnitude = np.sqrt(grad_x * grad_x + grad_y * grad_y).astype(np.float32)
    angle_deg = np.degrees(np.arctan2(grad_y, grad_x)).astype(np.float32)
    magnitude[nan_mask] = np.nan
    angle_deg[nan_mask] = np.nan
    return magnitude, angle_deg


def canny_boundary(index_image: np.ndarray, sigma: float, sea_mask: np.ndarray,
                   band_width_px: int = 2) -> np.ndarray:
    """Canny edges of the index image, kept only near the sea boundary (experiment E5).

    Uses skimage.feature.canny(index_image, sigma=sigma). Canny also finds pond walls,
    which is why only edges within band_width_px of the sea boundary are kept.
    """
    nan_mask = ~np.isfinite(index_image)
    safe = index_image.astype(np.float32).copy()
    if nan_mask.any():
        _, nearest_indices = ndimage.distance_transform_edt(
            nan_mask, return_distances=True, return_indices=True
        )
        safe = safe[nearest_indices[0], nearest_indices[1]]

    # feature.canny performs Gaussian smoothing, gradient NMS, and hysteresis thresholding
    edge_mask = feature.canny(safe, sigma=float(sigma))
    distance_to_sea_edge = _sea_boundary_distance(sea_mask)
    near_sea = distance_to_sea_edge <= float(band_width_px)
    filtered_edges = np.logical_and(edge_mask, near_sea)
    filtered_edges[nan_mask] = False
    return filtered_edges.astype(bool)


def to_linestring(row_col_points: np.ndarray, transform: rasterio_transform.Affine) -> LineString:
    """Turn (row, col) pixel points into a line in map coordinates (EPSG:32749, metres).

    Use rasterio.transform.xy(transform, rows, cols, offset="center").
    offset="center" matters: a pixel's centre is half a pixel away from its corner.
    """
    if len(row_col_points) < 2:
        raise ValueError("row_col_points must contain at least 2 points to build a LineString")

    rows = row_col_points[:, 0]
    cols = row_col_points[:, 1]
    # rasterio_transform.xy converts (row, col) array indices into map (x, y) coordinates
    xs, ys = rasterio_transform.xy(transform, rows, cols, offset="center")
    coords = []
    for idx in range(len(xs)):
        coords.append((float(xs[idx]), float(ys[idx])))
    return LineString(coords)


def simplify(line: LineString, tolerance_m: float) -> LineString:
    """Douglas-Peucker simplification: line.simplify(tolerance_m, preserve_topology=False).

    tolerance_m is in metres: 0.5 pixel = 5 m for Sentinel-2 (10 m), 15 m for Landsat (30 m).
    """
    return line.simplify(float(tolerance_m), preserve_topology=False)
