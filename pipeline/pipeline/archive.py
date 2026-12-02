"""Defensive ZIP extraction for downloaded or user-supplied source archives.

Rejects path traversal, absolute paths, symlinks, unexpected file types, oversized members,
suspicious compression ratios (zip bombs) and corrupted archives.
"""

from __future__ import annotations

import stat
import zipfile
import zlib
from pathlib import Path, PurePosixPath

ALLOWED_SUFFIXES = {".csv", ".txt", ".json", ".xml", ".pdf"}
MAX_MEMBER_BYTES = 2 * 1024 * 1024 * 1024  # 2 GiB uncompressed per member
MAX_TOTAL_BYTES = 4 * 1024 * 1024 * 1024
MAX_RATIO = 200.0
MAX_MEMBERS = 200


class UnsafeArchiveError(ValueError):
    pass


def _validate_member(info: zipfile.ZipInfo, allowed: set[str] = ALLOWED_SUFFIXES) -> PurePosixPath:
    name = info.filename
    if "\\" in name:
        raise UnsafeArchiveError(f"backslash in member name: {name!r}")
    p = PurePosixPath(name)
    if p.is_absolute() or ".." in p.parts or name.startswith("/"):
        raise UnsafeArchiveError(f"path traversal in member: {name!r}")
    mode = info.external_attr >> 16
    if stat.S_ISLNK(mode):
        raise UnsafeArchiveError(f"symlink member rejected: {name!r}")
    if info.is_dir():
        return p
    if p.suffix.lower() not in allowed:
        raise UnsafeArchiveError(f"unexpected file type in archive: {name!r}")
    if info.file_size > MAX_MEMBER_BYTES:
        raise UnsafeArchiveError(f"member too large: {name!r} ({info.file_size} bytes)")
    if info.compress_size > 0 and info.file_size / info.compress_size > MAX_RATIO:
        raise UnsafeArchiveError(f"suspicious compression ratio for {name!r}")
    return p


def inspect_zip(path: Path, allowed: set[str] = ALLOWED_SUFFIXES) -> list[zipfile.ZipInfo]:
    try:
        with zipfile.ZipFile(path) as zf:
            infos = zf.infolist()
            if len(infos) > MAX_MEMBERS:
                raise UnsafeArchiveError(f"too many members ({len(infos)})")
            total = 0
            for info in infos:
                _validate_member(info, allowed)
                total += info.file_size
            if total > MAX_TOTAL_BYTES:
                raise UnsafeArchiveError(f"archive expands to {total} bytes")
            bad = zf.testzip()
            if bad is not None:
                raise UnsafeArchiveError(f"corrupted member: {bad!r}")
            return infos
    except UnsafeArchiveError:
        raise
    except (zipfile.BadZipFile, zlib.error, NotImplementedError, EOFError, OSError, RuntimeError,
            ValueError) as exc:
        # Corrupted headers can surface as several exception types; all mean "do not trust".
        raise UnsafeArchiveError(f"not a valid or readable ZIP archive: {path.name} ({exc})") from exc


def safe_extract(path: Path, dest: Path, members: list[str] | None = None,
                 allowed: set[str] = ALLOWED_SUFFIXES) -> list[Path]:
    """Extract (selected) members of ``path`` into ``dest`` after validating every member."""
    infos = inspect_zip(path, allowed)
    dest = dest.resolve()
    dest.mkdir(parents=True, exist_ok=True)
    wanted = set(members) if members else None
    out: list[Path] = []
    with zipfile.ZipFile(path) as zf:
        for info in infos:
            if info.is_dir():
                continue
            if wanted is not None and info.filename not in wanted:
                continue
            target = (dest / info.filename).resolve()
            if dest not in target.parents:
                raise UnsafeArchiveError(f"member escapes destination: {info.filename!r}")
            target.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(info) as src, target.open("wb") as dst:
                remaining = MAX_MEMBER_BYTES
                while chunk := src.read(1024 * 1024):
                    remaining -= len(chunk)
                    if remaining < 0:
                        raise UnsafeArchiveError(f"member exceeded declared size: {info.filename!r}")
                    dst.write(chunk)
            out.append(target)
    if wanted:
        found = {p.name for p in out}
        missing = {m for m in wanted if PurePosixPath(m).name not in found}
        if missing:
            raise UnsafeArchiveError(f"expected members missing from archive: {sorted(missing)}")
    return out
