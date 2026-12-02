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
|  | Precipitation pilot (CHIRPS v3.0, 8 Sahel countries, 1981–2025, baseline 1991–2020) | **Passed (experimental)** | Coverage 100 %, baselines 30/30 years, centroid cross-check ≤ 2.0 %, CHC annual product ≤ 4e-9, 1,800/1,800 published values match; licence unverified; 3 boundary-area warnings |
|  | SPI, precipitation beyond the pilot, ERA5-Land | **Not started** | SPI needs a validated distribution fit; ERA5-Land needs CDS access |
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
| Sahel millet yield vs June–September rainfall anomaly preset; five precipitation indicators (pilot) | Working, experimental |
| Map image export, raster layers, subnational maps | Planned |

## Commands executed (results in `VALIDATION_REPORT.md`)

`fetch --mode bulk` (6 domains downloaded), `build`, `validate` (passed), `publish`, `validate-country`;
pytest (58 passed with the geo group), ruff; Vitest (20 passed), ESLint, tsc; Playwright (17 passed); axe;
npm audit; pip-audit; secret scan; performance measurement script; `fetch --source chirps` (540 files, resumed
after HTTP 429 rate limiting), `climate --source chirps`.

## Measured performance (production build, gzip, headless Chromium 1243, SwiftShader WebGL)

| Scenario | First usable map | Initial transfer | Cached indicator switch | JS heap |
|---|---|---|---|---|
| Desktop 1440×900, no throttling | 1.4 s | 678 KB | 149 ms | 28 MB |
| Mobile 412×915, 1.6 Mbps / 150 ms RTT, 4× CPU | 6.9 s | 678 KB | 248 ms | 28 MB |

## Next three priorities

1. Confirm the CHIRPS licence on the CHC website and replace Natural Earth analysis polygons with an
   authoritative boundary set for the pilot (Niger area −6.5 % vs FAOSTAT); then consider crop-calendar
   seasons and cropland-weighted means.
2. Render validated country packs (ADM1) in the app, starting with an authorised real pilot.
3. Obtain FAOSTAT API documentation/credentials for an external reconciliation path and run the GitHub
   Actions workflows once in the repository.
