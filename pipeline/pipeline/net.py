"""Bounded, polite HTTP downloads with retries, size caps and checksums.

Secrets are never logged: callers pass headers separately and this module never prints them.
"""

from __future__ import annotations

import hashlib
import logging
import time
from pathlib import Path
from urllib.parse import urlparse

import httpx

log = logging.getLogger(__name__)

USER_AGENT = "AgriClimateExplorer-pipeline/0.1 (+https://github.com/bakodramane/AgriClimate-Explorer)"
DEFAULT_TIMEOUT = httpx.Timeout(connect=20.0, read=120.0, write=30.0, pool=20.0)


class DownloadError(RuntimeError):
    """Raised when a download fails permanently (after retries) or violates a safety rule."""


def _check_host(url: str, allowed_hosts: list[str]) -> None:
    parsed = urlparse(url)
    if parsed.scheme != "https":
        raise DownloadError(f"refusing non-HTTPS URL: {url}")
    if parsed.hostname not in allowed_hosts:
        raise DownloadError(f"host {parsed.hostname!r} is not in the allow-list {allowed_hosts}")


def fetch_bytes(
    url: str,
    *,
    allowed_hosts: list[str],
    max_bytes: int = 20 * 1024 * 1024,
    retries: int = 4,
    backoff: float = 2.0,
    client: httpx.Client | None = None,
) -> bytes:
    _check_host(url, allowed_hosts)
    own = client is None
    client = client or httpx.Client(timeout=DEFAULT_TIMEOUT, headers={"User-Agent": USER_AGENT})
    try:
        for attempt in range(1, retries + 1):
            try:
                resp = client.get(url)
                if resp.status_code in (429, 500, 502, 503, 504) and attempt < retries:
                    raise httpx.HTTPStatusError("retryable", request=resp.request, response=resp)
                resp.raise_for_status()
                if len(resp.content) > max_bytes:
                    raise DownloadError(f"{url} exceeds {max_bytes} bytes")
                return resp.content
            except (httpx.TransportError, httpx.HTTPStatusError) as exc:
                if attempt == retries:
                    raise DownloadError(f"GET {url} failed after {retries} attempts: {exc}") from exc
                wait = _retry_wait(exc, attempt, backoff)
                log.warning("GET %s failed (%s); retry %d/%d in %.0fs", url, exc, attempt, retries, wait)
                time.sleep(wait)
    finally:
        if own:
            client.close()
    raise DownloadError("unreachable")  # pragma: no cover


RATE_LIMIT_BASE_WAIT = 30.0
MAX_WAIT = 300.0


def _retry_wait(exc: Exception, attempt: int, backoff: float) -> float:
    """Back-off that respects server rate limits: honour Retry-After, otherwise wait longer on 429/503."""
    if isinstance(exc, httpx.HTTPStatusError) and exc.response.status_code in (429, 503):
        ra = exc.response.headers.get("Retry-After", "")
        if ra.strip().isdigit():
            return min(float(ra), MAX_WAIT)
        return min(RATE_LIMIT_BASE_WAIT * attempt, MAX_WAIT)
    return backoff ** attempt


def download_file(
    url: str,
    dest: Path,
    *,
    allowed_hosts: list[str],
    max_bytes: int = 1024 * 1024 * 1024,
    retries: int = 4,
    backoff: float = 2.0,
    expected_sha256: str | None = None,
    client: httpx.Client | None = None,
) -> str:
    """Stream ``url`` to ``dest`` atomically and return its SHA-256."""
    _check_host(url, allowed_hosts)
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    own = client is None
    client = client or httpx.Client(timeout=DEFAULT_TIMEOUT, headers={"User-Agent": USER_AGENT})
    try:
        for attempt in range(1, retries + 1):
            try:
                digest = hashlib.sha256()
                size = 0
                with client.stream("GET", url) as resp:
                    resp.raise_for_status()
                    with tmp.open("wb") as fh:
                        for chunk in resp.iter_bytes(1024 * 256):
                            size += len(chunk)
                            if size > max_bytes:
                                raise DownloadError(f"{url} exceeds {max_bytes} bytes")
                            digest.update(chunk)
                            fh.write(chunk)
                sha = digest.hexdigest()
                if expected_sha256 and sha != expected_sha256:
                    raise DownloadError(f"checksum mismatch for {url}: {sha} != {expected_sha256}")
                tmp.replace(dest)
                return sha
            except (httpx.TransportError, httpx.HTTPStatusError) as exc:
                tmp.unlink(missing_ok=True)
                if attempt == retries:
                    raise DownloadError(f"GET {url} failed after {retries} attempts: {exc}") from exc
                wait = _retry_wait(exc, attempt, backoff)
                log.warning("download %s failed (%s); retry %d/%d in %.0fs", url, exc, attempt, retries, wait)
                time.sleep(wait)
            except DownloadError:
                tmp.unlink(missing_ok=True)
                raise
    finally:
        if own:
            client.close()
    raise DownloadError("unreachable")  # pragma: no cover


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()
