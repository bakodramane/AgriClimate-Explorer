# Implementation plan

**Product:** AgriClimate Explorer — agriculture, climate and natural resources
**Brief:** `temp/AgriClimate_Explorer_Agent_Prompt.md` (1 December 2026)
**Branch:** `claude/practical-planck-e5j64t` (the brief suggested `feat/agriclimate-explorer-mvp`; the
session that implemented it was restricted to this branch name). Starting commit: `b1769f7`.

## Scope and approach
A static-first, map-first atlas: a Python ETL produces a validated, versioned set of small JSON files;
a React + TypeScript + MapLibre single-page application reads them. No backend, no database, no API keys
in the browser, no tracking.

## Phase gates

| Phase | Scope | Gate | Status |
|---|---|---|---|
| 0 Discovery & scaffold | Source discovery, licences, connectivity, repo scaffold, fixtures, CI | Tests run; sources and risks documented; no secrets | see `STATUS.md` |
| 1 Global atlas (P0) | Real FAOSTAT crops, land, temperature, emissions; map, year, crop, hover/click, split-screen, country panel, ranking, charts, exports, metadata | Real observations; validated geography join; ≥30-value reconciliation; accessible UI; static build | see `STATUS.md` |
| 2 Water & climate (P1) | Irrigation, SDG 6.4.1/6.4.2 (FAOSTAT SDG domain); precipitation pilot | Verified access/units; baseline completeness; common period; no causal claims | see `STATUS.md` |
| 3 Geospatial & country toolkit (P2/P3) | EO-derived land cover (FAOSTAT LC), forest; country-pack schema and validator; synthetic test pack; guides | Spatial QA; licence clearance; confidentiality checks; no fictitious country results | see `STATUS.md` |
| 4 Hardening & handover | Accessibility, performance, security, screenshots, validation report, PR | Evidence recorded | see `STATUS.md` |

## Key decisions (made without maintainer input; reversible)
1. **Network:** the default cloud environment refused all FAO hosts; the session was moved (with the
   maintainer's approval) to the "AgriWorld" environment, which allows `bulks-faostat.fao.org`,
   `faostatservices.fao.org` and `www.fao.org`.
2. **FAOSTAT access:** bulk mode only. The API returned HTTP 401 without credentials and its authentication
   scheme was not verified, so the API adapter refuses to run rather than guess.
3. **Boundaries:** Natural Earth 1:50m v4.1.0 via `world-atlas@2.0.2` (public domain / ISC). GAUL and UN SALB
   were not reachable and have more restrictive terms; the choice is recorded with a neutral disclaimer.
4. **Joins:** FAOSTAT area code → UN M49 (published in the bulk files) → boundary id. No name joins.
5. **Water/forest/land-cover indicators** come from FAOSTAT domains (RL, SDGB, LC) that are already
   published, versioned and CC BY 4.0, which avoids separate AQUASTAT/FRA hosts (not allow-listed).
6. **Served data format:** one compact JSON file per indicator × item containing all years, so year
   animation needs no further requests. Measured size: 1.8 MB gzip for the whole release including
   boundaries; a single view loads well under 0.5 MB.
7. **Release data are committed** to `frontend/public/data/` so the static build works offline and in CI.
   This is permitted by CC BY 4.0 with attribution; raw downloads are never committed.
8. **Map engine:** MapLibre GL JS (no basemap, no keys). Charts: ECharts (tree-shaken).

## Risks
- Upstream schema or code changes → caught by unit/code checks (critical failures).
- Web Mercator distorts areas at global scale → documented; globe projection offered.
- Precipitation: CHIRPS v3.0 for 53 African countries with SPI and crop-season rainfall (FAO Crop Calendar,
  CROPGRIDS) is implemented (experimental). ERA5-Land and other continents remain unavailable. The CHIRPS
  and FAO Crop Calendar licences are unverified.
- Small territories without 1:50m polygons remain table-only.
