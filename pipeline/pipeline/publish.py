"""Atomic promotion of a validated release into the static frontend assets.

frontend/public/data/
    current.json                 {"release_id": ..., "previous": ...}  (swapped atomically)
    releases/<release_id>/...    immutable release directories
    geo/...                      boundary assets (built by frontend/scripts/build-boundaries.mjs)

Rollback = `python -m pipeline publish --rollback`, which points current.json at the previous release.
"""

from __future__ import annotations

import json
import os
import shutil
from pathlib import Path

from .config import FRONTEND_DATA_DIR


class PublishError(RuntimeError):
    pass


def _write_pointer(target: Path, pointer: dict) -> None:
    tmp = target.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(pointer, indent=2) + "\n")
    os.replace(tmp, target)


def publish(release_dir: Path, *, target_root: Path = FRONTEND_DATA_DIR, keep: int = 2) -> dict:
    report_path = release_dir / "validation_report.json"
    if not report_path.exists():
        raise PublishError("release has not been validated; run `python -m pipeline validate` first")
    report = json.loads(report_path.read_text())
    manifest = json.loads((release_dir / "manifest.json").read_text())
    if not report.get("passed"):
        raise PublishError(f"validation failed ({report['summary']}); refusing to publish")
    if not report.get("production"):
        raise PublishError("release was validated in non-production mode; refusing to publish")
    if manifest.get("bounded"):
        raise PublishError(f"bounded smoke build ({manifest['bounded']}) cannot be published; run a full build")
    if manifest.get("synthetic"):
        raise PublishError("synthetic fixture releases are never published to the app data directory")
    release_id = manifest["release_id"]
    releases = target_root / "releases"
    releases.mkdir(parents=True, exist_ok=True)
    final = releases / release_id
    staging = releases / f".{release_id}.staging"
    if staging.exists():
        shutil.rmtree(staging)
    shutil.copytree(release_dir, staging)
    if final.exists():
        shutil.rmtree(final)
    os.replace(staging, final)

    pointer_path = target_root / "current.json"
    previous = None
    if pointer_path.exists():
        cur = json.loads(pointer_path.read_text())
        previous = cur.get("release_id") if cur.get("release_id") != release_id else cur.get("previous")
    pointer = {"release_id": release_id, "previous": previous}
    _write_pointer(pointer_path, pointer)

    # Retain the current and previous release only (bounded repository size).
    keep_ids = {release_id, previous} - {None}
    removed = []
    for d in releases.iterdir():
        if d.is_dir() and not d.name.startswith(".") and d.name not in keep_ids and len(keep_ids) >= keep:
            shutil.rmtree(d)
            removed.append(d.name)
    return {"published": release_id, "previous": previous, "removed": removed}


def rollback(target_root: Path = FRONTEND_DATA_DIR) -> dict:
    pointer_path = target_root / "current.json"
    cur = json.loads(pointer_path.read_text())
    prev = cur.get("previous")
    if not prev or not (target_root / "releases" / prev).exists():
        raise PublishError("no previous release available for rollback")
    _write_pointer(pointer_path, {"release_id": prev, "previous": cur["release_id"]})
    return {"current": prev, "previous": cur["release_id"]}
