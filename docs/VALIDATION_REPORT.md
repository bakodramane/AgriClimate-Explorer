# Validation report — release `faostat-20261202-4394e266`

Executed on 2 December 2026 in the cloud build environment (FAOSTAT files retrieved 1 December, CHIRPS files 2 December). The full machine-readable report is
`frontend/public/data/releases/faostat-20261202-4394e266/validation_report.json` and the generated
Markdown version sits beside it.

## Result

**PASSED** — 0 critical findings, 14 warnings (reviewed below), 100 informational checks.

| Measure | Value |
|---|---|
| Source domains | QCL, RL, ET, GT, SDGB, LC (official FAOSTAT bulk files, checksums in manifest) |
| Fact rows | 495,725 (487,637 with a value), including 15,030 CHIRPS values for 53 African countries (14,498 with a value) |
| Indicators × items published | 66 chunks across 32 indicators |
| Geographies | 324 FAOSTAT areas: 235 countries/territories with polygons, 18 without, 9 historical, 62 aggregates |
| Boundary polygons without a FAOSTAT area | 0 |
| FAO projection rows excluded (flag F) | 0 for the selected emission items |
| Reconciled values | **120 of 120 matched** (94 with a value, 76 of them P0, 63 non-zero; 36 flagged E/I/X; 26 missing) across 89 countries, 21 indicators, 1961–2024 |

## Warnings and review decisions

1. **`geography_unmatched` (18 areas)** — Bouvet Island, Christmas Island, Cocos (Keeling) Islands,
   Mayotte, French Guiana, Gibraltar, Guadeloupe, Martinique, Midway Island, Bonaire, Sint Eustatius and
   Saba, United States Minor Outlying Islands, Réunion, Sark, Svalbard and Jan Mayen Islands, Tokelau,
   Tuvalu, Channel Islands, Wake Island. *Decision:* accepted; they have no polygon at 1:50 m and remain
   in tables, rankings and exports. Natural Earth's France polygon includes French Guiana (noted in the UI).
2. **`yield_identity` (8 warnings, one per crop)** — published FAOSTAT yield differs from production ÷ area
   beyond 0.0001 t/ha + 0.5 % for: cassava 195 of 6,169 pairs; maize 94 of 9,646; millet 36 of 4,699;
   potatoes 91 of 8,928; rice 18 of 7,247; sorghum 101 of 6,299; soybeans 47 of 4,950; wheat 20 of 7,088.
   Largest examples are small producers (e.g. Cook Islands cassava, Puerto Rico maize, Qatar wheat,
   Bahrain potatoes) where production or area are imputed or external. *Decision:* accepted as source
   characteristics; the published yield is the default and the recomputed yield is a separate,
   labelled indicator. Not adjusted.

3. **`climate_area_check`** — 11 of 53 Natural Earth 1:50 m analysis polygons differ from FAOSTAT "Country
   area" by more than 5 %: Western Sahara −65.9 % and Morocco +30.4 % (Natural Earth draws much of Western
   Sahara inside Morocco's polygon; FAOSTAT reports them separately), Saint Helena −52.2 % (tiny islands),
   Somalia −25.7 % (Natural Earth separates Somaliland, which has no ISO code), Comoros −15.4 %, Liberia
   −14.1 %, Guinea-Bissau −11.3 %, Gambia −8.7 %, Libya −7.6 %, Niger −6.5 %, Djibouti −6.5 %.
   *Decision:* accepted for an experimental module and documented; country means for these countries
   cover a different territory from FAOSTAT's. An authoritative boundary set should replace Natural Earth
   before operational use.
4. **`climate_centroid_crosscheck`** — Saint Helena differs by up to 9.8 % between the main and the
   centroid estimator (a few cells). All other countries ≤ 4.3 % (median 0.12 %). *Decision:* accepted.
5. **`climate_cropgrids_vs_faostat`** — 16 country–crop pairs (producers ≥ 10,000 ha) outside 0.67–1.5,
   mostly maize and border-dominated small countries (e.g. Central African Republic maize 0.40, South Sudan
   millet 0.23, Gambia millet 1.82). *Decision:* accepted: weights are relative within a country; CROPGRIDS
   is not independent of FAOSTAT.
6. **`climate_licence_unverified`**, **`crop_calendar_licence_unverified`** — no licence statements on
   reachable pages. Only derived aggregates and season months are committed; confirm before deployment.

## Precipitation, SPI and crop seasons — climate QA

