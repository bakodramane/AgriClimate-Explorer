"""End-to-end offline test of fetch(local) -> build -> release -> validate -> publish using SYNTHETIC data."""

import json

import httpx
import pytest

from pipeline import build as build_mod
from pipeline.adapters import faostat
from pipeline.fixtures import write_fixture_sources
from pipeline.publish import PublishError, publish
from pipeline.release import make_release
from pipeline.validation.checks import validate_release


@pytest.fixture(scope="module")
def fixture_release(tmp_path_factory):
    root = tmp_path_factory.mktemp("fx")
    raw = write_fixture_sources(root / "raw")
    out = build_mod.build(raw, profile="fixture", out_root=root / "processed", interim_root=root / "interim")
    rel = make_release(out, out_root=root / "releases")
    return {"root": root, "raw": raw, "build": out, "release": rel}


def _chunk(rel, ind, item):
    return json.loads((rel / "obs" / ind / f"{item}.json").read_text())


def test_production_profile_refuses_synthetic(fixture_release, tmp_path):
    with pytest.raises(build_mod.BuildError):
        build_mod.build(fixture_release["raw"], profile="global-mvp", out_root=tmp_path / "p",
                        interim_root=tmp_path / "i")


def test_build_report_and_flags(fixture_release):
    report = json.loads((fixture_release["build"] / "build_report.json").read_text())
    assert report["synthetic"] is True
    assert report["critical"] == []
    assert report["indicators"]["emissions_farm_gate"]["excluded_forecast_rows"] > 0
    assert report["indicators"]["crop_yield"]["raw_units"] == ["kg/ha"]


def test_units_and_yield_conversion(fixture_release):
    rel = fixture_release["release"]
    y = _chunk(rel, "crop_yield", "maize")
    assert y["unit"] == "t/ha"
    v = y["series"]["854"]["v"][0]
    assert v is not None and v < 200  # kg/ha converted to t/ha


def test_zero_denominator_gives_null_not_zero(fixture_release):
    rel = fixture_release["release"]
    rec = _chunk(rel, "crop_yield_recomputed", "maize")
    assert rec["series"]["686"]["v"][2] is None
    area = _chunk(rel, "crop_area_harvested", "maize")
    assert area["series"]["686"]["v"][2] == 0  # valid zero is kept as zero


def test_missing_kept_with_flag(fixture_release):
    prod = _chunk(fixture_release["release"], "crop_production", "maize")
    s = prod["series"]["250"]
    assert s["v"][0] is None and s["s"][0] == "-" and s["f"][0] == "M"


def test_aggregates_and_historical_separated(fixture_release):
    prod = _chunk(fixture_release["release"], "crop_production", "maize")
    assert "001" in prod["refs"] and "001" not in prod["series"]
    geos = json.loads((fixture_release["release"] / "geographies.json").read_text())["geographies"]
    kinds = {g["geo_id"]: g["kind"] for g in geos}
    assert kinds["810"] == "historical" and kinds["001"] == "aggregate"


def test_forecasts_excluded(fixture_release):
    em = _chunk(fixture_release["release"], "emissions_farm_gate", "total")
    assert em["last_year"] == 2022


def test_validation_fixture_mode_and_production_gate(fixture_release):
    rel = fixture_release["release"]
    res = validate_release(rel, production=False, raw_dir=fixture_release["raw"])
    assert res["passed"], res["summary"]
    assert res["reconciliation"] and all(r["passed"] for r in res["reconciliation"])
    res_prod = validate_release(rel, production=True, raw_dir=fixture_release["raw"])
    assert not res_prod["passed"]
    assert any(c["check"] == "synthetic_in_production" for c in res_prod["checks"])


def test_publish_refuses_synthetic(fixture_release, tmp_path):
    rel = fixture_release["release"]
    validate_release(rel, production=False, raw_dir=fixture_release["raw"])
    with pytest.raises(PublishError):
        publish(rel, target_root=tmp_path)


