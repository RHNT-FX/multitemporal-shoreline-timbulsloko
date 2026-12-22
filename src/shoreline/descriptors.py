"""Describe the shape of the shoreline with numbers. Owner: M3.

Course topics: Sub-CPMK 8 (feature extraction) and Sub-CPMK 9 (representation).
References: Freeman (1961) chain code; Zahn & Roskies (1972) Fourier descriptors;
Gonzalez & Woods (2018) chapter 11.
"""
import math

import numpy as np
from skimage import measure


# Freeman 8-direction chain code: code -> (change in row, change in col).
# 0 = east, then counter-clockwise. Rows increase DOWNWARDS in an image,
# so "north" means the row number goes down by 1.
#
#     3  2  1
#     4  .  0
#     5  6  7
FREEMAN_DIRECTIONS = {
    0: (0, 1),     # east
    1: (-1, 1),    # north-east
    2: (-1, 0),    # north
    3: (-1, -1),   # north-west
    4: (0, -1),    # west
    5: (1, -1),    # south-west
    6: (1, 0),     # south
    7: (1, 1),     # south-east
}

# Reverse lookup from (d_row, d_col) to Freeman 8-direction code
DELTA_TO_FREEMAN = {}
for _code, _delta in FREEMAN_DIRECTIONS.items():
    DELTA_TO_FREEMAN[_delta] = _code


def freeman_chain_code(boundary_row_col: np.ndarray) -> np.ndarray:
    """Our own Freeman chain code of an ordered boundary.

    Inputs:
        boundary_row_col: shape (number_of_points, 2), neighbouring boundary pixels in order
            (from contour.pixel_boundary).

    Returns:
        1-D int array of Freeman 8-direction codes in {0..7}.
    """
    if len(boundary_row_col) < 2:
        return np.array([], dtype=np.int32)

    codes = []
    for idx in range(len(boundary_row_col) - 1):
        d_row = int(round(float(boundary_row_col[idx + 1, 0] - boundary_row_col[idx, 0])))
        d_col = int(round(float(boundary_row_col[idx + 1, 1] - boundary_row_col[idx, 1])))
        if (d_row, d_col) == (0, 0):
            continue
        if (d_row, d_col) not in DELTA_TO_FREEMAN:
            raise ValueError(
                f"Consecutive boundary points are not 8-neighbours: step ({d_row}, {d_col}) at index {idx}"
            )
        codes.append(DELTA_TO_FREEMAN[(d_row, d_col)])

    return np.array(codes, dtype=np.int32)


def chain_first_difference(chain_code: np.ndarray, is_closed: bool = True) -> np.ndarray:
    """First difference: (code[i] - code[i - 1]) mod 8 (or mod 4 if 4-dir).

    Turning the whole shape by 90 degrees does not change the first difference
    (rotation invariance for 90-degree multiples).

    Inputs:
        chain_code: 1-D integer chain code sequence.
        is_closed: if True, wraps around from last code to first code;
            if False (open coastline), starts at index 1 without wrap-around.
    """
    n_codes = len(chain_code)
    if n_codes == 0:
        return np.array([], dtype=np.int32)
    if not is_closed and n_codes == 1:
        return np.array([], dtype=np.int32)

    diffs = []
    if is_closed:
        for idx in range(n_codes):
            prev_idx = (idx - 1) % n_codes
            diff_val = (int(chain_code[idx]) - int(chain_code[prev_idx])) % 8
            diffs.append(diff_val)
    else:
        for idx in range(1, n_codes):
            diff_val = (int(chain_code[idx]) - int(chain_code[idx - 1])) % 8
            diffs.append(diff_val)

    return np.array(diffs, dtype=np.int32)


def chain_min_rotation(chain_code: np.ndarray) -> np.ndarray:
    """Start-point normalisation: lexicographically smallest cyclic shift of a code sequence.

    Note (Modul Praktikum Sub-CPMK-9): on a 4-direction crack-code first difference, this is
    called the 'shape number'. On an 8-direction boundary code it provides start-point
    normalisation for closed contours (open coastlines do not wrap cyclically).
    """
    n_codes = len(chain_code)
    if n_codes <= 1:
        return chain_code.copy()

    code_tuple = tuple(int(val) for val in chain_code)
    best_shift = code_tuple
    for start_idx in range(1, n_codes):
        shifted = code_tuple[start_idx:] + code_tuple[:start_idx]
        if shifted < best_shift:
            best_shift = shifted

    return np.array(best_shift, dtype=chain_code.dtype)


