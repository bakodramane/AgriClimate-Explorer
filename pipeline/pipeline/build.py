"""Build canonical facts from registered FAOSTAT bulk files.

Output (all under data/processed/<build_id>/, gitignored):
    facts.parquet            canonical fact table (one row per geo x indicator x item x year)
    geographies.json         crosswalk records
    build_report.json        counts before/after each step, exclusions, unit checks
"""

from __future__ import annotations

import csv
import hashlib
import json
import logging
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import duckdb

from .archive import safe_extract
from .config import (
    INTERIM_DIR,
    PROCESSED_DIR,
    RAW_DIR,
    config_hash,
    crops,
    faostat_config,
    registry,
)
from .transforms.geography import build_crosswalk
from .transforms.units import factor as unit_factor

log = logging.getLogger(__name__)

FACT_COLUMNS = [
    "geo_id", "geography_version", "faostat_area_code", "indicator_id", "item_id", "year",
    "period_start", "period_end", "frequency", "source_id", "source_series_id", "dataset_version",
    "value", "unit", "raw_value", "raw_unit", "raw_flag", "flag_description", "status",
    "baseline_id", "aggregation_method", "coverage", "uncertainty_lower", "uncertainty_upper",
    "uncertainty_type", "lineage_id", "synthetic",
]


class BuildError(RuntimeError):
    pass


def _source_indicators() -> list[dict[str, Any]]:
    return [i for i in registry()["indicators"] if "source" in i]


def _derived_indicators() -> list[dict[str, Any]]:
    return [i for i in registry()["indicators"] if "derived" in i]


def required_domains() -> list[str]:
    return sorted({i["source"]["domain"] for i in _source_indicators()})


def _read_flags(path: Path) -> dict[str, str]:
    out = {}
    with path.open(encoding="utf-8-sig", newline="") as fh:
        reader = csv.reader(fh)
        next(reader, None)
        for row in reader:
            if row:
                out[row[0].strip()] = row[1].strip() if len(row) > 1 else ""
    return out


_CODE_RE = re.compile(r"^[0-9A-Za-z_.\-]{1,64}$")


def _check_codes(ind: dict[str, Any], crop_list: list[dict[str, Any]]) -> None:
    """SQL below interpolates codes from repository config; reject anything but plain codes."""
    values = [ind["id"], ind["unit"].replace(" ", "").replace("/", "").replace("%", "pct").replace("°", "deg")
              .replace("³", "3")]
    values += [str(v) for k, v in ind.get("source", {}).items() if k.endswith("_code") or k == "domain"]
    values += [c["id"] for c in crop_list] + [c["faostat_item_code"] for c in crop_list]
    for v in values:
        if not _CODE_RE.match(v):
            raise BuildError(f"unsafe code in configuration: {v!r}")


def _load_climate(root: Path, profile: str) -> dict[str, Any] | None:
    """Latest CHIRPS pilot output, if enabled in config and present. Fixture builds never include it."""
    if profile != "global-mvp":
        return None
    from .adapters.chirps import chirps_config

    cfg = chirps_config()
    latest = root / "LATEST"
    if not cfg.get("include_in_release") or not latest.exists():
        return None
    d = root / latest.read_text().strip()
    if not (d / "facts.parquet").exists() or not (d / "report.json").exists():
        raise BuildError(f"incomplete climate output in {d}")
    return {"dir": d, "report": json.loads((d / "report.json").read_text()), "cfg": cfg}


def _lineage(*parts: str) -> str:
    return hashlib.sha256("|".join(parts).encode()).hexdigest()[:16]


