"""Put rasters on a fixed pixel grid, resample them, and check how well they line up. Owner: M1.

Course topics: Sub-CPMK 5 (registration, warping, zooming) and Sub-CPMK 3 (phase correlation,
which uses the Fourier shift theorem).
"""
import math

import geopandas as gpd
import numpy as np
from rasterio import transform as rasterio_transform
from rasterio import warp as rasterio_warp
from scipy import ndimage


def build_fixed_grid(aoi_geojson_path: str, pixel_size_m: float,
                     target_crs: str = "EPSG:32749") -> dict:
    """Create a snapped fixed pixel grid covering the AOI polygon.

    Inputs:
        aoi_geojson_path: path to the AOI GeoJSON file.
        pixel_size_m: target pixel size in metres (e.g. 10.0 or 30.0).
        target_crs: projected CRS string (default "EPSG:32749").

    Returns:
        Dictionary with keys x0, y_top, res_m, width, height, crs.
    """
    aoi_table = gpd.read_file(aoi_geojson_path)
    aoi_projected = aoi_table.to_crs(target_crs)
    min_x, min_y, max_x, max_y = aoi_projected.total_bounds

    x0 = math.floor(min_x / pixel_size_m) * pixel_size_m
    y_top = math.ceil(max_y / pixel_size_m) * pixel_size_m
    width = int(math.ceil((max_x - x0) / pixel_size_m))
    height = int(math.ceil((y_top - min_y) / pixel_size_m))

    grid = {
        "x0": float(x0),
        "y_top": float(y_top),
        "res": float(pixel_size_m),
        "width": width,
        "height": height,
        "crs": target_crs,
    }
    return grid


def reproject_to_grid(array: np.ndarray, source_profile: dict, grid: dict,
                      target_crs: str = "EPSG:32749",
                      resampling_method: str = "bilinear") -> tuple[np.ndarray, dict]:
    """Move a raster onto one of our fixed pixel grids.

    Every epoch of one sensor must sit on exactly the same pixels, otherwise comparing masks
    pixel by pixel shows fake change. (See 05_STEP_BY_STEP.md, step 1.1.)

    Inputs:
        array: shape (rows, cols) or (bands, rows, cols).
        source_profile: rasterio profile of the input (gives its crs and transform).
        grid: dictionary with x0, y_top, res, width and height.
        target_crs: the CRS of the grid.
        resampling_method: "nearest" for masks and class bands (QA_PIXEL, SCL), "nearest" or
            "bilinear" or "cubic" for reflectance.

    Returns:
        new_array: the data on the grid.
        new_profile: the matching profile.

    Steps:
        1. Build the target transform from the grid: Affine(res, 0, x0, 0, -res, y_top).
        2. Call rasterio.warp.reproject() with that transform, width, height and CRS.
    """
    method_map = {
        "nearest": rasterio_warp.Resampling.nearest,
        "bilinear": rasterio_warp.Resampling.bilinear,
        "cubic": rasterio_warp.Resampling.cubic,
    }
    if resampling_method not in method_map:
        raise ValueError(f"Unknown resampling_method '{resampling_method}'; choose from {list(method_map.keys())}")

    resampling_enum = method_map[resampling_method]
    target_transform = rasterio_transform.Affine(
        grid["res"], 0.0, grid["x0"], 0.0, -grid["res"], grid["y_top"]
    )
    target_height = int(grid["height"])
    target_width = int(grid["width"])

    is_two_dim = array.ndim == 2
    if is_two_dim:
        source_data = array[np.newaxis, :, :]  # shape: (1, rows, cols)
    elif array.ndim == 3:
        source_data = array
    else:
        raise ValueError(f"array must be 2-D or 3-D, but has shape {array.shape}")

    band_count = source_data.shape[0]
    destination_data = np.empty((band_count, target_height, target_width), dtype=source_data.dtype)
    if np.issubdtype(source_data.dtype, np.floating):
        src_nodata = np.nan
        dst_nodata = np.nan
    else:
        src_nodata = source_profile.get("nodata", None)
        dst_nodata = source_profile.get("nodata", None)

    for band_idx in range(band_count):
        # rasterio_warp.reproject warps one band from source transform/CRS onto target grid
        rasterio_warp.reproject(
            source=source_data[band_idx],
            destination=destination_data[band_idx],
            src_transform=source_profile["transform"],
            src_crs=source_profile["crs"],
            src_nodata=src_nodata,
            dst_transform=target_transform,
            dst_crs=target_crs,
            dst_nodata=dst_nodata,
            resampling=resampling_enum,
        )

    new_profile = source_profile.copy()
    new_profile["crs"] = target_crs
    new_profile["transform"] = target_transform
    new_profile["width"] = target_width
    new_profile["height"] = target_height

    if is_two_dim:
        return destination_data[0], new_profile
    return destination_data, new_profile


