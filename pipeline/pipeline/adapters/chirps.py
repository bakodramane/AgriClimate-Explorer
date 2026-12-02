"""CHIRPS adapter: lists the official directory index, downloads monthly GeoTIFFs with checksums.

On-disk contract (git-ignored):
    data/raw/chirps/v3.0/monthly/africa/chirps-v3.0.YYYY.MM.tif
    data/raw/chirps/v3.0/monthly/africa/source.json   per-file sha256, size, server timestamp, retrieval time
    data/raw/naturalearth/ne_50m_admin_0_countries.geojson   analysis boundaries (pinned sha256)
"""

from __future__ import annotations

import html
import json
import logging
import re
import time
from datetime import UTC, datetime
from functools import lru_cache
from pathlib import Path
from typing import Any

from ..config import CONFIG_DIR, RAW_DIR, load_yaml
from ..net import DownloadError, download_file, fetch_bytes, sha256_file
from .faostat import SourceAccessError

log = logging.getLogger(__name__)
TIFF_MAGIC = (b"II*\x00", b"MM\x00*")
POLITE_DELAY_S = 1.0  # pause between file downloads to respect the provider's rate limits


@lru_cache(maxsize=1)
def chirps_config() -> dict[str, Any]:
    return load_yaml(CONFIG_DIR / "sources" / "chirps.yml")


def raw_dir_for(raw_dir: Path = RAW_DIR) -> Path:
    return raw_dir / "chirps" / "v3.0" / "monthly" / "africa"


def parse_index(page: str, pattern: str) -> list[dict[str, Any]]:
    """Extract file names from an Apache-style directory listing; only names matching `pattern`."""
    rx = re.compile(pattern)
    out = []
    for href in re.findall(r'href="([^"?#]+)"', page):
        name = html.unescape(href).rsplit("/", 1)[-1]
        m = rx.match(name)
        if m:
            out.append({"file": name, "year": int(m.group(1)), "month": int(m.group(2))})
    uniq = {f["file"]: f for f in out}
    return sorted(uniq.values(), key=lambda f: (f["year"], f["month"]))


def fetch_chirps(*, raw_dir: Path = RAW_DIR, year_from: int | None = None, year_to: int | None = None,
                 dry_run: bool = False, index_bytes: bytes | None = None) -> dict[str, Any]:
    cfg = chirps_config()
    y0, y1 = cfg["years"]
    y0 = year_from or y0
    y1 = year_to or y1
    try:
        page = (index_bytes or fetch_bytes(cfg["index_url"], allowed_hosts=cfg["allowed_download_hosts"])).decode(
            "utf-8", "replace")
    except DownloadError as exc:
        raise SourceAccessError(f"CHIRPS index unreachable ({exc}); allow data.chc.ucsb.edu or copy the "
                                "files into data/raw/chirps/v3.0/monthly/africa/") from exc
    files = [f for f in parse_index(page, cfg["file_pattern"]) if y0 <= f["year"] <= y1]
    expected = (y1 - y0 + 1) * 12
    if len(files) != expected:
        have = {(f["year"], f["month"]) for f in files}
        missing = [f"{y}-{m:02d}" for y in range(y0, y1 + 1) for m in range(1, 13) if (y, m) not in have]
        raise SourceAccessError(f"CHIRPS index lists {len(files)} of {expected} monthly files; missing {missing[:12]}")
    dest_dir = raw_dir_for(raw_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)
    meta_path = dest_dir / "source.json"
    previous = json.loads(meta_path.read_text())["files"] if meta_path.exists() else {}
    records: dict[str, Any] = dict(previous)
    downloaded = skipped = adopted = 0
    summary = {"source_id": "chirps", "version": cfg["version"], "index_url": cfg["index_url"],
               "years": [y0, y1], "files_listed": len(files), "dry_run": dry_run}

    def save() -> None:
        # Written after every file so an interrupted run (e.g. HTTP 429) resumes without re-downloading.
        kept = {f["file"]: records[f["file"]] for f in files if f["file"] in records}
        meta_path.write_text(json.dumps({**summary, "complete": len(kept) == len(files),
                                         "combined_sha256": sha256_of_manifest(kept), "files": kept}, indent=1))

    for f in files:
        dest = dest_dir / f["file"]
        prev = previous.get(f["file"])
        if prev and dest.exists() and sha256_file(dest) == prev["sha256"]:
            skipped += 1
            continue
        if dry_run:
            continue
        if dest.exists() and not prev:
            # Complete file from an interrupted run: downloads land in *.part and are renamed only when
            # finished, so a file under its final name is whole. Verify it is a readable TIFF and record it.
            with dest.open("rb") as fh:
                magic_ok = fh.read(4) in TIFF_MAGIC
            if magic_ok:
                records[f["file"]] = {"sha256": sha256_file(dest), "bytes": dest.stat().st_size, "year": f["year"],
                                      "month": f["month"], "adopted_from_interrupted_run": True,
                                      "retrieved_at_utc": datetime.fromtimestamp(dest.stat().st_mtime, UTC)
                                      .strftime("%Y-%m-%dT%H:%M:%SZ")}
                adopted += 1
                save()
                continue
            dest.unlink()
        url = cfg["index_url"] + f["file"]
        sha = download_file(url, dest, allowed_hosts=cfg["allowed_download_hosts"], max_bytes=cfg["max_file_bytes"],
                            retries=6)
        with dest.open("rb") as fh:
            if fh.read(4) not in TIFF_MAGIC:
                dest.unlink()
                raise SourceAccessError(f"{f['file']} is not a TIFF file; refusing it")
        records[f["file"]] = {"sha256": sha, "bytes": dest.stat().st_size, "year": f["year"], "month": f["month"],
                              "retrieved_at_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")}
        downloaded += 1
        save()
        if downloaded % 60 == 0:
            log.info("CHIRPS: %d files downloaded", downloaded)
        time.sleep(POLITE_DELAY_S)
    summary.update({"downloaded": downloaded, "skipped": skipped, "adopted": adopted})
    if not dry_run:
        save()
        summary["combined_sha256"] = json.loads(meta_path.read_text())["combined_sha256"]
    return summary


