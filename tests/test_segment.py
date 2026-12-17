"""Unit tests for shoreline.segment (Otsu vs skimage, adaptive, sea extraction, region grow)."""
import numpy as np
from skimage import filters

from shoreline import segment


def test_otsu_matches_skimage_within_one_bin():
    rng = np.random.default_rng(2026)
    water = rng.normal(0.35, 0.16, size=1000)
    land = rng.normal(-0.25, 0.16, size=1000)
    values = np.concatenate([water, land])

    own_thresh, eta_star = segment.otsu_with_separability(values, number_of_bins=256)
    sk_thresh = float(filters.threshold_otsu(values, nbins=256))
    bin_width = (float(np.max(values)) - float(np.min(values))) / 256.0

    assert abs(own_thresh - sk_thresh) <= bin_width * 1.1
    assert eta_star > 0.7


def test_adaptive_threshold_separates_local_water():
    # Non-negative intensities with background lighting gradient (Gonzalez Eq. 10-78/10-80)
    rows, cols = 60, 60
    y_grad = np.linspace(0.2, 0.8, rows)[:, np.newaxis]
    img = np.repeat(y_grad, cols, axis=1).astype(np.float32)
    img[:, :30] = img[:, :30] + 0.4  # bright water objects above uneven background
    mask, _ = segment.adaptive_threshold(img, window_size_px=21, weight_std_a=0.0, weight_mean_b=1.05)
    assert float(np.mean(mask[:, 22:29])) > 0.85
    assert float(np.mean(mask[:, 32:45])) < 0.15


def test_extract_sea_cuts_narrow_pond_channel():
    water_mask = np.zeros((40, 40), dtype=bool)
    water_mask[:, :18] = True       # open sea on left touching edge
    water_mask[19:21, 18:24] = True # narrow 2-px channel
    water_mask[14:26, 24:34] = True # inland tambak pond

    sea_mask = segment.extract_sea(water_mask, seed_row=10, seed_col=5, erosion_radius=2)
    assert bool(sea_mask[10, 5])
    assert bool(sea_mask[0, 0])         # border sea preserved
    assert not bool(sea_mask[20, 29])   # pond cut off


def test_region_grow_stops_at_step_edge():
    idx = np.full((25, 25), -0.4, dtype=np.float32)
    idx[:, :12] = 0.5
    grown = segment.region_grow(idx, seed_row=10, seed_col=5, minimum_value=0.0, max_neighbour_difference=0.2)
    assert bool(grown[10, 5])
    assert bool(grown[0, 11])
    assert not bool(grown[10, 15])