def test_hash_tamper_detected(fixture_release, tmp_path):
    import shutil

    rel = tmp_path / "copy"
    shutil.copytree(fixture_release["release"], rel)
    p = rel / "obs" / "crop_yield" / "maize.json"
    p.write_text(p.read_text().replace('"t/ha"', '"kg/ha"'))
    res = validate_release(rel, production=False, raw_dir=fixture_release["raw"])
    assert any(c["check"] == "hash_mismatch" for c in res["checks"])


def test_local_import_mode(fixture_release, tmp_path):
    res = faostat.import_local(["QCL"], fixture_release["raw"], raw_dir=tmp_path)
    assert res[0]["mode"] == "local"
    assert (tmp_path / "faostat" / "QCL" / "source.json").exists()
    with pytest.raises(faostat.SourceAccessError):
        faostat.import_local(["QCL"], tmp_path / "nowhere", raw_dir=tmp_path / "x")


def _catalogue(file="Production_Crops_Livestock_E_All_Data_(Normalized).zip"):
    return json.dumps({"Datasets": {"Dataset": [{
        "DatasetCode": "QCL", "DatasetName": "Production: Crops and livestock products",
        "FileLocation": f"https://bulks-faostat.fao.org/production/{file}", "DateUpdate": "2025-12-31T00:00:00",
        "FileSize": "1KB", "FileRows": 1}]}}).encode()


def test_bulk_fetch_with_mock_transport(fixture_release, tmp_path, monkeypatch):
    payload = (fixture_release["raw"] / "faostat" / "QCL" /
               "Production_Crops_Livestock_E_All_Data_(Normalized).zip").read_bytes()
    calls = {"n": 0}

    def handler(request):
        calls["n"] += 1
        if calls["n"] == 1:
            return httpx.Response(503)  # transient failure -> retried
        return httpx.Response(200, content=payload)

    real_client = httpx.Client

    def fake_client(*a, **k):
        k.pop("transport", None)
        return real_client(transport=httpx.MockTransport(handler), **k)

    monkeypatch.setattr("pipeline.net.httpx.Client", fake_client)
    monkeypatch.setattr("pipeline.net.time.sleep", lambda s: None)
    res = faostat.fetch_bulk(["QCL"], raw_dir=tmp_path, catalogue_bytes=_catalogue())
    assert res[0]["sha256"] and calls["n"] == 2
    res2 = faostat.fetch_bulk(["QCL"], raw_dir=tmp_path, catalogue_bytes=_catalogue())
    assert res2[0].get("skipped") is True  # deterministic refresh: unchanged source not re-downloaded
    with pytest.raises(faostat.SourceAccessError):
        faostat.fetch_bulk(["QCL"], raw_dir=tmp_path, catalogue_bytes=_catalogue("Renamed.zip"))


def test_host_allow_list_and_api_mode():
    from pipeline.net import DownloadError, fetch_bytes

    with pytest.raises(DownloadError):
        fetch_bytes("https://example.org/x.zip", allowed_hosts=["bulks-faostat.fao.org"])
    with pytest.raises(DownloadError):
        fetch_bytes("http://bulks-faostat.fao.org/x.zip", allowed_hosts=["bulks-faostat.fao.org"])
    with pytest.raises(faostat.SourceAccessError):
        faostat.fetch_api()


def test_bounded_build_gets_distinct_id_and_cannot_be_published(fixture_release, tmp_path):
    raw = fixture_release["raw"]
    out = build_mod.build(raw, profile="fixture", crop_ids=["maize"], year_from=2021,
                          out_root=fixture_release["root"] / "processed", interim_root=tmp_path / "i")
    assert out.name != fixture_release["build"].name
    rel = make_release(out, out_root=tmp_path / "rel")
    assert rel.name.startswith("fixture-")  # synthetic prefix wins; bounded recorded in manifest
    manifest = json.loads((rel / "manifest.json").read_text())
    assert manifest["bounded"]["crops"] == ["maize"]
    validate_release(rel, production=False, raw_dir=raw)
    with pytest.raises(PublishError):
        publish(rel, target_root=tmp_path / "pub")
