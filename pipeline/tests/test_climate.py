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
            base = 60.0 if m in (6, 7, 8, 9) else 2.0    # Sahel-like regime: June–September dominant
            arr = np.full((H, W), base)
            arr[15:, :] *= 2.0                           # southern rows of country B twice as wet
            arr[:, 15:] = -9999.0                       # "ocean" outside both countries
            if y == 2021:
                arr[arr >= 0] *= 1.5                     # wetter final year
            if y == 2000 and m == 7:
                arr[0:10, 0:10] = -9999.0                # country A (north-west) missing one month
            name = f"chirps-v3.0.{y}.{m:02d}.tif"
            _write(src / name, arr)
            files[name] = {"sha256": sha256_file(src / name), "bytes": 1, "year": y, "month": m,
                           "retrieved_at_utc": "2026-01-01T00:00:00Z"}
    (src / "source.json").write_text(json.dumps({"combined_sha256": sha256_of_manifest(files), "files": files}))
    # Two square "countries": A = 0..10 E, 10..20 N (M49 854), B = 0..10 E, 0..10 N (M49 686). SYNTHETIC.
    feats = [
        {"type": "Feature", "properties": {"ISO_N3": "854", "NAME": "A", "ISO_A2": "AA", "REGION_UN": "Africa"},
         "geometry": {"type": "Polygon", "coordinates": [[[0, 10], [10, 10], [10, 20], [0, 20], [0, 10]]]}},
        {"type": "Feature", "properties": {"ISO_N3": "686", "NAME": "B", "ISO_A2": "BB", "REGION_UN": "Africa"},
         "geometry": {"type": "Polygon", "coordinates": [[[0, 0], [10, 0], [10, 10], [0, 10], [0, 0]]]}},
    ]
    ne = raw / "naturalearth" / "ne_50m_admin_0_countries.geojson"
    ne.parent.mkdir(parents=True)
    ne.write_text(json.dumps({"type": "FeatureCollection", "features": feats}))
    cfg["analysis_boundaries"] = {**cfg["analysis_boundaries"], "sha256": sha256_file(ne)}
    return cfg, raw, tmp_path / "out"


def _facts(out):
    rows = pq.read_table(out / "facts.parquet").to_pylist()
    return {(r["geo_id"], r["indicator_id"], r["year"]): r["value"] for r in rows if r["item_id"] == "total"}


def _run(cfg, raw, out_root, **kw):
    return run_chirps_pilot(raw_dir=raw, out_root=out_root, check_years=(1995,), fetch_checks=False, cfg=cfg,
                            crop_grids=kw.get("crop_grids"), calendars=kw.get("calendars"))


def test_totals_baseline_anomalies_and_missing_months(workspace):
    cfg, raw, out_root = workspace
    out = _run(cfg, raw, out_root)
    f = _facts(out)
    # Country A (10–20 N) lies wholly in the 1x field: annual 4 x 60 + 8 x 2 = 256 mm, June–September 240 mm.
    assert f[("854", "precip_annual_total", 1995)] == pytest.approx(256.0)
    assert f[("854", "precip_jjas_total", 1995)] == pytest.approx(240.0)
    # A missing July 2000 makes both 2000 totals unavailable for A (never filled), but not for B.
    assert f[("854", "precip_annual_total", 2000)] is None
    assert f[("854", "precip_jjas_total", 2000)] is None
    assert f[("686", "precip_annual_total", 2000)] is not None
    # Baseline 1991–2020: A has 29 valid years (>= 27) so anomalies exist; 2021 is +50 %.
    assert f[("854", "precip_annual_anomaly_pct", 2021)] == pytest.approx(50.0)
    assert f[("686", "precip_jjas_anomaly_pct", 2021)] == pytest.approx(50.0)
    # Constant baseline -> sd = 0 -> no z-score and no SPI (gamma fit rejected for zero dispersion).
    assert f[("686", "precip_jjas_zscore", 2021)] is None
    assert f[("686", "precip_annual_spi", 2021)] is None
    rep = json.loads((out / "report.json").read_text())
    assert rep["qa"]["baselines"]["854"]["annual"]["valid_years"] == 29
    assert rep["qa"]["country_months_rejected_low_coverage"] == 1
    assert rep["qa"]["jjas_regimes"]["686"]["jjas_published"] is True
    assert "zero dispersion" in rep["qa"]["spi_fits_rejected"]["686/annual/total"]
    rows = {r["geo_id"]: r for r in rep["qa"]["centroid_check"]["rows"]}
    assert rows["854"]["rel_diff"] == pytest.approx(0.0, abs=1e-9)        # uniform field: identical
    assert 0 < rows["686"]["rel_diff"] < 0.01                            # latitude weighting differs slightly


