"""Tests for src/shoreline/io.py. Tiny 2x2 and 4x4 rasters, so the answers can be checked by hand."""
import json

import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin

from shoreline import io


def write_two_band_raster(raster_path):
    """Write a tiny 2 band raster: band 1 = 10, 0, 20, 30 and band 2 = 1, 2, 3, 4.

    Nodata is 0, so the second value of band 1 must become NaN when it is read.
    """
    band_one = np.array([[10, 0], [20, 30]], dtype="uint16")
    band_two = np.array([[1, 2], [3, 4]], dtype="uint16")
    raster_stack = np.array([band_one, band_two])

    with rasterio.open(
        raster_path,
        "w",
        driver="GTiff",
        height=2,
        width=2,
        count=2,
        dtype="uint16",
        crs="EPSG:32749",
        transform=from_origin(439230.0, 9243930.0, 10, 10),
        nodata=0,
    ) as dataset:
        dataset.write(raster_stack)


def test_read_stack_reads_every_band_as_float32(tmp_path):
    raster_path = tmp_path / "two_bands.tif"
    write_two_band_raster(raster_path)

    image_stack, profile = io.read_stack(raster_path)

    assert image_stack.shape == (2, 2, 2)
    assert image_stack.dtype == np.float32
    assert float(image_stack[0, 0, 0]) == 10.0
    assert float(image_stack[0, 1, 1]) == 30.0
    assert profile["count"] == 2


def test_read_stack_turns_nodata_into_nan(tmp_path):
    raster_path = tmp_path / "two_bands.tif"
    write_two_band_raster(raster_path)

    image_stack, profile = io.read_stack(raster_path)

    assert profile["nodata"] == 0
    assert np.isnan(image_stack[0, 0, 1])     # this pixel was DN 0
    assert not np.isnan(image_stack[1, 0, 1])  # band 2 has DN 2 there


def test_read_stack_can_select_one_band(tmp_path):
    raster_path = tmp_path / "two_bands.tif"
    write_two_band_raster(raster_path)

    image_stack, profile = io.read_stack(raster_path, band_numbers=[2])

    assert image_stack.shape == (1, 2, 2)     # one band, still with the band axis
    assert float(image_stack[0, 1, 1]) == 4.0


def test_read_stack_rejects_a_band_that_does_not_exist(tmp_path):
    raster_path = tmp_path / "two_bands.tif"
    write_two_band_raster(raster_path)

    with pytest.raises(ValueError):
        io.read_stack(raster_path, band_numbers=[3])


def test_read_stack_rejects_a_single_number_instead_of_a_list(tmp_path):
    raster_path = tmp_path / "two_bands.tif"
    write_two_band_raster(raster_path)

    with pytest.raises(TypeError):
        io.read_stack(raster_path, band_numbers=2)


def test_read_stack_rejects_a_band_number_that_is_not_an_integer(tmp_path):
    raster_path = tmp_path / "two_bands.tif"
    write_two_band_raster(raster_path)

    with pytest.raises(TypeError):
        io.read_stack(raster_path, band_numbers=[2.5])


def test_read_stack_reports_a_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        io.read_stack(tmp_path / "does_not_exist.tif")


def test_write_geotiff_keeps_crs_transform_and_nan_nodata(tmp_path):
    output_path = tmp_path / "written.tif"
    array = np.array([[[1.0, np.nan], [3.0, 4.0]]], dtype=np.float32)
    profile = {
        "crs": "EPSG:32749",
        "transform": from_origin(439230.0, 9243930.0, 10, 10),
    }

    returned_path = io.write_geotiff(output_path, array, profile)

    assert returned_path == output_path
    with rasterio.open(output_path) as dataset:
        assert dataset.count == 1
        assert dataset.dtypes[0] == "float32"
        assert np.isnan(dataset.nodata)
        assert dataset.crs.to_epsg() == 32749
        assert dataset.transform == profile["transform"]


def test_write_geotiff_accepts_a_2d_array(tmp_path):
    output_path = tmp_path / "one_band.tif"
    array = np.array([[5.0, 6.0], [7.0, 8.0]], dtype=np.float32)
    profile = {
        "crs": "EPSG:32749",
        "transform": from_origin(439230.0, 9243930.0, 10, 10),
    }

    io.write_geotiff(output_path, array, profile)

    with rasterio.open(output_path) as dataset:
        assert dataset.count == 1
        assert dataset.read(1)[1, 0] == 7.0


def test_write_geotiff_rejects_four_dimensions(tmp_path):
    array = np.zeros((2, 2, 2, 2), dtype=np.float32)
    profile = {
        "crs": "EPSG:32749",
        "transform": from_origin(439230.0, 9243930.0, 10, 10),
    }

    with pytest.raises(ValueError):
        io.write_geotiff(tmp_path / "bad.tif", array, profile)


def test_write_geotiff_rejects_a_profile_without_transform(tmp_path):
    array = np.zeros((2, 2), dtype=np.float32)
    profile = {"crs": "EPSG:32749"}

    with pytest.raises(ValueError):
        io.write_geotiff(tmp_path / "bad.tif", array, profile)