def resample(array: np.ndarray, zoom_factor: float, method: str = "bilinear") -> np.ndarray:
    """Make an image finer, e.g. 20 m -> 10 m with zoom_factor 2.0.

    Inputs:
        array: 2-D image (rows, cols).
        zoom_factor: scaling factor along both axes (> 0).
        method: "nearest", "bilinear" or "cubic" (experiment E6).

    Returns:
        Resampled 2-D array (float32 if input is floating).
    """
    order_map = {"nearest": 0, "bilinear": 1, "cubic": 3}
    if method not in order_map:
        raise ValueError(f"method must be one of {list(order_map.keys())}, got '{method}'")
    if array.ndim != 2:
        raise ValueError(f"resample expects a 2-D array, got shape {array.shape}")

    order = order_map[method]
    has_nans = np.issubdtype(array.dtype, np.floating) and np.isnan(array).any()

    if not has_nans or order == 0:
        # ndimage.zoom resizes an image by spline interpolation of the given order
        zoomed = ndimage.zoom(array.copy(), zoom=zoom_factor, order=order, mode="nearest")
        return zoomed

    # Fill NaNs with nearest valid neighbour before linear/cubic zoom so NaNs do not bleed
    nan_mask = np.isnan(array)
    # ndimage.distance_transform_edt with return_indices=True gives the nearest valid pixel index
    _, nearest_indices = ndimage.distance_transform_edt(nan_mask, return_distances=True, return_indices=True)
    filled = array[nearest_indices[0], nearest_indices[1]]
    zoomed_values = ndimage.zoom(filled, zoom=zoom_factor, order=order, mode="nearest")
    zoomed_nans = ndimage.zoom(nan_mask.astype(np.uint8), zoom=zoom_factor, order=0, mode="nearest") > 0
    zoomed_values = zoomed_values.astype(np.float32)
    zoomed_values[zoomed_nans] = np.nan
    return zoomed_values


