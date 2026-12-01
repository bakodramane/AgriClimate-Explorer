"""Offline validator for country data packs (ADM0/ADM1/ADM2 aggregate statistics).

A pack is a directory containing:
    country.yml                 identity, levels, disclosure policy, publication approval
    indicators.yml              indicators used by the pack (id, unit, kind, valid range)
    sources.yml                 sources with licence and publisher
    geography_crosswalk.csv     geo_id, geo_level, boundary_version, parent_geo_id, name, valid_from, valid_to
    boundaries.geojson          polygons whose properties.geo_id / boundary_version match the crosswalk
    observations.csv            long-format aggregate observations (columns below)
    i18n/<lang>.yml             optional translations

The validator never uploads anything; it reads local files and returns an actionable report.
Publication mode adds gates: no synthetic packs, licence and disclosure approval recorded.
"""

from __future__ import annotations

import csv
import json
import math
from collections import defaultdict
from datetime import date
from pathlib import Path
from typing import Any

import yaml

REQUIRED_COLUMNS = [
    "geo_id", "geo_level", "boundary_version", "period_start", "period_end", "year", "indicator_id", "crop_id",
    "value", "unit", "source_id", "source_flag", "estimate_type", "standard_error", "ci_lower", "ci_upper", "cv",
    "suppression_status", "release_version",
]
LEVELS = {"ADM0", "ADM1", "ADM2"}
ESTIMATE_TYPES = {"census", "survey", "administrative", "model", "eo", "official_aggregate"}
SUPPRESSION = {"", "published", "suppressed", "not_available"}
# Columns that would indicate microdata or personal data: refused outright.
FORBIDDEN_COLUMNS = {
    "holding_id", "farm_id", "household_id", "respondent", "respondent_name", "name_of_holder", "phone", "email",
    "latitude", "longitude", "lat", "lon", "gps", "address", "national_id",
}
REQUIRED_FILES = ["country.yml", "indicators.yml", "sources.yml", "geography_crosswalk.csv", "boundaries.geojson",
                  "observations.csv"]
MAX_FILE_BYTES = 200 * 1024 * 1024


class _Report:
    def __init__(self) -> None:
        self.errors: list[dict[str, Any]] = []
        self.warnings: list[dict[str, Any]] = []

    def error(self, file: str, message: str, row: int | None = None) -> None:
        self.errors.append({"file": file, "row": row, "message": message})

    def warn(self, file: str, message: str, row: int | None = None) -> None:
        self.warnings.append({"file": file, "row": row, "message": message})


def _num(v: str) -> float | None:
    v = (v or "").strip()
    if v == "":
        return None
    x = float(v)
    if not math.isfinite(x):
        raise ValueError("not finite")
    return x


def _load_yaml(path: Path, rep: _Report) -> Any:
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except (yaml.YAMLError, UnicodeDecodeError) as exc:
        rep.error(path.name, f"cannot parse YAML: {exc}")
        return {}


def _ring_ok(ring: list) -> bool:
    if len(ring) < 4 or ring[0] != ring[-1]:
        return False
    return all(isinstance(p, list) and len(p) >= 2 and -180 <= p[0] <= 180 and -90 <= p[1] <= 90 for p in ring)


