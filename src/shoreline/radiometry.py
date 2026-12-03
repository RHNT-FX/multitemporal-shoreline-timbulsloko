"""Convert raw satellite numbers (DN) to reflectance, and build cloud masks. Owner: M1.

Sources:
    - USGS Landsat 8-9 Collection 2 Level-2 Science Product Guide (scale 0.0000275, offset -0.2).
    - ESA Sentinel-2 product specification: from processing baseline 04.00 (25 Jan 2022) the
      products carry an offset of -1000 (BOA_ADD_OFFSET / RADIO_ADD_OFFSET).
"""
import numpy as np
from scipy import ndimage
from skimage import morphology


# Landsat Collection 2 Level-2: reflectance = DN * LANDSAT_SCALE + LANDSAT_OFFSET
LANDSAT_SCALE = 0.0000275
LANDSAT_OFFSET = -0.2

# Sentinel-2: reflectance = (DN + S2_OFFSET_DN) / S2_QUANTIFICATION_VALUE
S2_QUANTIFICATION_VALUE = 10000
# -1000 comes from BOA_ADD_OFFSET, which ESA added from processing baseline 04.00.
# Use it only for CDSE/SAFE products. GEE "COPERNICUS/S2_SR_HARMONIZED" already shifted
# the newer scenes back to the older range, so those exports need offset 0.
S2_OFFSET_DN = -1000

# USGS Landsat 8-9 Collection 2 Level-2 Science Product Guide, Surface Reflectance section:
# the file can store DN 1-65455, but with the scale and offset above only 7273-43636 give a
# reflectance between 0 and 1. Everything outside that range is treated as unusable.
LANDSAT_DN_MIN = 7273
LANDSAT_DN_MAX = 43636

# Reflectance is physically between 0 and 1.
REFLECTANCE_MIN = 0.0
REFLECTANCE_MAX = 1.0


def landsat_to_reflectance(digital_numbers: np.ndarray, scale: float = LANDSAT_SCALE,
                           offset: float = LANDSAT_OFFSET) -> np.ndarray:
    """Landsat surface reflectance from the stored integers (DN).

    Inputs:
        digital_numbers: one Landsat SR_B* band as stored in the file. Shape (rows, cols).
            Integers are expected, but a float band read by io.read_stack (NaN for nodata)
            also works.
        scale: multiplier from the product guide. Default is LANDSAT_SCALE.
        offset: added after multiplying. Default is LANDSAT_OFFSET.

    Returns:
        A new float32 array with shape (rows, cols). Fill pixels (DN = 0), DNs outside
        the valid range 7273-43636 and NaN pixels become NaN, not -0.2.
        The input array is not changed.

    Steps:
        1. Copy the band as float32, so the caller's array keeps its own type.
        2. reflectance = DN * scale + offset.
        3. Put NaN where the DN is fill, below 7273, above 43636, or already NaN.

    Formula: reflectance = DN * scale + offset.
    Check: DN 10000 -> 0.075, DN 43636 -> about 1.0, DN 0 -> NaN.
    Reference: USGS Landsat 8-9 Collection 2 Level-2 Science Product Guide.
    """
    if digital_numbers.ndim != 2:
        raise ValueError(
            "digital_numbers must be one band with shape (rows, cols), "
            f"but it has shape {digital_numbers.shape}"
        )

    band_as_float = digital_numbers.astype(np.float32)
    reflectance = band_as_float * scale + offset

    is_nan = np.isnan(band_as_float)
    is_below_valid_range = band_as_float < LANDSAT_DN_MIN
    is_above_valid_range = band_as_float > LANDSAT_DN_MAX

    invalid_mask = np.zeros(band_as_float.shape, dtype=bool)
    invalid_mask = invalid_mask | is_nan
    invalid_mask = invalid_mask | is_below_valid_range
    invalid_mask = invalid_mask | is_above_valid_range

    reflectance[invalid_mask] = np.nan
    return reflectance


