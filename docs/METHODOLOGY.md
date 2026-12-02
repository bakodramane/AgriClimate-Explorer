# Methodology

The rules below are implemented in `pipeline/pipeline/transforms/stats.py` (Python) and mirrored in
`frontend/src/utils/stats.ts` (TypeScript); both are unit-tested against the same expectations.

## 1. Values shown

- Values are **published FAOSTAT values**, converted only by the explicit unit dictionary
  (`pipeline/pipeline/transforms/units.py`): kg/ha → t/ha (×0.001), 1000 ha → ha (×1000). Raw value,
  raw unit and raw flag are stored for every fact.
- Rows with FAO projection flag `F` are excluded. Missing values (flags M, O, L) stay missing; they are
  never replaced by zero, interpolated or forward-filled. A valid zero is coloured as a value.
- Percentages that FAOSTAT publishes (shares of land area, of cropland and of agricultural land) are used
  as published instead of recomputing them from separately rounded totals.

## 2. Yield

- **Published yield** (QCL element 5412) is the default yield indicator.
- **Recomputed yield** = production (t) ÷ area harvested (ha) for the same crop, country and year. A zero
  or missing area gives **no value** (never zero or infinity). It is shown as a separate indicator.
- Validation compares the two for every country-year with both values (tolerance 0.0001 t/ha + 0.5 %).
  In the current release 1–3 % of pairs per crop differ beyond tolerance, mainly small territories and
  imputed series; these are reported as warnings (see `VALIDATION_REPORT.md`) and are **not** forced to agree.
- Regional yields are never averages of country yields. Where aggregate yields are needed they are
  ratios of summed production to summed area over the same countries. The app displays FAOSTAT's own
  regional aggregates as reference lines and does not compute its own regional totals.

## 3. Change over an interval

| Indicator kind | Rule | Unit |
|---|---|---|
| Levels and intensities (production, area, yield, emissions, WUE) | 100 × (end − start) / start, only if start > 0 | % |
| Shares (cropland share, water stress, irrigation share) | end − start | percentage points |
| Anomalies (temperature change) | end − start | °C |

Change maps use only countries with both values; the legend is a symmetric diverging scale computed for
the displayed pairs and labelled as such. Percent change of temperature anomalies is never computed.

## 4. Temperature anomaly

FAOSTAT's "Temperature change on land" is an anomaly relative to **1951–1980** (provider baseline, NASA
GISS GISTEMP), for the meteorological year December–November. The legend states this baseline. The
app derives **no** new climate anomalies, so the 1991–2020 baseline and 27-of-30-years completeness rule
in the brief do not apply to any shown value yet. The meteorological year is not a crop season; the
comparison presets say so.

## 5. Emissions

Farm-gate (item 6996) and agrifood-system (item 6518) emissions are separate indicators, both CO2eq with
**AR5 GWP-100**, FAO Tier 1 (source 3050). They overlap in scope and are never summed. No emission
intensity is computed (scopes and denominators would not match a single crop).

## 6. Water

SDG 6.4.2 (level of water stress) and SDG 6.4.1 (water-use efficiency) are the **published official series**
from FAOSTAT's SDG domain. Water stress is not capped at 100 %. Water-use efficiency is an economic
measure (USD/m³) and is not crop water productivity. Area equipped for irrigation is distinguished from
area actually irrigated, and each share names its denominator.

## 7. Geography

- Join: FAOSTAT area code → UN M49 code (published in each bulk file) → Natural Earth boundary id
  (ISO 3166-1 numeric, equal to M49 for countries). No name joins.
- FAOSTAT aggregates (area codes ≥ 5000, plus 351 "China" and 420 "Sub-Saharan Africa") are excluded
  from maps and rankings and kept as reference lines. China is mapped through its components
  (mainland 156, Hong Kong SAR 344, Macao SAR 446, Taiwan Province 158) to avoid double counting.
