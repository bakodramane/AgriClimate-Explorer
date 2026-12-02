"""CROPGRIDS adapter: verifies the figshare archive (size and MD5 from the article metadata) and extracts
the NetCDF grids for the configured crops.

On-disk contract (git-ignored):
    data/raw/cropgrids/v1.08/CROPGRIDSv1.08_NC_maps.zip
    data/interim/cropgrids/v1.08/CROPGRIDSv1.08_NC_maps/CROPGRIDSv1.08_<crop>.nc
"""

from __future__ import annotations

import hashlib
import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from ..archive import safe_extract
from ..config import CONFIG_DIR, INTERIM_DIR, RAW_DIR, load_yaml
from ..net import download_file, fetch_bytes
from .faostat import SourceAccessError


@lru_cache(maxsize=1)
def cropgrids_config() -> dict[str, Any]:
    return load_yaml(CONFIG_DIR / "sources" / "cropgrids.yml")


def _md5(path: Path) -> str:
    h = hashlib.md5()  # noqa: S324 - integrity check against the provider's published MD5, not security
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def archive_path(raw_dir: Path = RAW_DIR) -> Path:
    return raw_dir / "cropgrids" / "v1.08" / cropgrids_config()["archive"]["name"]


def fetch_cropgrids(*, raw_dir: Path = RAW_DIR) -> dict[str, Any]:
    cfg = cropgrids_config()
    arch = cfg["archive"]
    meta = json.loads(fetch_bytes(cfg["article_api"], allowed_hosts=cfg["allowed_download_hosts"]))
    files = {f["name"]: f for f in meta.get("files", [])}
    f = files.get(arch["name"])
    if not f:
        raise SourceAccessError(f"{arch['name']} not listed in the figshare article")
    if f.get("computed_md5") != arch["md5"] or int(f.get("size", 0)) != arch["bytes"]:
        raise SourceAccessError("figshare metadata no longer matches the configured CROPGRIDS archive; review first")
    dest = archive_path(raw_dir)
    if not (dest.exists() and dest.stat().st_size == arch["bytes"] and _md5(dest) == arch["md5"]):
        download_file(f["download_url"], dest, allowed_hosts=cfg["allowed_download_hosts"],
                      max_bytes=arch["bytes"] + 1024)
        if _md5(dest) != arch["md5"]:
            dest.unlink()
            raise SourceAccessError("CROPGRIDS archive MD5 mismatch; file removed")
    return {"archive": dest.name, "md5": arch["md5"], "licence": meta.get("license", {}).get("name"),
            "version": meta.get("version"), "doi": meta.get("doi")}


def crop_grid_paths(*, raw_dir: Path = RAW_DIR, interim_dir: Path = INTERIM_DIR) -> dict[str, Path]:
    """Extract (once) and return the NetCDF path per AgriClimate crop id."""
    cfg = cropgrids_config()
    arch = archive_path(raw_dir)
    if not arch.exists():
        raise SourceAccessError("CROPGRIDS archive missing; run `python -m pipeline fetch --source cropgrids`")
    out = interim_dir / "cropgrids" / "v1.08"
    members = {c: f"CROPGRIDSv1.08_NC_maps/CROPGRIDSv1.08_{name}.nc" for c, name in cfg["crops"].items()}
    missing = [m for m in members.values() if not (out / m).exists()]
    if missing:
        if arch.stat().st_size != cfg["archive"]["bytes"] or _md5(arch) != cfg["archive"]["md5"]:
            raise SourceAccessError("CROPGRIDS archive MD5 mismatch")
        safe_extract(arch, out, members=missing, allowed={".nc", ".pdf", ".txt", ".csv", ".xlsx"})
    return {c: out / m for c, m in members.items()}