def baseline_to_numbers(processing_baseline: str) -> tuple[int, int]:
    """Turn a Sentinel-2 processing baseline into two comparable numbers.

    Inputs:
        processing_baseline: text from the product name or metadata, for example
            "02.07", "04.00", "05.11" or "N0509" (the GEE form).

    Returns:
        A pair (major, minor). For example "05.09" -> (5, 9) and "N0509" -> (5, 9).

    Steps:
        1. Remove spaces and make the text upper case.
        2. Drop a leading "N", which the GEE product names use instead of a dot.
        3. Split on the dot when it is there, otherwise take two digits and two digits.
        4. Raise ValueError when the text does not contain two numbers.

    Why two numbers: comparing the text "4.00" with "04.00" gives the wrong answer,
    because text comparison looks at the first character.
    """
    text = processing_baseline.strip().upper()

    if text.startswith("N"):
        text = text[1:]

    if "." in text:
        major_text, minor_text = text.split(".", 1)
    else:
        major_text = text[0:2]
        minor_text = text[2:4]

    is_number = major_text.isdigit() and minor_text.isdigit()
    if not is_number:
        raise ValueError(
            "processing_baseline must look like '05.09' or 'N0509', "
            f"but got '{processing_baseline}'"
        )

    return (int(major_text), int(minor_text))


def s2_offset_for_baseline(processing_baseline: str, offset_dn: int = S2_OFFSET_DN,
                           first_baseline_with_offset: str = "04.00") -> int:
    """Which DN offset a Sentinel-2 product needs.

    Inputs:
        processing_baseline: from the product name or metadata, e.g. "05.09" or "N0509".
        offset_dn: the offset added by products from baseline 04.00 onward. Default -1000.
        first_baseline_with_offset: the first baseline that carries the offset. Default "04.00".

    Returns:
        offset_dn (-1000) if the baseline is 04.00 or newer, otherwise 0.

    Steps:
        1. Turn both baselines into pairs of numbers with baseline_to_numbers().
        2. Compare those numbers, not the text.

    Check: "02.07" -> 0; "04.00", "N0509", "05.11" -> -1000.
    Reference: ESA Sentinel-2 product specification (BOA_ADD_OFFSET from baseline 04.00).
    """
    baseline_numbers = baseline_to_numbers(processing_baseline)
    first_offset_numbers = baseline_to_numbers(first_baseline_with_offset)

    if baseline_numbers >= first_offset_numbers:
        return offset_dn
    return 0


def s2_to_reflectance(digital_numbers: np.ndarray, offset_dn: int = 0,
                      quantification_value: int = S2_QUANTIFICATION_VALUE) -> np.ndarray:
    """Sentinel-2 reflectance: (DN + offset_dn) / quantification_value.

    Inputs:
        digital_numbers: one Sentinel-2 band as stored in the file. Shape (rows, cols).
        offset_dn: 0 for GEE "*_HARMONIZED" exports, because that collection already
            shifted the newer scenes back to the older DN range (see the Earth Engine
            catalogue note for COPERNICUS/S2_SR_HARMONIZED). Use -1000 (S2_OFFSET_DN)
            only for CDSE/SAFE products from processing baseline 04.00 onward, which
            still carry BOA_ADD_OFFSET. A CDSE export may already be float reflectance:
            check the values first.
        quantification_value: the DN that means reflectance 1.0. Default 10000.

    Returns:
        A new float32 array with shape (rows, cols). DN 0 and NaN become NaN.
        Values are clipped to 0..1, and the number of clipped pixels is printed.

    Steps:
        1. Copy the band as float32 and remember where it is 0 or NaN.
        2. reflectance = (DN + offset_dn) / quantification_value.
        3. Clip to 0..1, print how many pixels were clipped, then put NaN back.

    Check: DN 2000 with offset_dn -1000 -> 0.1.
    Reference: ESA Sentinel-2 product specification (BOA_ADD_OFFSET); Earth Engine
        COPERNICUS/S2_SR_HARMONIZED catalogue note (harmonised data need offset 0).
    """
    if digital_numbers.ndim != 2:
        raise ValueError(
            "digital_numbers must be one band with shape (rows, cols), "
            f"but it has shape {digital_numbers.shape}"
        )

    band_as_float = digital_numbers.astype(np.float32)
    fill_mask = band_as_float == 0
    fill_mask = fill_mask | np.isnan(band_as_float)

    reflectance = (band_as_float + offset_dn) / quantification_value

    is_below_minimum = reflectance < REFLECTANCE_MIN
    is_above_maximum = reflectance > REFLECTANCE_MAX
    number_clipped = int(np.count_nonzero(is_below_minimum | is_above_maximum))

    reflectance = np.clip(reflectance, REFLECTANCE_MIN, REFLECTANCE_MAX)
    reflectance[fill_mask] = np.nan

    if number_clipped > 0:
        print(f"S2 reflectance: {number_clipped} pixels were clipped to 0..1")

    return reflectance


