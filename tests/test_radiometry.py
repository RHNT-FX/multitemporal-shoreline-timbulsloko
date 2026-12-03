"""Tests for src/shoreline/radiometry.py. Tiny numbers, so the answers can be checked by hand."""
import numpy as np
import pytest

from shoreline import radiometry


def test_landsat_to_reflectance_with_known_dn():
    digital_numbers = np.array([[10000.0]])
    reflectance = radiometry.landsat_to_reflectance(digital_numbers)
    expected = 0.075                      # 10000 * 0.0000275 - 0.2
    assert abs(float(reflectance[0, 0]) - expected) < 1e-6


def test_landsat_to_reflectance_marks_fill_and_out_of_range_as_nan():
    digital_numbers = np.array([[0.0, 5000.0, 50000.0]])
    reflectance = radiometry.landsat_to_reflectance(digital_numbers)
    assert np.isnan(reflectance[0, 0])    # DN 0 is fill
    assert np.isnan(reflectance[0, 1])    # below 7273 gives a negative reflectance
    assert np.isnan(reflectance[0, 2])    # above 43636 gives reflectance above 1


def test_landsat_to_reflectance_keeps_nan_and_top_of_range():
    digital_numbers = np.array([[np.nan, 43636.0]])
    reflectance = radiometry.landsat_to_reflectance(digital_numbers)
    assert np.isnan(reflectance[0, 0])
    assert abs(float(reflectance[0, 1]) - 1.0) < 1e-5


def test_landsat_to_reflectance_does_not_change_input():
    digital_numbers = np.array([[10000.0, 20000.0]])
    unchanged_copy = digital_numbers.copy()
    radiometry.landsat_to_reflectance(digital_numbers)
    assert np.array_equal(digital_numbers, unchanged_copy)


def test_landsat_to_reflectance_rejects_a_stack():
    reflectance_stack = np.zeros((3, 4, 4))
    with pytest.raises(ValueError):
        radiometry.landsat_to_reflectance(reflectance_stack)


def test_baseline_to_numbers_reads_both_text_forms():
    assert radiometry.baseline_to_numbers("05.09") == (5, 9)
    assert radiometry.baseline_to_numbers("N0509") == (5, 9)
    assert radiometry.baseline_to_numbers("02.07") == (2, 7)


def test_baseline_to_numbers_rejects_text_without_numbers():
    with pytest.raises(ValueError):
        radiometry.baseline_to_numbers("baseline")


def test_s2_offset_starts_at_baseline_4():
    assert radiometry.s2_offset_for_baseline("02.07") == 0
    assert radiometry.s2_offset_for_baseline("04.00") == -1000
    assert radiometry.s2_offset_for_baseline("N0509") == -1000
    assert radiometry.s2_offset_for_baseline("05.11") == -1000


def test_s2_to_reflectance_with_known_dn():
    digital_numbers = np.array([[2000.0]])
    reflectance = radiometry.s2_to_reflectance(digital_numbers, offset_dn=-1000)
    expected = 0.1                        # (2000 - 1000) / 10000
    assert abs(float(reflectance[0, 0]) - expected) < 1e-6


def test_s2_to_reflectance_marks_dn_zero_as_nan():
    digital_numbers = np.array([[0.0, 5000.0]])
    reflectance = radiometry.s2_to_reflectance(digital_numbers)
    assert np.isnan(reflectance[0, 0])
    assert abs(float(reflectance[0, 1]) - 0.5) < 1e-6


def test_s2_to_reflectance_clips_to_one():
    digital_numbers = np.array([[12000.0]])
    reflectance = radiometry.s2_to_reflectance(digital_numbers)
    assert float(reflectance[0, 0]) == 1.0


def test_landsat_qa_mask_reads_the_cloud_bits():
    qa_pixel = np.array([[21824, 21952, 22280, 1]])
    invalid_mask = radiometry.landsat_qa_mask(qa_pixel)
    assert invalid_mask[0, 0] == False    # clear land
    assert invalid_mask[0, 1] == False    # clear water
    assert invalid_mask[0, 2] == True     # cloud
    assert invalid_mask[0, 3] == True     # fill


def test_landsat_qa_mask_treats_nan_as_invalid():
    qa_pixel = np.array([[np.nan, 21824.0]])
    invalid_mask = radiometry.landsat_qa_mask(qa_pixel)
    assert invalid_mask[0, 0] == True
    assert invalid_mask[0, 1] == False


def test_s2_scl_mask_reads_the_bad_classes():
    scl = np.array([[6, 9, 0, 4]])
    invalid_mask = radiometry.s2_scl_mask(scl)
    assert invalid_mask[0, 0] == False    # 6 water
    assert invalid_mask[0, 1] == True     # 9 cloud high probability
    assert invalid_mask[0, 2] == True     # 0 no data
    assert invalid_mask[0, 3] == False    # 4 vegetation


def test_dilate_mask_grows_one_pixel_with_a_round_element():
    mask = np.zeros((5, 5), dtype=bool)
    mask[2, 2] = True
    dilated_mask = radiometry.dilate_mask(mask, grow_by_px=1)
    assert int(np.count_nonzero(dilated_mask)) == 5   # the centre plus its 4 neighbours
    assert dilated_mask[2, 2] == True
    assert dilated_mask[0, 0] == False


def test_dilate_mask_does_not_change_input():
    mask = np.zeros((3, 3), dtype=bool)
    mask[1, 1] = True
    unchanged_copy = mask.copy()
    radiometry.dilate_mask(mask, grow_by_px=1)
    assert np.array_equal(mask, unchanged_copy)


def test_dilate_mask_with_zero_returns_a_copy():
    mask = np.zeros((3, 3), dtype=bool)
    mask[1, 1] = True
    result = radiometry.dilate_mask(mask, grow_by_px=0)
    assert np.array_equal(result, mask)
    assert result is not mask


def test_dilate_mask_rejects_a_number_mask():
    with pytest.raises(ValueError):
        radiometry.dilate_mask(np.array([[0, 1], [1, 0]]))
