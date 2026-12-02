# Changelog

## Unreleased — 2026-12-02 (Africa precipitation)

- CHIRPS precipitation extended from the eight-country Sahel pilot to 53 African countries.
- SPI (annual, June–September, crop season): Thom gamma fit on 1991–2020, mixed distribution for zeros,
  Anderson–Darling bootstrap gate; 95 of 106 fits accepted.
- Crop-season rainfall for maize, millet and sorghum: FAO Crop Calendar main seasons (majority rule,
  rainfed-plausibility gate, harvest-year assignment) with CROPGRIDS v1.08 harvested-area weights.
- June–September indicators restricted to countries where that window holds ≥ 60 % of annual rainfall.
- New presets: millet yield vs crop-season rainfall; sorghum yield vs crop-season SPI.

## Unreleased — 2026-12-02

- CHIRPS v3.0 precipitation pilot for eight Sahelian CILSS countries (1981–2025): annual and June–September
  totals, relative anomalies and standardised anomalies against 1991–2020; area-weighted zonal statistics with
  fractional overlap; cross-checks against an independent estimator and CHC's annual product; boundary-area
  check against FAOSTAT. The millet yield–rainfall comparison is enabled. Licence to be confirmed.

## Unreleased — 2026-12-01

- First global MVP: FAOSTAT pipeline (bulk/local), validation with independent reconciliation, static
  release `faostat-20261201-b64a1a09`, map-first atlas with synchronised comparison, country profiles,
  rankings, scatter, exports, EN/FR.
- Water and land extensions from FAOSTAT RL/SDGB/LC; country-pack validator with a synthetic example.
- Precipitation/SPI and raster modules not available (source hosts blocked).
