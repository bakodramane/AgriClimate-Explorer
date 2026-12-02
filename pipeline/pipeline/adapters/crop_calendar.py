"""FAO Crop Calendar adapter: one JSON document per country, stored with checksums.

On-disk contract (git-ignored): data/raw/crop_calendar/<ISO2>.json and source.json
"""

from __future__ import annotations

import hashlib
import json
import re
import time
from datetime import UTC, datetime
from functools import lru_cache
from pathlib import Path
from typing import Any

from ..config import CONFIG_DIR, RAW_DIR, load_yaml
from ..net import DownloadError, fetch_bytes
from .faostat import SourceAccessError

ISO2 = re.compile(r"^[A-Z]{2}$")


@lru_cache(maxsize=1)
def calendar_config() -> dict[str, Any]:
    return load_yaml(CONFIG_DIR / "sources" / "crop_calendar.yml")


def calendar_dir(raw_dir: Path = RAW_DIR) -> Path:
    return raw_dir / "crop_calendar"


def fetch_calendars(iso2_codes: list[str] | None = None, *, raw_dir: Path = RAW_DIR) -> dict[str, Any]:
    cfg = calendar_config()
    hosts = cfg["allowed_download_hosts"]
    try:
        countries = json.loads(fetch_bytes(f"{cfg['api_base']}/countries", allowed_hosts=hosts))
    except (DownloadError, json.JSONDecodeError) as exc:
        raise SourceAccessError(f"FAO Crop Calendar unreachable ({exc}); allow api-cropcalendar.apps.fao.org") from exc
    available = sorted({c["id"] for c in countries if ISO2.match(str(c.get("id", "")))})
    wanted = [c for c in (iso2_codes or available) if c in available]
    out = calendar_dir(raw_dir)
    out.mkdir(parents=True, exist_ok=True)
    meta = {"api_base": cfg["api_base"], "countries_available": available, "files": {}, "failures": {}}
    for code in wanted:
        try:
            body = fetch_bytes(f"{cfg['api_base']}/countries/{code}/cropCalendar?language=en", allowed_hosts=hosts,
                               max_bytes=20 * 1024 * 1024, retries=3)
            data = json.loads(body)
        except (DownloadError, json.JSONDecodeError) as exc:
            # A failing country (e.g. persistent HTTP 503) is recorded and skipped, never guessed.
            meta["failures"][code] = str(exc).splitlines()[0][:300]
            continue
        if not isinstance(data, list):
            meta["failures"][code] = "unexpected payload (not a list)"
            continue
        (out / f"{code}.json").write_bytes(body)
        meta["files"][code] = {"sha256": hashlib.sha256(body).hexdigest(), "records": len(data),
                               "retrieved_at_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")}
        time.sleep(0.5)  # polite pacing
    meta["combined_sha256"] = hashlib.sha256(
        "".join(f"{k}:{v['sha256']}\n" for k, v in sorted(meta["files"].items())).encode()).hexdigest()
    (out / "source.json").write_text(json.dumps(meta, indent=1))
    return {"countries_available": len(available), "fetched": len(meta["files"]),
            "failures": meta["failures"], "combined_sha256": meta["combined_sha256"]}


def load_calendar(code: str, raw_dir: Path = RAW_DIR) -> list[dict[str, Any]] | None:
    p = calendar_dir(raw_dir) / f"{code}.json"
    meta_p = calendar_dir(raw_dir) / "source.json"
    if not p.exists() or not meta_p.exists():
        return None
    meta = json.loads(meta_p.read_text())
    body = p.read_bytes()
    if meta["files"].get(code, {}).get("sha256") != hashlib.sha256(body).hexdigest():
        raise SourceAccessError(f"crop calendar checksum mismatch for {code}")
    return json.loads(body)