def build(raw_dir: Path = RAW_DIR, *, profile: str = "global-mvp", domains: list[str] | None = None,
          crop_ids: list[str] | None = None, year_from: int | None = None, year_to: int | None = None,
          out_root: Path = PROCESSED_DIR, interim_root: Path = INTERIM_DIR,
          climate_root: Path | None = None) -> Path:
    cfg = faostat_config()
    flag_status: dict[str, str] = cfg["flag_status"]
    domains = domains or required_domains()
    sources: dict[str, dict[str, Any]] = {}
    synthetic = False
    for d in domains:
        meta_path = raw_dir / "faostat" / d / "source.json"
        if not meta_path.exists():
            raise BuildError(
                f"no registered source for FAOSTAT {d}; run `python -m pipeline fetch --source faostat` first"
            )
        meta = json.loads(meta_path.read_text())
        sources[d] = meta
        synthetic = synthetic or bool(meta.get("synthetic"))
    if profile == "global-mvp" and synthetic:
        raise BuildError("profile global-mvp refuses synthetic fixture sources")

    climate = _load_climate(climate_root if climate_root is not None else PROCESSED_DIR / "climate", profile)
    src_key = "|".join(f"{d}:{sources[d]['sha256']}" for d in sorted(sources))
    if climate:
        src_key += f"|CHIRPS:{climate['report']['run_id']}"
    # Bounded (smoke) builds must never share an id with a full build.
    bounds = {"crops": sorted(crop_ids) if crop_ids else None, "year_from": year_from, "year_to": year_to,
              "domains": sorted(domains) if domains != required_domains() else None}
    bounded = any(v is not None for v in bounds.values())
    build_id = hashlib.sha256(
        (src_key + config_hash() + profile + json.dumps(bounds, sort_keys=True)).encode()
    ).hexdigest()[:12]
    out_dir = out_root / build_id
    work = interim_root / build_id
    out_dir.mkdir(parents=True, exist_ok=True)

    con = duckdb.connect()
    con.execute("SET threads TO 4")
    report: dict[str, Any] = {
        "build_id": build_id,
        "profile": profile,
        "synthetic": synthetic,
        "bounded": bounds if bounded else None,
        "started_at_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "domains": {},
        "indicators": {},
        "critical": [],
        "warnings": [],
    }
    flags_by_domain: dict[str, dict[str, str]] = {}
    for d in domains:
        dcfg = cfg["domains"][d]
        zip_path = raw_dir / "faostat" / d / dcfg["expected_file"]
        safe_extract(zip_path, work / d, members=[dcfg["data_csv"], dcfg["flags_csv"]])
        flags_by_domain[d] = _read_flags(work / d / dcfg["flags_csv"])
        csv_path = (work / d / dcfg["data_csv"]).as_posix().replace("'", "''")
        con.execute(
            f"CREATE OR REPLACE TABLE raw_{d} AS "
            f"SELECT * FROM read_csv('{csv_path}', all_varchar=true, header=true)"
        )
        n = con.execute(f"SELECT count(*) FROM raw_{d}").fetchone()[0]
        unknown_flags = [
            r[0] for r in con.execute(f'SELECT DISTINCT coalesce("Flag", \'\') FROM raw_{d}').fetchall()
            if r[0] not in flag_status
        ]
        if unknown_flags:
            report["critical"].append({"check": "unknown_flag", "domain": d, "flags": unknown_flags})
        report["domains"][d] = {"rows": n, "flags": flags_by_domain[d], "unknown_flags": unknown_flags,
                                "catalogue_date_update": sources[d].get("catalogue_date_update")}

    # --- geography crosswalk from every area seen in the required domains
    areas: list[tuple[str, str, str]] = []
    for d in domains:
        rows = con.execute(
            f'SELECT DISTINCT "Area Code", "Area Code (M49)", "Area" FROM raw_{d}'
        ).fetchall()
        areas.extend(rows)
    geo_records, geo_report = build_crosswalk(areas)
    if geo_report["conflicts"]:
        report["critical"].append({"check": "geography_code_conflict", "detail": geo_report["conflicts"]})
    geo_version = "faostat-m49__ne50m-v4.1.0"
    con.execute(
        "CREATE TABLE geo (faostat_area_code VARCHAR, geo_id VARCHAR, kind VARCHAR, boundary_id VARCHAR)"
    )
    con.executemany(
        "INSERT INTO geo VALUES (?, ?, ?, ?)",
        [(g.faostat_area_code, g.geo_id, g.kind, g.boundary_id) for g in geo_records],
    )

    # --- standardise each source indicator
    crop_list = [c for c in crops() if not crop_ids or c["id"] in crop_ids]
    con.execute(
        "CREATE TABLE flags (domain VARCHAR, flag VARCHAR, description VARCHAR, status VARCHAR)"
    )
    con.executemany(
        "INSERT INTO flags VALUES (?, ?, ?, ?)",
        [(d, f, desc, flag_status.get(f, "unknown")) for d, fl in flags_by_domain.items() for f, desc in fl.items()]
        + [(d, "", "No flag", flag_status[""]) for d in domains],
    )
    parts = []
    for ind in _source_indicators():
        src = ind["source"]
        d = src["domain"]
        if d not in domains:
            continue
        _check_codes(ind, crop_list)
        fac = unit_factor(src["raw_unit"], ind["unit"])
        if abs(fac - ind["conversion"]["factor"]) > 1e-12:
            report["critical"].append({"check": "conversion_factor_mismatch", "indicator": ind["id"]})
        conds = [f"\"Element Code\" = '{src['element_code']}'"]
        if "months_code" in src:
            conds.append(f"\"Months Code\" = '{src['months_code']}'")
        if "source_code" in src:
            conds.append(f"\"Source Code\" = '{src['source_code']}'")
        if ind["item_dimension"] == "crop":
            mapping = " ".join(f"WHEN '{c['faostat_item_code']}' THEN '{c['id']}'" for c in crop_list)
            codes = ",".join(f"'{c['faostat_item_code']}'" for c in crop_list)
            conds.append(f'"Item Code" IN ({codes})')
            item_expr = f'CASE "Item Code" {mapping} END'
            item_code_expr = '"Item Code"'
        else:
            if "item_code" in src:
                conds.append(f"\"Item Code\" = '{src['item_code']}'")
                item_code_expr = '"Item Code"'
            else:
                item_code_expr = "NULL"
            item_expr = "'total'"
        if year_from:
            conds.append(f"CAST(\"Year\" AS INTEGER) >= {int(year_from)}")
        if year_to:
            conds.append(f"CAST(\"Year\" AS INTEGER) <= {int(year_to)}")
        where = " AND ".join(conds)
        sel = con.execute(f"SELECT count(*), count(DISTINCT \"Unit\") FROM raw_{d} WHERE {where}").fetchone()
        units = [r[0] for r in con.execute(f'SELECT DISTINCT "Unit" FROM raw_{d} WHERE {where}').fetchall()]
        stats = {"selected_rows": sel[0], "raw_units": units}
        if sel[0] == 0:
            report["critical"].append({"check": "configured_series_absent", "indicator": ind["id"]})
            report["indicators"][ind["id"]] = stats
            continue
        if units != [src["raw_unit"]]:
            report["critical"].append(
                {"check": "raw_unit_mismatch", "indicator": ind["id"], "expected": src["raw_unit"], "found": units}
            )
        forecast = con.execute(
            f"SELECT count(*) FROM raw_{d} WHERE {where} AND \"Flag\" = 'F'"
        ).fetchone()[0]
        stats["excluded_forecast_rows"] = forecast
        if ind["item_dimension"] == "crop":
            series_expr = (
                f"'{d}:item=' || \"Item Code\" || ':element={src['element_code']}'"
            )
        else:
            series_expr = f"'{d}:item=' || coalesce({item_code_expr}, '-') || ':element={src['element_code']}'" + (
                f" || ':months={src['months_code']}'" if "months_code" in src else ""
            ) + (f" || ':source={src['source_code']}'" if "source_code" in src else "")
        baseline_id = ind.get("baseline", {}).get("id")
        parts.append(
            f"""
            SELECT
              g.geo_id, '{geo_version}' AS geography_version, r."Area Code" AS faostat_area_code,
              '{ind['id']}' AS indicator_id, {item_expr} AS item_id,
              CAST(r."Year" AS INTEGER) AS year,
              CAST(r."Year" || '-01-01' AS DATE) AS period_start,
              CAST(r."Year" || '-12-31' AS DATE) AS period_end,
              'annual' AS frequency, 'faostat' AS source_id,
              {series_expr} AS source_series_id,
              '{d}@{sources[d].get('catalogue_date_update') or sources[d]['sha256'][:12]}' AS dataset_version,
              TRY_CAST(nullif(trim(r."Value"), '') AS DOUBLE) * {fac} AS value,
              '{ind['unit']}' AS unit,
              nullif(trim(r."Value"), '') AS raw_value,
              r."Unit" AS raw_unit,
              coalesce(r."Flag", '') AS raw_flag,
              f.description AS flag_description,
              CASE WHEN TRY_CAST(nullif(trim(r."Value"), '') AS DOUBLE) IS NULL AND f.status NOT IN
                   ('missing', 'suppressed') THEN 'missing' ELSE f.status END AS status,
              {f"'{baseline_id}'" if baseline_id else 'NULL'} AS baseline_id,
              'none (published country value)' AS aggregation_method,
              CAST(NULL AS DOUBLE) AS coverage,
              CAST(NULL AS DOUBLE) AS uncertainty_lower, CAST(NULL AS DOUBLE) AS uncertainty_upper,
              CAST(NULL AS VARCHAR) AS uncertainty_type,
              '{sources[d]['sha256'][:16]}' AS lineage_id,
              {str(bool(sources[d].get('synthetic'))).upper()} AS synthetic
            FROM raw_{d} r
            JOIN geo g ON g.faostat_area_code = r."Area Code"
            LEFT JOIN flags f ON f.domain = '{d}' AND f.flag = coalesce(r."Flag", '')
            WHERE {where} AND coalesce(r."Flag", '') <> 'F'
            """
        )
        report["indicators"][ind["id"]] = stats

    if not parts:
        raise BuildError("no indicator could be standardised")
    con.execute("CREATE TABLE facts AS " + " UNION ALL ".join(parts))

    # --- derived indicators (ratio of two source indicators for identical keys)
    for ind in _derived_indicators():
        der = ind["derived"]
        if der["formula"] != "ratio":
            raise BuildError(f"unsupported derived formula {der['formula']}")
        con.execute(
            f"""
            INSERT INTO facts
            SELECT n.geo_id, n.geography_version, n.faostat_area_code, '{ind['id']}', n.item_id, n.year,
                   n.period_start, n.period_end, n.frequency, 'agriclimate-derived',
                   n.source_series_id || ' / ' || d.source_series_id, n.dataset_version,
                   CASE WHEN d.value IS NULL OR d.value = 0 OR n.value IS NULL THEN NULL
                        ELSE n.value / d.value * {float(der['factor'])} END,
                   '{ind['unit']}', NULL, NULL,
                   n.raw_flag || '/' || d.raw_flag,
                   'Derived from ' || coalesce(n.flag_description, '') || ' / ' || coalesce(d.flag_description, ''),
                   CASE WHEN d.value IS NULL OR d.value = 0 OR n.value IS NULL THEN 'missing' ELSE 'derived' END,
                   NULL, 'ratio: {der['numerator']} / {der['denominator']} (same geo, item, year)',
                   NULL, NULL, NULL, NULL,
                   '{_lineage(ind['id'], der['numerator'], der['denominator'])}', n.synthetic
            FROM facts n
            JOIN facts d ON d.indicator_id = '{der['denominator']}' AND d.geo_id = n.geo_id
                        AND d.item_id = n.item_id AND d.year = n.year
            WHERE n.indicator_id = '{der['numerator']}'
            """
        )
        report["indicators"][ind["id"]] = {
            "derived_rows": con.execute(
                f"SELECT count(*) FROM facts WHERE indicator_id = '{ind['id']}'"
            ).fetchone()[0]
        }

    # --- external climate pilot facts (CHIRPS), joined to FAOSTAT geographies by M49 code
    if climate:
        rep = climate["report"]
        cpath = (climate["dir"] / "facts.parquet").as_posix().replace("'", "''")
        version = f"chirps-v{rep['source']['version']}@{rep['source']['combined_sha256'][:12]}"
        method = rep["method"]
        agg_land = (f"zonal area-weighted mean (fractional overlap {method['subsample']}x{method['subsample']}, "
                    f"valid share >= {method['min_valid_area_share']}); complete months only")
        agg_crop = ("zonal mean weighted by CROPGRIDS v1.08 harvested area of the crop (circa 2020) x overlap "
                    f"fraction (valid share >= {method['min_valid_area_share']}); FAO Crop Calendar main season")
        con.execute(
            f"""
            INSERT INTO facts
            SELECT g.geo_id, '{geo_version}', g.faostat_area_code, c.indicator_id, c.item_id, c.year,
                   CAST(c.period_start AS DATE), CAST(c.period_end AS DATE), c.frequency,
                   'chirps', 'CHIRPS v3.0 monthly Africa -> ' || c.indicator_id, '{version}',
                   c.value, c.unit, NULL, 'mm per month', '',
                   'Derived by AgriClimate Explorer from CHIRPS v3.0 final monthly fields',
                   CASE WHEN c.value IS NULL OR isnan(c.value) THEN 'missing' ELSE 'derived' END,
                   c.baseline_id,
                   CASE WHEN c.item_id = 'total' THEN '{agg_land}' ELSE '{agg_crop}' END,
                   NULL, NULL, NULL, NULL, '{rep['run_id']}', FALSE
            FROM read_parquet('{cpath}') c
            JOIN geo g ON g.geo_id = c.geo_id AND g.kind = 'country'
            """
        )
        unjoined = [r[0] for r in con.execute(
            f"""SELECT DISTINCT c.geo_id FROM read_parquet('{cpath}') c
                LEFT JOIN geo g ON g.geo_id = c.geo_id AND g.kind = 'country' WHERE g.geo_id IS NULL"""
        ).fetchall()]
        if unjoined:
            report["warnings"].append({"check": "climate_geography_unjoined",
                                       "message": f"climate values for {len(unjoined)} boundary codes without a "
                                                  f"FAOSTAT country were not published: {sorted(unjoined)}"})
        n_ok = con.execute("SELECT count(*) FROM facts WHERE source_id = 'chirps'").fetchone()[0]
        countries = list(rep["countries"])
        # Boundary-quality check: analysis polygon area vs FAOSTAT "Country area" (RL item 6600), latest year.
        area_check = []
        if "RL" in domains:
            rows = con.execute(
                """SELECT g.geo_id, max_by(TRY_CAST(r."Value" AS DOUBLE), CAST(r."Year" AS INTEGER)),
                          max(CAST(r."Year" AS INTEGER))
                   FROM raw_RL r JOIN geo g ON g.faostat_area_code = r."Area Code"
                   WHERE r."Item Code" = '6600' AND r."Element Code" = '5110' AND r."Value" <> ''
                   GROUP BY g.geo_id"""
            ).fetchall()
            fao = {g: (v * 10.0, y) for g, v, y in rows if g in countries}  # 1000 ha -> km2
            for g in countries:
                poly = rep["countries"][g]["area_km2_weighted"]
                ref, year = fao.get(g, (None, None))
                area_check.append({"geo_id": g, "polygon_km2": poly, "faostat_country_area_km2": ref,
                                   "faostat_year": year, "rel_diff": (poly - ref) / ref if ref else None})
        # CROPGRIDS (circa 2020) harvested area inside each polygon vs FAOSTAT 2020 area harvested (not independent:
        # CROPGRIDS is calibrated to FAOSTAT 2020); differences mainly reflect boundary cells.
        crop_area_check = []
        if "QCL" in domains and rep["qa"].get("crop_area_ha"):
            codes = {c["id"]: c["faostat_item_code"] for c in crops()}
            rows = con.execute(
                """SELECT g.geo_id, r."Item Code", TRY_CAST(r."Value" AS DOUBLE)
                   FROM raw_QCL r JOIN geo g ON g.faostat_area_code = r."Area Code"
                   WHERE r."Element Code" = '5312' AND r."Year" = '2020' AND r."Value" <> ''"""
            ).fetchall()
            fao2020 = {(g, i): v for g, i, v in rows}
            for key, ha in rep["qa"]["crop_area_ha"].items():
                g, crop = key.split("/")
                ref = fao2020.get((g, codes.get(crop)))
                crop_area_check.append({"geo_id": g, "crop": crop, "cropgrids_ha": ha, "faostat_2020_ha": ref,
                                        "ratio": ha / ref if ref else None})
        report["climate"] = {"run_id": rep["run_id"], "rows": n_ok, "report": rep, "area_check": area_check,
                             "crop_area_check": crop_area_check, "unjoined": unjoined}
        sources["CHIRPS"] = {"source_id": "chirps", "dataset_name": climate["cfg"]["title"],
                             "url": rep["source"]["index_url"], "catalogue_date_update": None,
                             "retrieved_at_utc": rep["source"]["retrieved_last_utc"],
                             "sha256": rep["source"]["combined_sha256"], "bytes": None, "mode": "bulk",
                             "files": rep["source"]["files"], "version": rep["source"]["version"]}
        if rep["inputs"].get("crop_grids"):
            from .adapters.cropgrids import cropgrids_config

            cg = cropgrids_config()
            sources["CROPGRIDS"] = {"source_id": "cropgrids", "dataset_name": cg["title"],
                                    "url": "https://doi.org/10.6084/m9.figshare.22491997.v9",
                                    "catalogue_date_update": None, "retrieved_at_utc": None,
                                    "sha256": f"md5:{cg['archive']['md5']}", "bytes": cg["archive"]["bytes"],
                                    "mode": "bulk", "version": "1.08"}
        cal_meta = raw_dir / "crop_calendar" / "source.json"
        if any(v.get("status") in ("used", "rejected") for v in rep["qa"].get("crop_seasons", {}).values()) \
                and cal_meta.exists():
            cm = json.loads(cal_meta.read_text())
            sources["CROP_CALENDAR"] = {"source_id": "fao_crop_calendar", "dataset_name": "FAO Crop Calendar",
                                        "url": "https://cropcalendar.apps.fao.org/", "catalogue_date_update": None,
                                        "retrieved_at_utc": max(v["retrieved_at_utc"] for v in cm["files"].values()),
                                        "sha256": cm["combined_sha256"], "bytes": None, "mode": "api",
                                        "files": len(cm["files"]), "failures": cm.get("failures", {})}
    else:
        report["warnings"].append({"check": "climate_pilot_absent",
                                   "message": "No CHIRPS pilot output found; precipitation indicators omitted"})

    dups = con.execute(
        "SELECT geo_id, indicator_id, item_id, year, count(*) c FROM facts GROUP BY ALL HAVING c > 1 LIMIT 20"
    ).fetchall()
    if dups:
        report["critical"].append({"check": "duplicate_fact_keys", "examples": [list(map(str, r)) for r in dups]})

    facts_path = out_dir / "facts.parquet"
    con.execute(
        f"COPY (SELECT {', '.join(FACT_COLUMNS)} FROM facts ORDER BY indicator_id, item_id, geo_id, year) "
        f"TO '{facts_path.as_posix()}' (FORMAT PARQUET, COMPRESSION ZSTD)"
    )
    report["fact_rows"] = con.execute("SELECT count(*) FROM facts").fetchone()[0]
    report["fact_rows_with_value"] = con.execute("SELECT count(*) FROM facts WHERE value IS NOT NULL").fetchone()[0]
    report["geography"] = geo_report
    report["sources"] = sources
    report["finished_at_utc"] = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    (out_dir / "geographies.json").write_text(
        json.dumps([g.to_dict() for g in geo_records], ensure_ascii=False, indent=1)
    )
    (out_dir / "build_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2, default=str))
    (out_root / "LATEST").write_text(build_id + "\n")
    con.close()
    return out_dir
