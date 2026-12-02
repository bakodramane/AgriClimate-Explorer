"""Analytic toy-grid tests for zonal statistics (expected values derived by hand)."""

import math

import numpy as np
import pytest

pytest.importorskip("rasterio")
from affine import Affine  # noqa: E402
from shapely.geometry import MultiPolygon, box  # noqa: E402

from pipeline.transforms.zonal import (  # noqa: E402
    EARTH_RADIUS_KM,
    centroid_mean,
    row_cell_areas_km2,
    zonal_mean,
    zone_weights,
)

# 1-degree global grid: origin (-180, 90), 360 x 180 cells
T1 = Affine(1.0, 0, -180.0, 0, -1.0, 90.0)
SHAPE1 = (180, 360)


def test_sphere_area_sums_to_4_pi_r2():
    rows = row_cell_areas_km2(T1, 0, 180)
    assert rows.sum() * 360 == pytest.approx(4 * math.pi * EARTH_RADIUS_KM**2, rel=1e-9)


def test_equatorial_cell_area():
    a = row_cell_areas_km2(T1, 89, 1)[0]  # 0..1 N
    assert a == pytest.approx(EARTH_RADIUS_KM**2 * math.radians(1) * math.sin(math.radians(1)), rel=1e-12)


def test_whole_cell_and_half_cell_fractions():
    zw = zone_weights(box(10, 0, 11, 1), T1, SHAPE1, subsample=10)
    assert zw.fraction.sum() == pytest.approx(1.0)
    assert zw.fraction.max() == pytest.approx(1.0)
    half = zone_weights(box(10, 0, 10.5, 1), T1, SHAPE1, subsample=10)
    assert half.fraction.sum() == pytest.approx(0.5)


def test_uniform_field_gives_constant_and_full_share():
    zw = zone_weights(box(-5.3, 10.2, 7.7, 20.9), T1, SHAPE1)
    vals = np.full(zw.weight.shape, 42.0)
    mean, share = zonal_mean(vals, zw, np.zeros_like(vals, dtype=bool))
    assert mean == pytest.approx(42.0)
    assert share == pytest.approx(1.0)


def test_area_weighting_across_latitudes():
    poly = MultiPolygon([box(0, 0, 1, 1), box(0, 60, 1, 61)])
    zw = zone_weights(poly, T1, SHAPE1)
    rows = np.arange(int(zw.window.row_off), int(zw.window.row_off + zw.window.height))
    lat_top = 90 - rows
    vals = np.where((lat_top == 61)[:, None], 1.0, 0.0) * np.ones(zw.weight.shape)
    mean, _ = zonal_mean(vals, zw, np.zeros_like(vals, dtype=bool))
    a_eq = math.sin(math.radians(1)) - math.sin(0)
    a_60 = math.sin(math.radians(61)) - math.sin(math.radians(60))
    assert mean == pytest.approx(a_60 / (a_eq + a_60), rel=1e-9)
    assert mean != pytest.approx(0.5)  # an unweighted mean would be wrong


def test_nodata_reduces_valid_share_and_is_excluded():
    zw = zone_weights(box(0, 0, 2, 1), T1, SHAPE1)
    vals = np.zeros(zw.weight.shape)
    invalid = np.zeros_like(vals, dtype=bool)
    rows, cols = np.nonzero(zw.fraction > 0)
    vals[rows[0], cols[0]] = 10.0
    vals[rows[1], cols[1]] = -9999.0
    invalid[rows[1], cols[1]] = True
    mean, share = zonal_mean(vals, zw, invalid)
    assert mean == pytest.approx(10.0)
    assert share == pytest.approx(0.5)


def test_centroid_reference_method():
    zw = zone_weights(box(0, 0, 2, 1), T1, SHAPE1)
    vals = np.ones(zw.weight.shape) * 3.0
    from rasterio import windows

    assert centroid_mean(vals, box(0, 0, 2, 1), windows.transform(zw.window, T1), np.zeros_like(vals, dtype=bool)) == 3.0


def test_polygon_outside_grid_rejected():
    with pytest.raises(ValueError):
        zone_weights(box(10, 0, 11, 1), Affine(1, 0, 100, 0, -1, 10), (5, 5))
