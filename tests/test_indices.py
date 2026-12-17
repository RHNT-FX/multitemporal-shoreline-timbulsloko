"""Unit tests for shoreline.indices."""
import numpy as np

from shoreline import indices


def test_ndwi_simple_numbers():
    green = np.array([0.1], dtype=np.float32)
    nir = np.array([0.3], dtype=np.float32)
    result = indices.ndwi(green, nir)
    assert abs(float(result[0]) - (-0.5)) < 1e-6


def test_awei_nsh_simple_numbers():
    green = np.array([0.1], dtype=np.float32)
    nir = np.array([0.05], dtype=np.float32)
    swir1 = np.array([0.02], dtype=np.float32)
    swir2 = np.array([0.01], dtype=np.float32)
    result = indices.awei_nsh(green, nir, swir1, swir2)
    expected = 4.0 * (0.1 - 0.02) - (0.25 * 0.05 + 2.75 * 0.01)
    assert abs(float(result[0]) - expected) < 1e-6


def test_separability_and_fisher():
    water = np.array([0.4, 0.5, 0.6])
    land = np.array([-0.5, -0.4, -0.3])
    m_val = indices.separability_m(water, land)
    f_val = indices.fisher_ratio(water, land)
    assert m_val > 1.0
    assert f_val > 1.0