- Historical entities (USSR, Yugoslav SFR, Czechoslovakia, Ethiopia PDR, Belgium-Luxembourg,
  Sudan (former), Serbia and Montenegro, Netherlands Antilles (former), Pacific Islands Trust Territory)
  are kept in tables and exports and never painted onto current boundaries.
- 18 FAOSTAT territories have no polygon at 1:50 m (e.g. Réunion, Martinique, French Guiana, Tuvalu);
  they are listed in the validation report and remain available in tables and exports. Natural Earth's
  France polygon includes French Guiana.
- Display geometry: rings crossing the antimeridian are unwrapped for the planar renderer. Geometry is
  never used to compute statistics in the current release.

## 8. Legends

- **Fixed (default)**: 7 classes from dataset-wide quantiles of all country values over all years,
  rounded to 2 significant figures, so colours mean the same across years.
- **Quantiles for this year** (optional): recomputed per year; the legend warns that classes change.
- **Diverging** (anomalies, change maps): 7 classes symmetric around zero with a neutral grey class
  (±m/5), where m is the 98th percentile of |value| rounded to 1 significant figure. Extremes fall in the
  end classes; tooltips and tables keep raw values.
- No-data is a hatched pattern, suppressed values a dotted pattern, both distinct from any value colour.
- Comparisons: identical indicator, item and unit → one shared scale. Otherwise the right map uses a
  different hue (orange) and the UI states that colours are not comparable.

## 9. Exploratory associations

The relationship panel pairs countries with valid values on both maps for the displayed years, reports
the number of pairs and the number missing, and shows Pearson r and Spearman ρ only with ≥ 10 pairs. No
p-values, regression lines or causal language. The panel states that associations are descriptive,
confounded and spatially dependent.

## 10. Precipitation (CHIRPS v3.0, Africa) — experimental

Implemented in `pipeline/pipeline/climate.py`, `transforms/zonal.py`, `transforms/spi.py` and
`transforms/seasons.py`; parameters in `config/sources/chirps.yml`, `crop_calendar.yml` and `cropgrids.yml`.

- **Source**: CHIRPS v3.0 final monthly Africa GeoTIFFs (0.05°, EPSG:4326, monthly totals in mm), 1981–2025
  (complete calendar years only). Each file is checked for grid shape, origin, resolution, CRS, data type
  and SHA-256. Cells equal to −9999, non-finite or negative are invalid and never set to zero.
- **Coverage**: every country whose Natural Earth `REGION_UN` is Africa, joined to FAOSTAT by M49. 53 are
  processed; Cabo Verde, Mauritius and Seychelles lie outside the CHIRPS Africa domain and are excluded. The
  original eight-country Sahel pilot is a subset with unchanged values.
- **Whole-land mean**: weight(cell) = fraction of the cell inside the country (10 × 10 sub-sampling) ×
  spherical cell area. Country value = Σ(value × weight) / Σ(weight) over valid cells; a country-month is
  rejected when valid cells hold < 80 % of the weight.
- **Totals**: calendar-year and June–September totals are sums of monthly means over complete months only.
  **June–September indicators are published only where that window holds ≥ 60 % of mean 1991–2020
  annual rainfall** (16 countries: Benin, Burkina Faso, Chad, Eritrea, Gambia, Guinea, Guinea-Bissau, Mali,
  Mauritania, Niger, Nigeria, Senegal, Sierra Leone, South Sudan, Sudan, Togo); elsewhere the window does not
  represent the main rainy season.
- **Baseline and anomalies**: fixed 1991–2020, ≥ 27 valid years; relative anomaly = 100 × (P − mean)/mean
  for mean > 0; z-score = (P − mean)/sd with a guard against near-zero sd.
- **Cross-checks**: independent centroid-in-polygon unweighted estimator (tolerance 5 %), CHC's own annual
  product vs summed monthly means (tolerance 2 %), and every published value vs the climate output.

