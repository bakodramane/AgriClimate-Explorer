"""Command-line interface: ``python -m pipeline <command>``."""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

from . import build as build_mod
from .adapters import faostat
from .config import PROCESSED_DIR, RAW_DIR, RELEASES_DIR


def _latest_release() -> Path:
    candidates = sorted((p for p in RELEASES_DIR.iterdir() if p.is_dir()), key=lambda p: p.stat().st_mtime)
    if not candidates:
        raise SystemExit("no release found; run `python -m pipeline build` first")
    return candidates[-1]


def cmd_fetch(args: argparse.Namespace) -> int:
    if args.source == "chirps":
        from .adapters import chirps

        try:
            res = chirps.fetch_chirps(year_from=args.year_from, year_to=args.year_to, dry_run=args.dry_run)
            if not args.dry_run:
                res["boundaries"] = str(chirps.fetch_boundaries())
        except faostat.SourceAccessError as exc:
            print(f"BLOCKED: {exc}", file=sys.stderr)
            return 3
        print(json.dumps(res, indent=2))
        return 0
    if args.source in ("crop_calendar", "cropgrids"):
        try:
            if args.source == "crop_calendar":
                from .adapters.crop_calendar import fetch_calendars

                res = fetch_calendars()
            else:
                from .adapters.cropgrids import fetch_cropgrids

                res = fetch_cropgrids()
        except faostat.SourceAccessError as exc:
            print(f"BLOCKED: {exc}", file=sys.stderr)
            return 3
        print(json.dumps(res, indent=2))
        return 0
    if args.source != "faostat":
        print(f"source {args.source!r} has no adapter yet (see docs/DATA_SOURCES.md)", file=sys.stderr)
        return 2
    domains = args.domains.split(",") if args.domains else build_mod.required_domains()
    try:
        if args.mode == "bulk":
            res = faostat.fetch_bulk(domains, dry_run=args.dry_run)
        elif args.mode == "local":
            if not args.input:
                print("--input is required with --mode local", file=sys.stderr)
                return 2
            res = faostat.import_local(domains, Path(args.input), dry_run=args.dry_run)
        else:
            faostat.fetch_api()
            return 2
    except faostat.SourceAccessError as exc:
        print(f"BLOCKED: {exc}", file=sys.stderr)
        return 3
    print(json.dumps(res, indent=2))
    return 0


def cmd_build(args: argparse.Namespace) -> int:
    from .release import make_release

    raw = Path(args.raw_dir) if args.raw_dir else RAW_DIR
    out = build_mod.build(
        raw, profile=args.profile,
        crop_ids=args.crops.split(",") if args.crops else None,
        year_from=args.year_from, year_to=args.year_to,
    )
    report = json.loads((out / "build_report.json").read_text())
    print(json.dumps({k: report[k] for k in ("build_id", "profile", "synthetic", "fact_rows",
                                             "fact_rows_with_value", "critical")}, indent=2))
    rel = make_release(out)
    print(f"release staged at {rel}")
    return 1 if report["critical"] else 0


def cmd_validate(args: argparse.Namespace) -> int:
    from .validation.checks import validate_release

    rel = Path(args.release) if args.release and args.release != "staging" else _latest_release()
    manifest = json.loads((rel / "manifest.json").read_text())
    build_report_path = PROCESSED_DIR / manifest["build_id"] / "build_report.json"
    build_report = json.loads(build_report_path.read_text()) if build_report_path.exists() else None
    raw = Path(args.raw_dir) if args.raw_dir else RAW_DIR
    res = validate_release(rel, production=not args.fixture, raw_dir=raw, build_report=build_report)
    print(json.dumps({"release_id": res["release_id"], "passed": res["passed"], **res["summary"],
                      "reconciled": len(res["reconciliation"])}, indent=2))
    print(f"report: {rel / 'validation_report.md'}")
    return 0 if res["passed"] else 1


def cmd_publish(args: argparse.Namespace) -> int:
    from .publish import PublishError, publish, rollback

    try:
        if args.rollback:
            print(json.dumps(rollback(), indent=2))
            return 0
        rel = Path(args.release) if args.release else _latest_release()
        print(json.dumps(publish(rel), indent=2))
    except PublishError as exc:
        print(f"REFUSED: {exc}", file=sys.stderr)
        return 1
    return 0


