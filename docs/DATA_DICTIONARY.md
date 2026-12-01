# Data dictionary

## Canonical fact table (`data/processed/<build_id>/facts.parquet`, offline)

| Column | Type | Description |
|---|---|---|
| `geo_id` | text | UN M49 code (3 digits) as published by FAOSTAT |
| `geography_version` | text | `faostat-m49__ne50m-v4.1.0` |
| `faostat_area_code` | text | FAOSTAT area code |
| `indicator_id` | text | Registry id (e.g. `crop_yield`) |
| `item_id` | text | Crop id (`maize`…) or `total` |
| `year`, `period_start`, `period_end`, `frequency` | int, date, date, text | Calendar year; annual |
| `source_id`, `source_series_id` | text | `faostat`; e.g. `QCL:item=56:element=5412` |
| `dataset_version` | text | Domain and catalogue update date, e.g. `QCL@2025-12-31T00:00:00` |
| `value`, `unit` | double, text | Converted value in display unit; null when missing |
| `raw_value`, `raw_unit`, `raw_flag`, `flag_description` | text | Exactly as in the source |
| `status` | text | official, external, estimated, imputed, low_reliability, missing, suppressed, derived, unflagged |
| `baseline_id` | text | e.g. `gistemp-1951-1980` for temperature change |
| `aggregation_method` | text | `none (published country value)` or derivation formula |
| `coverage`, `uncertainty_lower`, `uncertainty_upper`, `uncertainty_type` | — | Null: not published by the sources used |
| `lineage_id` | text | Source ZIP hash prefix or derivation hash |
| `synthetic` | bool | True only for fixture builds |

Uniqueness key: (`geo_id`, `indicator_id`, `item_id`, `year`) within a release; duplicates are a critical
failure.

## Browser release files

- `manifest.json`: `schema_version`, `release_id`, `generated_at_utc`, `synthetic`, `profile`, `build_id`,
  `code_revision`, `config_sha256`, `registry_version`, `geography_version`, `boundary`, `licence`,
  `disclaimer`, `sources[]` (domain, title, url, catalogue update, retrieval time, sha256, bytes, mode,
  licence, citation), `transformations[]`, `coverage{}`, `build_counts`, `files{path: sha256}`, `quality`.
- `indicators.json`: registry (titles, descriptions and caveats in EN/FR, unit, kind, change rule, scale,
  precision, valid range, source codes, baseline) plus per-item availability (`first_year`, `last_year`,
  `default_year`, `countries_with_data`, `file`).
- `geographies.json`: crosswalk records (`geo_id`, `faostat_area_code`, `name`, `kind`, `boundary_id`,
  `region`, `subregion`, `note`) and the boundary disclaimer.
- `obs/<indicator>/<item>.json`: `first_year`, `last_year`, `default_year`, `legend` (method, breaks, min,
  max), `coverage{year: {valid, missing}}`, `series{geo_id: {v[], s, f[]}}`, `refs{aggregate geo_id: …}`.
  `v` holds one value per year (null = none), `s` one status character per year (`A` official, `X`
  external, `E` estimated, `I` imputed, `U` low reliability, `D` derived, `-` missing, `S` suppressed,
  `N` unflagged, `.` no record), `f` the raw flags.
- `validation_report.json` / `.md`: see `DATA_QUALITY.md`.

`default_year` = the most recent year whose country coverage is at least 80 % of the best-covered year.

## Indicators (registry version 2026.12.1)

| id | Theme | Unit | Kind | Change rule | Status |
|---|---|---|---|---|---|
| crop_production | production | t | extensive | percent | verified |
| crop_area_harvested | production | ha | extensive | percent | verified |
| crop_yield | production | t/ha | intensive | percent | verified |
| crop_yield_recomputed | production | t/ha | intensive (derived) | percent | verified |
| agricultural_land_area / _share | land | ha / % | extensive / share | percent / pp | verified |
| cropland_area / cropland_share | land | ha / % | extensive / share | percent / pp | verified |
| pasture_area | land | ha | extensive | percent | verified |
| temperature_change | climate | °C | anomaly (1951–1980) | absolute | verified |
| emissions_farm_gate / emissions_agrifood | emissions | kt CO2eq (AR5) | extensive | percent | verified |
| irrigation_equipped_area / _share_cropland | water | ha / % | extensive / share | percent / pp | verified |
| irrigation_actual_share_agland | water | % of agricultural land | share | pp | verified |
| water_stress | water | % (SDG 6.4.2) | share | pp | verified |
| water_use_efficiency / _agriculture | water | USD/m³ (SDG 6.4.1) | intensive | percent | verified |
| forest_area / forest_share | land | ha / % | extensive / share | percent / pp | verified |
| landcover_tree_modis / landcover_cropland_modis | land | ha (EO) | extensive | percent | experimental |

## Export columns (CSV and JSON)

`release_id, indicator_id, indicator_title, item_id, item_source_name, geo_id_m49, faostat_area_code,
geography_name, geography_kind, period, value, unit, status, raw_flag, source_domain, source_codes,
source_last_update, method, citation, licence`. UTF-8 with BOM; text cells starting with `= + - @` or
control characters are prefixed with `'`; numbers are written as numbers. Suppressed values are never
written.
