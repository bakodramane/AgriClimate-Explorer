# Status

Last updated: 2 December 2026. Branch `claude/practical-planck-e5j64t`, base `main` at `b1769f7`.

## Overall readiness

**P0 global MVP: READY_FOR_REVIEW** (not published). All P0 gates below passed in this environment;
deployment awaits the owner's authorisation. Country (P3) and EO (P2 raster) modules have separate,
lower readiness.

## Phase gates

| Phase | Gate | Status | Evidence |
|---|---|---|---|
| 0 Discovery & scaffold | Tests run; sources and risks documented; no secrets | **Passed** | `DATA_SOURCES.md`, `IMPLEMENTATION_PLAN.md`, secret scan 0 findings |
| 1 Global atlas (P0) | Real observations | **Passed** | 6 FAOSTAT bulk domains, 473,139 values |
|  | Validated geography join | **Passed** | 235 areas mapped by M49, 0 conflicts, 18 table-only, 9 historical reported |
|  | Independent reconciliation ≥ 30 | **Passed** (with stated limitation) | 120/120 values match a separate reader of the raw ZIPs; no API cross-check possible |
|  | Accessible UI | **Passed (automated)** | axe 0 violations; keyboard search, slider and table; manual AT audit not done |
|  | Working static build | **Passed** | `npm run build`; E2E against `vite preview` |
|  | Licences | **Passed** | FAOSTAT CC BY 4.0 (terms read), Natural Earth public domain, code MIT |
| 2 Water & climate (P1) | Irrigation and SDG 6.4.x from verified official series | **Passed** | FAOSTAT RL and SDGB codes/units verified |
|  | Precipitation for Africa (CHIRPS v3.0, 53 countries, 1981–2025, baseline 1991–2020) | **Passed (experimental)** | 0 rejected country-months; centroid median 0.12 %; CHC annual product ≤ 2.2e-8; 15,030/15,030 published values match; licence unverified; 11 boundary-area warnings |
|  | SPI (annual, June–September, crop season) | **Passed (experimental)** | Thom gamma fit with Anderson–Darling bootstrap gate: 95 accepted, 11 rejected; Thom vs exact MLE ≤ 0.00022 |
|  | Crop-calendar seasons and cropland-weighted rainfall (maize, millet, sorghum) | **Passed (experimental)** | 37 plausible seasons (FAO Crop Calendar) with CROPGRIDS weights; grain-maize calendars rare; calendar licence unverified |
|  | Precipitation outside Africa, ERA5-Land | **Not started** | needs CHIRPS global files (≈ 12 GB) or CDS access |
| 3 Geospatial & country toolkit (P2/P3) | Forest and EO land-cover statistics | **Partial** | FAOSTAT RL/LC series (MODIS labelled experimental); no raster pipeline |
|  | Country-pack validator and synthetic pack | **Passed** | 10 tests; publication gate refuses synthetic pack |
|  | Real country pilot / subnational maps | **Not started** | No authorised country data available |
| 4 Hardening & handover | Evidence recorded | **Done** | `VALIDATION_REPORT.md`, `SECURITY.md`, screenshots, `HANDOVER.md` |

## Feature status

| Feature | Status |
|---|---|
| Global choropleth, indicator/crop/year, play/pause, fixed or quantile legend, no-data/suppressed patterns | Working |
| Hover tooltip, click selection, keyboard search (`/`, Ctrl K), region filter, globe view | Working |
| Side-by-side comparison with linked camera/selection/year, explicit unlinking, shared scale rules, presets | Working |
| Change maps (percent / percentage points / absolute by indicator) | Working |
| Country profile (series with gaps, FAOSTAT world/sub-region references, interval change, flags table, cards) | Working |
| Ranking (eligible, missing, ties), scatter with Pearson/Spearman (≥ 10 pairs) | Working |
| Accessible table view; CSV/JSON export with provenance and citation | Working |
| EN/FR, light/dark, mobile layout, reduced motion, shareable URL | Working |
| Ten precipitation indicators (annual and June–September totals, anomalies, SPI; crop-season total, anomaly and SPI); presets millet yield vs crop-season rainfall and sorghum yield vs crop-season SPI; season label in tooltip and profile | Working, experimental |
| Map image export, raster layers, subnational maps | Planned |

## Commands executed (results in `VALIDATION_REPORT.md`)

`fetch --mode bulk` (6 domains downloaded), `build`, `validate` (passed), `publish`, `validate-country`;
pytest (76 passed with the geo group), ruff; Vitest (20 passed), ESLint, tsc; Playwright (18 passed); axe;
npm audit; pip-audit; secret scan; performance measurement script; `fetch --source chirps` (540 files, resumed
after HTTP 429 rate limiting), `fetch --source cropgrids`, `fetch --source crop_calendar`, `climate --source chirps`.

## Measured performance (production build, gzip, headless Chromium 1243, SwiftShader WebGL)

| Scenario | First usable map | Initial transfer | Cached indicator switch | JS heap |
|---|---|---|---|---|
| Desktop 1440×900, no throttling | 1.4 s | 678 KB | 149 ms | 28 MB |
| Mobile 412×915, 1.6 Mbps / 150 ms RTT, 4× CPU | 6.9 s | 678 KB | 248 ms | 28 MB |

## Next three priorities

1. Confirm the CHIRPS and FAO Crop Calendar licences, and replace Natural Earth analysis polygons with an
   authoritative boundary set (Morocco/Western Sahara, Somalia/Somaliland and small islands differ most).
2. Obtain grain-maize crop calendars (or a vetted alternative such as a published global crop-calendar
   dataset) so maize — the main cereal in eastern and southern Africa — gets crop-season rainfall.
3. Extend precipitation beyond Africa (CHIRPS global files, ≈ 12 GB) and cross-check SPI against an
   independent package such as NOAA `climate-indices` once its installation is permitted.
