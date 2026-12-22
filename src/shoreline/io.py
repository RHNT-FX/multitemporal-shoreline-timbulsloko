"""Read and write rasters, clip to the AOI, and load the scene table. Owner: M1."""
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio import mask as rasterio_mask

from shoreline import config


def read_stack(raster_path: Path, band_numbers: list[int] | None = None) -> tuple[np.ndarray, dict]:
    """Read a GeoTIFF into an array, plus the information about where it is on the map.

    Inputs:
        raster_path: path of the GeoTIFF.
        band_numbers: which bands to read, counting from 1 (rasterio counts from 1).
            None means all bands.

    Returns:
        image_stack: float32 array with shape (bands, rows, cols). Nodata pixels become NaN.
        profile: rasterio's description of the file (crs, transform, width, height, ...).

    Steps:
        1. Open the file with rasterio.open().
        2. Read the bands and convert them to float32.
        3. Replace the nodata value with NaN.
    """
    with rasterio.open(raster_path) as dataset:
        if band_numbers is None:
            raw_array = dataset.read()
        else:
            raw_array = dataset.read(band_numbers)
        profile = dataset.profile.copy()
        nodata_value = dataset.nodata

    image_stack = raw_array.astype(np.float32)
    if nodata_value is not None:
        if np.isnan(nodata_value):
            return image_stack, profile
        is_nodata = image_stack == float(nodata_value)
        image_stack[is_nodata] = np.nan

    return image_stack, profile


def read_band_descriptions(raster_path: Path) -> list[str]:
    """Read the band names stored inside a GeoTIFF file.

    Inputs:
        raster_path: path of the GeoTIFF.

    Returns:
        List of band names (empty string if a band has no description).
    """
    with rasterio.open(raster_path) as dataset:
        descriptions = dataset.descriptions

    band_names = []
    for name in descriptions:
        if name is None:
            band_names.append("")
        else:
            band_names.append(str(name))
    return band_names


def clip_to_aoi(input_raster_path: Path, aoi_geojson_path: Path, output_raster_path: Path) -> Path:
    """Cut a full satellite scene down to the AOI box and save the result.

    Inputs:
        input_raster_path: path of the full GeoTIFF scene.
        aoi_geojson_path: path to the AOI polygon GeoJSON.
        output_raster_path: destination path for the clipped GeoTIFF.

    Returns:
        output_raster_path after saving.

    Steps:
        1. Read the AOI polygon and convert it to the raster's CRS.
        2. Cut with rasterio.mask.mask(..., crop=True).
        3. Save to output_raster_path and return that path.
    """
    aoi_table = gpd.read_file(aoi_geojson_path)
    with rasterio.open(input_raster_path) as dataset:
        aoi_in_raster_crs = aoi_table.to_crs(dataset.crs)
        geometries = list(aoi_in_raster_crs.geometry)
        # rasterio_mask.mask crops the raster to the polygon bounding box and masks outside pixels
        clipped_array, clipped_transform = rasterio_mask.mask(dataset, geometries, crop=True)
        out_profile = dataset.profile.copy()

    out_profile["height"] = clipped_array.shape[1]
    out_profile["width"] = clipped_array.shape[2]
    out_profile["transform"] = clipped_transform
    out_profile["compress"] = "deflate"

    output_raster_path.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.open(output_raster_path, "w", **out_profile) as out_dataset:
        out_dataset.write(clipped_array)

    return output_raster_path


def write_geotiff(output_path: Path, array: np.ndarray, profile: dict) -> Path:
    """Save a 2-D (rows, cols) or 3-D (bands, rows, cols) array as a GeoTIFF.

    Inputs:
        output_path: where to save.
        array: the data to save.
        profile: the profile of the raster the array came from (gives crs and transform).

    Returns:
        output_path after saving.
    """
    if array.ndim == 2:
        data_to_write = array[np.newaxis, :, :]  # add band axis so shape is (1, rows, cols)
    elif array.ndim == 3:
        data_to_write = array
    else:
        raise ValueError(f"array must be 2-D or 3-D, but has shape {array.shape}")

    band_count = data_to_write.shape[0]
    row_count = data_to_write.shape[1]
    col_count = data_to_write.shape[2]

    out_profile = profile.copy()
    out_profile["count"] = band_count
    out_profile["height"] = row_count
    out_profile["width"] = col_count
    out_profile["compress"] = "deflate"
    out_profile["driver"] = "GTiff"

    if data_to_write.dtype == bool:
        data_to_write = data_to_write.astype(np.uint8)
        out_profile["dtype"] = "uint8"
        out_profile["nodata"] = 255
    elif np.issubdtype(data_to_write.dtype, np.floating):
        data_to_write = data_to_write.astype(np.float32)
        out_profile["dtype"] = "float32"
        out_profile["nodata"] = np.nan
    else:
        out_profile["dtype"] = str(data_to_write.dtype)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.open(output_path, "w", **out_profile) as out_dataset:
        out_dataset.write(data_to_write)

    return output_path


def load_scenes_table(csv_path: Path | None = None) -> pd.DataFrame:
    """Read metadata/scenes.csv into a table.

    Inputs:
        csv_path: path of the CSV. If None, use paths.scenes_table from params.yaml.

    Returns:
        The table, with date_utc read as a date and an extra column decimal_year
        (for example 2016-07-02 -> about 2016.50).
    """
    if csv_path is None:
        csv_path = config.repo_path("scenes_table")

    scenes_table = pd.read_csv(csv_path)
    if "date_utc" in scenes_table.columns and len(scenes_table) > 0:
        parsed_dates = pd.to_datetime(scenes_table["date_utc"], errors="coerce")
        scenes_table["date_utc"] = parsed_dates
        day_of_year = parsed_dates.dt.dayofyear.astype(float)
        is_leap = parsed_dates.dt.is_leap_year
        days_in_year = np.where(is_leap, 366.0, 365.0)
        scenes_table["decimal_year"] = parsed_dates.dt.year.astype(float) + (day_of_year - 1.0) / days_in_year

    return scenes_table


def compute_aoi_cloud_pct(invalid_mask: np.ndarray, aoi_mask: np.ndarray) -> float:
    """Percentage of AOI pixels that are cloud, shadow, cirrus or nodata.

    Inputs:
        invalid_mask: True where the pixel is not usable
            (from radiometry.landsat_qa_mask or radiometry.s2_scl_mask).
        aoi_mask: True inside the AOI.

    Returns:
        A number from 0 to 100. It goes in the column cloud_aoi_pct of scenes.csv.

    Steps:
        1. Count the pixels that are inside the AOI.
        2. Count the pixels that are inside the AOI AND invalid.
        3. Percentage = 100 * (step 2) / (step 1).
    """
    if invalid_mask.shape != aoi_mask.shape:
        raise ValueError(f"invalid_mask {invalid_mask.shape} and aoi_mask {aoi_mask.shape} must have the same shape")

    aoi_pixel_count = int(np.sum(aoi_mask))
    if aoi_pixel_count == 0:
        raise ValueError("aoi_mask has 0 True pixels; cannot divide by zero")

    invalid_inside_aoi = np.logical_and(aoi_mask, invalid_mask)
    invalid_pixel_count = int(np.sum(invalid_inside_aoi))
    cloud_aoi_pct = 100.0 * float(invalid_pixel_count) / float(aoi_pixel_count)
    return cloud_aoi_pct