def phase_correlation(reference_image: np.ndarray, moving_image: np.ndarray,
                      upsample_factor: int = 10) -> tuple[float, float, float]:
    """Our own phase correlation: how far is moving_image shifted compared to reference_image?

    Inputs:
        reference_image, moving_image: same shape, cut from a STABLE inland window (villages,
            roads), not the eroding coast. NaNs must be filled first.
        upsample_factor: how finely to measure below one pixel.

    Returns:
        shift_rows, shift_cols (in pixels) and peak_value (how sharp the match is).
        Adding (shift_rows, shift_cols) to moving_image via apply_shift aligns it to reference_image.

    Steps (Fourier shift theorem):
        1. Subtract mean and multiply both images by a 2-D Hann window to soften edges.
        2. F = FFT of reference_image, G = FFT of moving_image.
        3. R = F * conj(G) / (|F * conj(G)| + eps)   (normalised cross-power spectrum).
        4. r = inverse FFT of R. Find integer peak shift (wrapped to [-N/2, N/2)).
        5. Refine below one pixel on a local grid of step 1 / upsample_factor around the peak.

    Reference: Foroosh et al. (2002); Gonzalez & Woods (2018), §4.6.
    """
    if reference_image.shape != moving_image.shape:
        raise ValueError(
            f"reference_image {reference_image.shape} and moving_image {moving_image.shape} must match"
        )
    if np.isnan(reference_image).any() or np.isnan(moving_image).any():
        raise ValueError("reference_image and moving_image must not contain NaN; fill NaNs first")

    rows = reference_image.shape[0]
    cols = reference_image.shape[1]

    ref_zero_mean = reference_image.astype(np.float64) - float(np.mean(reference_image))
    mov_zero_mean = moving_image.astype(np.float64) - float(np.mean(moving_image))

    # 2-D Hann window suppresses wrap-around boundary artefacts in the DFT
    hann_rows = np.hanning(rows)
    hann_cols = np.hanning(cols)
    window_2d = np.outer(hann_rows, hann_cols)

    ref_windowed = ref_zero_mean * window_2d
    mov_windowed = mov_zero_mean * window_2d

    fft_ref = np.fft.fft2(ref_windowed)
    fft_mov = np.fft.fft2(mov_windowed)

    cross_power = fft_ref * np.conj(fft_mov)
    magnitude = np.abs(cross_power)
    # Guard against exact zeros in flat regions
    safe_magnitude = np.where(magnitude > 1e-12, magnitude, 1.0)
    normalized_cross_power = cross_power / safe_magnitude
    normalized_cross_power[magnitude <= 1e-12] = 0.0

    correlation_surface = np.real(np.fft.ifft2(normalized_cross_power))
    flat_peak = int(np.argmax(correlation_surface))
    peak_row_idx, peak_col_idx = np.unravel_index(flat_peak, correlation_surface.shape)
    peak_value = float(correlation_surface[peak_row_idx, peak_col_idx])

    if peak_row_idx > rows // 2:
        coarse_shift_row = float(peak_row_idx - rows)
    else:
        coarse_shift_row = float(peak_row_idx)

    if peak_col_idx > cols // 2:
        coarse_shift_col = float(peak_col_idx - cols)
    else:
        coarse_shift_col = float(peak_col_idx)

    if upsample_factor <= 1:
        return coarse_shift_row, coarse_shift_col, peak_value

    # Sub-pixel refinement by direct inverse-DFT evaluation in a +-1.5 px neighbourhood
    freq_row = np.fft.fftfreq(rows)  # cycles per pixel along rows
    freq_col = np.fft.fftfreq(cols)  # cycles per pixel along cols
    step_px = 1.0 / float(upsample_factor)
    half_search_steps = int(round(1.5 * float(upsample_factor)))

    best_score = -np.inf
    best_shift_row = coarse_shift_row
    best_shift_col = coarse_shift_col

    # Precompute 1-D phase vectors to evaluate the 2-D inverse DFT quickly
    candidate_rows = []
    for offset_step in range(-half_search_steps, half_search_steps + 1):
        candidate_rows.append(coarse_shift_row + float(offset_step) * step_px)
    candidate_cols = []
    for offset_step in range(-half_search_steps, half_search_steps + 1):
        candidate_cols.append(coarse_shift_col + float(offset_step) * step_px)

    row_array = np.array(candidate_rows, dtype=np.float64)
    col_array = np.array(candidate_cols, dtype=np.float64)
    # Matrix product evaluates sum_{u,v} R[u,v] * exp(+2j*pi*(u*dr + v*dc)) / (rows * cols)
    kernel_row = np.exp(2j * np.pi * np.outer(row_array, freq_row))
    kernel_col = np.exp(2j * np.pi * np.outer(freq_col, col_array))
    local_surface = np.real((kernel_row @ normalized_cross_power) @ kernel_col) / float(rows * cols)

    sub_flat_peak = int(np.argmax(local_surface))
    sub_r_idx, sub_c_idx = np.unravel_index(sub_flat_peak, local_surface.shape)
    best_score = float(local_surface[sub_r_idx, sub_c_idx])
    best_shift_row = float(row_array[sub_r_idx])
    best_shift_col = float(col_array[sub_c_idx])

    if best_score > peak_value:
        peak_value = best_score

    return best_shift_row, best_shift_col, peak_value


def apply_shift(array: np.ndarray, shift_rows: float, shift_cols: float,
                interpolation_order: int = 1) -> np.ndarray:
    """Move an image by (shift_rows, shift_cols) pixels with scipy.ndimage.shift.

    Inputs:
        array: 2-D (rows, cols) or 3-D (bands, rows, cols) array.
        shift_rows: vertical shift in pixels (positive = move downwards).
        shift_cols: horizontal shift in pixels (positive = move right).
        interpolation_order: 1 for reflectance, 0 for True/False masks.

    Returns:
        Shifted copy of the array.
    """
    if array.ndim == 2:
        # ndimage.shift shifts the image using spline interpolation of the given order
        shifted = ndimage.shift(
            array.copy(),
            shift=(shift_rows, shift_cols),
            order=interpolation_order,
            mode="nearest",
        )
        return shifted

    if array.ndim == 3:
        band_count = array.shape[0]
        shifted_bands = []
        for band_idx in range(band_count):
            shifted_band = ndimage.shift(
                array[band_idx].copy(),
                shift=(shift_rows, shift_cols),
                order=interpolation_order,
                mode="nearest",
            )
            shifted_bands.append(shifted_band)
        return np.stack(shifted_bands, axis=0)

    raise ValueError(f"array must be 2-D or 3-D, got shape {array.shape}")
