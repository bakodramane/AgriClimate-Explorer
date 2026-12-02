"""Zonal statistics for regular latitude/longitude grids (EPSG:4326).

Method (docs/METHODOLOGY.md §10):
  weight(cell) = fraction of the cell inside the polygon  x  spherical area of the cell
  zonal mean   = sum(value * weight over valid cells) / sum(weight over valid cells)
  valid share  = sum(weight over valid cells) / sum(weight over all cells touching the polygon)
The overlap fraction is estimated by rasterising the polygon on an s x s finer grid (default s = 10) and
averaging sub-cell centres; error per cell is at most about 1/s of the cell width along the boundary.
Geometry is used only for weights; statistics never depend on display simplification.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from affine import Affine
from rasterio import features, windows

EARTH_RADIUS_KM = 6371.0088  # mean radius (IUGG)


def row_cell_areas_km2(transform: Affine, row_off: int, height: int) -> np.ndarray:
    """Exact spherical area of one cell per row: R^2 * dlon * (sin(lat_top) - sin(lat_bottom))."""
    dlon = math.radians(abs(transform.a))
    rows = np.arange(row_off, row_off + height)
    lat_top = transform.f + transform.e * rows
    lat_bot = lat_top + transform.e
    return EARTH_RADIUS_KM**2 * dlon * np.abs(np.sin(np.radians(lat_top)) - np.sin(np.radians(lat_bot)))


@dataclass
class ZoneWeights:
    window: windows.Window
    fraction: np.ndarray   # 0..1 overlap per cell
    weight: np.ndarray     # fraction x area (km2)

    @property
    def total_area_km2(self) -> float:
        return float(self.weight.sum())


def zone_weights(geom, transform: Affine, shape: tuple[int, int], subsample: int = 10) -> ZoneWeights:
    """Overlap fractions and area weights for one (multi)polygon on the grid described by transform/shape."""
    minx, miny, maxx, maxy = geom.bounds
    win = windows.from_bounds(minx, miny, maxx, maxy, transform=transform)
    win = win.round_offsets(op="floor").round_lengths(op="ceil")
    row0 = max(int(win.row_off) - 1, 0)
    col0 = max(int(win.col_off) - 1, 0)
    row1 = min(int(win.row_off + win.height) + 1, shape[0])
    col1 = min(int(win.col_off + win.width) + 1, shape[1])
    if row1 <= row0 or col1 <= col0:
        raise ValueError("polygon outside the grid")
    win = windows.Window(col0, row0, col1 - col0, row1 - row0)
    wt = windows.transform(win, transform)
    fine_t = wt @ Affine.scale(1 / subsample)
    h, w = int(win.height), int(win.width)
    fine = features.rasterize([(geom, 1)], out_shape=(h * subsample, w * subsample), transform=fine_t,
                              fill=0, dtype="uint8", all_touched=False)
    frac = fine.reshape(h, subsample, w, subsample).mean(axis=(1, 3))
    area = row_cell_areas_km2(transform, row0, h)[:, None]
    return ZoneWeights(win, frac, frac * area)


def zonal_mean(values: np.ndarray, zw: ZoneWeights, invalid: np.ndarray) -> tuple[float | None, float]:
    """Area-weighted mean over valid cells and the valid share of the zone's weighted area."""
    total = zw.weight.sum()
    if total <= 0:
        return None, 0.0
    ok = ~invalid & (zw.weight > 0)
    wsum = zw.weight[ok].sum()
    share = float(wsum / total)
    if wsum <= 0:
        return None, share
    return float((values[ok] * zw.weight[ok]).sum() / wsum), share


def centroid_mean(values: np.ndarray, geom, transform: Affine, invalid: np.ndarray) -> float | None:
    """Independent cross-check: unweighted mean of valid cells whose centre lies in the polygon."""
    import shapely

    h, w = values.shape
    cols, rows = np.meshgrid(np.arange(w), np.arange(h))
    xs = transform.c + transform.a * (cols + 0.5)
    ys = transform.f + transform.e * (rows + 0.5)
    inside = shapely.contains_xy(geom, xs, ys) & ~invalid
    if not inside.any():
        return None
    return float(values[inside].mean())
