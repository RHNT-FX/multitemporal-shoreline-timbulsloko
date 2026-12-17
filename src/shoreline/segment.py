"""Thresholding, morphology and sea extraction. Owner: M2.

Course topics: Sub-CPMK 6 (morphology) and Sub-CPMK 7 (segmentation).

Order of use:
    index image -> threshold() -> clean_mask() -> extract_sea() -> sea mask and land mask
"""
from collections import deque

import numpy as np
from scipy import ndimage
from skimage import filters
from skimage import morphology


def otsu_with_separability(values: np.ndarray, number_of_bins: int = 256) -> tuple[float, float]:
    """Our own Otsu threshold (Otsu 1979) returning both threshold and separability eta*.

    Inputs:
        values: the index values to split into two groups. NaN values are ignored.
        number_of_bins: number of histogram bins.

    Returns:
        threshold_value: bin centre maximising between-class variance (averaged if tied).
        eta_star: separability measure sigma_B^2(k*) / sigma_G^2 in [0, 1] (Sub-CPMK-7).

    Steps:
        1. Compute histogram of valid values; p = counts / total; keep bin centres.
        2. omega(k) = cumulative sum of p; mu(k) = cumulative sum of p * centre; mu_total = mu[-1].
        3. between_class_variance(k) = (mu_total * omega(k) - mu(k))^2 / (omega(k) * (1 - omega(k))).
        4. Average all bin centres achieving the maximum variance; compute eta* = max_var / total_var.

    Reference: Otsu (1979); Gonzalez & Woods (2018), Eq. 10-49 to 10-63.
    """
    finite_values = values[np.isfinite(values)].astype(np.float64)
    if len(finite_values) == 0:
        raise ValueError("values contains no finite numbers for Otsu thresholding")

    min_val = float(np.min(finite_values))
    max_val = float(np.max(finite_values))
    if max_val - min_val <= 1e-12:
        return min_val, 0.0

    counts, bin_edges = np.histogram(finite_values, bins=int(number_of_bins))
    bin_centres = 0.5 * (bin_edges[:-1] + bin_edges[1:])
    total_pixels = float(np.sum(counts))
    probabilities = counts.astype(np.float64) / total_pixels

    omega = np.cumsum(probabilities)
    mu = np.cumsum(probabilities * bin_centres)
    mu_total = float(mu[-1])

    total_variance = float(np.sum(((bin_centres - mu_total) ** 2) * probabilities))
    between_variance = np.zeros(len(bin_centres), dtype=np.float64)

    for bin_idx in range(len(bin_centres)):
        w = float(omega[bin_idx])
        if w > 0.0 and w < 1.0:
            diff = mu_total * w - float(mu[bin_idx])
            between_variance[bin_idx] = (diff * diff) / (w * (1.0 - w))

    max_between_var = float(np.max(between_variance))
    if max_between_var <= 0.0:
        return 0.5 * (min_val + max_val), 0.0

    # Average tied peak bins as taught in Modul Praktikum Sub-CPMK-7 Tahap 1.1
    tolerance = 1e-12 * max(1.0, max_between_var)
    peak_indices = np.where(between_variance >= max_between_var - tolerance)[0]
    threshold_value = float(np.mean(bin_centres[peak_indices]))

    if total_variance > 1e-12:
        eta_star = max_between_var / total_variance
    else:
        eta_star = 0.0

    return threshold_value, float(eta_star)


def otsu(values: np.ndarray, number_of_bins: int = 256) -> float:
    """Our own Otsu threshold (Otsu 1979).

    Inputs:
        values: the index values to split into two groups. NaN values are ignored.
        number_of_bins: number of histogram bins.

    Returns:
        The threshold. Values ABOVE it are the "bright" group (water for MNDWI).

    Check: within one bin width of skimage.filters.threshold_otsu.
    """
    threshold_value, _ = otsu_with_separability(values, number_of_bins=number_of_bins)
    return threshold_value