def write_aoi_geojson(aoi_path):
    """Write a polygon just inside the right half of a 4x4 raster.

    The raster covers longitude 110.45 to 110.49 and latitude -6.87 to -6.83 with 0.01 deg
    pixels. The polygon stops 0.001 deg (a tenth of a pixel) inside the pixel edges, because
    a polygon exactly on a pixel edge can make rasterio include one extra column.
    """
    aoi_geometry = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {},
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [
                        [
                            [110.471, -6.869],
                            [110.489, -6.869],
                            [110.489, -6.831],
                            [110.471, -6.831],
                            [110.471, -6.869],
                        ]
                    ],
                },
            }
        ],
    }

    with open(aoi_path, "w", encoding="utf-8") as geojson_file:
        json.dump(aoi_geometry, geojson_file)


def test_clip_to_aoi_keeps_only_the_right_half(tmp_path):
    input_path = tmp_path / "full_scene.tif"
    aoi_path = tmp_path / "aoi.geojson"
    output_path = tmp_path / "clipped.tif"
    write_aoi_geojson(aoi_path)

    band_one = np.ones((4, 4), dtype="uint16")
    band_one[:, 2:] = 7                        # the right half is 7
    band_two = np.ones((4, 4), dtype="uint16")
    band_two[:, 2:] = 8
    raster_stack = np.array([band_one, band_two])

    with rasterio.open(
        input_path,
        "w",
        driver="GTiff",
        height=4,
        width=4,
        count=2,
        dtype="uint16",
        crs="EPSG:4326",
        transform=from_origin(110.45, -6.83, 0.01, 0.01),
        nodata=0,
    ) as dataset:
        dataset.write(raster_stack)

    returned_path = io.clip_to_aoi(input_path, aoi_path, output_path)
    clipped_stack, clipped_profile = io.read_stack(returned_path)

    assert clipped_stack.shape == (2, 4, 2)    # 2 bands, 4 rows, only 2 columns
    assert float(clipped_stack[0, 0, 0]) == 7.0
    assert float(clipped_stack[1, 3, 1]) == 8.0
    assert clipped_profile["count"] == 2


def test_clip_to_aoi_reports_a_missing_aoi_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        io.clip_to_aoi(tmp_path / "no_raster.tif", tmp_path / "no_aoi.geojson", tmp_path / "out.tif")


def test_load_scenes_table_adds_decimal_year(tmp_path):
    csv_path = tmp_path / "scenes.csv"
    csv_path.write_text(
        "scene_key,date_utc\n"
        "S2_2016_07_02,2016-07-02\n"
        "S2_2026_07_02,2026-07-02\n",
        encoding="utf-8",
    )

    scene_table = io.load_scenes_table(csv_path)

    assert scene_table["decimal_year"].iloc[0] == pytest.approx(2016.5, abs=0.01)
    assert scene_table["decimal_year"].iloc[1] == pytest.approx(2026.5, abs=0.01)


def test_load_scenes_table_accepts_a_header_only_file(tmp_path):
    csv_path = tmp_path / "scenes.csv"
    csv_path.write_text("scene_key,date_utc\n", encoding="utf-8")

    scene_table = io.load_scenes_table(csv_path)

    assert len(scene_table) == 0
    assert "decimal_year" in scene_table.columns


def test_load_scenes_table_rejects_a_missing_date_column(tmp_path):
    csv_path = tmp_path / "scenes.csv"
    csv_path.write_text("scene_key\nS2_2016_07_02\n", encoding="utf-8")

    with pytest.raises(ValueError):
        io.load_scenes_table(csv_path)


def test_compute_aoi_cloud_pct_counts_only_inside_the_aoi():
    invalid_mask = np.array([[True, False], [False, False]])
    aoi_mask = np.array([[True, True], [True, True]])

    percentage = io.compute_aoi_cloud_pct(invalid_mask, aoi_mask)

    assert percentage == 25.0                  # 1 of 4 pixels


def test_compute_aoi_cloud_pct_ignores_invalid_pixels_outside_the_aoi():
    invalid_mask = np.array([[True, True], [True, True]])
    aoi_mask = np.array([[True, False], [True, False]])

    percentage = io.compute_aoi_cloud_pct(invalid_mask, aoi_mask)

    assert percentage == 100.0                 # both pixels inside the AOI are invalid


def test_compute_aoi_cloud_pct_rejects_an_empty_aoi():
    invalid_mask = np.array([[True, False], [False, False]])
    aoi_mask = np.zeros((2, 2), dtype=bool)

    with pytest.raises(ValueError):
        io.compute_aoi_cloud_pct(invalid_mask, aoi_mask)


def test_compute_aoi_cloud_pct_rejects_masks_with_different_shapes():
    invalid_mask = np.zeros((2, 2), dtype=bool)
    aoi_mask = np.zeros((3, 3), dtype=bool)

    with pytest.raises(ValueError):
        io.compute_aoi_cloud_pct(invalid_mask, aoi_mask)
