"""Convert raw satellite numbers (DN) to reflectance, and build cloud masks. Owner: M1.

Sources:
    - USGS Landsat 8-9 Collection 2 Level-2 Science Product Guide (scale 0.0000275, offset -0.2).
    - ESA Sentinel-2 product specification: from processing baseline 04.00 (25 Jan 2022) the
      products carry an offset of -1000 (BOA_ADD_OFFSET / RADIO_ADD_OFFSET).
"""
import numpy as np
from skimage import morphology


# Landsat Collection 2 Level-2: reflectance = DN * LANDSAT_SCALE + LANDSAT_OFFSET
LANDSAT_SCALE = 0.0000275
LANDSAT_OFFSET = -0.2
# Valid DN range in USGS Collection 2 L2 (0 is fill; 7273 -> 0.0, 43636 -> 1.0)
LANDSAT_DN_MIN = 7273
LANDSAT_DN_MAX = 43636

# Sentinel-2: reflectance = (DN + offset) / S2_QUANTIFICATION_VALUE
S2_QUANTIFICATION_VALUE = 10000
S2_OFFSET_DN = -1000


def landsat_to_reflectance(digital_numbers: np.ndarray, scale: float = LANDSAT_SCALE,
                           offset: float = LANDSAT_OFFSET) -> np.ndarray:
    """Landsat surface reflectance from the stored integers (DN).

    Inputs:
        digital_numbers: a Landsat SR_B* band as stored in the file.
        scale: multiplicative scale factor (USGS default 0.0000275).
        offset: additive offset (USGS default -0.2).

    Returns:
        float32 reflectance between 0 and 1. Fill pixels (DN = 0) and DNs outside the valid
        range 7273-43636 become NaN, not -0.2.

    Steps:
        1. Convert DN to float32 so NaN can be stored.
        2. Mark fill (DN == 0) and out-of-range DNs as invalid.
        3. Compute reflectance = DN * scale + offset, clip valid values to 0..1, set invalid to NaN.
    """
    dn_float = digital_numbers.astype(np.float32)
    is_in_range = (dn_float >= float(LANDSAT_DN_MIN)) & (dn_float <= float(LANDSAT_DN_MAX))
    reflectance = dn_float * float(scale) + float(offset)
    reflectance = np.clip(reflectance, 0.0, 1.0)
    reflectance[~is_in_range] = np.nan
    return reflectance.astype(np.float32)


def s2_offset_for_baseline(processing_baseline: str, offset_dn: int = S2_OFFSET_DN,
                           first_baseline_with_offset: str = "04.00") -> int:
    """Which DN offset a Sentinel-2 product needs.

    Inputs:
        processing_baseline: from the product name or metadata, e.g. "05.09" or "N0509".
        offset_dn: DN offset applied from baseline 04.00 onwards (-1000).
        first_baseline_with_offset: baseline version where offset starts ("04.00").

    Returns:
        offset_dn (-1000) if the baseline is 04.00 or newer, otherwise 0.

    Steps:
        1. Remove a leading "N" and turn "0509" or "05.09" into two numbers: (5, 9).
        2. Parse first_baseline_with_offset into (major, minor).
        3. Compare the two number pairs.
    """
    cleaned_text = str(processing_baseline).strip().upper()
    if cleaned_text.startswith("N"):
        cleaned_text = cleaned_text[1:]

    if "." in cleaned_text:
        parts = cleaned_text.split(".")
        major = int(parts[0])
        minor = int(parts[1])
    elif len(cleaned_text) == 4 and cleaned_text.isdigit():
        major = int(cleaned_text[:2])
        minor = int(cleaned_text[2:])
    else:
        raise ValueError(f"Cannot parse Sentinel-2 processing_baseline '{processing_baseline}'")

    ref_parts = str(first_baseline_with_offset).strip().split(".")
    ref_major = int(ref_parts[0])
    ref_minor = int(ref_parts[1])

    if (major, minor) >= (ref_major, ref_minor):
        return int(offset_dn)
    return 0


