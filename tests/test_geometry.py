"""Unit tests for shoreline.geometry (including phase correlation vs skimage)."""
import numpy as np
from scipy import ndimage
from skimage import registration

from shoreline import geometry


def test_phase_correlation_matches_skimage():
    rng = np.random.default_rng(2026)
    base = rng.normal(0.0, 1.0, size=(128, 128))
    reference = ndimage.gaussian_filter(base, sigma=1.0, mode="wrap")

    true_shift_row = 2.4
    true_shift_col = -1.7
    # Moving image is shifted by (-true_shift_row, -true_shift_col) relative to reference
    moving = ndimage.shift(reference, shift=(-true_shift_row, -true_shift_col), order=3, mode="wrap")

    own_row, own_col, peak = geometry.phase_correlation(reference, moving, upsample_factor=10)
    sk_shift, _, _ = registration.phase_cross_correlation(reference, moving, upsample_factor=10)

    assert peak > 0.1
    assert abs(own_row - float(sk_shift[0])) <= 0.15
    assert abs(own_col - float(sk_shift[1])) <= 0.15
    assert abs(own_row - true_shift_row) <= 0.15
    assert abs(own_col - true_shift_col) <= 0.15


def test_resample_preserves_sharp_edge_position():
    step_image = np.zeros((20, 20), dtype=np.float32)
    step_image[:, 10:] = 1.0
    for method in ["nearest", "bilinear", "cubic"]:
        zoomed = geometry.resample(step_image, zoom_factor=2.0, method=method)
        assert zoomed.shape == (40, 40)
        mid_row = zoomed[20, :]
        crossing_cols = np.where(mid_row > 0.5)[0]
        first_bright_col = int(crossing_cols[0])
        assert abs(first_bright_col - 20) <= 1