## 11. Standardized Precipitation Index (SPI)

Following McKee, Doesken & Kleist (1993), Edwards & McKee (1997) and the WMO SPI user guide (WMO-No. 1090):

1. One accumulated total per year for a fixed window (calendar year = SPI-12 ending December;
   June–September = SPI-4 ending September; crop season = SPI-n over the crop's main season).
2. Calibration on the 1991–2020 totals: q = share of zero totals; a two-parameter gamma (location 0) is fitted
   to the positive totals by maximum likelihood using Thom's approximation
   (A = ln mean − mean ln x; shape = (1 + √(1 + 4A/3)) / 4A; scale = mean / shape).
3. H(x) = q + (1 − q)·G(x); SPI = Φ⁻¹(H(x)), with H bounded to [0.001, 0.999] (|SPI| ≤ 3.09, flagged).
4. **Rejection rules** (no SPI is published; reasons are in the validation report): fewer than 27 baseline
   years; zero share > 20 %; zero dispersion; Anderson–Darling goodness of fit with a parametric-bootstrap
   p-value (499 replicates, fixed seed) below 0.05.
5. Validation: analytic tests (median → 0, Φ⁻¹ mapping, zero handling, bounds, rejection), Thom vs SciPy exact
   MLE on synthetic samples (≤ 2 % parameter difference), and on the real series the largest |SPI| difference
   between Thom and exact-MLE fits (0.00022 over 95 accepted series). 11 of 106 fits were rejected.
6. Legend categories are fixed (McKee): ≤ −2 extremely dry, −2 to −1.5 severely dry, −1.5 to −1 moderately
   dry, −1 to 1 near normal, and the wet equivalents. SPI is a precipitation index, not an agricultural
   drought index.

## 12. Crop seasons and cropland-weighted rainfall

- **Crop calendar**: FAO Crop Calendar records per agro-ecological zone (AEZ). Calendar crops are pinned by id
  and scientific name: maize = 0338 "Corn"; sorghum = 0325; millet = 0265, 0009, 0141, 0224. Id 0009 is
  displayed as "Anis" but carries the scientific name *Pennisetum glaucum* and lists pearl-millet varieties;
  it is treated as pearl millet. Id 0113 "Corn, sweet" (201 records) is **not** used for grain maize, so only
  one country (Zimbabwe) has a maize season.
- **Main season**: a month is in season when ≥ 50 % of the AEZs listing the crop have it between their
  earliest sowing and latest harvest month; the contiguous run (circular) with the largest summed count is the
  main season; secondary runs are reported, not used.
- **Rainfed-plausibility gate**: a season is used only if it lasts ≤ 8 months and holds ≥ 50 % of the mean
  annual rainfall over the crop's area. This rejects flood-recession (e.g. Mali sorghum Jan–May, 10 %),
  irrigated (Egypt sorghum, 6 %) and merged multi-season windows (Ethiopia, Rwanda, Somalia, Uganda) without
  interpreting free-text comments. Result: 37 country–crop seasons (sorghum 19, millet 17, maize 1).
- **Year assignment**: a season total belongs to the year in which its last month falls; each value records
  its actual period start and end.
- **Crop weights**: CROPGRIDS v1.08 harvested area (ha, circa 2020, 0.05°, aligned to CHIRPS through the
  geotransforms) × overlap fraction. Weighted means need ≥ 1,000 ha of the crop and ≥ 80 % valid weight.
  The single 2020 map is applied to all years; CROPGRIDS is calibrated to FAOSTAT 2020 and is not independent
  of it. Inside-polygon CROPGRIDS areas are compared with FAOSTAT 2020 in validation (warnings outside
  0.67–1.5 for producers ≥ 10,000 ha).

Not implemented: precipitation outside Africa, ERA5-Land, crop-stage-specific windows (e.g. flowering),
soil-moisture or evaporation-based drought indices, and raster display layers.