def validate_country_pack(path: Path, *, publication: bool = False) -> dict[str, Any]:
    rep = _Report()
    path = path.resolve()
    for f in REQUIRED_FILES:
        p = path / f
        if not p.is_file():
            rep.error(f, "required file missing")
        elif p.stat().st_size > MAX_FILE_BYTES:
            rep.error(f, f"file larger than {MAX_FILE_BYTES} bytes")
    if rep.errors:
        return _result(rep, path, publication, {})

    country = _load_yaml(path / "country.yml", rep)
    indicators = {i["id"]: i for i in (_load_yaml(path / "indicators.yml", rep).get("indicators") or [])}
    sources = {s["id"]: s for s in (_load_yaml(path / "sources.yml", rep).get("sources") or [])}
    policy = country.get("disclosure_policy") or {}
    allowed_flags = set(country.get("allowed_flags") or [])
    synthetic = bool(country.get("synthetic"))

    for key in ("id", "name", "levels", "disclosure_policy", "allowed_flags"):
        if key not in country:
            rep.error("country.yml", f"missing key '{key}'")
    for sid, s in sources.items():
        if not s.get("licence"):
            rep.error("sources.yml", f"source '{sid}' has no licence")
    if publication:
        if synthetic:
            rep.error("country.yml", "synthetic pack: never publishable as official statistics")
        approval = country.get("publication_approval") or {}
        for k in ("data_owner_approved", "boundaries_approved", "disclosure_review_completed"):
            if approval.get(k) is not True:
                rep.error("country.yml", f"publication_approval.{k} must be true before publication")

    # --- crosswalk
    xwalk: dict[tuple[str, str], dict[str, str]] = {}
    children: dict[str, list[str]] = defaultdict(list)
    with (path / "geography_crosswalk.csv").open(encoding="utf-8-sig", newline="") as fh:
        for i, row in enumerate(csv.DictReader(fh), start=2):
            if row.get("geo_level") not in LEVELS:
                rep.error("geography_crosswalk.csv", f"invalid geo_level {row.get('geo_level')!r}", i)
            key = (row.get("geo_id", ""), row.get("boundary_version", ""))
            if key in xwalk:
                rep.error("geography_crosswalk.csv", f"duplicate geo_id/boundary_version {key}", i)
            xwalk[key] = row
            if row.get("parent_geo_id"):
                children[row["parent_geo_id"]].append(row["geo_id"])
    for (gid, bv), row in xwalk.items():
        p = row.get("parent_geo_id")
        if p and (p, bv) not in xwalk:
            rep.error("geography_crosswalk.csv", f"{gid}: parent {p} not defined for boundary version {bv}")

    # --- boundaries
    try:
        gj = json.loads((path / "boundaries.geojson").read_text(encoding="utf-8"))
        feats = gj.get("features", [])
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        rep.error("boundaries.geojson", f"cannot parse GeoJSON: {exc}")
        feats = []
    poly_keys = set()
    for n, f in enumerate(feats):
        props = f.get("properties") or {}
        key = (str(props.get("geo_id", "")), str(props.get("boundary_version", "")))
        if key not in xwalk:
            rep.error("boundaries.geojson", f"feature {n}: {key} not in crosswalk")
        poly_keys.add(key)
        g = f.get("geometry") or {}
        polys = [g.get("coordinates", [])] if g.get("type") == "Polygon" else (
            g.get("coordinates", []) if g.get("type") == "MultiPolygon" else None)
        if polys is None:
            rep.error("boundaries.geojson", f"feature {n}: geometry must be Polygon or MultiPolygon")
            continue
        if not all(_ring_ok(r) for poly in polys for r in poly):
            rep.error("boundaries.geojson",
                      f"feature {n} ({key[0]}): invalid ring (unclosed, too short or out of range)")
    for key, row in xwalk.items():
        if row["geo_level"] != "ADM0" and key not in poly_keys:
            rep.warn("boundaries.geojson", f"{key[0]} has no polygon (table-only)")

    # --- observations
    stats = {"rows": 0, "published": 0, "suppressed": 0}
    seen: set[tuple] = set()
    values: dict[tuple, dict[str, float | None]] = defaultdict(dict)  # (ind, crop, year, bv) -> geo -> value
    suppressed_cells: dict[tuple, set[str]] = defaultdict(set)
    max_cv = policy.get("max_cv_publish")
    with (path / "observations.csv").open(encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        cols = [c.strip() for c in (reader.fieldnames or [])]
        bad = FORBIDDEN_COLUMNS.intersection(c.lower() for c in cols)
        if bad:
            rep.error("observations.csv", f"columns suggest microdata or personal data and are refused: {sorted(bad)}")
        missing = [c for c in REQUIRED_COLUMNS if c not in cols]
        if missing:
            rep.error("observations.csv", f"missing columns: {missing}")
            return _result(rep, path, publication, stats)
        for i, row in enumerate(reader, start=2):
            stats["rows"] += 1
            f = "observations.csv"
            gkey = (row["geo_id"], row["boundary_version"])
            if gkey not in xwalk:
                rep.error(f, f"geo_id {row['geo_id']} / {row['boundary_version']} not in crosswalk", i)
            elif xwalk[gkey]["geo_level"] != row["geo_level"]:
                rep.error(f, f"geo_level {row['geo_level']} differs from crosswalk", i)
            ind = indicators.get(row["indicator_id"])
            if not ind:
                rep.error(f, f"unknown indicator_id {row['indicator_id']!r}", i)
            elif row["unit"] != ind.get("unit"):
                rep.error(f, f"unit {row['unit']!r} differs from indicator unit {ind.get('unit')!r}", i)
            if row["source_id"] not in sources:
                rep.error(f, f"unknown source_id {row['source_id']!r}", i)
            if row["source_flag"] and row["source_flag"] not in allowed_flags:
                rep.error(f, f"flag {row['source_flag']!r} not in allowed_flags", i)
            if row["estimate_type"] not in ESTIMATE_TYPES:
                rep.error(f, f"estimate_type must be one of {sorted(ESTIMATE_TYPES)}", i)
            status = row["suppression_status"].strip()
            if status not in SUPPRESSION:
                rep.error(f, f"suppression_status must be one of {sorted(SUPPRESSION - {''})}", i)
            try:
                year = int(row["year"])
                ps, pe = date.fromisoformat(row["period_start"]), date.fromisoformat(row["period_end"])
                if ps > pe:
                    rep.error(f, "period_start after period_end", i)
                if not (ps.year <= year <= pe.year):
                    rep.warn(f, "year outside period_start..period_end (check harvest-year assignment)", i)
            except ValueError:
                rep.error(f, "year must be an integer and periods ISO dates (YYYY-MM-DD)", i)
                continue
            try:
                v, se, lo, hi, cv = (_num(row[k]) for k in ("value", "standard_error", "ci_lower", "ci_upper", "cv"))
            except ValueError:
                rep.error(f, "value/standard_error/ci/cv must be numeric or empty", i)
                continue
            if status == "suppressed":
                stats["suppressed"] += 1
                if v is not None:
                    rep.error(f, "suppressed row carries a value: remove it from the pack (never only hide it)", i)
            elif v is None and status != "not_available":
                rep.error(f, "empty value requires suppression_status 'suppressed' or 'not_available'", i)
            if v is not None:
                stats["published"] += 1
                if ind:
                    lo_r, hi_r = (float(x) for x in ind.get("valid_range", [-math.inf, math.inf]))
                    if not lo_r <= v <= hi_r:
                        rep.error(f, f"value {v} outside valid range [{lo_r}, {hi_r}]", i)
                for name, x in (("standard_error", se), ("cv", cv)):
                    if x is not None and x < 0:
                        rep.error(f, f"{name} must be non-negative", i)
                if lo is not None and hi is not None and not (lo <= v <= hi):
                    rep.error(f, "value outside its confidence interval", i)
                if max_cv is not None and cv is not None and cv > float(max_cv):
                    rep.error(f, f"cv {cv} exceeds disclosure policy max_cv_publish {max_cv}: suppress or flag", i)
                if row["estimate_type"] == "survey" and se is None and cv is None and lo is None:
                    rep.warn(f, "survey estimate without SE, CV or CI: uncertainty cannot be shown", i)
            key = (row["geo_id"], row["indicator_id"], row["crop_id"], row["period_start"], row["period_end"],
                   row["release_version"])
            if key in seen:
                rep.error(f, f"duplicate key {key}", i)
            seen.add(key)
            cell = (row["indicator_id"], row["crop_id"], row["year"], row["boundary_version"])
            values[cell][row["geo_id"]] = v
            if status == "suppressed":
                suppressed_cells[cell].add(row["geo_id"])

    # --- differencing disclosure: a parent total plus all-but-one child reveals the suppressed child.
    if policy.get("check_differencing", True):
        for cell, sup in suppressed_cells.items():
            ind = indicators.get(cell[0]) or {}
            if ind.get("kind") != "extensive":
                continue
            for child in sup:
                parent = (xwalk.get((child, cell[3])) or {}).get("parent_geo_id")
                if not parent or values[cell].get(parent) is None:
                    continue
                siblings = children.get(parent, [])
                hidden = [s for s in siblings if values[cell].get(s) is None]
                if len(hidden) == 1:
                    rep.error("observations.csv", f"disclosure by differencing: {child} ({cell[0]}, {cell[2]}) can be "
                              f"derived from parent {parent} minus published siblings; suppress a second cell or "
                              "the parent total")
    return _result(rep, path, publication, stats, synthetic)


def _result(rep: _Report, path: Path, publication: bool, stats: dict, synthetic: bool | None = None) -> dict[str, Any]:
    return {
        "pack": path.name,
        "publication_mode": publication,
        "synthetic": synthetic,
        "valid": not rep.errors,
        "summary": {"valid": not rep.errors, "errors": len(rep.errors), "warnings": len(rep.warnings), **stats},
        "errors": rep.errors,
        "warnings": rep.warnings,
    }