def sha256_of_manifest(records: dict[str, Any]) -> str:
    import hashlib

    h = hashlib.sha256()
    for name in sorted(records):
        h.update(f"{name}:{records[name]['sha256']}\n".encode())
    return h.hexdigest()


def fetch_boundaries(*, raw_dir: Path = RAW_DIR) -> Path:
    b = chirps_config()["analysis_boundaries"]
    dest = raw_dir / "naturalearth" / Path(b["url"]).name
    if dest.exists() and sha256_file(dest) == b["sha256"]:
        return dest
    download_file(b["url"], dest, allowed_hosts=b["allowed_download_hosts"], max_bytes=50 * 1024 * 1024,
                  expected_sha256=b["sha256"])
    return dest


ANNUAL_INDEX = "https://data.chc.ucsb.edu/products/CHIRPS/v3.0/annual/africa/tifs/"


def annual_dir_for(raw_dir: Path = RAW_DIR) -> Path:
    return raw_dir / "chirps" / "v3.0" / "annual" / "africa"


def fetch_annual_check_files(years: list[int], *, raw_dir: Path = RAW_DIR) -> dict[str, Any]:
    """Download CHC's own annual Africa totals for selected years (used only as a cross-check)."""
    cfg = chirps_config()
    dest_dir = annual_dir_for(raw_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)
    meta_path = dest_dir / "source.json"
    records = json.loads(meta_path.read_text())["files"] if meta_path.exists() else {}
    for y in years:
        name = f"chirps-v3.0.{int(y)}.tif"
        dest = dest_dir / name
        if name in records and dest.exists() and sha256_file(dest) == records[name]["sha256"]:
            continue
        sha = download_file(ANNUAL_INDEX + name, dest, allowed_hosts=cfg["allowed_download_hosts"],
                            max_bytes=cfg["max_file_bytes"])
        with dest.open("rb") as fh:
            if fh.read(4) not in TIFF_MAGIC:
                dest.unlink()
                raise SourceAccessError(f"{name} is not a TIFF file; refusing it")
        records[name] = {"sha256": sha, "bytes": dest.stat().st_size, "year": int(y),
                         "retrieved_at_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")}
    meta_path.write_text(json.dumps({"index_url": ANNUAL_INDEX, "files": records}, indent=1))
    return records