| Check | Result |
|---|---|
| Inputs | 540 CHIRPS v3.0 monthly Africa GeoTIFFs (SHA-256 verified, grid checked); CROPGRIDS v1.08 (MD5 verified); FAO Crop Calendar for 57 countries |
| Coverage | 53 countries processed, 3 excluded outside the grid (Cabo Verde, Mauritius, Seychelles); 28,620 country-months, 0 rejected |
| June–September regime | indicators published for 16 of 53 countries (≥ 60 % of annual rainfall) |
| SPI | 95 gamma fits accepted, 11 rejected by the Anderson–Darling test (p 0.008–0.048), e.g. Kenya, Lesotho, Senegal and Somalia annual; Thom vs exact MLE max \|ΔSPI\| 0.00022 |
| Crop seasons | 37 used (sorghum 19, millet 17, maize 1), 52 rejected (no dated grain-maize sessions, implausible or merged seasons), 36 without calendar, 34 without crop area |
| Independent estimator (centroid) | median 0.12 %, max 9.8 % (Saint Helena), all others ≤ 4.3 % |
| CHC annual product vs monthly sums | max 2.2 × 10⁻⁸ relative |
| Published vs climate output | 15,030 of 15,030 identical within storage rounding |
| Tests | zonal (8), climate end-to-end (6), SPI (9), seasons (7) — all passing |
| Plausibility | 2024: very wet Sahel (Mali, Niger, Chad SPI ≥ +2) and drought in southern Africa (Zambia SPI ≤ −2; Zimbabwe, Malawi, Mozambique dry), consistent with widely reported 2024 conditions; 1984 Sahel drought strongly negative |

Limitations: no official national rainfall or SPI series were available for an external comparison; the
cross-checks test aggregation and fitting, not CHIRPS itself. A cross-check against the NOAA
`climate-indices` package was attempted but the package installation was not permitted in this session.

## Internal consistency (informational)

Sum of country values ÷ FAOSTAT World aggregate in each indicator's default year: between **0.998 and
1.000** for all 25 extensive series (e.g. maize production 2024: 0.9997 over 169 countries; agrifood
emissions 2024: 0.9985 over 231 countries). Small shortfalls are consistent with aggregates including
areas outside the country set; they are not forced to agree.

## Reconciliation sample (excerpt)

| Indicator | Item | FAOSTAT area | Year | Raw value | Raw unit | Flag | Release value | Result |
|---|---|---|---|---|---|---|---|---|
| crop_yield | millet | 223 (Türkiye) | 1990 | 1377.8 | kg/ha | A | 1.3778 t/ha | match |
| crop_yield | rice | 176 (Timor-Leste) | 2022 | 2169.8 | kg/ha | E | 2.1698 t/ha | match |
| crop_production | rice | 250 (DR Congo) | 1987 | 330000 | t | A | 330000 t | match |
| crop_area_harvested | rice | 107 (Côte d'Ivoire) | 2018 | 734848 | ha | I | 734848 ha | match |
| crop_production | potatoes | 107 (Côte d'Ivoire) | 1974 | 0 | t | A | 0 (valid zero) | match |
| crop_production | maize | 131 (Malaysia) | 2011 | (empty) | t | M | missing | match |
| cropland_area | total | 110 (Japan) | 1982 | 5426 | 1000 ha | A | 5,426,000 ha | match |
| pasture_area | total | 39 (Chad) | 2009 | 45000 | 1000 ha | I | 45,000,000 ha | match |
| temperature_change | total | 79 (Germany) | 2021 | 1.319 | °C | E | 1.319 °C | match |
| water_use_efficiency | total | 134 (Malta) | 2012 | 199.41 | USD/m3 | A | 199.41 | match |

Country names in this excerpt are added for readability from the FAOSTAT area list; the full sample of
120 records is in the release's `validation_report.md`.

## Tests executed (2 December 2026)

| Suite | Command | Result |
|---|---|---|
| Pipeline unit/integration (synthetic fixtures, incl. geo group) | `uv run --project pipeline --group geo pytest` | 76 passed |
| Pipeline lint | `uv run --project pipeline ruff check .` | passed |
| Country pack (synthetic example) | `python -m pipeline validate-country --path examples/country-pack` | valid; `--publication` correctly refused (4 errors) |
| Frontend lint / types | `npm run lint`, `npm run typecheck`, `npx tsc -p tsconfig.node.json` | passed |
| Frontend unit | `npm test` (Vitest) | 20 passed |
| Frontend E2E | `npx playwright test` against `vite preview` (Chromium 1243, SwiftShader WebGL) | 18 passed (17 desktop, 1 mobile) |
| Accessibility | axe-core via Playwright (map canvas excluded) | 0 violations reported |
| Dependency audit | `npm audit`, `pip-audit` | 0 known vulnerabilities |
| Secret scan | `python3 scripts/secret_scan.py` | 0 findings across all tracked files |

GitHub Actions workflows were written but have **not** been executed in GitHub during this session.