def s2_to_reflectance(digital_numbers: np.ndarray, offset_dn: int = 0,
                      quantification_value: int = S2_QUANTIFICATION_VALUE) -> np.ndarray:
    """Sentinel-2 reflectance: (DN + offset_dn) / quantification_value. DN 0 becomes NaN.

    Inputs:
        digital_numbers: Sentinel-2 band array (int DN or already float reflectance).
        offset_dn: -1000 for raw ESA L2A/L1C baseline >= 04.00, 0 for GEE *_HARMONIZED.
        quantification_value: divisor to convert DN to 0..1 reflectance (default 10000).

    Returns:
        float32 reflectance array clipped to 0..1, with nodata/DN 0 set to NaN.

    Steps:
        1. Check if input is already float reflectance in 0..1.5; if so, clip and return.
        2. Otherwise compute (DN + offset_dn) / quantification_value.
        3. Set DN == 0 (and non-finite values) to NaN, clip to 0..1, and print clipped count.
    """
    values_float = digital_numbers.astype(np.float32)
    is_already_float = np.issubdtype(digital_numbers.dtype, np.floating)
    if np.isfinite(values_float).any():
        max_finite = float(np.nanmax(values_float))
    else:
        max_finite = 0.0

    if is_already_float and max_finite <= 1.5:
        is_invalid = ~np.isfinite(values_float)
        clipped = np.clip(values_float, 0.0, 1.0)
        clipped[is_invalid] = np.nan
        return clipped.astype(np.float32)

    is_nodata = (values_float == 0.0) | (~np.isfinite(values_float))
    reflectance = (values_float + float(offset_dn)) / float(quantification_value)
    below_zero = np.logical_and(~is_nodata, reflectance < 0.0)
    above_one = np.logical_and(~is_nodata, reflectance > 1.0)
    clipped_count = int(np.sum(below_zero) + np.sum(above_one))
    if clipped_count > 0:
        print(f"s2_to_reflectance: clipped {clipped_count} pixels outside 0..1")

    reflectance = np.clip(reflectance, 0.0, 1.0)
    reflectance[is_nodata] = np.nan
    return reflectance.astype(np.float32)


def landsat_qa_mask(qa_pixel_band: np.ndarray, bits_to_mask: tuple = (0, 1, 2, 3, 4)) -> np.ndarray:
    """True where a Landsat pixel is not usable, using the QA_PIXEL band.

    Inputs:
        qa_pixel_band: integer QA_PIXEL array.
        bits_to_mask: bit positions marking invalid pixels
            (0 fill, 1 dilated cloud, 2 cirrus, 3 cloud, 4 cloud shadow).

    Returns:
        True/False mask with the same shape as qa_pixel_band (True = bad pixel).

    Steps:
        1. Convert QA values to integer type (replacing NaN with 0).
        2. For each bit, test (qa_int & (1 << bit)) != 0 and combine with logical OR.
    """
    qa_safe = np.nan_to_num(qa_pixel_band, nan=0).astype(np.int64)
    invalid_mask = np.zeros(qa_safe.shape, dtype=bool)
    for bit_index in bits_to_mask:
        bit_value = 1 << int(bit_index)
        is_bit_set = np.bitwise_and(qa_safe, bit_value) != 0
        invalid_mask = np.logical_or(invalid_mask, is_bit_set)
    return invalid_mask


def s2_scl_mask(scl_band: np.ndarray, invalid_classes: tuple = (0, 1, 3, 8, 9, 10)) -> np.ndarray:
    """True where a Sentinel-2 pixel is not usable, using the Scene Classification Layer (SCL).

    Inputs:
        scl_band: integer SCL array.
        invalid_classes: SCL codes treated as bad (0 nodata, 1 saturated, 3 shadow,
            8 cloud medium, 9 cloud high, 10 thin cirrus).

    Returns:
        True/False mask with the same shape as scl_band (True = bad pixel).
    """
    scl_int = np.nan_to_num(scl_band, nan=0).astype(np.int32)
    invalid_mask = np.zeros(scl_int.shape, dtype=bool)
    for class_code in invalid_classes:
        is_class = scl_int == int(class_code)
        invalid_mask = np.logical_or(invalid_mask, is_class)
    return invalid_mask


def s2_cloud_prob_mask(cloud_prob_band: np.ndarray, max_prob: float = 0.4) -> np.ndarray:
    """True where Sentinel-2 L1C cloud probability exceeds max_prob.

    Inputs:
        cloud_prob_band: array from s2cloudless / COPERNICUS/S2_CLOUD_PROBABILITY
            (either 0..100 integer percentages or 0..1 floats).
        max_prob: probability threshold in 0..1 (default 0.4).

    Returns:
        True/False mask (True = cloud).
    """
    prob_float = cloud_prob_band.astype(np.float32)
    if np.isfinite(prob_float).any():
        max_value = float(np.nanmax(prob_float))
    else:
        max_value = 0.0
    if max_value > 1.0:
        prob_float = prob_float / 100.0
    is_cloud = prob_float > float(max_prob)
    return is_cloud


def dilate_mask(mask: np.ndarray, grow_by_px: int = 1) -> np.ndarray:
    """Grow a bad-pixel mask by grow_by_px pixels, to also catch the soft edges of clouds.

    Inputs:
        mask: boolean array where True = invalid pixel.
        grow_by_px: radius of the disk structuring element in pixels.

    Returns:
        Dilated boolean mask (new copy; input is unchanged).
    """
    if mask.dtype != bool:
        raise ValueError(f"mask must contain True/False values, but its type is {mask.dtype}")

    if grow_by_px <= 0:
        return mask.copy()

    # morphology.disk creates a round structuring element of radius grow_by_px (odd size)
    structuring_element = morphology.disk(int(grow_by_px))
    # morphology.dilation expands True regions by the disk radius
    dilated_mask = morphology.dilation(mask, footprint=structuring_element)
    return dilated_mask.astype(bool)
