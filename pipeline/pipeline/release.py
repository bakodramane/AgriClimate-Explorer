"""Turn canonical facts into a versioned, static release for the browser.

Layout of a release directory (``data/releases/<release_id>/``):
    manifest.json                       provenance, coverage, file hashes, QA summary
    indicators.json                     registry subset + per item availability
    geographies.json                    crosswalk records used by the UI
    obs/<indicator_id>/<item_id>.json   all years for one indicator x item (countries + official aggregates)
    validation_report.json / .md        written by the validate step
"""

from __future__ import annotations

import hashlib
import json
import math
import shutil
import subprocess
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import duckdb

from .config import (
    PROCESSED_DIR,
    RELEASES_DIR,
    SCHEMA_VERSION,
    config_hash,
    crops,
    faostat_config,
    registry,
    special_areas,
)
from .transforms.stats import diverging_breaks, sequential_breaks

STATUS_CODES = {
    "official": "A", "external": "X", "estimated": "E", "imputed": "I", "low_reliability": "U",
    "derived": "D", "missing": "-", "suppressed": "S", "unflagged": "N", "forecast": "F",
}


def _git_revision() -> str | None:
    try:
        return subprocess.run(  # noqa: S603
            ["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True, timeout=10  # noqa: S607
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None


def _round(v: float | None, precision: int) -> float | None:
    if v is None or (isinstance(v, float) and not math.isfinite(v)):
        return None
    # Store more precision than displayed: display rounding happens in the browser.
    digits = max(precision + 3, 4)
    r = round(v, digits)
    return int(r) if float(r).is_integer() and abs(r) < 2**53 else r


def _write_json(path: Path, obj: Any) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    body = json.dumps(obj, ensure_ascii=False, separators=(",", ":"), sort_keys=False).encode("utf-8")
    path.write_bytes(body)
    return hashlib.sha256(body).hexdigest()


def make_release(build_dir: Path | None = None, out_root: Path = RELEASES_DIR) -> Path:
    if build_dir is None:
        latest = (PROCESSED_DIR / "LATEST").read_text().strip()
        build_dir = PROCESSED_DIR / latest
    build_report = json.loads((build_dir / "build_report.json").read_text())
    geos = json.loads((build_dir / "geographies.json").read_text())
    geo_kind = {g["geo_id"]: g["kind"] for g in geos}
    reg = registry()
    cfg = faostat_config()
    synthetic = bool(build_report.get("synthetic"))
    date_part = datetime.now(UTC).strftime("%Y%m%d")
    bounded = build_report.get("bounded")
    prefix = "fixture" if synthetic else ("smoke" if bounded else "faostat")
    release_id = f"{prefix}-{date_part}-{build_report['build_id'][:8]}"
    out = out_root / release_id
    if out.exists():
        shutil.rmtree(out)  # same release id = same inputs; rebuild deterministically
    out.mkdir(parents=True)

    con = duckdb.connect()
    facts_path = (build_dir / "facts.parquet").as_posix().replace("'", "''")
    con.execute(f"CREATE VIEW facts AS SELECT * FROM read_parquet('{facts_path}')")
    files: dict[str, str] = {}
    indicators_out = []
    coverage_summary: dict[str, Any] = {}

    for ind in reg["indicators"]:
        rows = con.execute(
            "SELECT item_id, geo_id, year, value, status, raw_flag FROM facts WHERE indicator_id = ? "
            "ORDER BY item_id, geo_id, year",
            [ind["id"]],
        ).fetchall()
        if not rows:
            continue
        by_item: dict[str, list[tuple]] = defaultdict(list)
        for r in rows:
            by_item[r[0]].append(r[1:])
        items_meta = {}
        for item_id, item_rows in by_item.items():
            years = [r[1] for r in item_rows]
            y0, y1 = min(years), max(years)
            n = y1 - y0 + 1
            series: dict[str, dict[str, Any]] = {}
            refs: dict[str, dict[str, Any]] = {}
            country_values: list[float] = []
            per_year_valid: dict[int, int] = defaultdict(int)
            per_year_missing: dict[int, int] = defaultdict(int)
            for geo_id, year, value, status, raw_flag in item_rows:
                kind = geo_kind.get(geo_id)
                target = refs if kind == "aggregate" else series
                if kind == "historical":
                    target = series
                s = target.setdefault(geo_id, {"v": [None] * n, "s": ["."] * n, "f": [""] * n})
                i = year - y0
                s["v"][i] = _round(value, ind.get("precision", 2))
                s["s"][i] = STATUS_CODES.get(status, "?")
                s["f"][i] = raw_flag or ""
                if kind == "country":
                    if value is not None:
                        country_values.append(value)
                        per_year_valid[year] += 1
                    else:
                        per_year_missing[year] += 1
            for s in list(series.values()) + list(refs.values()):
                s["s"] = "".join(s["s"])
                # Flags are short codes; keep a compact list only when any are present.
                if not any(s["f"]):
                    del s["f"]
            scale = ind["scale"]
            if scale.get("breaks"):
                breaks = [float(b) for b in scale["breaks"]]  # fixed, documented categories (e.g. SPI)
                legend_method = scale.get("breaks_method", "fixed categories from the indicator registry")
            elif scale["type"] == "diverging":
                breaks = diverging_breaks(country_values)
                legend_method = "symmetric around 0 with a neutral class (+-m/5); m = 98th percentile of |value|"
            else:
                breaks = sequential_breaks(country_values)
                legend_method = "dataset-wide quantiles (all countries, all years)"
            max_valid = max(per_year_valid.values()) if per_year_valid else 0
            recent = [y for y in range(y1, y0 - 1, -1) if per_year_valid.get(y, 0) >= 0.8 * max_valid]
            default_year = recent[0] if recent else y1
            chunk = {
                "schema_version": SCHEMA_VERSION,
                "release_id": release_id,
                "indicator_id": ind["id"],
                "item_id": item_id,
                "unit": ind["unit"],
                "first_year": y0,
                "last_year": y1,
                "default_year": default_year,
                "legend": {
                    "method": legend_method,
                    "breaks": breaks,
                    "min": min(country_values) if country_values else None,
                    "max": max(country_values) if country_values else None,
                },
                "coverage": {str(y): {"valid": per_year_valid.get(y, 0), "missing": per_year_missing.get(y, 0)}
                             for y in range(y0, y1 + 1)},
                "series": series,
                "refs": refs,
            }
            rel = f"obs/{ind['id']}/{item_id}.json"
            files[rel] = _write_json(out / rel, chunk)
            items_meta[item_id] = {
                "first_year": y0, "last_year": y1, "default_year": default_year,
                "countries_with_data": sum(1 for g, s in series.items() if geo_kind.get(g) == "country"
                                           and any(v is not None for v in s["v"])),
                "file": rel,
            }
            coverage_summary[f"{ind['id']}/{item_id}"] = {
                "years": f"{y0}-{y1}", "default_year": default_year,
                "countries_in_default_year": per_year_valid.get(default_year, 0),
                "values": len(country_values),
            }
        public = {k: v for k, v in ind.items() if k not in ("conversion",)}
        public["items"] = items_meta
        indicators_out.append(public)

    files["indicators.json"] = _write_json(out / "indicators.json", {
        "schema_version": SCHEMA_VERSION,
        "registry_version": reg["registry_version"],
        "themes": reg["themes"],
        "crops": crops(),
        "indicators": indicators_out,
    })
    climate = build_report.get("climate")
    if climate:
        seasons = {}
        for key, row in climate["report"]["qa"].get("crop_seasons", {}).items():
            g, crop = key.split("/")
            if row.get("status") == "used":
                s = row["season"]
                seasons.setdefault(g, {})[crop] = {
                    "label": s["label"], "months": s["months"], "crosses_year": s["crosses_year"],
                    "aez_count": s["aez_count"], "plausibility": row["plausibility"],
                    "crop_area_ha_cropgrids": row.get("crop_area_ha")}
        files["climate_seasons.json"] = _write_json(out / "climate_seasons.json", {
            "schema_version": SCHEMA_VERSION,
            "description": "Main crop seasons (FAO Crop Calendar, majority rule across agro-ecological zones, "
                           "rainfed-plausibility gate) used for crop-season rainfall indicators.",
            "jjas_published": sorted(g for g, v in climate["report"]["qa"].get("jjas_regimes", {}).items()
                                     if v.get("jjas_published")),
            "seasons": seasons,
        })
    files["geographies.json"] = _write_json(out / "geographies.json", {
        "schema_version": SCHEMA_VERSION,
        "geography_version": special_areas()["geography_version"],
        "boundary": special_areas()["boundary"],
        "boundary_file": "geo/countries-ne50m-v4.1.0.topo.json",
        "geographies": geos,
    })
    sources_out = []
    for d, meta in sorted(build_report["sources"].items()):
        update = meta.get("catalogue_date_update") or ""
        accessed = (meta.get("retrieved_at_utc") or "")[:10]
        if meta.get("source_id") == "cropgrids":
            from .adapters.cropgrids import cropgrids_config

            cg = cropgrids_config()
            sources_out.append({
                "source_id": "cropgrids", "domain": "CROPGRIDS", "title": cg["title"], "url": meta["url"],
                "catalogue_date_update": None, "retrieved_at_utc": meta.get("retrieved_at_utc"),
                "sha256": meta["sha256"], "bytes": meta.get("bytes"), "mode": "bulk", "synthetic": False,
                "version": meta.get("version"), "licence": cg["licence"]["id"],
                "caveats": " ".join(cg["caveats"].split()),
                "citation": " ".join(cg["licence"]["citation"].split()).format(
                    accessed=build_report.get("started_at_utc", "")[:10]),
            })
            continue
        if meta.get("source_id") == "fao_crop_calendar":
            from .adapters.crop_calendar import calendar_config

            cc = calendar_config()
            sources_out.append({
                "source_id": "fao_crop_calendar", "domain": "CROP_CALENDAR", "title": cc["title"], "url": meta["url"],
                "catalogue_date_update": None, "retrieved_at_utc": meta.get("retrieved_at_utc"),
                "sha256": meta["sha256"], "bytes": None, "mode": "api", "synthetic": False,
                "licence": cc["licence"]["id"], "licence_status": " ".join(cc["licence"]["status"].split()),
                "failures": meta.get("failures", {}),
                "citation": cc["licence"]["citation"].format(accessed=accessed),
            })
            continue
        if meta.get("source_id") == "chirps":
            from .adapters.chirps import chirps_config

            ccfg = chirps_config()
            sources_out.append({
                "source_id": "chirps", "domain": "CHIRPS", "title": ccfg["title"], "url": meta["url"],
                "catalogue_date_update": None, "retrieved_at_utc": meta.get("retrieved_at_utc"),
                "sha256": meta["sha256"], "sha256_scope": f"combined manifest of {meta.get('files')} monthly files",
                "bytes": None, "mode": "bulk", "synthetic": False, "version": meta.get("version"),
                "licence": ccfg["licence"]["id"], "licence_status": ccfg["licence"]["status"],
                "pilot": ccfg["pilot"],
                "citation": " ".join(ccfg["licence"]["citation"].split()).format(accessed=accessed),
            })
            continue
        sources_out.append({
            "source_id": "faostat",
            "domain": d,
            "title": meta.get("dataset_name") or cfg["domains"][d]["title"],
            "url": meta["url"],
            "catalogue_date_update": update or None,
            "retrieved_at_utc": meta.get("retrieved_at_utc"),
            "sha256": meta["sha256"],
            "bytes": meta.get("bytes"),
            "mode": meta.get("mode"),
            "synthetic": bool(meta.get("synthetic")),
            "licence": cfg["licence"]["id"],
            "citation": cfg["licence"]["citation_template"].format(
                year_of_update=update[:4] or "n.d.", dataset_name=cfg["domains"][d]["title"],
                accessed=accessed, url=cfg["portal_url"],
            ),
        })
    manifest = {
        "schema_version": SCHEMA_VERSION,
        "release_id": release_id,
        "generated_at_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "synthetic": synthetic,
        "bounded": bounded,
        "profile": build_report["profile"],
        "build_id": build_report["build_id"],
        "code_revision": _git_revision(),
        "config_sha256": config_hash(),
        "registry_version": reg["registry_version"],
        "geography_version": special_areas()["geography_version"],
        "boundary": special_areas()["boundary"],
        "licence": {"code": "MIT", "data": cfg["licence"]},
        "disclaimer": cfg["licence"]["disclaimer"],
        "sources": sources_out,
        "transformations": [
            "Rows selected by verified FAOSTAT item/element/months/source codes (config/indicators/registry.yml).",
            "Raw units checked against the registry; values converted with the tested unit dictionary.",
            "FAO projections (flag F) excluded from observation series.",
            "CHIRPS (Africa): country area-weighted means of valid cells (fractional overlap), complete months only; "
            "anomalies and SPI vs 1991-2020 only with >= 27 valid baseline years; SPI only after a passed gamma fit.",
            "Crop-season rainfall: CROPGRIDS harvested-area weights; FAO Crop Calendar main seasons after a "
            "rainfed-plausibility gate; values assigned to the year in which the season ends.",
            "Countries joined to boundaries by UN M49 code; aggregates and historical entities kept separately.",
            "Recomputed yield = production / area harvested for identical keys; zero denominator -> null.",
        ],
        "coverage": coverage_summary,
        "build_counts": {"fact_rows": build_report["fact_rows"],
                         "fact_rows_with_value": build_report["fact_rows_with_value"]},
        "files": files,
        "quality": None,
    }
    _write_json(out / "manifest.json", manifest)
    con.close()
    return out