def test_jjas_only_where_june_september_dominates(workspace):
    cfg, raw, out_root = workspace
    cfg["method"] = {**cfg["method"], "jjas_min_share": 0.99}   # 240/256 = 0.94 < 0.99
    f = _facts(_run(cfg, raw, out_root))
    assert not any(k[1].startswith("precip_jjas") for k in f)
    assert f[("854", "precip_annual_total", 1995)] == pytest.approx(256.0)


def test_crop_weighted_season_from_calendar(workspace, tmp_path):
    cfg, raw, out_root = workspace
    # SYNTHETIC crop grid: sorghum only in the southern half of country B (rows 15-19), 100 ha per cell.
    ha = np.full((H, W), -1.0)
    ha[15:20, 0:10] = 100.0
    grid = tmp_path / "sorghum.tif"
    _write(grid, ha)
    cal = {"BB": [{"crop": {"id": "0325", "name": "Sorghum"}, "aez": {"id": "1", "name": "z"},
                   "sessions": [{"early_sowing": {"month": "6"}, "late_harvest": {"month": "9"}, "all_year": "no"}]}]}
    out = _run(cfg, raw, out_root, crop_grids={"sorghum": str(grid)}, calendars=cal)
    rows = pq.read_table(out / "facts.parquet").to_pylist()
    f = {(r["geo_id"], r["indicator_id"], r["item_id"], r["year"]): r for r in rows}
    r = f[("686", "precip_crop_season_total", "sorghum", 1995)]
    # Crop-weighted = southern (2x) rows only: 4 x 120 = 480 mm, above the whole-land June–September mean.
    assert r["value"] == pytest.approx(480.0)
    assert r["period_start"] == "1995-06-01" and r["period_end"] == "1995-09-30"
    land = _facts(out)[("686", "precip_jjas_total", 1995)]
    assert 240.0 < land < 480.0
    assert f[("686", "precip_crop_season_anomaly_pct", "sorghum", 2021)]["value"] == pytest.approx(50.0)
    rep = json.loads((out / "report.json").read_text())
    assert rep["qa"]["crop_seasons"]["686/sorghum"]["status"] == "used"
    assert rep["qa"]["crop_seasons"]["854/sorghum"]["status"] == "no_crop"   # no sorghum area in A


def test_insufficient_baseline_years_gives_no_anomaly(workspace):
    cfg, raw, out_root = workspace
    cfg["method"] = {**cfg["method"], "baseline": {**cfg["method"]["baseline"], "min_valid_years": 30}}
    f = _facts(_run(cfg, raw, out_root))
    assert f[("854", "precip_annual_anomaly_pct", 2021)] is None   # only 29 valid years
    assert f[("686", "precip_annual_anomaly_pct", 2021)] == pytest.approx(50.0)


def test_grid_mismatch_and_checksum_are_refused(workspace):
    cfg, raw, out_root = workspace
    bad = copy.deepcopy(cfg)
    bad["grid"]["west"] = -20.0
    with pytest.raises(ClimateError):
        _run(bad, raw, out_root)
    src = raw / "chirps" / "v3.0" / "monthly" / "africa" / "chirps-v3.0.1999.03.tif"
    _write(src, np.full((H, W), 99.0))
    with pytest.raises(ClimateError, match="checksum"):
        _run(cfg, raw, out_root)


def test_index_parsing_is_strict():
    page = ('<a href="chirps-v3.0.1981.01.tif">x</a><a href="../evil.tif">y</a>'
            '<a href="chirps-v3.0.1981.02.tif.gz">z</a><a href="/products/chirps-v3.0.1981.03.tif">w</a>')
    names = [f["file"] for f in parse_index(page, chirps_config()["file_pattern"])]
    assert names == ["chirps-v3.0.1981.01.tif", "chirps-v3.0.1981.03.tif"]
