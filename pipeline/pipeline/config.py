"""Configuration loading and repository paths."""

from __future__ import annotations

import csv
import hashlib
import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(os.environ.get("AGRICLIMATE_REPO_ROOT", Path(__file__).resolve().parents[2]))
CONFIG_DIR = REPO_ROOT / "config"
DATA_DIR = Path(os.environ.get("AGRICLIMATE_DATA_DIR", REPO_ROOT / "data"))
RAW_DIR = DATA_DIR / "raw"
INTERIM_DIR = DATA_DIR / "interim"
PROCESSED_DIR = DATA_DIR / "processed"
RELEASES_DIR = DATA_DIR / "releases"
FRONTEND_DATA_DIR = REPO_ROOT / "frontend" / "public" / "data"

SCHEMA_VERSION = 1


def load_yaml(path: Path) -> Any:
    with path.open(encoding="utf-8") as fh:
        return yaml.safe_load(fh)


@lru_cache(maxsize=1)
def faostat_config() -> dict[str, Any]:
    return load_yaml(CONFIG_DIR / "sources" / "faostat.yml")


@lru_cache(maxsize=1)
def registry() -> dict[str, Any]:
    reg = load_yaml(CONFIG_DIR / "indicators" / "registry.yml")
    for ind in reg["indicators"]:
        # YAML 1.1 parses "2.0e9" as a string; normalise numeric ranges explicitly.
        lo, hi = ind["valid_range"]
        ind["valid_range"] = [float(lo), float(hi)]
    return reg


@lru_cache(maxsize=1)
def special_areas() -> dict[str, Any]:
    return load_yaml(CONFIG_DIR / "geographies" / "special_areas.yml")


@dataclass(frozen=True)
class Boundary:
    boundary_id: str
    ne_name: str
    region: str
    subregion: str


@lru_cache(maxsize=1)
def boundaries() -> dict[str, Boundary]:
    path = CONFIG_DIR / "geographies" / "boundaries_ne50m_v4.1.0.csv"
    out: dict[str, Boundary] = {}
    with path.open(encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            out[row["boundary_id"]] = Boundary(
                row["boundary_id"], row["ne_name"], row["region_un"], row["subregion"]
            )
    return out


def config_hash() -> str:
    """Stable hash of every config file that influences a release."""
    h = hashlib.sha256()
    for path in sorted(CONFIG_DIR.rglob("*")):
        if path.is_file() and "country-packs" not in path.parts:
            h.update(path.relative_to(CONFIG_DIR).as_posix().encode())
            h.update(path.read_bytes())
    return h.hexdigest()


def indicator_by_id() -> dict[str, dict[str, Any]]:
    return {ind["id"]: ind for ind in registry()["indicators"]}


def crops() -> list[dict[str, Any]]:
    return registry()["crops"]