def chain_histogram(chain_code: np.ndarray) -> tuple[np.ndarray, float]:
    """How often each of the 8 directions occurs, and how mixed they are.

    Returns:
        direction_shares: 8 numbers that add up to 1.
        entropy_bits: Shannon entropy = -sum(share * log2(share)), between 0 and 3.
            A higher value means a more irregular coast.
    """
    counts = np.zeros(8, dtype=np.float64)
    if len(chain_code) == 0:
        return counts, 0.0

    for code in chain_code:
        code_int = int(code)
        if 0 <= code_int < 8:
            counts[code_int] = counts[code_int] + 1.0

    total = float(np.sum(counts))
    if total <= 0.0:
        return counts, 0.0

    direction_shares = counts / total
    entropy_bits = 0.0
    for share in direction_shares:
        if share > 0.0:
            entropy_bits = entropy_bits - float(share) * math.log2(float(share))

    return direction_shares, float(entropy_bits)


def chain_length(chain_code: np.ndarray, pixel_size_m: float) -> float:
    """Boundary length in metres: even codes count 1 pixel, odd (diagonal) codes count sqrt(2) pixels."""
    total_pixels = 0.0
    sqrt_two = math.sqrt(2.0)
    for code in chain_code:
        if int(code) % 2 == 0:
            total_pixels = total_pixels + 1.0
        else:
            total_pixels = total_pixels + sqrt_two
    return float(total_pixels * float(pixel_size_m))


def resample_curve(points_xy: np.ndarray, number_of_points: int = 512) -> np.ndarray:
    """Put number_of_points points along a line, equally spaced by distance along the line.

    Inputs:
        points_xy: shape (N, 2) holding (x, y) coordinates.
        number_of_points: target number of resampled vertices.

    Returns:
        Resampled array of shape (number_of_points, 2).
    """
    if len(points_xy) < 2:
        raise ValueError("points_xy must contain at least 2 points")

    dx = np.diff(points_xy[:, 0])
    dy = np.diff(points_xy[:, 1])
    segment_lengths = np.sqrt(dx * dx + dy * dy)
    cumulative_distance = np.concatenate([np.array([0.0]), np.cumsum(segment_lengths)])
    total_length = float(cumulative_distance[-1])

    if total_length <= 1e-12:
        return np.repeat(points_xy[:1], number_of_points, axis=0)

    target_distances = np.linspace(0.0, total_length, int(number_of_points))
    x_resampled = np.interp(target_distances, cumulative_distance, points_xy[:, 0])
    y_resampled = np.interp(target_distances, cumulative_distance, points_xy[:, 1])
    return np.column_stack([x_resampled, y_resampled])


def fourier_descriptors(points_xy: np.ndarray, number_of_points: int = 512,
                        close_by_mirroring: bool = True) -> np.ndarray:
    """Our own Fourier descriptors of a shoreline.

    Inputs:
        points_xy: shape (M, 2) coordinates along the same coast stretch.
        number_of_points: arc-length resampling count (default 512).
        close_by_mirroring: if True, mirror the open curve (z followed by reversed z)
            so the DFT sees a continuous periodic loop without an artificial jump.

    Returns:
        Complex FFT coefficients (scaled by 1 / len(z)) before magnitude normalisation;
        keep this full complex array so reconstruct_fd() and fd_roughness() can both use it.
    """
    resampled = resample_curve(points_xy, number_of_points=number_of_points)
    z_open = resampled[:, 0].astype(np.float64) + 1j * resampled[:, 1].astype(np.float64)

    if close_by_mirroring:
        # Mirror excluding endpoints so the loop is smooth and strictly periodic
        z_closed = np.concatenate([z_open, z_open[::-1]])
    else:
        z_closed = z_open

    coefficients = np.fft.fft(z_closed) / float(len(z_closed))
    return coefficients


