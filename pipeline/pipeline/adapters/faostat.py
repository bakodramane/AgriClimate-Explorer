"""FAOSTAT adapter: bulk (official ZIP downloads), local (pre-downloaded exports) and API modes.

All modes produce the same on-disk contract:

    data/raw/faostat/<DOMAIN>/<expected_file>     the official bulk ZIP (or a user-supplied copy)
    data/raw/faostat/<DOMAIN>/source.json         provenance: url, catalogue date, retrieval time, sha256

The build step only reads that contract, so it is independent of how files were obtained.
"""

from __future__ import annotations

import json
import logging
import shutil
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from ..archive import inspect_zip
from ..config import RAW_DIR, faostat_config
from ..net import DownloadError, download_file, fetch_bytes, sha256_file

log = logging.getLogger(__name__)


class SourceAccessError(RuntimeError):
    """Access to an upstream source is blocked or not permitted; message states the exact reason."""


def domain_dir(domain: str, raw_dir: Path = RAW_DIR) -> Path:
    return raw_dir / "faostat" / domain


def read_catalogue(*, catalogue_bytes: bytes | None = None) -> dict[str, dict[str, Any]]:
    cfg = faostat_config()
    if catalogue_bytes is None:
        try:
            catalogue_bytes = fetch_bytes(cfg["catalogue_url"], allowed_hosts=cfg["allowed_download_hosts"])
        except DownloadError as exc:
            raise SourceAccessError(
                f"FAOSTAT bulk catalogue unreachable ({exc}). Enable HTTPS access to "
                "bulks-faostat.fao.org, or download the ZIPs manually and run "
                "`python -m pipeline fetch --source faostat --mode local --input <dir>`."
            ) from exc
    data = json.loads(catalogue_bytes)
    return {d["DatasetCode"]: d for d in data["Datasets"]["Dataset"]}


def fetch_bulk(domains: list[str], *, dry_run: bool = False, raw_dir: Path = RAW_DIR,
               catalogue_bytes: bytes | None = None) -> list[dict[str, Any]]:
    cfg = faostat_config()
    catalogue = read_catalogue(catalogue_bytes=catalogue_bytes)
    results = []
    for code in domains:
        dcfg = cfg["domains"].get(code)
        if dcfg is None:
            raise ValueError(f"domain {code!r} is not configured in config/sources/faostat.yml")
        entry = catalogue.get(code)
        if entry is None:
            raise SourceAccessError(f"domain {code} no longer listed in the FAOSTAT bulk catalogue")
        url = entry["FileLocation"]
        if not url.endswith("/" + dcfg["expected_file"]):
            raise SourceAccessError(
                f"catalogue file for {code} changed: {url} (expected {dcfg['expected_file']}); "
                "review the schema before updating config/sources/faostat.yml"
            )
        dest = domain_dir(code, raw_dir) / dcfg["expected_file"]
        meta_path = dest.parent / "source.json"
        previous = json.loads(meta_path.read_text()) if meta_path.exists() else None
        record: dict[str, Any] = {
            "source_id": "faostat",
            "domain": code,
            "dataset_name": entry["DatasetName"],
            "url": url,
            "catalogue_date_update": entry.get("DateUpdate"),
            "catalogue_file_size": entry.get("FileSize"),
            "catalogue_file_rows": entry.get("FileRows"),
            "mode": "bulk",
        }
        if (previous and dest.exists() and previous.get("catalogue_date_update") == entry.get("DateUpdate")
                and sha256_file(dest) == previous.get("sha256")):
            log.info("%s unchanged since %s; skipping download", code, entry.get("DateUpdate"))
            results.append({**previous, "skipped": True})
            continue
        if dry_run:
            results.append({**record, "dry_run": True})
            continue
        try:
            sha = download_file(url, dest, allowed_hosts=cfg["allowed_download_hosts"])
        except DownloadError as exc:
            raise SourceAccessError(f"bulk download failed for {code}: {exc}") from exc
        inspect_zip(dest)
        record.update(
            {
                "retrieved_at_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "sha256": sha,
                "bytes": dest.stat().st_size,
                "file": dest.name,
            }
        )
        meta_path.write_text(json.dumps(record, indent=2) + "\n")
        results.append(record)
    return results


def import_local(domains: list[str], input_dir: Path, *, raw_dir: Path = RAW_DIR,
                 dry_run: bool = False) -> list[dict[str, Any]]:
    """Register maintainer-supplied official bulk ZIPs (e.g. downloaded on another machine)."""
    cfg = faostat_config()
    results = []
    for code in domains:
        dcfg = cfg["domains"][code]
        candidates = [p for p in input_dir.rglob(dcfg["expected_file"]) if p.is_file()]
        if not candidates:
            raise SourceAccessError(f"{dcfg['expected_file']} not found under {input_dir}")
        src = candidates[0]
        inspect_zip(src)
        sha = sha256_file(src)
        record = {
            "source_id": "faostat",
            "domain": code,
            "dataset_name": dcfg["title"],
            "url": f"https://bulks-faostat.fao.org/production/{dcfg['expected_file']}",
            "catalogue_date_update": None,
            "mode": "local",
            "local_source_path": src.name,
            "retrieved_at_utc": datetime.fromtimestamp(src.stat().st_mtime, UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "sha256": sha,
            "bytes": src.stat().st_size,
            "file": dcfg["expected_file"],
        }
        if not dry_run:
            dest = domain_dir(code, raw_dir) / dcfg["expected_file"]
            dest.parent.mkdir(parents=True, exist_ok=True)
            if src.resolve() != dest.resolve():
                shutil.copy2(src, dest)
            (dest.parent / "source.json").write_text(json.dumps(record, indent=2) + "\n")
        results.append(record)
    return results


def fetch_api(*_args: Any, **_kwargs: Any) -> None:
    """The FAOSTAT API requires authentication (HTTP 401 observed on 2026-12-01).

    The authentication scheme was not verified from official documentation during this
    implementation, so the adapter refuses to guess parameter names or token formats.
    """
    cfg = faostat_config()["api"]
    raise SourceAccessError(
        f"FAOSTAT API mode is disabled ({cfg['status']}). Base URL {cfg['base_url']} returned HTTP 401 "
        "without credentials. Use --mode bulk (no credentials needed) or --mode local."
    )
