"""CHIRPS precipitation for African countries: totals, anomalies, SPI, and crop-season rainfall.

Rules (docs/METHODOLOGY.md §10–§12):
  * monthly country value = weighted mean of valid cells (zonal.py). Whole-land weights = overlap fraction x
    cell area; crop weights = overlap fraction x CROPGRIDS harvested area of the crop (circa 2020). A
    country-month is rejected if the valid share of its weights is below `min_valid_area_share` (0.8);
  * totals only when every month of the period is valid; missing months are never filled;
  * baseline 1991–2020; anomalies only with >= 27 valid baseline years; relative anomaly only for mean > 0;
  * z-score = (P - mean) / sd with a near-zero-sd guard; SPI = gamma-based index (transforms/spi.py) with a
    goodness-of-fit gate; rejected fits publish no SPI;
  * June–September indicators only where June–September holds >= `jjas_min_share` of mean annual rainfall;
  * crop seasons from the FAO Crop Calendar (transforms/seasons.py) after a rainfed-plausibility gate; the
    season total for year Y is assigned to the year in which the season ends.
Outputs (git-ignored): data/processed/climate/<run_id>/facts.parquet, monthly.csv, report.json.
"""

from __future__ import annotations

import calendar
import hashlib
import json
import logging
import math
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

import numpy as np

from .adapters.chirps import annual_dir_for, chirps_config, fetch_annual_check_files, raw_dir_for, sha256_of_manifest
from .config import PROCESSED_DIR, RAW_DIR
from .net import sha256_file

log = logging.getLogger(__name__)

WHOLE_LAND = {
    "precip_annual_total": ("annual", "total", "mm"),
    "precip_annual_anomaly_pct": ("annual", "pct", "%"),
    "precip_annual_spi": ("annual", "spi", "SPI"),
    "precip_jjas_total": ("jjas", "total", "mm"),
    "precip_jjas_anomaly_pct": ("jjas", "pct", "%"),
    "precip_jjas_zscore": ("jjas", "z", "z"),
    "precip_jjas_spi": ("jjas", "spi", "SPI"),
}
CROP_SEASON = {
    "precip_crop_season_total": ("total", "mm"),
    "precip_crop_season_anomaly_pct": ("pct", "%"),
    "precip_crop_season_spi": ("spi", "SPI"),
}


class ClimateError(RuntimeError):
    pass


def _check_grid(ds, grid: dict[str, Any], name: str) -> None:
    import rasterio

    t = ds.transform
    problems = []
    if (ds.height, ds.width) != (grid["height"], grid["width"]):
        problems.append(f"shape {(ds.height, ds.width)}")
    if ds.crs is None or ds.crs.to_epsg() != 4326:
        problems.append(f"crs {ds.crs}")
    if abs(t.c - grid["west"]) > 1e-6 or abs(t.f - grid["north"]) > 1e-6:
        problems.append(f"origin {(t.c, t.f)}")
    if abs(t.a - grid["resolution"]) > 1e-6 or abs(-t.e - grid["resolution"]) > 1e-6:
        problems.append(f"resolution {(t.a, t.e)}")
    if ds.dtypes[0] != "float32":
        problems.append(f"dtype {ds.dtypes[0]}")
    if ds.count != 1:
        problems.append(f"bands {ds.count}")
    if problems:
        raise ClimateError(f"{name}: unexpected raster grid ({', '.join(problems)}); rasterio {rasterio.__version__}")


def load_geometries(boundaries_path: Path, *, region_un: str | None = None,
                    m49_codes: list[str] | None = None) -> dict[str, Any]:
    """Analysis polygons keyed by M49 (= ISO_N3), with ISO alpha-2 for crop-calendar lookups."""
    from shapely.geometry import shape
    from shapely.validation import make_valid

    data = json.loads(boundaries_path.read_text(encoding="utf-8"))
    found: dict[str, Any] = {}
    for f in data["features"]:
        p = f["properties"]
        code = str(p.get("ISO_N3", "")).zfill(3)
        if not code.isdigit() or code == "-99" or int(code) <= 0:
            continue
        if m49_codes is not None and code not in m49_codes:
            continue
        if region_un is not None and p.get("REGION_UN") != region_un:
            continue
        g = shape(f["geometry"])
        if not g.is_valid:
            g = make_valid(g)
        iso2 = p.get("ISO_A2") if p.get("ISO_A2") not in (None, "-99") else None
        found[code] = {"geom": g, "ne_name": p.get("NAME"), "iso2": iso2}
    if m49_codes is not None:
        missing = sorted(set(m49_codes) - set(found))
        if missing:
            raise ClimateError(f"countries without analysis boundary (by M49/ISO_N3): {missing}")
    return found


