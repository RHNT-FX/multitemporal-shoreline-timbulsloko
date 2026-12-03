"""Read and write rasters, clip to the AOI, and load the scene table. Owner: M1."""
from pathlib import Path

import geopandas
import numpy as np
import pandas as pd
import rasterio
import rasterio.mask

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

    A single band is still returned as (1, rows, cols), so the caller always knows where
    the band axis is. The file on disk is not changed.
    """
    raster_path = Path(raster_path)
    if not raster_path.exists():
        raise FileNotFoundError(f"raster not found: {raster_path}")

    if isinstance(band_numbers, int):
        raise TypeError("band_numbers must be a list such as [4, 3, 2], not a single number")

    with rasterio.open(raster_path) as dataset:
        profile = dataset.profile.copy()

        if band_numbers is None:
            indexes_to_read = list(range(1, dataset.count + 1))
        else:
            indexes_to_read = []
            for band_number in band_numbers:
                indexes_to_read.append(band_number)

        if len(indexes_to_read) == 0:
            raise ValueError("band_numbers is empty; give at least one band, counting from 1")

        for band_number in indexes_to_read:
            if not isinstance(band_number, (int, np.integer)):
                raise TypeError(
                    f"every band number must be an integer, but got {band_number}"
                )
            if band_number < 1 or band_number > dataset.count:
                raise ValueError(
                    f"band {band_number} does not exist; this file has bands 1 to {dataset.count}"
                )

        # dataset.read() with a list of band numbers returns (bands, rows, cols).
        image_stack = dataset.read(indexes_to_read).astype(np.float32)
        nodata_value = dataset.nodata

    if nodata_value is not None:
        if np.isnan(float(nodata_value)):
            is_nodata = np.isnan(image_stack)
        else:
            is_nodata = image_stack == nodata_value
        image_stack[is_nodata] = np.nan

    return image_stack, profile


def clip_to_aoi(input_raster_path: Path, aoi_geojson_path: Path, output_raster_path: Path) -> Path:
    """Cut a full satellite scene down to the AOI box and save the result.

    Inputs:
        input_raster_path: the full scene GeoTIFF (any size, any CRS).
        aoi_geojson_path: the AOI polygon, for example data/aoi/aoi_timbulsloko.geojson.
        output_raster_path: where the clipped GeoTIFF is saved.

    Returns:
        output_raster_path, so the caller can pass it straight to read_stack().

    Steps:
        1. Read the AOI polygon and convert it to the raster's CRS.
        2. Cut with rasterio.mask.mask(..., crop=True).
        3. Save to output_raster_path and return that path.

    The clipped file keeps the source data type, band count and nodata value.
    """
    input_raster_path = Path(input_raster_path)
    aoi_geojson_path = Path(aoi_geojson_path)
    output_raster_path = Path(output_raster_path)

    if not input_raster_path.exists():
        raise FileNotFoundError(f"input raster not found: {input_raster_path}")
    if not aoi_geojson_path.exists():
        raise FileNotFoundError(f"AOI file not found: {aoi_geojson_path}")

    aoi_table = geopandas.read_file(aoi_geojson_path)

    if len(aoi_table) == 0:
        raise ValueError(f"the AOI file has no polygons: {aoi_geojson_path}")
    if aoi_table.crs is None:
        raise ValueError(
            f"the AOI file has no CRS, so it cannot be matched to the raster: {aoi_geojson_path}"
        )

    with rasterio.open(input_raster_path) as source:
        aoi_in_raster_crs = aoi_table.to_crs(source.crs)

        aoi_shapes = []
        for polygon in aoi_in_raster_crs.geometry:
            aoi_shapes.append(polygon)

        clipped_array, clipped_transform = rasterio.mask.mask(source, aoi_shapes, crop=True)
        source_profile = source.profile.copy()

    number_of_bands = clipped_array.shape[0]
    number_of_rows = clipped_array.shape[1]
    number_of_cols = clipped_array.shape[2]

    output_raster_path.parent.mkdir(parents=True, exist_ok=True)

    with rasterio.open(
        output_raster_path,
        "w",
        driver="GTiff",
        height=number_of_rows,
        width=number_of_cols,
        count=number_of_bands,
        dtype=source_profile["dtype"],
        crs=source_profile["crs"],
        transform=clipped_transform,
        nodata=source_profile["nodata"],
        compress="deflate",
    ) as destination:
        destination.write(clipped_array)

    return output_raster_path


def write_geotiff(output_path: Path, array: np.ndarray, profile: dict) -> Path:
    """Save a 2-D (rows, cols) or 3-D (bands, rows, cols) array as a GeoTIFF.

    Inputs:
        output_path: where to save.
        array: the data to save.
        profile: the profile of the raster the array came from (gives crs and transform).

    Returns:
        output_path, so the caller can log it or pass it on.

    Steps:
        1. Check the array shape: 2-D means one band, 3-D means shape[0] bands.
        2. Copy the profile and update band count, height, width and data type.
        3. Use NaN as the nodata value for float data, keep the old one for integer data.
        4. Write with deflate compression, which keeps files small without losing data.

    The function copies the profile and updates the band count, data type, nodata value
    (NaN for float data) and compression (deflate) to match the array. It returns output_path.
    """
    output_path = Path(output_path)

    if array.ndim == 2:
        number_of_bands = 1
        number_of_rows = array.shape[0]
        number_of_cols = array.shape[1]
    elif array.ndim == 3:
        number_of_bands = array.shape[0]
        number_of_rows = array.shape[1]
        number_of_cols = array.shape[2]
    else:
        raise ValueError(
            "array must be 2-D (rows, cols) or 3-D (bands, rows, cols), "
            f"but its shape is {array.shape}"
        )

    if "crs" not in profile or "transform" not in profile:
        raise ValueError(
            "profile must contain 'crs' and 'transform', "
            "because without them the array cannot be placed on the map"
        )

    is_float = np.issubdtype(array.dtype, np.floating)
    if is_float:
        nodata_value = float("nan")
    else:
        nodata_value = profile.get("nodata")

    output_profile = profile.copy()
    output_profile["driver"] = "GTiff"
    output_profile["dtype"] = str(array.dtype)
    output_profile["count"] = number_of_bands
    output_profile["height"] = number_of_rows
    output_profile["width"] = number_of_cols
    output_profile["nodata"] = nodata_value
    output_profile["compress"] = "deflate"

    output_path.parent.mkdir(parents=True, exist_ok=True)

    with rasterio.open(
        output_path,
        "w",
        driver=output_profile["driver"],
        height=output_profile["height"],
        width=output_profile["width"],
        count=output_profile["count"],
        dtype=output_profile["dtype"],
        crs=output_profile["crs"],
        transform=output_profile["transform"],
        nodata=output_profile["nodata"],
        compress=output_profile["compress"],
    ) as destination:
        if array.ndim == 2:
            destination.write(array, 1)
        else:
            destination.write(array)

    return output_path


def load_scenes_table(csv_path: Path | None = None) -> pd.DataFrame:
    """Read metadata/scenes.csv into a table.

    Inputs:
        csv_path: path of the CSV. If None, use paths.scenes_table from params.yaml.

    Returns:
        The table, with date_utc read as a date and an extra column decimal_year
        (for example 2016-07-02 -> about 2016.50). Step 4.1 needs decimal_year for EPR and LRR.

    Steps:
        1. Read the CSV with pandas. A header-only file gives an empty table, which is allowed.
        2. Check that the column date_utc exists.
        3. Count the days from 1 January of the same year and divide by 365 or 366.
        4. decimal_year = year + days_into_year / days_in_year.

    A row with an empty date gets NaN in decimal_year instead of an error.
    """
    if csv_path is None:
        csv_path = config.repo_path("scenes_table")
    csv_path = Path(csv_path)

    if not csv_path.exists():
        raise FileNotFoundError(f"scene table not found: {csv_path}")

    scene_table = pd.read_csv(csv_path)

    if "date_utc" not in scene_table.columns:
        raise ValueError(
            "the scene table needs a 'date_utc' column, "
            f"but the columns are {list(scene_table.columns)}"
        )

    dates = pd.to_datetime(scene_table["date_utc"])
    decimal_year_values = []

    for date in dates:
        if pd.isna(date):
            decimal_year_values.append(float("nan"))
            continue

        start_of_year = pd.Timestamp(year=date.year, month=1, day=1)
        days_into_year = (date - start_of_year).days

        if date.is_leap_year:
            days_in_year = 366
        else:
            days_in_year = 365

        decimal_year_values.append(date.year + days_into_year / days_in_year)

    scene_table["date_utc"] = dates
    scene_table["decimal_year"] = decimal_year_values
    return scene_table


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

    Invalid pixels outside the AOI are ignored, because only the AOI is analysed.
    """
    if invalid_mask.shape != aoi_mask.shape:
        raise ValueError(
            "invalid_mask and aoi_mask must cover the same pixels, "
            f"but their shapes are {invalid_mask.shape} and {aoi_mask.shape}"
        )
    if invalid_mask.dtype != bool or aoi_mask.dtype != bool:
        raise ValueError(
            "both masks must contain True/False values, "
            f"but their types are {invalid_mask.dtype} and {aoi_mask.dtype}"
        )

    number_of_aoi_pixels = int(np.count_nonzero(aoi_mask))
    if number_of_aoi_pixels == 0:
        raise ValueError(
            "aoi_mask has no True pixels; check that the AOI polygon overlaps the raster"
        )

    number_of_invalid_inside = int(np.count_nonzero(invalid_mask & aoi_mask))
    return 100.0 * number_of_invalid_inside / number_of_aoi_pixels
