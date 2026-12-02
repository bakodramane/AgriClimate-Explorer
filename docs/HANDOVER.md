# Handover report

Date: 1 December 2026; updated 2 December 2026 (precipitation pilot, then Africa-wide precipitation, SPI and crop seasons). Prepared for the repository maintainer.

## 1. Overall status

| Scope | Readiness |
|---|---|
| **P0 global statistical MVP** | **READY_FOR_REVIEW** — real FAOSTAT data, working map and synchronised comparison, provenance, licences, reproducible pipeline, validation passed, static build and tests passing. Not deployed. |
| P1 water & climate | Irrigation and SDG 6.4.1/6.4.2: **verified**. CHIRPS precipitation for 53 African countries (1981–2025) with SPI and crop-season rainfall (FAO Crop Calendar, CROPGRIDS): **experimental**, gates passed, CHIRPS and crop-calendar licences unverified. Outside Africa / ERA5-Land: not started. |
| P2 EO / land | Forest land (FRA via FAOSTAT) verified; MODIS land-cover statistics **experimental**; raster/tile pipeline **not started**. |
| P3 country toolkit | Pack schema, validator, disclosure safeguards: **experimental**; synthetic example only; no subnational rendering; **NOT_READY** for publication. |
| P4 research modules | Not started (by design). |

Key files: `frontend/src/App.tsx`, `frontend/src/state/view.ts`, `frontend/src/maps/MapView.tsx`,
`pipeline/pipeline/build.py`, `pipeline/pipeline/validation/checks.py`,
`pipeline/pipeline/validation/country_pack.py`, `config/indicators/registry.yml`,
`config/sources/faostat.yml`, `config/geographies/special_areas.yml`.

## 2. Repository

- Branch: `claude/practical-planck-e5j64t` (session-mandated name; the brief suggested
  `feat/agriclimate-explorer-mvp`). Base: `main` at `b1769f7`.
- Commits (oldest first): `78472b4` pipeline · `190dc21` frontend + first release · `5203005` tests ·
  `8bce39a` mobile/performance/screenshots · `ae3f1c7` country-pack toolkit · `037e7a3` docs, CI, security,
  bounded-build fix · `814a850` release `faostat-20261201-b64a1a09` · `dca49b2` to `533dc7c` CHIRPS pilot code
  (adapter, zonal statistics, climate module, rate-limit fixes) · final commit: release
  `faostat-20261202-a516b8b8` with the pilot.
- The branch is pushed to `origin`. A draft pull request is opened for review; nothing is merged or deployed.
- Build artefact: `npm --prefix frontend run build` → `frontend/dist/` (not committed).

## 3. Data inventory

Six FAOSTAT bulk domains (QCL 2025-12-31, RL 2026-10-02, ET 2026-04-01, GT 2026-11-06, SDGB 2026-09-29,
LC 2026-07-17 catalogue updates), retrieved 1 December 2026, CC BY 4.0. 480,695 facts (473,139 values);
crops 1961–2024, temperature 1961–2025, emissions 1990–2024, SDG water 2000–2023, MODIS land cover
2001–2024. Default-year coverage, for example: maize yield 2024 162 countries; temperature 2025 225;
farm-gate emissions 2024 230; water stress 2023 183. Details: `DATA_SOURCES.md`. Boundaries: Natural Earth
1:50 m v4.1.0. Access failures: ERA5-Land, NASA POWER, FRA/AQUASTAT portals and `www.chc.ucsb.edu` (network policy);
FAOSTAT API (HTTP 401).
Precipitation: CHIRPS v3.0 final monthly Africa rasters (540 files, 1981–2025, combined SHA-256 `c077ec5c…`)
for 53 African countries; annual and June–September (where dominant) totals, anomalies vs 1991–2020, SPI;
crop-season rainfall for maize, millet and sorghum using FAO Crop Calendar seasons (57 countries retrieved;
Lesotho HTTP 503) and CROPGRIDS v1.08 weights (CC BY 4.0, MD5-verified); 15,030 values. CHIRPS and crop-calendar
licences unverified.

## 4. Evidence

- Commands and results: `VALIDATION_REPORT.md` (pipeline 76 tests, frontend 20 unit + 18 E2E, axe 0
  violations, audits 0 vulnerabilities, secret scan 0 findings).
- Reconciliation: 120/120 sampled values match an independent standard-library read of the raw ZIPs
  (76 P0 values with data, 89 countries). Limitation: no external API/portal cross-check possible.
- Warnings reviewed: 18 territories without polygons; published vs recomputed yield differs for 1–3 % of
  pairs per crop (kept, documented).
- Performance (measured, headless Chromium + software WebGL): first usable map 1.4 s desktop, 6.9 s on
  throttled mobile; 678 KB initial transfer; cached switch 149–248 ms.
- Security: `SECURITY.md`. Accessibility: automated checks only; manual assistive-technology audit pending.

## 5. How to run, configure and deploy

- Run locally: `npm --prefix frontend ci && npm --prefix frontend run dev`.
- Refresh data: README "Refresh the data" (no credentials needed). Local ZIP import for restricted networks.
- Credentials: none required. If the FAOSTAT API is adopted later, store the key as a GitHub Actions secret
  or in the cloud environment's credential store, never in `VITE_*` variables or committed files, and
  implement the adapter only from FAO's published authentication documentation.
- Country data: `COUNTRY_ADAPTATION.md`; validate with `python -m pipeline validate-country`.
- Deploy: `DEPLOYMENT.md` (manual, owner-authorised Pages workflow; no deployment made).

## 6. Decisions made without maintainer input

1. Natural Earth 1:50 m boundaries (GAUL/SALB unreachable and more restrictive), with neutral disclaimer.
2. Water, forest and land-cover series taken from FAOSTAT domains rather than separate portals.
3. Published FAOSTAT shares used as published; recomputed yield shown separately, never replacing the
   published yield.
4. Validated release JSON committed to the repository (CC BY 4.0) so builds work offline; raw files never
   committed; two releases retained for rollback.
5. MapLibre without basemap (no keys), ECharts lazy-loaded, hash routing for Pages.
6. FAO projections (flag F) excluded; UNFCCC-sourced emission series not mixed with FAO Tier 1.
7. Diverging legends use a neutral grey class around zero; comparison maps of different indicators use a
   second hue.

## 7. Deferred items and blockers

- Precipitation outside Africa; grain-maize crop calendars; external SPI cross-check (NOAA `climate-indices`, installation not permitted in this session); licence confirmations.
- Raster layers (CROPGRIDS, WaPOR) and tile hosting.
- Subnational rendering of country packs; a real, authorised country pilot.
- Map image export; RTL support; native-speaker review of French; manual accessibility audit.
- First run of the GitHub Actions workflows in GitHub.

## 8. Next three actions

1. Confirm the CHIRPS and FAO Crop Calendar licences and replace Natural Earth analysis polygons with authoritative boundaries.
2. Choose an authorised country pilot and add ADM1 rendering of validated packs.
3. Run the CI workflows on the pull request and review the first results; decide on Pages deployment.