# Backwards-compatible name used by earlier scripts.
def load_pilot_geometries(boundaries_path: Path, m49_codes: list[str]) -> dict[str, Any]:
    return load_geometries(boundaries_path, m49_codes=m49_codes)


def _stats(series: dict[int, float | None], b0: int, b1: int, bmin: int) -> dict[str, Any]:
    vals = [series.get(y) for y in range(b0, b1 + 1)]
    valid = [v for v in vals if v is not None]
    n = len(valid)
    usable = n >= bmin
    mean = float(np.mean(valid)) if usable else None
    sd = float(np.std(valid, ddof=1)) if usable else None
    return {"valid_years": n, "mean_mm": mean, "sd_mm": sd, "usable": usable, "baseline_values": vals}


def _derived(series: dict[int, float | None], st: dict[str, Any], fit) -> dict[str, dict[int, Any]]:
    from .transforms.spi import spi as spi_value

    out: dict[str, dict[int, Any]] = {"total": {}, "pct": {}, "z": {}, "spi": {}, "spi_bounded": {}}
    mean, sd = st["mean_mm"], st["sd_mm"]
    sd_ok = sd is not None and mean is not None and sd > 1e-9 * max(1.0, abs(mean))
    for y, p in series.items():
        out["total"][y] = p
        out["pct"][y] = 100 * (p - mean) / mean if (p is not None and mean and mean > 0) else None
        out["z"][y] = (p - mean) / sd if (p is not None and sd_ok) else None
        s, bounded = spi_value(p, fit) if fit is not None else (None, False)
        out["spi"][y] = s
        out["spi_bounded"][y] = bounded
    return out


def _period(year: int, months: list[int], crosses: bool, start_month: int) -> tuple[str, str]:
    y_start = year - 1 if crosses else year
    last = months[-1]
    end = date(year, last, calendar.monthrange(year, last)[1])
    return date(y_start, start_month, 1).isoformat(), end.isoformat()


