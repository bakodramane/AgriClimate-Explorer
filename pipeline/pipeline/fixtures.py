"""Deterministic SYNTHETIC FAOSTAT-shaped sources for offline tests and CI.

Every value produced here is invented. Files are written with ``"synthetic": true`` in their
provenance record, the build refuses them under the production profile, validation flags them as
critical in production mode and publication refuses them. They exist only to exercise code paths
(including edge cases: zero denominators, missing flags, forecasts, aggregates, historical areas).
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import zipfile
from pathlib import Path

from .config import faostat_config, registry

# (area_code, m49, name) — real code structure, invented values.
AREAS = [
    ("233", "'854", "Burkina Faso"),
    ("68", "'250", "France"),
    ("195", "'686", "Senegal"),
    ("228", "'810", "USSR"),          # historical entity
    ("5000", "'001", "World"),        # aggregate
]
YEARS = [2020, 2021, 2022]

FLAGS = {
    "QCL": [("A", "Official figure"), ("E", "Estimated value"), ("I", "Value imputed by a receiving agency"),
            ("M", "Missing value; data cannot exist"), ("X", "Figure from external organization")],
    "default": [("A", "Official value"), ("E", "Estimated value"), ("F", "Forecast value"),
                ("I", "Value imputed by a receiving agency"), ("L", "Missing value; data exist but were not collected"),
                ("M", "Missing value; data cannot exist"), ("O", "Missing value"), ("Q", "Missing value; suppressed"),
                ("U", "Low reliability"), ("X", "Value from external organization")],
}


def _value(*parts: object) -> float:
    h = int(hashlib.sha256("|".join(map(str, parts)).encode()).hexdigest()[:8], 16)
    return round(10 + (h % 100000) / 10, 1)


def _domain_rows(domain: str) -> tuple[list[str], list[list[str]]]:
    reg = registry()
    crops = reg["crops"]
    header = ["Area Code", "Area Code (M49)", "Area"]
    if domain == "ET":
        header += ["Months Code", "Months"]
    else:
        header += ["Item Code", "Item"]
    header += ["Element Code", "Element", "Year Code", "Year"]
    if domain == "GT":
        header += ["Source Code", "Source"]
    header += ["Unit", "Value", "Flag"]
    rows: list[list[str]] = []
    for ind in reg["indicators"]:
        src = ind.get("source")
        if not src or src["domain"] != domain:
            continue
        items = ([(c["faostat_item_code"], c["source_name"]) for c in crops[:2]]
                 if ind["item_dimension"] == "crop" else [(src.get("item_code") or src.get("months_code"), ind["id"])])
        for area_code, m49, name in AREAS:
            for item_code, item_name in items:
                for year in YEARS:
                    val = _value(domain, area_code, item_code, src["element_code"], year)
                    flag = "E" if year == 2021 else "A"
                    if ind["id"] == "temperature_change":
                        val = round((val % 40) / 10 - 1.5, 3)
                    # Edge cases: zero area harvested, and a missing value with flag M.
                    if ind["id"] == "crop_area_harvested" and area_code == "195" and year == 2022:
                        val = 0.0
                    if ind["id"] == "crop_production" and area_code == "68" and year == 2020:
                        row_val, flag = "", "M"
                    else:
                        row_val = f"{val:.6f}"
                    row = [area_code, m49, name]
                    row += [item_code, "Meteorological year" if domain == "ET" else item_name]
                    row += [src["element_code"], ind["id"], str(year), str(year)]
                    if domain == "GT":
                        row += [src.get("source_code", "3050"), "FAO TIER 1"]
                    row += [src["raw_unit"], row_val, flag]
                    rows.append(row)
                if domain == "GT":
                    rows.append([area_code, m49, name, items[0][0], items[0][1], src["element_code"], ind["id"],
                                 "2050", "2050", src.get("source_code", "3050"), "FAO TIER 1", src["raw_unit"],
                                 "999.000000", "F"])
    return header, rows


def write_fixture_sources(out: Path) -> Path:
    cfg = faostat_config()
    for domain, dcfg in cfg["domains"].items():
        header, rows = _domain_rows(domain)
        buf = io.StringIO()
        w = csv.writer(buf, quoting=csv.QUOTE_ALL, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)
        fbuf = io.StringIO()
        fw = csv.writer(fbuf, lineterminator="\n")
        fw.writerow(["Flag", "Description"])
        fw.writerows(FLAGS.get(domain, FLAGS["default"]))
        ddir = out / "faostat" / domain
        ddir.mkdir(parents=True, exist_ok=True)
        zpath = ddir / dcfg["expected_file"]
        with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as zf:
            info = zipfile.ZipInfo(dcfg["data_csv"], date_time=(2026, 1, 1, 0, 0, 0))
            zf.writestr(info, buf.getvalue())
            info = zipfile.ZipInfo(dcfg["flags_csv"], date_time=(2026, 1, 1, 0, 0, 0))
            zf.writestr(info, fbuf.getvalue())
        sha = hashlib.sha256(zpath.read_bytes()).hexdigest()
        (ddir / "source.json").write_text(json.dumps({
            "source_id": "faostat", "domain": domain, "dataset_name": f"SYNTHETIC FIXTURE {domain}",
            "url": f"https://bulks-faostat.fao.org/production/{dcfg['expected_file']}",
            "catalogue_date_update": "2026-01-01T00:00:00", "mode": "fixture", "synthetic": True,
            "retrieved_at_utc": "2026-01-01T00:00:00Z", "sha256": sha, "bytes": zpath.stat().st_size,
            "file": dcfg["expected_file"],
        }, indent=2))
    return out