def normalized_fd_magnitudes(coefficients: np.ndarray, number_of_harmonics: int = 16) -> np.ndarray:
    """Normalise complex Fourier coefficients for translation, scale, rotation, and start point.

    Steps:
        1. Drop DC component a(0) (translation invariance).
        2. Divide magnitudes by the dominant first harmonic max(|a(1)|, |a(-1)|) (scale invariance).
        3. Keep |a(u)| / scale for u = +/-1 .. +/-number_of_harmonics (rotation & start-point invariance).
    """
    n_coeff = len(coefficients)
    if n_coeff < 4:
        raise ValueError("coefficients array too short")

    mag_pos_1 = float(np.abs(coefficients[1]))
    mag_neg_1 = float(np.abs(coefficients[-1]))
    # Ensure consistent traversal orientation check as in Modul Praktikum Sub-CPMK-9
    if mag_neg_1 > mag_pos_1:
        oriented_coeff = np.concatenate([coefficients[:1], coefficients[1:][::-1]])
        scale_ref = mag_neg_1
    else:
        oriented_coeff = coefficients
        scale_ref = mag_pos_1

    if scale_ref <= 1e-12:
        scale_ref = 1.0

    max_k = min(int(number_of_harmonics), (n_coeff // 2) - 1)
    features = [float(np.abs(oriented_coeff[-1])) / scale_ref]
    for k in range(2, max_k + 1):
        features.append(float(np.abs(oriented_coeff[k])) / scale_ref)
        features.append(float(np.abs(oriented_coeff[-k])) / scale_ref)

    return np.array(features, dtype=np.float64)


def reconstruct_fd(coefficients: np.ndarray, number_of_harmonics: int) -> np.ndarray:
    """Rebuild the line from DC plus the lowest number_of_harmonics positive and negative harmonics.

    Used for figure F13 (K = 4, 8, 16, 32).
    """
    n_coeff = len(coefficients)
    filtered = np.zeros(n_coeff, dtype=np.complex128)
    filtered[0] = coefficients[0]

    max_k = min(int(number_of_harmonics), n_coeff // 2)
    for k in range(1, max_k + 1):
        filtered[k] = coefficients[k]
        filtered[-k] = coefficients[-k]

    z_reconstructed = np.fft.ifft(filtered * float(n_coeff))
    points_reconstructed = np.column_stack([np.real(z_reconstructed), np.imag(z_reconstructed)])
    return points_reconstructed


def fd_reconstruction_error(original_points_xy: np.ndarray,
                            coefficients: np.ndarray,
                            number_of_harmonics: int,
                            close_by_mirroring: bool = True) -> dict:
    """Measure mean and maximum reconstruction error in map units (Sub-CPMK-9).

    Returns:
        Dictionary with mean_error_m and max_error_m.
    """
    reconstructed = reconstruct_fd(coefficients, number_of_harmonics=number_of_harmonics)
    if close_by_mirroring:
        half_len = len(reconstructed) // 2
        reconstructed_open = reconstructed[:half_len]
    else:
        reconstructed_open = reconstructed

    resampled_orig = resample_curve(original_points_xy, number_of_points=len(reconstructed_open))
    diffs = reconstructed_open - resampled_orig
    distances = np.sqrt(diffs[:, 0] ** 2 + diffs[:, 1] ** 2)
    return {
        "mean_error_m": float(np.mean(distances)),
        "max_error_m": float(np.max(distances)),
    }


def fd_invariance_check(points_xy: np.ndarray, number_of_points: int = 256,
                        number_of_harmonics: int = 12) -> dict:
    """Empirically verify translation, scale, and rotation invariance of normalised FDs (Sub-CPMK-9).

    Returns:
        Dictionary with max_diff_translation, max_diff_scale, max_diff_rotation.
    """
    base_coeff = fourier_descriptors(points_xy, number_of_points=number_of_points, close_by_mirroring=True)
    base_vec = normalized_fd_magnitudes(base_coeff, number_of_harmonics=number_of_harmonics)

    translated_pts = points_xy.copy() + np.array([500.0, -300.0])
    trans_coeff = fourier_descriptors(translated_pts, number_of_points=number_of_points, close_by_mirroring=True)
    trans_vec = normalized_fd_magnitudes(trans_coeff, number_of_harmonics=number_of_harmonics)

    scaled_pts = points_xy.copy() * 0.6
    scale_coeff = fourier_descriptors(scaled_pts, number_of_points=number_of_points, close_by_mirroring=True)
    scale_vec = normalized_fd_magnitudes(scale_coeff, number_of_harmonics=number_of_harmonics)

    theta_rad = math.radians(37.0)
    cos_t = math.cos(theta_rad)
    sin_t = math.sin(theta_rad)
    rot_x = points_xy[:, 0] * cos_t - points_xy[:, 1] * sin_t
    rot_y = points_xy[:, 0] * sin_t + points_xy[:, 1] * cos_t
    rotated_pts = np.column_stack([rot_x, rot_y])
    rot_coeff = fourier_descriptors(rotated_pts, number_of_points=number_of_points, close_by_mirroring=True)
    rot_vec = normalized_fd_magnitudes(rot_coeff, number_of_harmonics=number_of_harmonics)

    return {
        "max_diff_translation": float(np.max(np.abs(trans_vec - base_vec))),
        "max_diff_scale": float(np.max(np.abs(scale_vec - base_vec))),
        "max_diff_rotation": float(np.max(np.abs(rot_vec - base_vec))),
    }


def fd_roughness(coefficients: np.ndarray, number_of_harmonics: int = 8) -> float:
    """Roughness = 1 - (energy in the lowest number_of_harmonics harmonics / total energy).

    Energy = sum of |coefficient|^2, without coefficient 0. A higher value means a rougher coast.
    """
    n_coeff = len(coefficients)
    if n_coeff <= 2:
        return 0.0

    energies = np.abs(coefficients) ** 2
    total_energy = float(np.sum(energies[1:]))
    if total_energy <= 1e-18:
        return 0.0

    max_k = min(int(number_of_harmonics), (n_coeff - 1) // 2)
    low_energy = 0.0
    for k in range(1, max_k + 1):
        low_energy = low_energy + float(energies[k]) + float(energies[-k])

    roughness = 1.0 - (low_energy / total_energy)
    return float(max(0.0, min(1.0, roughness)))


def shape_metrics(points_xy: np.ndarray) -> dict:
    """Simple numbers for one line.

    Returns a dictionary with:
        length_m, endpoint_distance_m, sinuosity (= length_m / endpoint_distance_m).
    """
    if len(points_xy) < 2:
        raise ValueError("points_xy must contain at least 2 points")

    dx = np.diff(points_xy[:, 0])
    dy = np.diff(points_xy[:, 1])
    length_m = float(np.sum(np.sqrt(dx * dx + dy * dy)))

    end_dx = float(points_xy[-1, 0] - points_xy[0, 0])
    end_dy = float(points_xy[-1, 1] - points_xy[0, 1])
    endpoint_distance_m = math.sqrt(end_dx * end_dx + end_dy * end_dy)

    if endpoint_distance_m > 1e-12:
        sinuosity = length_m / endpoint_distance_m
    else:
        sinuosity = np.nan

    return {
        "length_m": length_m,
        "endpoint_distance_m": endpoint_distance_m,
        "sinuosity": float(sinuosity),
    }


def patch_props(mask: np.ndarray, pixel_size_m: float) -> list[dict]:
    """Numbers for every separate patch (8 neighbours) of a mask, e.g. the land-loss mask.

    Uses skimage.measure.regionprops. One dictionary per patch with:
        area_ha, perimeter_m, compactness (4 * pi * area / perimeter^2),
        eccentricity, orientation_deg, major_axis_m.
    """
    if mask.dtype != bool:
        raise ValueError(f"mask must contain True/False values, got {mask.dtype}")

    # measure.label with connectivity=2 uses 8-connectivity
    labelled = measure.label(mask, connectivity=2)
    # measure.regionprops computes geometric properties for each labelled patch
    regions = measure.regionprops(labelled)

    pixel_area_m2 = float(pixel_size_m) * float(pixel_size_m)
    patch_list = []
    for region in regions:
        area_m2 = float(region.area) * pixel_area_m2
        area_ha = area_m2 / 10000.0
        perimeter_m = float(region.perimeter) * float(pixel_size_m)
        if perimeter_m > 1e-12:
            compactness = (4.0 * math.pi * area_m2) / (perimeter_m * perimeter_m)
        else:
            compactness = 0.0

        patch_list.append({
            "label": int(region.label),
            "area_ha": area_ha,
            "perimeter_m": perimeter_m,
            "compactness": compactness,
            "eccentricity": float(region.eccentricity),
            "orientation_deg": math.degrees(float(region.orientation)),
            "major_axis_m": float(region.axis_major_length) * float(pixel_size_m),
        })

    patch_list.sort(key=_patch_area_key, reverse=True)
    return patch_list


def _patch_area_key(patch_dict: dict) -> float:
    """Sort helper returning patch area in hectares."""
    return float(patch_dict["area_ha"])


def box_counting_fractal_dim(binary_mask: np.ndarray) -> float:
    """Estimate Minkowski-Bouligand (box-counting) fractal dimension of a 2-D boundary mask.

    Inputs:
        binary_mask: 2-D boolean array where True marks boundary pixels.

    Returns:
        Estimated fractal dimension D in [1.0, 2.0] (slope of log(N) vs log(1/box_size)).
    """
    if binary_mask.dtype != bool:
        raise ValueError(f"binary_mask must contain True/False values, got {binary_mask.dtype}")
    if not binary_mask.any():
        return 0.0

    min_side = min(binary_mask.shape[0], binary_mask.shape[1])
    box_sizes = []
    size_px = 2
    while size_px <= min_side // 4:
        box_sizes.append(size_px)
        size_px = size_px * 2

    if len(box_sizes) < 2:
        return 1.0

    counts = []
    inv_sizes = []
    rows, cols = binary_mask.shape
    for box_px in box_sizes:
        usable_rows = (rows // box_px) * box_px
        usable_cols = (cols // box_px) * box_px
        trimmed = binary_mask[:usable_rows, :usable_cols]
        reshaped = trimmed.reshape(usable_rows // box_px, box_px, usable_cols // box_px, box_px)
        box_occupied = reshaped.any(axis=(1, 3))
        occupied_count = int(np.sum(box_occupied))
        if occupied_count > 0:
            counts.append(math.log(float(occupied_count)))
            inv_sizes.append(math.log(1.0 / float(box_px)))

    if len(counts) < 2:
        return 1.0

    slope, _ = np.polyfit(np.array(inv_sizes), np.array(counts), 1)
    return float(slope)
