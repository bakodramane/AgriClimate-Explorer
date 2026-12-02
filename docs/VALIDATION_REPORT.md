# Validation report — release `faostat-20261202-a516b8b8`

Executed on 2 December 2026 in the cloud build environment (FAOSTAT files retrieved 1 December, CHIRPS files 2 December). The full machine-readable report is
`frontend/public/data/releases/faostat-20261202-a516b8b8/validation_report.json` and the generated
Markdown version sits beside it.

## Result

**PASSED** — 0 critical findings, 13 warnings (reviewed below), 87 informational checks.

| Measure | Value |
|---|---|
| Source domains | QCL, RL, ET, GT, SDGB, LC (official FAOSTAT bulk files, checksums in manifest) |
| Fact rows | 482,495 (474,939 with a value), including 1,800 CHIRPS pilot values |
| Indicators × items published | 55 chunks across 27 indicators |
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

3. **`climate_area_check` (3 warnings)** — Natural Earth 1:50 m analysis polygons vs FAOSTAT "Country
   area" (2024): Gambia −8.7 % (10,309 vs 11,295 km²), Guinea-Bissau −11.3 % (32,049 vs 36,125 km²),
   Niger −6.5 % (1,185,036 vs 1,267,000 km²). Gambia and Guinea-Bissau differences are of the order of
   their inland/coastal waters (FAOSTAT land area 10,120 and 28,120 km²); Niger's is not explained by water.
   *Decision:* accepted for an experimental pilot and documented; whole-country rainfall means for Niger
   omit a border strip. An authoritative boundary set (GAUL/national) should replace Natural Earth before
   any operational use. The weights themselves match each polygon's spherical area within 0.01 %.
4. **`climate_licence_unverified`** — no licence statement on the reachable CHIRPS host. *Decision:* only
   derived country aggregates are committed; confirm the licence before any public deployment.

## Precipitation pilot (CHIRPS v3.0, Sahel) — climate QA

| Check | Result |
|---|---|
| Inputs | 540 final monthly Africa GeoTIFFs 1981–2025, all SHA-256 verified; grid checks passed for every file |
| Coverage | 4,320 country-months; 0 rejected (minimum valid share 1.000) |
| Baselines 1991–2020 | 30 of 30 valid years for all 8 countries, annual and June–September |
| Independent estimator (centroid-in-polygon, unweighted) vs main method, annual totals 1985/1995/2005/2015/2025 | max 1.99 % (Chad), median 0.64 % — within 5 % |
| CHC annual product vs sum of monthly country means, same years | max 4 × 10⁻⁹ relative — within 2 % |
| Published values vs pilot output | 1,800 of 1,800 identical within storage rounding |
| Analytic toy-grid tests (sphere area, fractional overlap, latitude weighting, NoData, z-score guard, missing months, baseline completeness) | 12 passed |
| Plausibility | 1983–84 strongly negative (Niger June–September 1984 −59 %); 1994 and 2020 positive; 2024 exceptional (Niger +77 %, Mauritania +44 %, Chad +41 %) |

Baseline means (1991–2020, annual): Mauritania 102 mm, Niger 149 mm, Mali 330 mm, Chad 335 mm,
Senegal 682 mm, Burkina Faso 823 mm, Gambia 887 mm, Guinea-Bissau 1,646 mm.

Limitation: no official national rainfall statistics were available for an external comparison; the two
cross-checks share the input rasters. They test the zonal and temporal aggregation, not CHIRPS itself.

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
| Pipeline unit/integration (synthetic fixtures, incl. geo group) | `uv run --project pipeline --group geo pytest` | 58 passed |
| Pipeline lint | `uv run --project pipeline ruff check .` | passed |
| Country pack (synthetic example) | `python -m pipeline validate-country --path examples/country-pack` | valid; `--publication` correctly refused (4 errors) |
| Frontend lint / types | `npm run lint`, `npm run typecheck`, `npx tsc -p tsconfig.node.json` | passed |
| Frontend unit | `npm test` (Vitest) | 20 passed |
| Frontend E2E | `npx playwright test` against `vite preview` (Chromium 1243, SwiftShader WebGL) | 17 passed (16 desktop, 1 mobile) |
| Accessibility | axe-core via Playwright (map canvas excluded) | 0 violations reported |
| Dependency audit | `npm audit`, `pip-audit` | 0 known vulnerabilities |
| Secret scan | `python3 scripts/secret_scan.py` | 0 findings across all tracked files |

GitHub Actions workflows were written but have **not** been executed in GitHub during this session.