def cmd_validate_country(args: argparse.Namespace) -> int:
    from .validation.country_pack import validate_country_pack

    res = validate_country_pack(Path(args.path), publication=args.publication)
    print(json.dumps(res["summary"], indent=2))
    for e in res["errors"][:50]:
        print(f"ERROR  {e['file']}:{e.get('row', '-')}: {e['message']}")
    for w in res["warnings"][:50]:
        print(f"WARN   {w['file']}:{w.get('row', '-')}: {w['message']}")
    return 0 if res["valid"] else 1


def cmd_climate(args: argparse.Namespace) -> int:
    from .climate import ClimateError, run_chirps_pilot

    try:
        out = run_chirps_pilot(fetch_checks=not args.no_checks)
    except ClimateError as exc:
        print(f"FAILED: {exc}", file=sys.stderr)
        return 1
    rep = json.loads((out / "report.json").read_text())
    qa = rep["qa"]
    print(json.dumps({"run_id": rep["run_id"], "facts": rep["facts"], "facts_with_value": rep["facts_with_value"],
                      "country_months_rejected_low_coverage": qa["country_months_rejected_low_coverage"],
                      "min_valid_area_share": qa["min_valid_area_share"],
                      "centroid_check_max_rel_diff": qa["centroid_check"]["max_rel_diff"],
                      "annual_product_check_max_rel_diff": qa["annual_product_check"]["max_rel_diff"]}, indent=2))
    print(f"outputs: {out}")
    return 0


def cmd_fixtures(args: argparse.Namespace) -> int:
    from .fixtures import write_fixture_sources

    out = write_fixture_sources(Path(args.out))
    print(f"SYNTHETIC fixture sources written to {out}")
    return 0


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    p = argparse.ArgumentParser(prog="python -m pipeline", description="AgriClimate Explorer data pipeline")
    sub = p.add_subparsers(dest="command", required=True)

    f = sub.add_parser("fetch", help="download or register source files")
    f.add_argument("--source", default="faostat")
    f.add_argument("--mode", choices=["bulk", "local", "api"], default="bulk")
    f.add_argument("--input", help="directory containing official bulk ZIPs (local mode)")
    f.add_argument("--domains", help="comma-separated FAOSTAT domain codes (default: all required)")
    f.add_argument("--dry-run", action="store_true")
    f.add_argument("--year-from", type=int, help="CHIRPS: first year (default from config)")
    f.add_argument("--year-to", type=int, help="CHIRPS: last year (default from config)")
    f.set_defaults(func=cmd_fetch)

    b = sub.add_parser("build", help="standardise sources into canonical facts and stage a release")
    b.add_argument("--profile", choices=["global-mvp", "fixture"], default="global-mvp")
    b.add_argument("--raw-dir", help="override raw data directory (fixtures)")
    b.add_argument("--crops", help="comma-separated crop ids for a bounded smoke build")
    b.add_argument("--year-from", type=int)
    b.add_argument("--year-to", type=int)
    b.set_defaults(func=cmd_build)

    v = sub.add_parser("validate", help="validate a staged release")
    v.add_argument("--release", default="staging", help="release directory or 'staging' (latest)")
    v.add_argument("--raw-dir")
    v.add_argument("--fixture", action="store_true", help="non-production validation (fixtures)")
    v.set_defaults(func=cmd_validate)

    pb = sub.add_parser("publish", help="promote a validated release to frontend/public/data")
    pb.add_argument("--target", choices=["local"], default="local")
    pb.add_argument("--release")
    pb.add_argument("--rollback", action="store_true")
    pb.set_defaults(func=cmd_publish)

    vc = sub.add_parser("validate-country", help="validate a country data pack")
    vc.add_argument("--path", required=True)
    vc.add_argument("--publication", action="store_true", help="apply publication gates (rejects synthetic)")
    vc.set_defaults(func=cmd_validate_country)

    cl = sub.add_parser("climate", help="aggregate CHIRPS rasters for the configured pilot (needs --group geo)")
    cl.add_argument("--source", choices=["chirps"], default="chirps")
    cl.add_argument("--no-checks", action="store_true", help="skip downloading CHC annual files for cross-checks")
    cl.set_defaults(func=cmd_climate)

    fx = sub.add_parser("fixtures", help="write deterministic SYNTHETIC FAOSTAT-shaped test sources")
    fx.add_argument("--out", required=True)
    fx.set_defaults(func=cmd_fixtures)

    args = p.parse_args(argv)
    return args.func(args)
