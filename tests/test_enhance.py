"""Unit tests for shoreline.enhance (HE vs skimage, FFT lowpass vs spatial Gaussian)."""
import numpy as np
from scipy import ndimage
from skimage import exposure

from shoreline import enhance


def test_hist_equalize_matches_skimage():
    rng = np.random.default_rng(2026)
    img = rng.beta(2.0, 5.0, size=(64, 64)).astype(np.float32)
    own_eq = enhance.hist_equalize(img, number_of_bins=256)
    sk_eq = exposure.equalize_hist(img, nbins=256)
    corr = float(np.corrcoef(own_eq.ravel(), sk_eq.ravel())[0, 1])
    assert corr > 0.99


def test_fft_lowpass_matches_spatial_gaussian():
    rng = np.random.default_rng(2026)
    img = rng.normal(0.5, 0.2, size=(64, 64)).astype(np.float32)
    fft_smooth = enhance.fft_lowpass(img, sigma=1.5)
    spatial_smooth = ndimage.gaussian_filter(img, sigma=1.5, mode="reflect")
    interior_diff = np.abs(fft_smooth[6:-6, 6:-6] - spatial_smooth[6:-6, 6:-6])
    assert float(np.mean(interior_diff)) < 0.005


def test_flat_patch_noise_stats():
    rng = np.random.default_rng(2026)
    raw = rng.normal(0.2, 0.05, size=(40, 40)).astype(np.float32)
    filtered = enhance.denoise(raw, method="median", median_size=3)
    patch = np.ones((40, 40), dtype=bool)
    stats = enhance.flat_patch_noise_stats(raw, filtered, patch)
    assert stats["filtered_std"] < stats["raw_std"]
    assert abs(stats["bias"]) < 0.01