def adaptive_threshold(index_image: np.ndarray, window_size_px: int = 101,
                       weight_std_a: float = 0.0, weight_mean_b: float = 1.0,
                       valid_mask: np.ndarray | None = None) -> tuple[np.ndarray, np.ndarray]:
    """Local adaptive threshold T(x, y) = a * std_local + b * mean_local (Gonzalez Eq. 10-78/10-80).

    Inputs:
        index_image: 2-D index image (e.g. MNDWI).
        window_size_px: local sliding window size in pixels (odd integer).
        weight_std_a: multiplier for local standard deviation (a).
        weight_mean_b: multiplier for local mean (b).
        valid_mask: True where pixel is usable; None means all finite pixels.

    Returns:
        water_mask: boolean mask where index_image > local_threshold.
        local_threshold: 2-D threshold surface T(x, y).
    """
    if index_image.ndim != 2:
        raise ValueError(f"adaptive_threshold expects a 2-D image, got shape {index_image.shape}")

    if valid_mask is None:
        usable_mask = np.isfinite(index_image)
    else:
        usable_mask = np.logical_and(valid_mask, np.isfinite(index_image))

    safe_values = np.where(usable_mask, index_image.astype(np.float64), 0.0)
    weight_map = usable_mask.astype(np.float64)

    # ndimage.uniform_filter computes local box sums/averages efficiently
    sum_values = ndimage.uniform_filter(safe_values, size=int(window_size_px), mode="reflect")
    sum_squares = ndimage.uniform_filter(safe_values * safe_values, size=int(window_size_px), mode="reflect")
    mean_weights = ndimage.uniform_filter(weight_map, size=int(window_size_px), mode="reflect")

    safe_weights = np.where(mean_weights > 1e-12, mean_weights, 1.0)
    local_mean = sum_values / safe_weights
    local_second_moment = sum_squares / safe_weights
    local_var = np.maximum(0.0, local_second_moment - local_mean * local_mean)
    local_std = np.sqrt(local_var)

    local_threshold = (float(weight_std_a) * local_std + float(weight_mean_b) * local_mean).astype(np.float32)
    water_mask = np.logical_and(usable_mask, index_image > local_threshold)
    return water_mask, local_threshold


def threshold(index_image: np.ndarray, method: str = "otsu_buffer",
              valid_mask: np.ndarray | None = None, buffer_mask: np.ndarray | None = None,
              fixed_value: float = 0.0, number_of_classes: int = 3,
              hysteresis_low: float | None = None,
              hysteresis_high: float | None = None,
              adaptive_window_px: int = 101,
              adaptive_a_std: float = 0.0,
              adaptive_b_mean: float = 1.0) -> tuple[np.ndarray, list[float]]:
    """Make a water mask from an index image (experiment E3).

    Inputs:
        index_image: e.g. the MNDWI image.
        method: "fixed", "otsu", "otsu_buffer", "multi_otsu", "hysteresis", or "adaptive".
        valid_mask: True where the pixel is usable. None = all finite pixels.
        buffer_mask: needed for "otsu_buffer" (coastal band ~1.5 km around shoreline).
        fixed_value: threshold used when method == "fixed".
        number_of_classes: class count for "multi_otsu".
        hysteresis_low: lower threshold for "hysteresis" (defaults near Otsu - 0.05).
        hysteresis_high: upper threshold for "hysteresis" (defaults near Otsu + 0.05).
        adaptive_window_px, adaptive_a_std, adaptive_b_mean: parameters for "adaptive".

    Returns:
        water_mask: True = water.
        thresholds_used: list of the threshold value(s), to report per scene (table T3).
    """
    valid_methods = ["fixed", "otsu", "otsu_buffer", "multi_otsu", "hysteresis", "adaptive"]
    if method not in valid_methods:
        raise ValueError(f"method must be one of {valid_methods}, got '{method}'")

    if valid_mask is None:
        usable_mask = np.isfinite(index_image)
    else:
        usable_mask = np.logical_and(valid_mask, np.isfinite(index_image))

    if method == "fixed":
        water_mask = np.logical_and(usable_mask, index_image > float(fixed_value))
        return water_mask, [float(fixed_value)]

    if method == "otsu":
        threshold_val = otsu(index_image[usable_mask])
        water_mask = np.logical_and(usable_mask, index_image > threshold_val)
        return water_mask, [threshold_val]

    if method == "otsu_buffer":
        if buffer_mask is None:
            raise ValueError("buffer_mask is required when method='otsu_buffer'")
        sample_mask = np.logical_and(usable_mask, buffer_mask)
        if not sample_mask.any():
            raise ValueError("buffer_mask and valid_mask have no overlapping valid pixels")
        threshold_val = otsu(index_image[sample_mask])
        water_mask = np.logical_and(usable_mask, index_image > threshold_val)
        return water_mask, [threshold_val]

    if method == "multi_otsu":
        # filters.threshold_multiotsu splits values into number_of_classes ordered classes
        thresholds = filters.threshold_multiotsu(index_image[usable_mask], classes=int(number_of_classes))
        highest_threshold = float(thresholds[-1])
        water_mask = np.logical_and(usable_mask, index_image > highest_threshold)
        threshold_list = [float(val) for val in thresholds]
        return water_mask, threshold_list

    if method == "hysteresis":
        center_val = otsu(index_image[usable_mask])
        if hysteresis_low is None:
            low_val = center_val - 0.05
        else:
            low_val = float(hysteresis_low)
        if hysteresis_high is None:
            high_val = center_val + 0.05
        else:
            high_val = float(hysteresis_high)

        safe_image = np.where(usable_mask, index_image, -np.inf)
        # filters.apply_hysteresis_threshold keeps pixels > low_val connected to pixels > high_val
        water_mask = filters.apply_hysteresis_threshold(safe_image, low_val, high_val)
        water_mask = np.logical_and(usable_mask, water_mask)
        return water_mask, [low_val, high_val]

    water_mask, local_surface = adaptive_threshold(
        index_image,
        window_size_px=adaptive_window_px,
        weight_std_a=adaptive_a_std,
        weight_mean_b=adaptive_b_mean,
        valid_mask=usable_mask,
    )
    mean_threshold = float(np.nanmean(local_surface[usable_mask]))
    return water_mask, [mean_threshold]


