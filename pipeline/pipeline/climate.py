"""CHIRPS precipitation pilot: monthly rasters -> country annual/seasonal totals and baseline anomalies.

Rules (docs/METHODOLOGY.md §10):
  * monthly country value = area-weighted mean of valid cells (zonal.py); rejected if the valid share of
    the country's weighted area is below `min_valid_area_share` (0.8);
  * annual (Jan–Dec) and seasonal (June–September) totals only when every month in the period is valid —
    missing months are never filled;
  * baseline 1991–2020 only when at least 27 of the 30 years are valid; otherwise no anomaly;
  * relative anomaly = 100 x (P - mean) / mean, only for mean > 0;
  * standardised anomaly = (P - mean) / sd (sample sd, ddof=1), only for sd > 0. It is a simple z-score,
    not SPI (no distribution fitting).
Outputs (git-ignored): data/processed/climate/<run_id>/facts.parquet, monthly.csv, report.json.
"""

from __future__ import annotations

import hashlib
import json
import logging
import math
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np

from .adapters.chirps import annual_dir_for, chirps_config, fetch_annual_check_files, raw_dir_for, sha256_of_manifest
from .config import PROCESSED_DIR, RAW_DIR
from .net import sha256_file

log = logging.getLogger(__name__)

INDICATORS = {
    "precip_annual_total": ("annual", "total", "mm"),
    "precip_annual_anomaly_pct": ("annual", "pct", "%"),
    "precip_jjas_total": ("jjas", "total", "mm"),
    "precip_jjas_anomaly_pct": ("jjas", "pct", "%"),
    "precip_jjas_zscore": ("jjas", "z", "z"),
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


def load_pilot_geometries(boundaries_path: Path, m49_codes: list[str]) -> dict[str, Any]:
    from shapely.geometry import shape
    from shapely.validation import make_valid

    data = json.loads(boundaries_path.read_text(encoding="utf-8"))
    found: dict[str, Any] = {}
    for f in data["features"]:
        code = str(f["properties"].get("ISO_N3", "")).zfill(3)
        if code in m49_codes:
            g = shape(f["geometry"])
            if not g.is_valid:
                g = make_valid(g)
            found[code] = {"geom": g, "ne_name": f["properties"].get("NAME")}
    missing = sorted(set(m49_codes) - set(found))
    if missing:
        raise ClimateError(f"pilot countries without analysis boundary (by M49/ISO_N3): {missing}")
    return found


def run_chirps_pilot(*, raw_dir: Path = RAW_DIR, out_root: Path = PROCESSED_DIR / "climate",
                     check_years: tuple[int, ...] = (1985, 1995, 2005, 2015, 2025),
                     fetch_checks: bool = True, cfg: dict[str, Any] | None = None) -> Path:
    import rasterio
    from rasterio import windows

    from .transforms.zonal import centroid_mean, zonal_mean, zone_weights

    cfg = cfg or chirps_config()
    grid = cfg["grid"]
    method = cfg["method"]
    y0, y1 = cfg["years"]
    src_dir = raw_dir_for(raw_dir)
    meta_path = src_dir / "source.json"
    if not meta_path.exists():
        raise ClimateError("no registered CHIRPS files; run `python -m pipeline fetch --source chirps`")
    meta = json.loads(meta_path.read_text())
    files = meta["files"]
    expected = {f"chirps-v3.0.{y}.{m:02d}.tif" for y in range(y0, y1 + 1) for m in range(1, 13)}
    missing = sorted(expected - set(files))
    if missing:
        raise ClimateError(f"{len(missing)} monthly CHIRPS files missing, e.g. {missing[:5]}")
    bpath = raw_dir / "naturalearth" / Path(cfg["analysis_boundaries"]["url"]).name
    if not bpath.exists() or sha256_file(bpath) != cfg["analysis_boundaries"]["sha256"]:
        raise ClimateError("analysis boundaries missing or checksum mismatch; run fetch --source chirps")

    countries = cfg["pilot"]["countries"]
    geoms = load_pilot_geometries(bpath, countries)
    transform = rasterio.Affine(grid["resolution"], 0, grid["west"], 0, -grid["resolution"], grid["north"])
    # Use the files' own transform (their resolution is stored as 0.05000000074505806).
    first = src_dir / f"chirps-v3.0.{y0}.01.tif"
    with rasterio.open(first) as ds:
        _check_grid(ds, grid, first.name)
        transform = ds.transform
        shape = (ds.height, ds.width)
    weights = {c: zone_weights(geoms[c]["geom"], transform, shape, subsample=method["subsample"]) for c in countries}
    union = windows.union(*[w.window for w in weights.values()])
    union = windows.Window(int(union.col_off), int(union.row_off), int(union.width), int(union.height))
    nodata_values = np.array(grid["nodata_values"], dtype="float32")

    def local(c: str):
        w = weights[c].window
        return (slice(int(w.row_off - union.row_off), int(w.row_off - union.row_off + w.height)),
                slice(int(w.col_off - union.col_off), int(w.col_off - union.col_off + w.width)))

    def read_window(path: Path):
        with rasterio.open(path) as ds:
            _check_grid(ds, grid, path.name)
            arr = ds.read(1, window=union).astype("float64")
        invalid = ~np.isfinite(arr) | np.isin(arr, nodata_values) | (arr < 0)
        return arr, invalid

    monthly: dict[str, dict[tuple[int, int], dict[str, float | None]]] = {c: {} for c in countries}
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
                sl = local(c)
                mean, share = zonal_mean(arr[sl], weights[c], invalid[sl])
                ok = mean is not None and share >= method["min_valid_area_share"]
                monthly[c][(y, m)] = {"value": mean if ok else None, "valid_share": share}
    if checksum_failures:
        raise ClimateError(f"checksum mismatch for {len(checksum_failures)} files, e.g. {checksum_failures[:3]}")

    season = method["season"]["months"]
    b0, b1, bmin = method["baseline"]["start"], method["baseline"]["end"], method["baseline"]["min_valid_years"]
    totals: dict[str, dict[str, dict[int, float | None]]] = {c: {"annual": {}, "jjas": {}} for c in countries}
    for c in countries:
        for y in range(y0, y1 + 1):
            for key, months in (("annual", range(1, 13)), ("jjas", season)):
                vals = [monthly[c][(y, m)]["value"] for m in months]
                totals[c][key][y] = None if any(v is None for v in vals) else float(sum(vals))

    baselines: dict[str, dict[str, dict[str, Any]]] = {}
    facts = []
    for c in countries:
        baselines[c] = {}
        for key in ("annual", "jjas"):
            base_vals = [totals[c][key][y] for y in range(b0, b1 + 1) if totals[c][key][y] is not None]
            n = len(base_vals)
            if n >= bmin:
                mean = float(np.mean(base_vals))
                sd = float(np.std(base_vals, ddof=1))
            else:
                mean = sd = None
            baselines[c][key] = {"valid_years": n, "mean_mm": mean, "sd_mm": sd, "usable": n >= bmin}
            for y in range(y0, y1 + 1):
                p = totals[c][key][y]
                pct = 100 * (p - mean) / mean if (p is not None and mean and mean > 0) else None
                # Floating-point spread of a constant series is ~1e-15, not 0: treat tiny sd as zero.
                sd_ok = sd is not None and mean is not None and sd > 1e-9 * max(1.0, abs(mean))
                z = (p - mean) / sd if (p is not None and sd_ok) else None
                for ind, (k, kind, unit) in INDICATORS.items():
                    if k != key:
                        continue
                    v = p if kind == "total" else pct if kind == "pct" else z
                    facts.append({"geo_id": c, "indicator_id": ind, "year": y, "value": v, "unit": unit,
                                  "baseline_id": None if kind == "total" else method["baseline"]["id"]})

    # Cross-check 1: independent centroid-in-polygon, unweighted means of annual totals (different code path).
    centroid_rows = []
    for y in check_years:
        sums = {c: 0.0 for c in countries}
        ok = {c: True for c in countries}
        for m in range(1, 13):
            arr, invalid = read_window(src_dir / f"chirps-v3.0.{y}.{m:02d}.tif")
            for c in countries:
                sl = local(c)
                v = centroid_mean(arr[sl], geoms[c]["geom"], windows.transform(weights[c].window, transform),
                                  invalid[sl])
                if v is None:
                    ok[c] = False
                else:
                    sums[c] += v
        for c in countries:
            main = totals[c]["annual"][y]
            ref = sums[c] if ok[c] else None
            rel = abs(main - ref) / ref if (main is not None and ref) else None
            centroid_rows.append({"geo_id": c, "year": y, "main_mm": main, "centroid_mm": ref, "rel_diff": rel})

    # Cross-check 2: CHC's own annual product vs our sum of monthly country means (same zonal weights).
    annual_rows = []
    if fetch_checks:
        recs = fetch_annual_check_files(list(check_years), raw_dir=raw_dir)
        for y in check_years:
            name = f"chirps-v3.0.{y}.tif"
            arr, invalid = read_window(annual_dir_for(raw_dir) / name)
            for c in countries:
                sl = local(c)
                mean, share = zonal_mean(arr[sl], weights[c], invalid[sl])
                main = totals[c]["annual"][y]
                rel = abs(main - mean) / mean if (main is not None and mean) else None
                annual_rows.append({"geo_id": c, "year": y, "monthly_sum_mm": main, "annual_product_mm": mean,
                                    "valid_share": share, "rel_diff": rel, "file_sha256": recs[name]["sha256"]})

    combined = sha256_of_manifest(files)
    cfg_hash = hashlib.sha256(json.dumps(cfg, sort_keys=True, default=str).encode()).hexdigest()
    run_id = hashlib.sha256((combined + cfg_hash + sha256_file(bpath)).encode()).hexdigest()[:12]
    out = out_root / run_id
    out.mkdir(parents=True, exist_ok=True)

    import pyarrow as pa
    import pyarrow.parquet as pq

    pq.write_table(pa.Table.from_pylist(facts), out / "facts.parquet")
    with (out / "monthly.csv").open("w", encoding="utf-8") as fh:
        fh.write("geo_id,year,month,value_mm,valid_share\n")
        for c in countries:
            for (y, m), r in sorted(monthly[c].items()):
                v = "" if r["value"] is None else f"{r['value']:.4f}"
                fh.write(f"{c},{y},{m},{v},{r['valid_share']:.4f}\n")
    rejected_months = sum(1 for c in countries for r in monthly[c].values() if r["value"] is None)
    min_share = min(r["valid_share"] for c in countries for r in monthly[c].values())
    rels_c = [r["rel_diff"] for r in centroid_rows if r["rel_diff"] is not None]
    rels_a = [r["rel_diff"] for r in annual_rows if r["rel_diff"] is not None]
    report = {
        "run_id": run_id,
        "generated_at_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": {"id": "chirps", "version": cfg["version"], "index_url": cfg["index_url"],
                   "files": len(files), "combined_sha256": combined, "years": [y0, y1],
                   "retrieved_first_utc": min(f["retrieved_at_utc"] for f in files.values()),
                   "retrieved_last_utc": max(f["retrieved_at_utc"] for f in files.values())},
        "boundaries": {"file": bpath.name, "sha256": sha256_file(bpath)},
        "pilot": cfg["pilot"],
        "countries": {c: {"ne_name": geoms[c]["ne_name"], "area_km2_weighted": weights[c].total_area_km2,
                          "cells": int((weights[c].fraction > 0).sum())} for c in countries},
        "method": method,
        "qa": {
            "months_processed": (y1 - y0 + 1) * 12,
            "country_months": (y1 - y0 + 1) * 12 * len(countries),
            "country_months_rejected_low_coverage": rejected_months,
            "min_valid_area_share": min_share,
            "unexpected_negative_cells": negative_cells,
            "baselines": baselines,
            "centroid_check": {"rows": centroid_rows, "max_rel_diff": max(rels_c) if rels_c else None,
                               "median_rel_diff": float(np.median(rels_c)) if rels_c else None},
            "annual_product_check": {"rows": annual_rows, "max_rel_diff": max(rels_a) if rels_a else None,
                                     "median_rel_diff": float(np.median(rels_a)) if rels_a else None},
        },
        "facts": len(facts),
        "facts_with_value": sum(1 for f in facts if f["value"] is not None and not math.isnan(f["value"])),
    }
    (out / "report.json").write_text(json.dumps(report, indent=1, default=str))
    (out_root / "LATEST").write_text(run_id + "\n")
    return out