def landsat_qa_mask(qa_pixel_band: np.ndarray, bits_to_mask: tuple = (0, 1, 2, 3, 4)) -> np.ndarray:
    """True where a Landsat pixel is not usable, using the QA_PIXEL band.

    Inputs:
        qa_pixel_band: the QA_PIXEL band. Shape (rows, cols). Integers are expected,
            but a float band read by io.read_stack (NaN for nodata) also works.
        bits_to_mask: bit numbers that mark a bad pixel. Default (0, 1, 2, 3, 4), which is
            params.masks.landsat_qa_bits: 0 fill, 1 dilated cloud, 2 cirrus, 3 cloud, 4 shadow.

    Returns:
        A new True/False mask with the same shape. True = not usable.
        NaN (nodata) counts as not usable. The input array is not changed.

    Steps:
        1. Start with True where the value is NaN, because nodata cannot be analysed.
        2. For every bit number, test (qa_value AND 2**bit) against 0.
        3. Combine all bit tests with OR.

    Check: 21824 (clear land) and 21952 (clear water) -> False; 22280 (cloud) and 1 (fill) -> True.
    Reference: USGS Landsat Collection 2 Level-2 QA_PIXEL bit index.
    """
    if qa_pixel_band.ndim != 2:
        raise ValueError(
            "qa_pixel_band must have shape (rows, cols), "
            f"but it has shape {qa_pixel_band.shape}"
        )

    invalid_mask = ~np.isfinite(qa_pixel_band)

    # np.where replaces NaN with 0 here, so the bit operation below stays an integer operation.
    qa_as_integer = np.where(np.isfinite(qa_pixel_band), qa_pixel_band, 0).astype(np.int64)

    for bit_number in bits_to_mask:
        bit_value = 1 << bit_number
        is_bit_set = (qa_as_integer & bit_value) != 0
        invalid_mask = invalid_mask | is_bit_set

    return invalid_mask


def s2_scl_mask(scl_band: np.ndarray, invalid_classes: tuple = (0, 1, 3, 8, 9, 10)) -> np.ndarray:
    """True where a Sentinel-2 pixel is not usable, using the Scene Classification Layer (SCL).

    Inputs:
        scl_band: the SCL band. Shape (rows, cols).
        invalid_classes: class numbers treated as bad. Default (0, 1, 3, 8, 9, 10), which is
            params.masks.s2_scl_invalid: 0 no data, 1 saturated/defective, 3 cloud shadow,
            8 cloud medium probability, 9 cloud high probability, 10 thin cirrus.

    Returns:
        A new True/False mask with the same shape. True = not usable.
        NaN (nodata) counts as not usable. The input array is not changed.

    Steps:
        1. Start with True where the value is NaN.
        2. For every bad class number, add the pixels that equal it.
        3. Values that are not in the list (water 6, vegetation 4, ...) stay False.

    Check: 6 (water) -> False; 9 and 0 -> True.
    Reference: ESA Sentinel-2 Level-2A Scene Classification Layer.
    """
    if scl_band.ndim != 2:
        raise ValueError(
            f"scl_band must have shape (rows, cols), but it has shape {scl_band.shape}"
        )

    invalid_mask = ~np.isfinite(scl_band)

    for class_number in invalid_classes:
        is_this_class = scl_band == class_number
        invalid_mask = invalid_mask | is_this_class

    return invalid_mask


def dilate_mask(mask: np.ndarray, grow_by_px: int = 1) -> np.ndarray:
    """Grow a bad-pixel mask by grow_by_px pixels, to also catch the soft edges of clouds.

    Inputs:
        mask: True = not usable. Shape (rows, cols).
        grow_by_px: how many pixels to grow in every direction. Default 1 (params.masks.dilate_px).
            0 or less returns a copy of the mask.

    Returns:
        A new True/False mask with the same shape. The input array is not changed.

    Steps:
        1. Check that the mask really contains True/False values.
        2. Build a round structuring element with skimage.morphology.disk().
        3. scipy.ndimage.binary_dilation() grows the True pixels with that element.

    Reference: Gonzalez & Woods (2018), chapter 9 (morphology); plan Stage 3.2.
    """
    if mask.dtype != bool:
        raise ValueError(f"mask must contain True/False values, but its type is {mask.dtype}")

    if grow_by_px <= 0:
        return mask.copy()

    round_element = morphology.disk(grow_by_px)
    dilated_mask = ndimage.binary_dilation(mask, structure=round_element)
    return dilated_mask
