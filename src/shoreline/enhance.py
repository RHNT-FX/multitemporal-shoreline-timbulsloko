"""Contrast enhancement and noise removal. Owner: M2.

Course topics: Sub-CPMK 2 (spatial enhancement) and Sub-CPMK 3 (frequency-domain filtering).

Important: stretch, histogram equalisation and CLAHE are ONLY for pictures and for labelling.
Thresholds are always computed on the real reflectance or index values
(see 02_PIPELINE_METHODS.md, Stage 1, the note under the table).
"""
import cv2
import numpy as np
from scipy import ndimage


def _fill_nans_nearest(image: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Replace NaNs with the nearest finite pixel value for spatial/frequency filtering."""
    nan_mask = ~np.isfinite(image)
    if not nan_mask.any():
        return image.copy(), nan_mask
    if nan_mask.all():
        return np.zeros_like(image, dtype=np.float32), nan_mask
    # ndimage.distance_transform_edt returns the indices of the nearest valid pixel
    _, nearest_indices = ndimage.distance_transform_edt(
        nan_mask, return_distances=True, return_indices=True
    )
    filled = image[nearest_indices[0], nearest_indices[1]].copy()
    return filled, nan_mask


def percentile_stretch(image: np.ndarray, low_percent: float = 2,
                       high_percent: float = 98) -> np.ndarray:
    """Linear contrast stretch for display. Output values are between 0 and 1.

    Inputs:
        image: 2-D array (rows, cols) or 3-D RGB composite (rows, cols, 3).
        low_percent: lower percentile cutoff (default 2).
        high_percent: upper percentile cutoff (default 98).

    Returns:
        float32 stretched array in [0, 1].
    """
    if image.ndim == 2:
        valid_values = image[np.isfinite(image)]
        if len(valid_values) == 0:
            return np.zeros_like(image, dtype=np.float32)
        low_value = float(np.nanpercentile(valid_values, low_percent))
        high_value = float(np.nanpercentile(valid_values, high_percent))
        span = high_value - low_value
        if span <= 1e-12:
            return np.zeros_like(image, dtype=np.float32)
        stretched = (image.astype(np.float32) - low_value) / span
        return np.clip(stretched, 0.0, 1.0).astype(np.float32)

    if image.ndim == 3:
        band_count = image.shape[2]
        output_bands = []
        for channel_idx in range(band_count):
            stretched_channel = percentile_stretch(image[:, :, channel_idx], low_percent, high_percent)
            output_bands.append(stretched_channel)
        return np.stack(output_bands, axis=2)

    raise ValueError(f"image must be 2-D or 3-D, got shape {image.shape}")


def hist_equalize(image: np.ndarray, number_of_bins: int = 256) -> np.ndarray:
    """Our own histogram equalisation (Gonzalez & Woods 2018, section 3.3).

    Inputs:
        image: 2-D float or int array. NaNs are preserved.
        number_of_bins: number of histogram bins (default 256).

    Returns:
        float32 array in [0, 1] with equalised histogram; NaNs stay NaN.

    Steps:
        1. Compute histogram of valid (finite) pixels.
        2. Build cumulative distribution function (CDF) normalised to [0, 1].
        3. Map each pixel via linear interpolation on bin centres / CDF.
    """
    if image.ndim != 2:
        raise ValueError(f"hist_equalize expects a 2-D array, got shape {image.shape}")

    valid_mask = np.isfinite(image)
    valid_values = image[valid_mask].astype(np.float64)
    if len(valid_values) == 0:
        return image.astype(np.float32)

    min_value = float(np.min(valid_values))
    max_value = float(np.max(valid_values))
    if max_value - min_value <= 1e-12:
        result = np.zeros(image.shape, dtype=np.float32)
        result[~valid_mask] = np.nan
        return result

    counts, bin_edges = np.histogram(valid_values, bins=number_of_bins, range=(min_value, max_value))
    cdf = np.cumsum(counts).astype(np.float64)
    cdf_normalized = cdf / float(cdf[-1])

    bin_centres = 0.5 * (bin_edges[:-1] + bin_edges[1:])
    equalized_valid = np.interp(valid_values, bin_centres, cdf_normalized)

    output = np.full(image.shape, np.nan, dtype=np.float32)
    output[valid_mask] = equalized_valid.astype(np.float32)
    return output


def clahe(image: np.ndarray, clip_limit: float = 2.0, tile_grid: tuple = (8, 8)) -> np.ndarray:
    """CLAHE (contrast-limited adaptive histogram equalisation) for display.

    Inputs:
        image: 2-D image (stretched to 0..1 or raw float) or 3-D uint8/float RGB.
        clip_limit: OpenCV contrast clip limit (default 2.0).
        tile_grid: grid size for local tiles (default (8, 8)).

    Returns:
        float32 image in [0, 1], with original NaNs restored.
    """
    if image.ndim != 2:
        raise ValueError(f"clahe expects a 2-D array, got shape {image.shape}")

    valid_mask = np.isfinite(image)
    if not valid_mask.any():
        return image.astype(np.float32)

    stretched = percentile_stretch(image, 0.0, 100.0)
    filled, _ = _fill_nans_nearest(stretched)
    uint8_copy = np.round(np.clip(filled, 0.0, 1.0) * 255.0).astype(np.uint8)

    # cv2.createCLAHE applies contrast-limited adaptive histogram equalisation on uint8 tiles
    clahe_filter = cv2.createCLAHE(clipLimit=float(clip_limit), tileGridSize=(int(tile_grid[0]), int(tile_grid[1])))
    enhanced_uint8 = clahe_filter.apply(uint8_copy)
    enhanced_float = enhanced_uint8.astype(np.float32) / 255.0
    enhanced_float[~valid_mask] = np.nan
    return enhanced_float


def fft_lowpass(image: np.ndarray, sigma: float = 1.0) -> np.ndarray:
    """Gaussian low-pass filter done in the frequency domain.

    Inputs:
        image: 2-D array.
        sigma: spatial Gaussian standard deviation in pixels.

    Returns:
        Smoothed float32 2-D array; NaNs are restored.

    Steps:
        1. Fill NaNs with nearest valid neighbour and pad by reflection to avoid wrap-around.
        2. Compute 2-D FFT of the padded image.
        3. Multiply by Gaussian transfer function H(u, v) = exp(-2 * pi^2 * sigma^2 * (u^2 + v^2)).
        4. Inverse FFT and crop back to original shape.

    Reference: Gonzalez & Woods (2018), §4.8 (convolution theorem).
    """
    if image.ndim != 2:
        raise ValueError(f"fft_lowpass expects a 2-D array, got shape {image.shape}")
    if sigma <= 0.0:
        return image.astype(np.float32).copy()

    filled, nan_mask = _fill_nans_nearest(image.astype(np.float32))
    rows, cols = filled.shape
    pad_px = int(max(4, round(4.0 * float(sigma))))
    padded = np.pad(filled, pad_width=pad_px, mode="reflect")
    padded_rows, padded_cols = padded.shape

    freq_u = np.fft.fftfreq(padded_rows)
    freq_v = np.fft.fftfreq(padded_cols)
    grid_v, grid_u = np.meshgrid(freq_v, freq_u)  # frequency grid in cycles/pixel
    freq_squared = grid_u * grid_u + grid_v * grid_v

    # Continuous Fourier transform of a 2-D Gaussian with spatial std sigma
    transfer_function = np.exp(-2.0 * (np.pi ** 2) * (float(sigma) ** 2) * freq_squared)
    fft_image = np.fft.fft2(padded.astype(np.float64))
    filtered_padded = np.real(np.fft.ifft2(fft_image * transfer_function))

    cropped = filtered_padded[pad_px:pad_px + rows, pad_px:pad_px + cols].astype(np.float32)
    cropped[nan_mask] = np.nan
    return cropped


def denoise(image: np.ndarray, method: str = "median", gaussian_sigma: float = 1.0,
            median_size: int = 3, bilateral_diameter: int = 5) -> np.ndarray:
    """Smooth an index image before thresholding (experiment E2).

    Inputs:
        image: 2-D index image (e.g. MNDWI).
        method: "none", "gaussian", "median", "bilateral" or "fft_lowpass".
        gaussian_sigma: used by "gaussian" and "fft_lowpass", in pixels.
        median_size: window size for "median", in pixels.
        bilateral_diameter: neighbourhood size for "bilateral", in pixels.

    Returns:
        Smoothed float32 2-D image with original NaNs restored.
    """
    valid_methods = ["none", "gaussian", "median", "bilateral", "fft_lowpass"]
    if method not in valid_methods:
        raise ValueError(f"method must be one of {valid_methods}, got '{method}'")
    if image.ndim != 2:
        raise ValueError(f"denoise expects a 2-D array, got shape {image.shape}")

    if method == "none":
        return image.astype(np.float32).copy()

    if method == "fft_lowpass":
        return fft_lowpass(image, sigma=gaussian_sigma)

    filled, nan_mask = _fill_nans_nearest(image.astype(np.float32))

    if method == "gaussian":
        # ndimage.gaussian_filter applies a spatial 2-D Gaussian smoothing kernel
        smoothed = ndimage.gaussian_filter(filled, sigma=float(gaussian_sigma), mode="reflect")
    elif method == "median":
        # ndimage.median_filter replaces each pixel by the local window median (preserves edges)
        smoothed = ndimage.median_filter(filled, size=int(median_size), mode="reflect")
    else:
        # cv2.bilateralFilter smooths flat regions while keeping sharp shoreline edges
        smoothed = cv2.bilateralFilter(
            filled.astype(np.float32),
            d=int(bilateral_diameter),
            sigmaColor=0.1,
            sigmaSpace=float(bilateral_diameter),
        )

    output = smoothed.astype(np.float32)
    output[nan_mask] = np.nan
    return output


def flat_patch_noise_stats(raw_image: np.ndarray, filtered_image: np.ndarray,
                           patch_mask: np.ndarray) -> dict:
    """Measure noise reduction and brightness bias inside a flat sea patch (Sub-CPMK-5).

    Inputs:
        raw_image: 2-D image before denoising.
        filtered_image: 2-D image after denoising.
        patch_mask: True inside a homogeneous open-sea window.

    Returns:
        Dictionary with raw_std, filtered_std, bias (mean_filtered - mean_raw), and noise_reduction_pct.
    """
    valid_both = patch_mask & np.isfinite(raw_image) & np.isfinite(filtered_image)
    if not valid_both.any():
        raise ValueError("patch_mask has no valid pixels in common between raw and filtered images")

    raw_vals = raw_image[valid_both].astype(np.float64)
    filt_vals = filtered_image[valid_both].astype(np.float64)
    raw_std = float(np.std(raw_vals))
    filtered_std = float(np.std(filt_vals))
    bias = float(np.mean(filt_vals) - np.mean(raw_vals))
    if raw_std > 1e-12:
        noise_reduction_pct = 100.0 * (raw_std - filtered_std) / raw_std
    else:
        noise_reduction_pct = 0.0

    return {
        "raw_std": raw_std,
        "filtered_std": filtered_std,
        "bias": bias,
        "noise_reduction_pct": noise_reduction_pct,
    }
