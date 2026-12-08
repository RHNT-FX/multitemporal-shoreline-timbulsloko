"""Water and vegetation indices, and how well a feature separates water from land. Owner: M2.

Course topic: Sub-CPMK 8 (feature extraction and selection).

Which band is which colour:
    colour   Landsat 8/9   Sentinel-2
    blue     B2            B2
    green    B3            B3
    red      B4            B4
    NIR      B5            B8
    SWIR1    B6            B11
    SWIR2    B7            B12

All inputs are reflectance (0..1) arrays of the same shape.

References: McFeeters (1996) NDWI; Xu (2006) MNDWI; Feyisa et al. (2014) AWEI;
Kaufman & Remer (1994) separability index M.
"""
import numpy as np


def normalized_difference(first_band: np.ndarray, second_band: np.ndarray) -> np.ndarray:
    """(first_band - second_band) / (first_band + second_band).

    Inputs:
        first_band: reflectance array (float).
        second_band: reflectance array (float) with the same shape.

    Returns:
        float32 array; NaN where the sum is 0 or where an input is NaN.
    """
    if first_band.shape != second_band.shape:
        raise ValueError(f"Band shapes must match, got {first_band.shape} and {second_band.shape}")

    first_float = first_band.astype(np.float32)
    second_float = second_band.astype(np.float32)
    numerator = first_float - second_float
    denominator = first_float + second_float

    is_zero_denom = np.abs(denominator) <= 1e-12
    safe_denom = np.where(is_zero_denom, 1.0, denominator)
    index_array = numerator / safe_denom
    index_array[is_zero_denom] = np.nan
    return index_array.astype(np.float32)


def ndwi(green: np.ndarray, nir: np.ndarray) -> np.ndarray:
    """NDWI (Normalized Difference Water Index, McFeeters 1996) = (Green - NIR) / (Green + NIR).

    Not the same as Gao's (1996) NDWI, which uses NIR and SWIR and measures plant water.
    Check: green 0.1, nir 0.3 -> -0.5.
    """
    return normalized_difference(green, nir)


def mndwi(green: np.ndarray, swir1: np.ndarray) -> np.ndarray:
    """MNDWI (Modified NDWI, Xu 2006) = (Green - SWIR1) / (Green + SWIR1).

    SWIR1 must already be on the same pixel grid as green (Sentinel-2: 20 m -> 10 m first).
    """
    return normalized_difference(green, swir1)


def awei_nsh(green: np.ndarray, nir: np.ndarray, swir1: np.ndarray, swir2: np.ndarray) -> np.ndarray:
    """AWEI_nsh (Automated Water Extraction Index, "no shadow", Feyisa et al. 2014).

    AWEI_nsh = 4 * (Green - SWIR1) - (0.25 * NIR + 2.75 * SWIR2)
    Check: green 0.1, nir 0.05, swir1 0.02, swir2 0.01 -> 0.28.
    """
    green_f = green.astype(np.float32)
    nir_f = nir.astype(np.float32)
    swir1_f = swir1.astype(np.float32)
    swir2_f = swir2.astype(np.float32)
    result = 4.0 * (green_f - swir1_f) - (0.25 * nir_f + 2.75 * swir2_f)
    return result.astype(np.float32)


def awei_sh(blue: np.ndarray, green: np.ndarray, nir: np.ndarray, swir1: np.ndarray,
            swir2: np.ndarray) -> np.ndarray:
    """AWEI_sh (the "shadow" version, Feyisa et al. 2014).

    AWEI_sh = Blue + 2.5 * Green - 1.5 * (NIR + SWIR1) - 0.25 * SWIR2
    """
    blue_f = blue.astype(np.float32)
    green_f = green.astype(np.float32)
    nir_f = nir.astype(np.float32)
    swir1_f = swir1.astype(np.float32)
    swir2_f = swir2.astype(np.float32)
    result = blue_f + 2.5 * green_f - 1.5 * (nir_f + swir1_f) - 0.25 * swir2_f
    return result.astype(np.float32)


def ndvi(red: np.ndarray, nir: np.ndarray) -> np.ndarray:
    """NDVI (Normalized Difference Vegetation Index) = (NIR - Red) / (NIR + Red).

    Only used as extra information (mangrove and vegetation), not for the water mask.
    """
    return normalized_difference(nir, red)


def separability_m(water_values: np.ndarray, land_values: np.ndarray) -> float:
    """Separability index M (Kaufman & Remer 1994), for experiment E1.

    M = |mean_water - mean_land| / (std_water + std_land)
    M above 1 means the feature separates water and land well.
    Inputs are the feature values inside the water and the land training polygons.
    """
    water_clean = water_values[np.isfinite(water_values)].astype(np.float64)
    land_clean = land_values[np.isfinite(land_values)].astype(np.float64)
    if len(water_clean) == 0 or len(land_clean) == 0:
        raise ValueError("water_values and land_values must each contain at least one finite value")

    mean_water = float(np.mean(water_clean))
    mean_land = float(np.mean(land_clean))
    std_water = float(np.std(water_clean))
    std_land = float(np.std(land_clean))

    denom = std_water + std_land
    if denom <= 1e-12:
        return 0.0
    m_value = abs(mean_water - mean_land) / denom
    return float(m_value)


def fisher_ratio(water_values: np.ndarray, land_values: np.ndarray) -> float:
    """Fisher ratio, for experiment E1.

    Fisher ratio = (mean_water - mean_land)^2 / (std_water^2 + std_land^2)
    """
    water_clean = water_values[np.isfinite(water_values)].astype(np.float64)
    land_clean = land_values[np.isfinite(land_values)].astype(np.float64)
    if len(water_clean) == 0 or len(land_clean) == 0:
        raise ValueError("water_values and land_values must each contain at least one finite value")

    mean_diff = float(np.mean(water_clean)) - float(np.mean(land_clean))
    var_sum = float(np.var(water_clean)) + float(np.var(land_clean))
    if var_sum <= 1e-12:
        return 0.0
    ratio = (mean_diff * mean_diff) / var_sum
    return float(ratio)