def run_chirps_pilot(*, raw_dir: Path = RAW_DIR, out_root: Path = PROCESSED_DIR / "climate",
                     check_years: tuple[int, ...] = (1985, 1995, 2005, 2015, 2025),
                     fetch_checks: bool = True, cfg: dict[str, Any] | None = None,
                     crop_grids: dict[str, str] | None | str = "auto",
                     calendars: dict[str, list] | None | str = "auto") -> Path:
    import rasterio
    from rasterio import windows

    from .transforms import seasons as seasons_mod
    from .transforms import spi as spi_mod
    from .transforms.zonal import ZoneWeights, centroid_mean, zonal_mean, zone_weights

    cfg = cfg or chirps_config()
    grid = cfg["grid"]
    method = cfg["method"]
    y0, y1 = cfg["years"]
    src_dir = raw_dir_for(raw_dir)
    meta_path = src_dir / "source.json"
    if not meta_path.exists():
        raise ClimateError("no registered CHIRPS files; run `python -m pipeline fetch --source chirps`")
    files = json.loads(meta_path.read_text())["files"]
    expected = {f"chirps-v3.0.{y}.{m:02d}.tif" for y in range(y0, y1 + 1) for m in range(1, 13)}
    missing = sorted(expected - set(files))
    if missing:
        raise ClimateError(f"{len(missing)} monthly CHIRPS files missing, e.g. {missing[:5]}")
    bpath = raw_dir / "naturalearth" / Path(cfg["analysis_boundaries"]["url"]).name
    if not bpath.exists() or sha256_file(bpath) != cfg["analysis_boundaries"]["sha256"]:
        raise ClimateError("analysis boundaries missing or checksum mismatch; run fetch --source chirps")

    cov = cfg["pilot"]
    geoms = load_geometries(bpath, region_un=cov.get("region_un"), m49_codes=cov.get("countries"))
    first = src_dir / f"chirps-v3.0.{y0}.01.tif"
    with rasterio.open(first) as ds:
        _check_grid(ds, grid, first.name)
        transform = ds.transform
        shape = (ds.height, ds.width)

    excluded: dict[str, str] = {}
    weights: dict[str, ZoneWeights] = {}
    for c, g in geoms.items():
        try:
            zw = zone_weights(g["geom"], transform, shape, subsample=method["subsample"])
        except ValueError as exc:
            excluded[c] = f"{g['ne_name']}: outside the CHIRPS {cfg.get('domain', 'Africa')} grid ({exc})"
            continue
        if zw.total_area_km2 <= 0:
            excluded[c] = f"{g['ne_name']}: no overlap with the grid"
            continue
        weights[c] = zw
    countries = sorted(weights)
    union = windows.union(*[w.window for w in weights.values()])
    union = windows.Window(int(union.col_off), int(union.row_off), int(union.width), int(union.height))
    nodata_values = np.array(grid["nodata_values"], dtype="float32")

    def local(w):
        return (slice(int(w.row_off - union.row_off), int(w.row_off - union.row_off + w.height)),
                slice(int(w.col_off - union.col_off), int(w.col_off - union.col_off + w.width)))

    # ---- crop weights from CROPGRIDS (harvested area), aligned through the two geotransforms
    if crop_grids == "auto":
        try:
            from .adapters.cropgrids import crop_grid_paths, cropgrids_config

            layer = cropgrids_config()["layer"]
            crop_grids = {c: f"netcdf:{p}:{layer}" for c, p in crop_grid_paths(raw_dir=raw_dir).items()}
        except Exception as exc:  # noqa: BLE001 - absence is reported, never fatal
            log.warning("CROPGRIDS unavailable: %s", exc)
            crop_grids = None
    crop_w: dict[tuple[str, str], ZoneWeights] = {}
    crop_area: dict[tuple[str, str], float] = {}
    crop_notes: dict[tuple[str, str], str] = {}
    min_crop_ha = float(method.get("min_crop_area_ha", 1000))
    for crop, ident in (crop_grids or {}).items():
        with rasterio.open(ident) as ds:
            t2 = ds.transform
            if abs(t2.a - transform.a) > 1e-6 or abs(t2.e - transform.e) > 1e-6:
                raise ClimateError(f"CROPGRIDS {crop}: resolution {t2.a, t2.e} differs from CHIRPS")
            dc = (transform.c - t2.c) / t2.a
            dr = (transform.f - t2.f) / t2.e
            if abs(dc - round(dc)) > 0.01 or abs(dr - round(dr)) > 0.01:
                raise ClimateError(f"CROPGRIDS {crop}: grid not aligned with CHIRPS (offset {dc:.3f}, {dr:.3f})")
            dc, dr = int(round(dc)), int(round(dr))
            for c in countries:
                w = weights[c].window
                win2 = windows.Window(w.col_off + dc, w.row_off + dr, w.width, w.height)
                ha = ds.read(1, window=win2, boundless=True, fill_value=-1).astype("float64")
                ha[~np.isfinite(ha) | (ha < 0) | (ha > 1e7)] = 0.0  # -1 / fill = no crop
                wt = weights[c].fraction * ha
                total = float(wt.sum())
                crop_area[(c, crop)] = total
                if total < min_crop_ha:
                    crop_notes[(c, crop)] = f"CROPGRIDS harvested area {total:,.0f} ha < {min_crop_ha:,.0f} ha"
                    continue
                crop_w[(c, crop)] = ZoneWeights(w, weights[c].fraction, wt)

    def read_window(path: Path):
        with rasterio.open(path) as ds:
            _check_grid(ds, grid, path.name)
            arr = ds.read(1, window=union).astype("float64")
        invalid = ~np.isfinite(arr) | np.isin(arr, nodata_values) | (arr < 0)
        return arr, invalid

    min_share = method["min_valid_area_share"]
    monthly: dict[str, dict[tuple[int, int], dict[str, float | None]]] = {c: {} for c in countries}
    monthly_crop: dict[tuple[str, str], dict[tuple[int, int], float | None]] = {k: {} for k in crop_w}
    checksum_failures = []
    negative_cells = 0
    for y in range(y0, y1 + 1):
        for m in range(1, 13):
            name = f"chirps-v3.0.{y}.{m:02d}.tif"
            path = src_dir / name
            if sha256_file(path) != files[name]["sha256"]:
                checksum_failures.append(name)
                continue
            arr, invalid = read_window(path)
            negative_cells += int(((arr < 0) & ~np.isin(arr, nodata_values)).sum())
            for c in countries:
                sl = local(weights[c].window)
                mean, share = zonal_mean(arr[sl], weights[c], invalid[sl])
                ok = mean is not None and share >= min_share
                monthly[c][(y, m)] = {"value": mean if ok else None, "valid_share": share}
            for (c, crop), zw in crop_w.items():
                sl = local(zw.window)
                mean, share = zonal_mean(arr[sl], zw, invalid[sl])
                monthly_crop[(c, crop)][(y, m)] = mean if (mean is not None and share >= min_share) else None
    if checksum_failures:
        raise ClimateError(f"checksum mismatch for {len(checksum_failures)} files, e.g. {checksum_failures[:3]}")

    b0, b1, bmin = method["baseline"]["start"], method["baseline"]["end"], method["baseline"]["min_valid_years"]
    base_id = method["baseline"]["id"]
    spi_cfg = method.get("spi", {})
    fit_kw = {"min_years": bmin, "max_zero_share": spi_cfg.get("max_zero_share", 0.2),
              "alpha": spi_cfg.get("alpha", 0.05), "n_boot": spi_cfg.get("n_boot", 499)}
    jjas_months = method["season"]["months"]
    jjas_min_share = method.get("jjas_min_share", 0.6)
    facts: list[dict[str, Any]] = []
    baselines: dict[str, Any] = {}
    fits: dict[str, Any] = {}
    regimes: dict[str, Any] = {}

    def emit(c, ind, item, y, value, unit, baseline, ps, pe, freq):
        facts.append({"geo_id": c, "indicator_id": ind, "item_id": item, "year": y, "value": value, "unit": unit,
                      "baseline_id": baseline, "period_start": ps, "period_end": pe, "frequency": freq})

    for c in countries:
        mon = {k: v["value"] for k, v in monthly[c].items()}
        clim = {m: float(np.mean([mon[(y, m)] for y in range(b0, b1 + 1) if mon.get((y, m)) is not None] or [0]))
                for m in range(1, 13)}
        annual_clim = sum(clim.values())
        jjas_share = sum(clim[m] for m in jjas_months) / annual_clim if annual_clim > 0 else 0.0
        regimes[c] = {"jjas_share_of_annual": jjas_share, "jjas_published": jjas_share >= jjas_min_share}
        baselines[c] = {}
        periods = [("annual", list(range(1, 13)), "annual")]
        if regimes[c]["jjas_published"]:
            periods.append(("jjas", jjas_months, "seasonal (Jun-Sep)"))
        for key, months, freq in periods:
            series = {}
            for y in range(y0, y1 + 1):
                vals = [mon[(y, m)] for m in months]
                series[y] = None if any(v is None for v in vals) else float(sum(vals))
            st = _stats(series, b0, b1, bmin)
            fit = spi_mod.fit(st["baseline_values"], **fit_kw)
            fits[f"{c}/{key}/total"] = {**fit.to_dict(), "mle_max_abs_diff": spi_mod.mle_crosscheck(
                list(series.values()), st["baseline_values"], fit)}
            baselines[c][key] = {k: v for k, v in st.items() if k != "baseline_values"}
            d = _derived(series, st, fit)
            for ind, (k, kind, unit) in WHOLE_LAND.items():
                if k != key:
                    continue
                for y in range(y0, y1 + 1):
                    ps, pe = _period(y, months, False, months[0])
                    emit(c, ind, "total", y, d[kind][y], unit, None if kind == "total" else base_id, ps, pe, freq)

    # ---- crop seasons
    season_rows: dict[str, Any] = {}
    if calendars == "auto":
        from .adapters.crop_calendar import calendar_config, load_calendar

        cal_cfg = calendar_config()
        calendars = {}
        for c in countries:
            iso2 = geoms[c]["iso2"]
            if iso2:
                recs = load_calendar(iso2, raw_dir)
                if recs is not None:
                    calendars[iso2] = recs
    else:
        from .adapters.crop_calendar import calendar_config

        cal_cfg = calendar_config()
    min_aez = cal_cfg["season_rule"]["min_aez_share"]
    for (c, crop), mon in sorted(monthly_crop.items()):
        key = f"{c}/{crop}"
        iso2 = geoms[c]["iso2"]
        recs = (calendars or {}).get(iso2) if iso2 else None
        if not recs:
            season_rows[key] = {"status": "no_calendar", "reason": "country not in the FAO Crop Calendar"}
            continue
        ids = set(cal_cfg["crops"][crop]["ids"])
        season, why = seasons_mod.derive_season(recs, crop, ids, min_aez_share=min_aez)
        if season is None:
            season_rows[key] = {"status": "rejected", "reason": why}
            continue
        clim = {m: float(np.mean([mon[(y, m)] for y in range(b0, b1 + 1) if mon.get((y, m)) is not None] or [0]))
                for m in range(1, 13)}
        ok, why = seasons_mod.plausible(season, clim)
        row = {"season": season.to_dict(), "plausibility": why}
        if not ok:
            season_rows[key] = {**row, "status": "rejected", "reason": why}
            continue
        series = {}
        for y in range(y0, y1 + 1):
            if season.crosses_year and y == y0:
                series[y] = None  # season starts before the first available year
                continue
            series[y] = seasons_mod.season_total(mon, season, y)
        st = _stats(series, b0, b1, bmin)
        fit = spi_mod.fit(st["baseline_values"], **fit_kw)
        fits[f"{c}/crop_season/{crop}"] = {**fit.to_dict(), "mle_max_abs_diff": spi_mod.mle_crosscheck(
            list(series.values()), st["baseline_values"], fit)}
        d = _derived(series, st, fit)
        season_rows[key] = {**row, "status": "used",
                            "baseline": {k: v for k, v in st.items() if k != "baseline_values"},
                            "crop_area_ha": crop_area[(c, crop)]}
        for ind, (kind, unit) in CROP_SEASON.items():
            for y in range(y0, y1 + 1):
                ps, pe = _period(y, season.months, season.crosses_year, season.start_month)
                emit(c, ind, crop, y, d[kind][y], unit, None if kind == "total" else base_id, ps, pe,
                     f"crop season ({season.label()})")
    for (c, crop), note in crop_notes.items():
        season_rows[f"{c}/{crop}"] = {"status": "no_crop", "reason": note, "crop_area_ha": crop_area[(c, crop)]}

    # ---- cross-check 1: independent centroid-in-polygon, unweighted means of annual totals
    centroid_rows = []
    annual_tot = {c: {} for c in countries}
    for c in countries:
        for y in check_years:
            vals = [monthly[c][(y, m)]["value"] for m in range(1, 13)]
            annual_tot[c][y] = None if any(v is None for v in vals) else float(sum(vals))
    for y in check_years:
        sums = {c: 0.0 for c in countries}
        ok = {c: True for c in countries}
        for m in range(1, 13):
            arr, invalid = read_window(src_dir / f"chirps-v3.0.{y}.{m:02d}.tif")
            for c in countries:
                sl = local(weights[c].window)
                v = centroid_mean(arr[sl], geoms[c]["geom"], windows.transform(weights[c].window, transform),
                                  invalid[sl])
                if v is None:
                    ok[c] = False
                else:
                    sums[c] += v
        for c in countries:
            main = annual_tot[c][y]
            ref = sums[c] if ok[c] else None
            rel = abs(main - ref) / ref if (main is not None and ref) else None
            centroid_rows.append({"geo_id": c, "year": y, "main_mm": main, "centroid_mm": ref, "rel_diff": rel})

    # ---- cross-check 2: CHC annual product vs sum of monthly country means (same weights)
    annual_rows = []
    if fetch_checks:
        recs_a = fetch_annual_check_files(list(check_years), raw_dir=raw_dir)
        for y in check_years:
            name = f"chirps-v3.0.{y}.tif"
            arr, invalid = read_window(annual_dir_for(raw_dir) / name)
            for c in countries:
                sl = local(weights[c].window)
                mean, share = zonal_mean(arr[sl], weights[c], invalid[sl])
                main = annual_tot[c][y]
                rel = abs(main - mean) / mean if (main is not None and mean) else None
                annual_rows.append({"geo_id": c, "year": y, "monthly_sum_mm": main, "annual_product_mm": mean,
                                    "valid_share": share, "rel_diff": rel, "file_sha256": recs_a[name]["sha256"]})

    combined = sha256_of_manifest(files)
    inputs = {"chirps": combined, "boundaries": sha256_file(bpath),
              "cfg": hashlib.sha256(json.dumps(cfg, sort_keys=True, default=str).encode()).hexdigest(),
              "crop_grids": sorted((crop_grids or {}).items()),
              "calendars": hashlib.sha256(json.dumps(calendars or {}, sort_keys=True).encode()).hexdigest()}
    run_id = hashlib.sha256(json.dumps(inputs, sort_keys=True).encode()).hexdigest()[:12]
    out = out_root / run_id
    out.mkdir(parents=True, exist_ok=True)

    import pyarrow as pa
    import pyarrow.parquet as pq

    pq.write_table(pa.Table.from_pylist(facts), out / "facts.parquet")
    with (out / "monthly.csv").open("w", encoding="utf-8") as fh:
        fh.write("geo_id,weighting,year,month,value_mm,valid_share\n")
        for c in countries:
            for (y, m), r in sorted(monthly[c].items()):
                v = "" if r["value"] is None else f"{r['value']:.4f}"
                fh.write(f"{c},land,{y},{m},{v},{r['valid_share']:.4f}\n")
        for (c, crop), mon in sorted(monthly_crop.items()):
            for (y, m), v in sorted(mon.items()):
                fh.write(f"{c},{crop},{y},{m},{'' if v is None else f'{v:.4f}'},\n")

    country_months = sum(len(monthly[c]) for c in countries)
    rejected_months = sum(1 for c in countries for r in monthly[c].values() if r["value"] is None)
    min_valid = min((r["valid_share"] for c in countries for r in monthly[c].values()), default=None)
    rels_c = [r["rel_diff"] for r in centroid_rows if r["rel_diff"] is not None]
    rels_a = [r["rel_diff"] for r in annual_rows if r["rel_diff"] is not None]
    published = sorted({f["geo_id"] for f in facts if f["value"] is not None
                        and not (isinstance(f["value"], float) and math.isnan(f["value"]))})
    report = {
        "run_id": run_id,
        "generated_at_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": {"id": "chirps", "version": cfg["version"], "index_url": cfg["index_url"],
                   "files": len(files), "combined_sha256": combined, "years": [y0, y1],
                   "retrieved_first_utc": min(f["retrieved_at_utc"] for f in files.values()),
                   "retrieved_last_utc": max(f["retrieved_at_utc"] for f in files.values())},
        "inputs": inputs,
        "boundaries": {"file": bpath.name, "sha256": sha256_file(bpath)},
        "pilot": {**{k: v for k, v in cov.items() if k != "countries"}, "countries": published},
        "countries": {c: {"ne_name": geoms[c]["ne_name"], "iso2": geoms[c]["iso2"],
                          "area_km2_weighted": weights[c].total_area_km2,
                          "cells": int((weights[c].fraction > 0).sum())} for c in countries},
        "excluded": excluded,
        "method": method,
        "qa": {
            "months_processed": (y1 - y0 + 1) * 12,
            "country_months": country_months,
            "country_months_rejected_low_coverage": rejected_months,
            "countries_without_any_value": sorted(set(countries) - set(published)),
            "min_valid_area_share": min_valid,
            "unexpected_negative_cells": negative_cells,
            "baselines": baselines,
            "jjas_regimes": regimes,
            "spi_fits": fits,
            "spi_fits_rejected": {k: v["reason"] for k, v in fits.items() if not v["accepted"]},
            "spi_mle_crosscheck_max_abs_diff": max((v["mle_max_abs_diff"] for v in fits.values()
                                                    if v.get("mle_max_abs_diff") is not None), default=None),
            "crop_seasons": season_rows,
            "crop_area_ha": {f"{c}/{crop}": v for (c, crop), v in crop_area.items()},
            "centroid_check": {"rows": centroid_rows, "max_rel_diff": max(rels_c) if rels_c else None,
                               "median_rel_diff": float(np.median(rels_c)) if rels_c else None},
            "annual_product_check": {"rows": annual_rows, "max_rel_diff": max(rels_a) if rels_a else None,
                                     "median_rel_diff": float(np.median(rels_a)) if rels_a else None},
        },
        "facts": len(facts),
        "facts_with_value": sum(1 for f in facts if f["value"] is not None
                                and not (isinstance(f["value"], float) and math.isnan(f["value"]))),
    }
    (out / "report.json").write_text(json.dumps(report, indent=1, default=str))
    (out_root / "LATEST").write_text(run_id + "\n")
    return out