def clean_mask(mask: np.ndarray, opening_radius: int = 1, closing_radius: int = 1,
               min_object_px: int = 10) -> np.ndarray:
    """Remove small noise from a water mask while protecting image-edge water/land.

    Inputs:
        mask: boolean array (True = water).
        opening_radius: disk radius for opening (removes isolated speckles).
        closing_radius: disk radius for closing (fills 1-pixel gaps).
        min_object_px: water groups and land holes smaller than this are removed.

    Returns:
        Cleaned boolean mask (new copy; input is unchanged).

    Steps:
        1. Pad with edge replication before morphological closing so AOI border pixels are
           not treated as background (see Modul Praktikum Sub-CPMK-6 Tahap 2.1).
        2. Opening with disk(opening_radius), then closing with disk(closing_radius).
        3. Remove water objects and land holes smaller than min_object_px.
    """
    if mask.dtype != bool:
        raise ValueError(f"mask must contain True/False values, but its type is {mask.dtype}")

    cleaned = mask.copy()
    if opening_radius > 0:
        open_se = morphology.disk(int(opening_radius))
        pad_open = int(opening_radius)
        padded_open = np.pad(cleaned, pad_width=pad_open, mode="edge")
        # morphology.opening removes small bright speckles smaller than the disk
        opened_padded = morphology.opening(padded_open, footprint=open_se)
        cleaned = opened_padded[pad_open:pad_open + mask.shape[0], pad_open:pad_open + mask.shape[1]]

    if closing_radius > 0:
        close_se = morphology.disk(int(closing_radius))
        pad_close = int(closing_radius)
        padded_close = np.pad(cleaned, pad_width=pad_close, mode="edge")
        # morphology.closing fills thin dark gaps inside water regions
        closed_padded = morphology.closing(padded_close, footprint=close_se)
        cleaned = closed_padded[pad_close:pad_close + mask.shape[0], pad_close:pad_close + mask.shape[1]]

    if min_object_px > 1:
        # Remove tiny water islands and tiny land holes inside water (8-connected)
        cleaned = morphology.remove_small_objects(cleaned, max_size=int(min_object_px) - 1, connectivity=2)
        cleaned = morphology.remove_small_holes(cleaned, max_size=int(min_object_px) - 1, connectivity=2)

    return cleaned.astype(bool)


def extract_sea(water_mask: np.ndarray, seed_row: int, seed_col: int,
                erosion_radius: int = 2) -> np.ndarray:
    """Keep only the open sea, not the fish ponds (tambak) next to it (experiment E4).

    Inputs:
        water_mask: True = water (sea and ponds together).
        seed_row, seed_col: pixel of the sea seed point, which is open sea in every year.
        erosion_radius: radius of the disk, in pixels.

    Returns:
        Boolean sea_mask (True = open sea).

    Steps:
        1. Pad with edge mode and erode water_mask with disk(erosion_radius) to cut narrow
           pond connections while preserving open sea touching the AOI edge.
        2. Label 8-connected components and keep only the component containing the seed.
        3. Dilate that component with the same disk and intersect with water_mask.
    """
    if water_mask.dtype != bool:
        raise ValueError(f"water_mask must contain True/False values, got {water_mask.dtype}")

    rows, cols = water_mask.shape
    if seed_row < 0 or seed_row >= rows or seed_col < 0 or seed_col >= cols:
        raise ValueError(f"Sea seed ({seed_row}, {seed_col}) is outside image shape {water_mask.shape}")

    if erosion_radius > 0:
        se_disk = morphology.disk(int(erosion_radius))
        pad_px = int(erosion_radius)
        padded = np.pad(water_mask, pad_width=pad_px, mode="edge")
        eroded_padded = morphology.erosion(padded, footprint=se_disk)
        eroded_mask = eroded_padded[pad_px:pad_px + rows, pad_px:pad_px + cols]
    else:
        se_disk = None
        eroded_mask = water_mask.copy()

    # ndimage.label with 3x3 ones uses 8-connectivity
    structure_8 = np.ones((3, 3), dtype=int)
    labelled_image, _ = ndimage.label(eroded_mask, structure=structure_8)
    seed_label = int(labelled_image[seed_row, seed_col])
    if seed_label == 0:
        raise ValueError(
            f"Sea seed ({seed_row}, {seed_col}) is False after erosion (radius={erosion_radius}); "
            "verify sea_seed coordinates or reduce erosion_radius"
        )

    sea_core = labelled_image == seed_label

    if erosion_radius > 0 and se_disk is not None:
        pad_px = int(erosion_radius)
        padded_core = np.pad(sea_core, pad_width=pad_px, mode="edge")
        dilated_padded = morphology.dilation(padded_core, footprint=se_disk)
        sea_dilated = dilated_padded[pad_px:pad_px + rows, pad_px:pad_px + cols]
        sea_mask = np.logical_and(sea_dilated, water_mask)
    else:
        sea_mask = sea_core

    return sea_mask.astype(bool)


