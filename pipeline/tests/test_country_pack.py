"""Country-pack validator tests. The example pack is SYNTHETIC (fictional 'Testland')."""

import shutil
from pathlib import Path

import pytest

from pipeline.validation.country_pack import validate_country_pack

EXAMPLE = Path(__file__).resolve().parents[2] / "examples" / "country-pack"


@pytest.fixture
def pack(tmp_path):
    dst = tmp_path / "pack"
    shutil.copytree(EXAMPLE, dst)
    return dst


def _edit(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    assert old in text, old
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def _messages(res):
    return " | ".join(e["message"] for e in res["errors"])


def test_example_valid_for_testing_but_not_publishable():
    res = validate_country_pack(EXAMPLE)
    assert res["valid"], res["errors"]
    assert res["synthetic"] is True
    pub = validate_country_pack(EXAMPLE, publication=True)
    assert not pub["valid"]
    assert "synthetic" in _messages(pub)


def test_missing_file(pack):
    (pack / "sources.yml").unlink()
    res = validate_country_pack(pack)
    assert not res["valid"] and "required file missing" in _messages(res)


def test_personal_data_columns_refused(pack):
    obs = pack / "observations.csv"
    _edit(obs, "release_version\n", "release_version,holding_id\n")
    res = validate_country_pack(pack)
    assert "personal data" in _messages(res)


def test_suppressed_value_must_be_removed(pack):
    _edit(pack / "observations.csv", "maize,,ha,xtl-census-2020,A,census,,,,,suppressed", "maize,2000,ha,xtl-census-2020,A,census,,,,,suppressed")
    res = validate_country_pack(pack)
    assert "suppressed row carries a value" in _messages(res)


def test_differencing_disclosure_detected(pack):
    # Publish West so that South becomes derivable as parent total minus siblings.
    _edit(pack / "observations.csv",
          "XTL-W,ADM1,xtl-adm1-2020,2020-01-01,2020-12-31,2020,crop_area_harvested,maize,,ha,xtl-census-2020,A,census,,,,,suppressed",
          "XTL-W,ADM1,xtl-adm1-2020,2020-01-01,2020-12-31,2020,crop_area_harvested,maize,1500,ha,xtl-census-2020,A,census,,,,,published")
    res = validate_country_pack(pack)
    assert "differencing" in _messages(res)


def test_unknown_geography_unit_and_flag(pack):
    _edit(pack / "observations.csv", "XTL-N,ADM1,xtl-adm1-2020,2022-01-01,2022-12-31,2022,crop_yield,maize,1.8,t/ha,xtl-survey-2022,E",
          "XTL-Q,ADM1,xtl-adm1-2020,2022-01-01,2022-12-31,2022,crop_yield,maize,1.8,kg/ha,xtl-survey-2022,Z")
    msgs = _messages(validate_country_pack(pack))
    assert "not in crosswalk" in msgs and "differs from indicator unit" in msgs and "not in allowed_flags" in msgs


def test_cv_policy_and_confidence_interval(pack):
    _edit(pack / "observations.csv", "1.4,t/ha,xtl-survey-2022,E,survey,0.21,0.99,1.81,0.15", "1.4,t/ha,xtl-survey-2022,E,survey,0.21,1.5,1.81,0.45")
    msgs = _messages(validate_country_pack(pack))
    assert "outside its confidence interval" in msgs and "max_cv_publish" in msgs


def test_duplicate_keys_and_bad_dates(pack):
    obs = pack / "observations.csv"
    lines = obs.read_text(encoding="utf-8").splitlines()
    obs.write_text("\n".join([*lines, lines[1], lines[2].replace("2020-12-31", "2020-13-45")]) + "\n", encoding="utf-8")
    msgs = _messages(validate_country_pack(pack))
    assert "duplicate key" in msgs and "ISO dates" in msgs


def test_invalid_geometry(pack):
    _edit(pack / "boundaries.geojson", "-38\n", "-138\n")
    assert "invalid ring" in _messages(validate_country_pack(pack))


def test_publication_requires_approvals(pack):
    _edit(pack / "country.yml", "synthetic: true", "synthetic: false")
    msgs = _messages(validate_country_pack(pack, publication=True))
    assert "data_owner_approved" in msgs and "synthetic" not in msgs
