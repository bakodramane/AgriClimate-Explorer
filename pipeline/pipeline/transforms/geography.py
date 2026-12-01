"""Geography crosswalk: FAOSTAT area code -> UN M49 -> display boundary id.

Rules (see config/geographies/special_areas.yml):
  * joins use codes only, never names;
  * FAOSTAT area codes >= 5000 and configured composite areas (e.g. China 351) are aggregates;
  * historical entities are kept but never painted onto current boundaries;
  * every unmatched code is reported.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

from ..config import boundaries, special_areas


@dataclass
class GeoRecord:
    geo_id: str                 # UN M49 code (3 digits) as published by FAOSTAT
    faostat_area_code: str
    name: str                   # official FAOSTAT English name, preserved
    kind: str                   # country | aggregate | historical
    boundary_id: str | None
    region: str | None
    subregion: str | None
    note: str | None = None

    def to_dict(self) -> dict:
        return asdict(self)


def normalise_m49(raw: str) -> str:
    """FAOSTAT writes M49 with a leading apostrophe to protect zeros in spreadsheets ("'004")."""
    code = raw.strip().lstrip("'")
    if not code.isdigit():
        raise ValueError(f"invalid M49 code: {raw!r}")
    return code.zfill(3)


def classify(area_code: str, m49: str, name: str) -> GeoRecord:
    cfg = special_areas()
    bnd = boundaries()
    code_int = int(area_code)
    notes = cfg.get("boundary_notes", {})
    if code_int >= 5000 or area_code in cfg.get("aggregate_area_codes", {}):
        return GeoRecord(m49, area_code, name, "aggregate", None, None, None,
                         cfg.get("aggregate_area_codes", {}).get(area_code))
    if area_code in cfg.get("historical_area_codes", {}):
        return GeoRecord(m49, area_code, name, "historical", None, None, None,
                         cfg["historical_area_codes"][area_code])
    b = bnd.get(m49)
    if b is None:
        return GeoRecord(m49, area_code, name, "country", None, None, None,
                         "No polygon at Natural Earth 1:50m for this M49 code (table and exports only).")
    return GeoRecord(m49, area_code, name, "country", b.boundary_id, b.region or None, b.subregion or None,
                     notes.get(m49))


def build_crosswalk(areas: list[tuple[str, str, str]]) -> tuple[list[GeoRecord], dict]:
    """``areas`` holds (faostat_area_code, raw_m49, name) tuples from all source domains."""
    by_code: dict[str, GeoRecord] = {}
    m49_owner: dict[str, str] = {}
    conflicts: list[dict] = []
    for area_code, raw_m49, name in areas:
        m49 = normalise_m49(raw_m49)
        if area_code in by_code:
            prev = by_code[area_code]
            if prev.geo_id != m49:
                conflicts.append({"faostat_area_code": area_code, "m49": [prev.geo_id, m49]})
            continue
        if m49 in m49_owner and m49_owner[m49] != area_code:
            conflicts.append({"m49": m49, "faostat_area_codes": [m49_owner[m49], area_code]})
            continue
        m49_owner[m49] = area_code
        by_code[area_code] = classify(area_code, m49, name)
    records = sorted(by_code.values(), key=lambda r: (r.kind, r.geo_id))
    matched_boundaries = {r.boundary_id for r in records if r.boundary_id}
    report = {
        "faostat_areas": len(records),
        "countries_with_boundary": sum(1 for r in records if r.kind == "country" and r.boundary_id),
        "countries_without_boundary": [
            {"geo_id": r.geo_id, "faostat_area_code": r.faostat_area_code, "name": r.name}
            for r in records if r.kind == "country" and not r.boundary_id
        ],
        "historical": [
            {"geo_id": r.geo_id, "faostat_area_code": r.faostat_area_code, "name": r.name}
            for r in records if r.kind == "historical"
        ],
        "aggregates": sum(1 for r in records if r.kind == "aggregate"),
        "boundaries_without_faostat_area": sorted(
            [{"boundary_id": b.boundary_id, "ne_name": b.ne_name}
             for b in boundaries().values() if b.boundary_id not in matched_boundaries],
            key=lambda x: x["boundary_id"],
        ),
        "conflicts": conflicts,
    }
    return records, report
