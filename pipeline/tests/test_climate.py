"""End-to-end test of the CHIRPS pilot aggregation on a tiny SYNTHETIC raster grid with known answers."""

import copy
import json

import numpy as np
import pytest

rasterio = pytest.importorskip("rasterio")
pq = pytest.importorskip("pyarrow.parquet")

from pipeline.adapters.chirps import chirps_config, parse_index, sha256_of_manifest  # noqa: E402
from pipeline.climate import ClimateError, run_chirps_pilot  # noqa: E402
from pipeline.net import sha256_file  # noqa: E402

W, H, RES, WEST, NORTH = 20, 20, 1.0, 0.0, 20.0
YEARS = (1991, 2021)


def _cfg():
    cfg = copy.deepcopy(chirps_config())
    cfg["grid"] = {"width": W, "height": H, "west": WEST, "north": NORTH, "resolution": RES,
                   "nodata_values": [-9999.0], "units": "mm per month"}
    cfg["years"] = list(YEARS)
    cfg["pilot"] = {"id": "test", "title": {"en": "t", "fr": "t"}, "countries": ["854", "686"]}
    return cfg


def _write(path, arr):
    profile = {"driver": "GTiff", "dtype": "float32", "width": W, "height": H, "count": 1, "crs": "EPSG:4326",
               "transform": rasterio.Affine(RES, 0, WEST, 0, -RES, NORTH)}
    with rasterio.open(path, "w", **profile) as ds:
        ds.write(arr.astype("float32"), 1)


@pytest.fixture
def workspace(tmp_path):
    cfg = _cfg()
    raw = tmp_path / "raw"
    src = raw / "chirps" / "v3.0" / "monthly" / "africa"
    src.mkdir(parents=True)
    files = {}
    for y in range(YEARS[0], YEARS[1] + 1):
        for m in range(1, 13):
            arr = np.full((H, W), 10.0)
            arr[:, 15:] = -9999.0                       # "ocean" outside both countries
            if y == 2021:
                arr[arr >= 0] = 15.0                     # wetter final year
            if y == 2000 and m == 7:
                arr[0:10, 0:10] = -9999.0                # country A (north-west) missing one month
            name = f"chirps-v3.0.{y}.{m:02d}.tif"
            _write(src / name, arr)
            files[name] = {"sha256": sha256_file(src / name), "bytes": 1, "year": y, "month": m,
                           "retrieved_at_utc": "2026-01-01T00:00:00Z"}
    (src / "source.json").write_text(json.dumps({"combined_sha256": sha256_of_manifest(files), "files": files}))
    # Two square "countries": A = 0..10 E, 10..20 N (M49 854), B = 0..10 E, 0..10 N (M49 686). SYNTHETIC.
    feats = [
        {"type": "Feature", "properties": {"ISO_N3": "854", "NAME": "A"},
         "geometry": {"type": "Polygon", "coordinates": [[[0, 10], [10, 10], [10, 20], [0, 20], [0, 10]]]}},
        {"type": "Feature", "properties": {"ISO_N3": "686", "NAME": "B"},
         "geometry": {"type": "Polygon", "coordinates": [[[0, 0], [10, 0], [10, 10], [0, 10], [0, 0]]]}},
    ]
    ne = raw / "naturalearth" / "ne_50m_admin_0_countries.geojson"
    ne.parent.mkdir(parents=True)
    ne.write_text(json.dumps({"type": "FeatureCollection", "features": feats}))
    cfg["analysis_boundaries"] = {**cfg["analysis_boundaries"], "sha256": sha256_file(ne)}
    return cfg, raw, tmp_path / "out"


def _facts(out):
    rows = pq.read_table(out / "facts.parquet").to_pylist()
    return {(r["geo_id"], r["indicator_id"], r["year"]): r["value"] for r in rows}


def test_totals_baseline_anomalies_and_missing_months(workspace):
    cfg, raw, out_root = workspace
    out = run_chirps_pilot(raw_dir=raw, out_root=out_root, check_years=(1995,), fetch_checks=False, cfg=cfg)
    f = _facts(out)
    assert f[("686", "precip_annual_total", 1995)] == pytest.approx(120.0)
    assert f[("686", "precip_jjas_total", 1995)] == pytest.approx(40.0)
    # A missing July 2000 makes both 2000 totals unavailable for A (never filled), but not for B.
    assert f[("854", "precip_annual_total", 2000)] is None
    assert f[("854", "precip_jjas_total", 2000)] is None
    assert f[("686", "precip_annual_total", 2000)] == pytest.approx(120.0)
    # Baseline 1991–2020: A has 29 valid years (>= 27) so anomalies exist; 2021 is +50 %.
    assert f[("854", "precip_annual_anomaly_pct", 2021)] == pytest.approx(50.0)
    assert f[("686", "precip_jjas_anomaly_pct", 2021)] == pytest.approx(50.0)
    # Constant baseline -> sd = 0 -> no z-score (never divide by zero).
    assert f[("686", "precip_jjas_zscore", 2021)] is None
    rep = json.loads((out / "report.json").read_text())
    assert rep["qa"]["baselines"]["854"]["annual"]["valid_years"] == 29
    assert rep["qa"]["country_months_rejected_low_coverage"] == 1
    assert rep["qa"]["centroid_check"]["max_rel_diff"] == pytest.approx(0.0, abs=1e-9)


def test_insufficient_baseline_years_gives_no_anomaly(workspace):
    cfg, raw, out_root = workspace
    cfg["method"] = {**cfg["method"], "baseline": {**cfg["method"]["baseline"], "min_valid_years": 30}}
    out = run_chirps_pilot(raw_dir=raw, out_root=out_root, check_years=(1995,), fetch_checks=False, cfg=cfg)
    f = _facts(out)
    assert f[("854", "precip_annual_anomaly_pct", 2021)] is None   # only 29 valid years
    assert f[("686", "precip_annual_anomaly_pct", 2021)] == pytest.approx(50.0)


def test_grid_mismatch_and_checksum_are_refused(workspace):
    cfg, raw, out_root = workspace
    bad = copy.deepcopy(cfg)
    bad["grid"]["west"] = -20.0
    with pytest.raises(ClimateError):
        run_chirps_pilot(raw_dir=raw, out_root=out_root, fetch_checks=False, cfg=bad)
    src = raw / "chirps" / "v3.0" / "monthly" / "africa" / "chirps-v3.0.1999.03.tif"
    _write(src, np.full((H, W), 99.0))
    with pytest.raises(ClimateError, match="checksum"):
        run_chirps_pilot(raw_dir=raw, out_root=out_root, fetch_checks=False, cfg=cfg)


def test_index_parsing_is_strict():
    page = ('<a href="chirps-v3.0.1981.01.tif">x</a><a href="../evil.tif">y</a>'
            '<a href="chirps-v3.0.1981.02.tif.gz">z</a><a href="/products/chirps-v3.0.1981.03.tif">w</a>')
    names = [f["file"] for f in parse_index(page, chirps_config()["file_pattern"])]
    assert names == ["chirps-v3.0.1981.01.tif", "chirps-v3.0.1981.03.tif"]
