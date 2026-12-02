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

## 10. Precipitation pilot (CHIRPS v3.0, Sahel) — experimental

Implemented in `pipeline/pipeline/climate.py` and `pipeline/pipeline/transforms/zonal.py`; parameters in
`config/sources/chirps.yml`.

- **Source**: CHIRPS v3.0 final monthly Africa GeoTIFFs (0.05°, EPSG:4326, monthly totals in mm),
  1981–2025 (complete calendar years only; 2026 is partial and recent months can be revised). Each file is
  checked for grid shape, origin, resolution, CRS, data type and SHA-256 before use. Cells equal to −9999,
  non-finite or negative are invalid; they are never set to zero.
- **Pilot geography**: the eight Sahelian mainland CILSS member states — Burkina Faso, Chad, Gambia,
  Guinea-Bissau, Mali, Mauritania, Niger and Senegal — joined to FAOSTAT by M49. Analysis polygons:
  Natural Earth 1:50 m v4.1.0 GeoJSON (full precision, pinned SHA-256), never the simplified display layer.
- **Zonal mean**: weight(cell) = fraction of the cell inside the country × spherical cell area
  (R² · Δλ · |sin φ₁ − sin φ₂|, R = 6,371.0088 km). The fraction is estimated by rasterising the polygon on a
  10 × 10 finer grid. Country value = Σ(value × weight) / Σ(weight) over valid cells. A country-month is
  rejected if valid cells cover less than 80 % of the country's weighted area. This is a whole-land mean;
  crop-weighted means need a crop mask (CROPGRIDS) and are not computed.
- **Totals**: annual (January–December) and seasonal (June–September, the main Sahelian rainy season) totals
  are sums of country monthly means and exist only when every month of the period is valid. A fixed season is
  used for all pilot countries; it is not a validated crop calendar.
- **Baseline**: fixed 1991–2020 per country and period; computed only with ≥ 27 valid years of 30;
  otherwise no anomaly is published and validation reports it.
- **Relative anomaly** = 100 × (P − mean) / mean, only for mean > 0, in %. Changes of anomalies over time
  are shown in percentage points.
- **Standardised anomaly** = (P − mean) / sd (sample standard deviation, ddof = 1), only when the
  standard deviation exceeds 10⁻⁹ × max(1, |mean|), which excludes spreads that are zero apart from
  floating-point rounding. It is a simple z-score, **not the SPI** (no gamma fit and no handling of
  zero-rainfall probability).
- **Cross-checks** (in each run's `report.json` and the release validation report):
  1. an independent estimator — the unweighted mean of valid cells whose centres fall inside the polygon
     (no fractional overlap, no area weights; different code) — for the annual totals of 1985, 1995, 2005,
     2015 and 2025 (tolerance 5 %);
  2. CHC's own annual Africa product for the same years, aggregated with the same zonal weights, against
     the sum of monthly country means (tolerance 2 %);
  3. every published value compared with the pilot output (exact within storage rounding).
- **Analysis guards**: with eight countries the relationship panel shows no correlation (minimum 10 pairs).
  Rainfall–yield comparisons are descriptive; rainfall is not a measure of agricultural drought.

Not implemented: SPI, crop-calendar seasons, crop-area weighting, other regions, ERA5-Land and NASA POWER
comparisons, and raster display layers.