def region_grow(index_image: np.ndarray, seed_row: int, seed_col: int, minimum_value: float,
                max_neighbour_difference: float) -> np.ndarray:
    """Our own region growing from the sea seed: an alternative to extract_sea for E4.

    Inputs:
        index_image: 2-D index image (e.g. MNDWI).
        seed_row, seed_col: starting open-sea pixel.
        minimum_value: minimum index value allowed in the grown sea region.
        max_neighbour_difference: maximum |value(neighbour) - value(current)| step.

    Returns:
        Boolean region mask (True = grown sea region).

    Reference: Gonzalez & Woods (2018), §10.4.
    """
    rows, cols = index_image.shape
    if seed_row < 0 or seed_row >= rows or seed_col < 0 or seed_col >= cols:
        raise ValueError(f"Seed ({seed_row}, {seed_col}) is outside shape {index_image.shape}")

    region_mask = np.zeros((rows, cols), dtype=bool)
    seed_value = float(index_image[seed_row, seed_col])
    if not np.isfinite(seed_value) or seed_value <= float(minimum_value):
        return region_mask

    neighbour_offsets = [
        (-1, -1), (-1, 0), (-1, 1),
        (0, -1),           (0, 1),
        (1, -1),  (1, 0),  (1, 1),
    ]

    queue = deque()
    queue.append((seed_row, seed_col))
    region_mask[seed_row, seed_col] = True

    while len(queue) > 0:
        current_row, current_col = queue.popleft()
        current_val = float(index_image[current_row, current_col])

        for d_row, d_col in neighbour_offsets:
            next_row = current_row + d_row
            next_col = current_col + d_col
            if next_row < 0 or next_row >= rows or next_col < 0 or next_col >= cols:
                continue
            if region_mask[next_row, next_col]:
                continue
            next_val = float(index_image[next_row, next_col])
            if not np.isfinite(next_val):
                continue
            if next_val > float(minimum_value) and abs(next_val - current_val) < float(max_neighbour_difference):
                region_mask[next_row, next_col] = True
                queue.append((next_row, next_col))

    return region_mask


def region_grow_area_curve(index_image: np.ndarray, seed_row: int, seed_col: int,
                           minimum_value: float,
                           tolerances: list[float]) -> list[dict]:
    """Sweep max_neighbour_difference to build an area-vs-threshold curve (Sub-CPMK-7).

    Inputs:
        index_image: 2-D index image.
        seed_row, seed_col: sea seed pixel.
        minimum_value: lower bound for index values.
        tolerances: list of max_neighbour_difference values to test.

    Returns:
        List of dicts with keys tolerance, pixel_count, and growth_jump_pct.
    """
    curve_records = []
    previous_count = None
    for tolerance in tolerances:
        grown_mask = region_grow(
            index_image,
            seed_row=seed_row,
            seed_col=seed_col,
            minimum_value=minimum_value,
            max_neighbour_difference=float(tolerance),
        )
        pixel_count = int(np.sum(grown_mask))
        if previous_count is None or previous_count == 0:
            jump_pct = 0.0
        else:
            jump_pct = 100.0 * float(pixel_count - previous_count) / float(previous_count)
        curve_records.append({
            "tolerance": float(tolerance),
            "pixel_count": pixel_count,
            "growth_jump_pct": jump_pct,
        })
        previous_count = pixel_count
    return curve_records
