"""Unit tests for shoreline.change."""
import numpy as np
from shapely.geometry import LineString

from shoreline import change


def test_make_transects_and_intersect():
    baseline = LineString([(0.0, 0.0), (1000.0, 0.0)])
    transects = change.make_transects(baseline, spacing_m=50.0, length_m=2000.0, seaward_side="left")
    assert len(transects) == 21
    # Check first transect points towards +y
    first_coords = list(transects[0].coords)
    assert abs(first_coords[1][0] - 0.0) < 1e-9
    assert abs(first_coords[1][1] - 2000.0) < 1e-9

    shoreline = LineString([(0.0, 750.0), (1000.0, 750.0)])
    distances_m, has_multi = change.intersect_transects(transects, shoreline, which_crossing="seaward")
    assert np.allclose(distances_m, 750.0)
    assert not has_multi.any()


def test_change_metrics_known_retreat():
    years = [2016.0, 2020.0, 2024.0, 2026.0]
    dists = np.zeros((4, 3), dtype=np.float64)
    for row_idx, yr in enumerate(years):
        dists[row_idx, :] = 1000.0 - 10.0 * (yr - 2016.0)

    table = change.change_metrics(dists, years)
    assert abs(float(table.loc[0, "nsm_m"]) - (-100.0)) < 1e-6
    assert abs(float(table.loc[0, "epr_m_per_year"]) - (-10.0)) < 1e-6
    assert abs(float(table.loc[0, "lrr_m_per_year"]) - (-10.0)) < 1e-6
    assert abs(float(table.loc[0, "r_squared"]) - 1.0) < 1e-6


def test_area_change_and_hausdorff():
    land_before = np.zeros((10, 10), dtype=bool)
    land_before[:, :6] = True
    sea_before = ~land_before

    land_after = np.zeros((10, 10), dtype=bool)
    land_after[:, :4] = True
    sea_after = ~land_after

    valid = np.ones((10, 10), dtype=bool)
    res = change.area_change(land_before, sea_before, land_after, sea_after, valid, pixel_size_m=10.0)
    # 20 pixels lost * 0.01 ha = 0.20 ha
    assert abs(res["loss_ha"] - 0.20) < 1e-9
    assert abs(res["gain_ha"] - 0.0) < 1e-9
    assert abs(res["net_ha"] - (-0.20)) < 1e-9

    pts1 = np.array([[0.0, 0.0], [100.0, 0.0]])
    pts2 = np.array([[0.0, 50.0], [100.0, 50.0]])
    assert abs(change.hausdorff(pts1, pts2) - 50.0) < 1e-9
