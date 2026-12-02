"""Release validation: machine-readable JSON report + human-readable Markdown.

Severity levels:
  critical  blocks publication
  warning   requires documented review, never silently suppressed
  info      descriptive diagnostics (coverage, flag mix, counts)
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import math
import random
import zipfile
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import jsonschema

from ..config import RAW_DIR, faostat_config, indicator_by_id
from ..transforms.units import factor as unit_factor

MANIFEST_SCHEMA = {
    "type": "object",
    "required": ["schema_version", "release_id", "generated_at_utc", "synthetic", "sources", "files",
                 "licence", "geography_version", "coverage"],
    "properties": {
        "schema_version": {"const": 1},
        "release_id": {"type": "string", "pattern": "^[a-z]+-[0-9]{8}-[0-9a-f]{8}$"},
        "synthetic": {"type": "boolean"},
        "sources": {"type": "array", "minItems": 1, "items": {
            "type": "object", "required": ["domain", "url", "sha256", "licence", "citation"]}},
        "files": {"type": "object", "additionalProperties": {"type": "string", "pattern": "^[0-9a-f]{64}$"}},
    },
}

CHUNK_SCHEMA = {
    "type": "object",
    "required": ["schema_version", "release_id", "indicator_id", "item_id", "unit", "first_year", "last_year",
                 "default_year", "legend", "coverage", "series", "refs"],
    "properties": {
        "series": {"type": "object", "additionalProperties": {
            "type": "object", "required": ["v", "s"],
            "properties": {"v": {"type": "array", "items": {"type": ["number", "null"]}},
                           "s": {"type": "string"}}}},
    },
}

YIELD_ABS_TOL = 0.0001   # t/ha: covers kg/ha published with one decimal
YIELD_REL_TOL = 0.005    # 0.5 %: covers integer rounding of production and area


class Report:
    def __init__(self) -> None:
        self.items: list[dict[str, Any]] = []

    def add(self, severity: str, check: str, message: str, **detail: Any) -> None:
        self.items.append({"severity": severity, "check": check, "message": message, **detail})

    def count(self, severity: str) -> int:
        return sum(1 for i in self.items if i["severity"] == severity)


def _load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _independent_raw_lookup(domain: str, keys: set[tuple], raw_dir: Path) -> dict[tuple, tuple[str, str, str]]:
    """Read the official ZIP with the standard library only (no DuckDB), as an independent path."""
    cfg = faostat_config()["domains"][domain]
    zpath = raw_dir / "faostat" / domain / cfg["expected_file"]
    found: dict[tuple, tuple[str, str, str]] = {}
    with zipfile.ZipFile(zpath) as zf, zf.open(cfg["data_csv"]) as fh:
        reader = csv.DictReader(io.TextIOWrapper(fh, encoding="utf-8-sig", newline=""))
        for row in reader:
            key = (row["Area Code"], row.get("Item Code") or row.get("Months Code"), row["Element Code"],
                   row["Year"], row.get("Source Code", ""))
            if key in keys:
                found[key] = (row["Value"], row["Unit"], row.get("Flag", ""))
    return found


def reconcile(release_dir: Path, report: Report, *, raw_dir: Path = RAW_DIR, sample_size: int = 120,
              seed: int = 20261201, min_records: int = 30) -> list[dict[str, Any]]:
    """Compare published release values with an independent read of the raw bulk files."""
    indicators = indicator_by_id()
    geos = {g["geo_id"]: g for g in _load(release_dir / "geographies.json")["geographies"]}
    crops = {c["id"]: c for c in _load(release_dir / "indicators.json")["crops"]}
    rng = random.Random(seed)  # deterministic, documented selection
    candidates: list[dict[str, Any]] = []
    for path in sorted((release_dir / "obs").rglob("*.json")):
        chunk = _load(path)
        ind = indicators[chunk["indicator_id"]]
        if "source" not in ind:
            continue
        pool_flagged, pool_zero, pool_any, pool_missing = [], [], [], []
        for geo_id, s in chunk["series"].items():
            if geos.get(geo_id, {}).get("kind") != "country":
                continue
            for i, v in enumerate(s["v"]):
                rec = (geo_id, chunk["first_year"] + i, v, s["s"][i])
                if v is None:
                    if s["s"][i] != ".":
                        pool_missing.append(rec)
                elif v == 0:
                    pool_zero.append(rec)
                elif s["s"][i] in "EIX":
                    pool_flagged.append(rec)
                else:
                    pool_any.append(rec)
        picks = []
        for pool, k in ((pool_any, 2), (pool_flagged, 1), (pool_zero, 1), (pool_missing, 1)):
            if pool:
                picks += rng.sample(pool, min(k, len(pool)))
        for geo_id, year, v, st in picks:
            candidates.append({"indicator_id": chunk["indicator_id"], "item_id": chunk["item_id"],
                               "geo_id": geo_id, "year": year, "release_value": v, "release_status": st})
    rng.shuffle(candidates)
    # Ensure breadth: at most 4 picks per indicator/item before filling up to the sample size.
    chosen, per = [], Counter()
    for c in candidates:
        k = (c["indicator_id"], c["item_id"])
        if per[k] < 4:
            chosen.append(c)
            per[k] += 1
        if len(chosen) >= sample_size:
            break

    by_domain: dict[str, set[tuple]] = {}
    for c in chosen:
        ind = indicators[c["indicator_id"]]
        src = ind["source"]
        item = crops[c["item_id"]]["faostat_item_code"] if ind["item_dimension"] == "crop" else (
            src.get("item_code") or src.get("months_code"))
        key = (geos[c["geo_id"]]["faostat_area_code"], item, src["element_code"], str(c["year"]),
               src.get("source_code", ""))
        c["raw_key"] = key
        by_domain.setdefault(src["domain"], set()).add(key)
    raw: dict[tuple, tuple[str, str, str]] = {}
    for domain, keys in by_domain.items():
        raw.update(_independent_raw_lookup(domain, keys, raw_dir))

    results = []
    for c in chosen:
        ind = indicators[c["indicator_id"]]
        rv = raw.get(c["raw_key"])
        row = {k: v for k, v in c.items() if k != "raw_key"}
        row["faostat_area_code"], row["source_item"], row["source_element"] = c["raw_key"][:3]
        row["domain"] = ind["source"]["domain"]
        if rv is None:
            row.update(outcome="not_found_in_raw", passed=False)
        else:
            raw_value, raw_unit, raw_flag = rv
            row.update(raw_value=raw_value, raw_unit=raw_unit, raw_flag=raw_flag)
            expected = None if raw_value.strip() == "" else float(raw_value) * unit_factor(raw_unit, ind["unit"])
            got = c["release_value"]
            if expected is None or got is None:
                ok = expected is None and got is None
            else:
                ok = abs(expected - got) <= max(1e-9, abs(expected) * 1e-6) + 10 ** -(ind.get("precision", 2) + 3)
            row.update(expected_value=expected, unit=ind["unit"], passed=ok,
                       tolerance="relative 1e-6 plus storage rounding", outcome="match" if ok else "mismatch")
        results.append(row)
    failed = [r for r in results if not r["passed"]]
    if len(results) < min_records:
        report.add("critical", "reconciliation_sample_size",
                   f"only {len(results)} records reconciled (< {min_records})")
    if failed:
        report.add("critical", "reconciliation_mismatch", f"{len(failed)} of {len(results)} sampled values "
                   "differ from the raw bulk file", examples=failed[:10])
    else:
        report.add("info", "reconciliation", f"{len(results)} sampled values match an independent read of the "
                   "raw bulk files", records=len(results))
    return results


CLIMATE_CENTROID_TOL = 0.05     # main vs centroid-in-polygon method, relative
CLIMATE_ANNUAL_TOL = 0.02       # sum of monthly vs CHC annual product, relative
CLIMATE_AREA_TOL = 0.05         # analysis polygon area vs FAOSTAT country area, relative
CLIMATE_SPI_MLE_TOL = 0.05      # SPI with Thom approximation vs exact MLE, absolute


def _climate_checks(climate: dict[str, Any] | None, report: Report) -> None:
    if not climate:
        return
    rep = climate["report"]
    qa = rep["qa"]
    names = {g: v.get("ne_name", g) for g, v in rep["countries"].items()}

    def lbl(g: str) -> str:
        return f"{names.get(g, g)} ({g})"

    report.add("info", "climate_coverage",
               f"CHIRPS {rep['pilot']['id']}: {len(rep['countries'])} countries processed, "
               f"{len(rep.get('excluded', {}))} excluded {sorted(rep.get('excluded', {}).values())}; "
               f"{qa['country_months']} country-months, "
               f"{qa['country_months_rejected_low_coverage']} rejected for valid share < "
               f"{rep['method']['min_valid_area_share']}", run_id=rep["run_id"], excluded=rep.get("excluded"))
    if qa.get("countries_without_any_value"):
        report.add("warning", "climate_no_values",
                   f"countries processed but without any value: {[lbl(g) for g in qa['countries_without_any_value']]}")
    if qa["unexpected_negative_cells"]:
        report.add("warning", "climate_negative_cells",
                   f"{qa['unexpected_negative_cells']} negative non-NoData cells treated as invalid")
    incomplete = [f"{lbl(g)} {k} ({v['valid_years']} yrs)" for g, b in qa["baselines"].items() for k, v in b.items()
                  if not v["usable"]]
    if incomplete:
        report.add("warning", "climate_baseline_incomplete", f"baselines with < required years: {incomplete}")
    regimes = qa.get("jjas_regimes", {})
    if regimes:
        report.add("info", "climate_jjas_regime",
                   f"June–September indicators published for {sum(v['jjas_published'] for v in regimes.values())} "
                   f"of {len(regimes)} countries (June–September >= "
                   f"{100 * rep['method'].get('jjas_min_share', 0.6):.0f} % of mean annual rainfall)")
    fits = qa.get("spi_fits", {})
    if fits:
        rejected = qa.get("spi_fits_rejected", {})
        report.add("info", "climate_spi_fits",
                   f"SPI gamma fits: {len(fits) - len(rejected)} accepted, {len(rejected)} rejected (no SPI "
                   "published for rejected series)", rejected=rejected)
        mle = qa.get("spi_mle_crosscheck_max_abs_diff")
        if mle is not None:
            sev = "info" if mle <= CLIMATE_SPI_MLE_TOL else "warning"
            report.add(sev, "climate_spi_mle_crosscheck",
                       f"SPI with Thom's approximation vs exact maximum likelihood: max |difference| {mle:.5f} "
                       f"(tolerance {CLIMATE_SPI_MLE_TOL})")
    seasons = qa.get("crop_seasons", {})
    if seasons:
        from collections import Counter

        counts = Counter(v["status"] for v in seasons.values())
        report.add("info", "climate_crop_seasons",
                   f"crop seasons (country x crop): {dict(counts)}; rejected reasons are listed in detail",
                   rejected={k: v["reason"] for k, v in seasons.items() if v["status"] == "rejected"})
    c = qa["centroid_check"]
    if c["max_rel_diff"] is not None:
        bad = [r for r in c["rows"] if r["rel_diff"] is not None and r["rel_diff"] > CLIMATE_CENTROID_TOL]
        sev = "warning" if bad else "info"
        report.add(sev, "climate_centroid_crosscheck",
                   f"annual totals vs independent centroid-in-polygon unweighted means: median relative difference "
                   f"{c['median_rel_diff']:.4f}, max {c['max_rel_diff']:.4f}; above {CLIMATE_CENTROID_TOL}: "
                   f"{sorted({lbl(r['geo_id']) for r in bad})}", rows=c["rows"])
    a = qa["annual_product_check"]
    if a["max_rel_diff"] is None:
        report.add("warning", "climate_annual_crosscheck", "CHC annual product cross-check not run")
    else:
        sev = "info" if a["max_rel_diff"] <= CLIMATE_ANNUAL_TOL else "warning"
        report.add(sev, "climate_annual_crosscheck",
                   f"sum of monthly country means vs CHC annual product: max relative difference "
                   f"{a['max_rel_diff']:.2e}, median {a['median_rel_diff']:.2e} (tolerance {CLIMATE_ANNUAL_TOL})",
                   rows=a["rows"])
    area = climate.get("area_check", [])
    off = [r for r in area if r["rel_diff"] is not None and abs(r["rel_diff"]) > CLIMATE_AREA_TOL]
    missing = [r for r in area if r["rel_diff"] is None]
    if off:
        report.add("warning", "climate_area_check",
                   f"{len(off)} of {len(area)} analysis polygons differ from FAOSTAT country area by more than "
                   f"{100 * CLIMATE_AREA_TOL:.0f} %: " + ", ".join(
                       f"{lbl(r['geo_id'])} {100 * r['rel_diff']:+.1f} %"
                       for r in sorted(off, key=lambda r: r["rel_diff"])),
                   rows=off)
    if missing:
        report.add("warning", "climate_area_check_missing",
                   f"no FAOSTAT country area for {[lbl(r['geo_id']) for r in missing]}")
    crop_area = climate.get("crop_area_check", [])
    if crop_area:
        flagged = [r for r in crop_area if r["ratio"] is not None and r["faostat_2020_ha"] >= 10_000
                   and not (1 / 1.5 <= r["ratio"] <= 1.5)]
        sev = "warning" if flagged else "info"
        report.add(sev, "climate_cropgrids_vs_faostat",
                   f"CROPGRIDS harvested area inside analysis polygons vs FAOSTAT 2020 (producers >= 10,000 ha): "
                   f"{len(flagged)} outside 0.67–1.5 " + ", ".join(
                       f"{lbl(r['geo_id'])} {r['crop']} {r['ratio']:.2f}" for r in flagged)
                   + ". Not independent (CROPGRIDS is calibrated to FAOSTAT 2020); weights are relative.",
                   rows=crop_area)
    if climate.get("unjoined"):
        report.add("warning", "climate_geography_unjoined",
                   f"climate values for boundary codes without a FAOSTAT country: {climate['unjoined']}")
    from ..adapters.chirps import chirps_config
    from ..adapters.crop_calendar import calendar_config

    if chirps_config()["licence"]["id"] == "unverified":
        report.add("warning", "climate_licence_unverified",
                   "CHIRPS licence not verified from reachable sources; confirm before any public deployment")
    if seasons and calendar_config()["licence"]["id"] == "unverified":
        report.add("warning", "crop_calendar_licence_unverified",
                   "FAO Crop Calendar licence not stated in the application or API; only derived season months are "
                   "published; confirm before any public deployment")


def validate_release(release_dir: Path, *, production: bool = True, raw_dir: Path = RAW_DIR,
                     build_report: dict[str, Any] | None = None) -> dict[str, Any]:
    report = Report()
    manifest = _load(release_dir / "manifest.json")
    try:
        jsonschema.validate(manifest, MANIFEST_SCHEMA)
    except jsonschema.ValidationError as exc:
        report.add("critical", "manifest_schema", exc.message)
    if production and (manifest.get("synthetic") or any(s.get("synthetic") for s in manifest["sources"])):
        report.add("critical", "synthetic_in_production", "synthetic fixture data cannot be published as official")

    for rel, sha in manifest["files"].items():
        p = release_dir / rel
        if not p.exists():
            report.add("critical", "missing_file", f"{rel} listed in manifest but absent")
        elif hashlib.sha256(p.read_bytes()).hexdigest() != sha:
            report.add("critical", "hash_mismatch", f"{rel} does not match its manifest hash")

    if build_report:
        for c in build_report.get("critical", []):
            report.add("critical", c.get("check", "build"), "build-time failure", detail=c)
        for w in build_report.get("warnings", []):
            report.add("warning", w.get("check", "build"), w.get("message", "build-time warning"))
        _climate_checks(build_report.get("climate"), report)
        geo = build_report.get("geography", {})
        if geo.get("countries_without_boundary"):
            report.add("warning", "geography_unmatched",
                       f"{len(geo['countries_without_boundary'])} FAOSTAT countries/territories have no polygon "
                       "at 1:50m; they remain in tables and exports", areas=geo["countries_without_boundary"])
        if geo.get("boundaries_without_faostat_area"):
            report.add("info", "boundaries_without_data",
                       f"{len(geo['boundaries_without_faostat_area'])} boundary polygons have no FAOSTAT area",
                       boundaries=geo["boundaries_without_faostat_area"])
        if geo.get("historical"):
            report.add("info", "historical_entities", "historical entities kept but not mapped",
                       areas=geo["historical"])
        for ind_id, st in build_report.get("indicators", {}).items():
            if st.get("excluded_forecast_rows"):
                report.add("info", "forecast_excluded",
                           f"{ind_id}: {st['excluded_forecast_rows']} FAO projection rows (flag F) excluded")

    indicators = indicator_by_id()
    geos = {g["geo_id"]: g for g in _load(release_dir / "geographies.json")["geographies"]}
    chunks: dict[tuple[str, str], dict[str, Any]] = {}
    for path in sorted((release_dir / "obs").rglob("*.json")):
        chunk = _load(path)
        try:
            jsonschema.validate(chunk, CHUNK_SCHEMA)
        except jsonschema.ValidationError as exc:
            report.add("critical", "chunk_schema", f"{path.name}: {exc.message}")
            continue
        chunks[(chunk["indicator_id"], chunk["item_id"])] = chunk
        ind = indicators[chunk["indicator_id"]]
        lo, hi = ind["valid_range"]
        out_of_range, zeros, statuses = [], 0, Counter()
        n_years = chunk["last_year"] - chunk["first_year"] + 1
        for geo_id, s in chunk["series"].items():
            if len(s["v"]) != n_years or len(s["s"]) != n_years:
                report.add("critical", "series_length", f"{path.name}:{geo_id} length mismatch")
            for i, v in enumerate(s["v"]):
                statuses[s["s"][i]] += 1
                if v is None:
                    continue
                if v == 0:
                    zeros += 1
                if not (lo <= v <= hi):
                    out_of_range.append({"geo_id": geo_id, "year": chunk["first_year"] + i, "value": v})
        if out_of_range:
            report.add("warning", "valid_range", f"{ind['id']}/{chunk['item_id']}: {len(out_of_range)} values "
                       f"outside [{lo}, {hi}]", examples=out_of_range[:10])
        report.add("info", "status_mix", f"{ind['id']}/{chunk['item_id']}", statuses=dict(statuses),
                   zeros=zeros, default_year=chunk["default_year"],
                   coverage_default_year=chunk["coverage"][str(chunk["default_year"])])
        if chunk["default_year"] != chunk["last_year"]:
            report.add("info", "default_year_not_latest",
                       f"{ind['id']}/{chunk['item_id']}: default year {chunk['default_year']} (latest "
                       f"{chunk['last_year']} has under 80% of peak country coverage)")

    # Climate pilot: every published value must equal the climate output (end-to-end serialisation check).
    if build_report and build_report.get("climate"):
        import pyarrow.parquet as pq

        from ..config import PROCESSED_DIR

        cpath = PROCESSED_DIR / "climate" / build_report["climate"]["run_id"] / "facts.parquet"
        if not cpath.exists():
            report.add("critical", "climate_output_missing", f"{cpath} not found for validation")
        else:
            mism, compared = [], 0
            for r in pq.read_table(cpath).to_pylist():
                ch = chunks.get((r["indicator_id"], r.get("item_id") or "total"))
                if not ch:
                    mism.append({**r, "problem": "chunk missing"})
                    continue
                s = ch["series"].get(r["geo_id"])
                i = r["year"] - ch["first_year"]
                got = s["v"][i] if s and 0 <= i < len(s["v"]) else None
                exp = r["value"]
                compared += 1
                if exp is None or (isinstance(exp, float) and math.isnan(exp)):
                    ok = got is None
                else:
                    prec = indicators[r["indicator_id"]].get("precision", 2)
                    ok = got is not None and abs(got - exp) <= 10 ** -(prec + 3) + 1e-9
                if not ok:
                    mism.append({**r, "published": got})
            if mism:
                report.add("critical", "climate_publication_mismatch",
                           f"{len(mism)} of {compared} climate values differ from the pilot output", examples=mism[:5])
            else:
                report.add("info", "climate_publication_match",
                           f"all {compared} CHIRPS pilot values match the climate output", records=compared)

    # Published vs recomputed yield (identity check)
    for (ind_id, item), pub in chunks.items():
        if ind_id != "crop_yield" or ("crop_yield_recomputed", item) not in chunks:
            continue
        rec = chunks[("crop_yield_recomputed", item)]
        diffs, compared = [], 0
        for geo_id, s in pub["series"].items():
            r = rec["series"].get(geo_id)
            if not r:
                continue
            for i, v in enumerate(s["v"]):
                j = pub["first_year"] + i - rec["first_year"]
                if v is None or not (0 <= j < len(r["v"])) or r["v"][j] is None:
                    continue
                compared += 1
                d = abs(v - r["v"][j])
                if d > YIELD_ABS_TOL + YIELD_REL_TOL * abs(v):
                    diffs.append({"geo_id": geo_id, "name": geos.get(geo_id, {}).get("name"),
                                  "year": pub["first_year"] + i, "published": v, "recomputed": r["v"][j]})
        sev = "warning" if diffs else "info"
        report.add(sev, "yield_identity", f"{item}: {len(diffs)} of {compared} published yields differ from "
                   "production/area beyond tolerance", item=item, compared=compared, differing=len(diffs),
                   examples=sorted(diffs, key=lambda x: -abs(x["published"] - x["recomputed"]))[:5])

    # Official world aggregate vs sum of country values (coverage-aware; never forced to agree)
    for (ind_id, item), ch in chunks.items():
        ind = indicators[ind_id]
        if ind["kind"] != "extensive" or "001" not in ch["refs"]:
            continue
        y = ch["default_year"]
        i = y - ch["first_year"]
        world = ch["refs"]["001"]["v"][i]
        total, n = 0.0, 0
        for geo_id, s in ch["series"].items():
            if geos.get(geo_id, {}).get("kind") in ("country", "historical") and s["v"][i] is not None:
                total += s["v"][i]
                n += 1
        if world:
            ratio = total / world
            sev = "info" if abs(ratio - 1) <= 0.01 else "warning"
            report.add(sev, "world_aggregate", f"{ind_id}/{item} {y}: sum of {n} countries = {ratio:.4f} x "
                       "FAOSTAT World aggregate", ratio=ratio, countries=n, year=y)

    recon = reconcile(release_dir, report, raw_dir=raw_dir, min_records=30 if production else 1)

    summary = {"critical": report.count("critical"), "warning": report.count("warning"),
               "info": report.count("info")}
    result = {
        "schema_version": 1,
        "release_id": manifest["release_id"],
        "validated_at_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "production": production,
        "passed": summary["critical"] == 0,
        "summary": summary,
        "checks": report.items,
        "reconciliation": recon,
    }
    (release_dir / "validation_report.json").write_text(json.dumps(result, ensure_ascii=False, indent=1))
    (release_dir / "validation_report.md").write_text(render_markdown(result), encoding="utf-8")
    manifest["quality"] = {"passed": result["passed"], **summary,
                           "reconciled_records": len(recon),
                           "reconciliation_failures": sum(1 for r in recon if not r["passed"])}
    body = json.dumps(manifest, ensure_ascii=False, separators=(",", ":")).encode()
    (release_dir / "manifest.json").write_bytes(body)
    return result


def render_markdown(result: dict[str, Any]) -> str:
    s = result["summary"]
    lines = [
        f"# Validation report — {result['release_id']}",
        "",
        f"Validated at {result['validated_at_utc']} (production mode: {result['production']}).",
        "",
        f"**Result: {'PASSED' if result['passed'] else 'FAILED'}** — {s['critical']} critical, "
        f"{s['warning']} warnings, {s['info']} informational.",
        "",
        "## Critical and warning checks",
        "",
    ]
    for item in result["checks"]:
        if item["severity"] in ("critical", "warning"):
            lines.append(f"- **{item['severity'].upper()}** `{item['check']}` — {item['message']}")
    if not any(i["severity"] in ("critical", "warning") for i in result["checks"]):
        lines.append("- none")
    lines += ["", "## Reconciliation sample", "",
              "Deterministic stratified sample (seed 20261201): per indicator × item, two ordinary values, one "
              "estimated/imputed/external value, one zero and one missing value where present. Release values "
              "are compared with an independent standard-library read of the official bulk ZIP.", "",
              "| Indicator | Item | Area code | Year | Raw value | Raw unit | Flag | Expected | Release | Result |",
              "|---|---|---|---|---|---|---|---|---|---|"]
    for r in result["reconciliation"]:
        lines.append(
            f"| {r['indicator_id']} | {r['item_id']} | {r['faostat_area_code']} | {r['year']} | "
            f"{r.get('raw_value', '')} | {r.get('raw_unit', '')} | {r.get('raw_flag', '')} | "
            f"{r.get('expected_value')} | {r['release_value']} | {r['outcome']} |"
        )
    lines += ["", "## Informational checks", ""]
    for item in result["checks"]:
        if item["severity"] == "info":
            lines.append(f"- `{item['check']}` — {item['message']}")
    return "\n".join(lines) + "\n"
