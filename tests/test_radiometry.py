"""Unit tests for shoreline.radiometry."""
import numpy as np

from shoreline import radiometry


def test_landsat_to_reflectance_known_values():
    dn = np.array([0, 10000, 43636, 50000], dtype=np.int32)
    refl = radiometry.landsat_to_reflectance(dn)
    assert np.isnan(refl[0])
    assert abs(float(refl[1]) - 0.075) < 1e-5
    assert abs(float(refl[2]) - 1.0) < 1e-4
    assert np.isnan(refl[3])


def test_s2_offset_for_baseline():
    assert radiometry.s2_offset_for_baseline("02.07") == 0
    assert radiometry.s2_offset_for_baseline("04.00") == -1000
    assert radiometry.s2_offset_for_baseline("N0509") == -1000
    assert radiometry.s2_offset_for_baseline("05.11") == -1000


def test_s2_to_reflectance():
    dn = np.array([0, 2000], dtype=np.int16)
    refl = radiometry.s2_to_reflectance(dn, offset_dn=-1000)
    assert np.isnan(refl[0])
    assert abs(float(refl[1]) - 0.1) < 1e-6


def test_landsat_qa_mask():
    qa = np.array([21824, 21952, 22280, 1], dtype=np.int32)
    mask = radiometry.landsat_qa_mask(qa)
    assert not bool(mask[0])
    assert not bool(mask[1])
    assert bool(mask[2])
    assert bool(mask[3])


def test_s2_scl_and_cloud_prob_masks():
    scl = np.array([6, 4, 9, 0], dtype=np.int16)
    scl_mask = radiometry.s2_scl_mask(scl)
    assert not bool(scl_mask[0])
    assert not bool(scl_mask[1])
    assert bool(scl_mask[2])
    assert bool(scl_mask[3])

    prob_pct = np.array([10, 40, 41], dtype=np.uint8)
    prob_mask = radiometry.s2_cloud_prob_mask(prob_pct, max_prob=0.4)
    assert not bool(prob_mask[0])
    assert not bool(prob_mask[1])
    assert bool(prob_mask[2])
