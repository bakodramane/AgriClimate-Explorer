# Validation report — faostat-20261201-e61345f1

Validated at 2026-12-01T23:19:18Z (production mode: True).

**Result: PASSED** — 0 critical, 9 warnings, 77 informational.

## Critical and warning checks

- **WARNING** `geography_unmatched` — 18 FAOSTAT countries/territories have no polygon at 1:50m; they remain in tables and exports
- **WARNING** `yield_identity` — cassava: 195 of 6169 published yields differ from production/area beyond tolerance
- **WARNING** `yield_identity` — maize: 94 of 9646 published yields differ from production/area beyond tolerance
- **WARNING** `yield_identity` — millet: 36 of 4699 published yields differ from production/area beyond tolerance
- **WARNING** `yield_identity` — potatoes: 91 of 8928 published yields differ from production/area beyond tolerance
- **WARNING** `yield_identity` — rice: 18 of 7247 published yields differ from production/area beyond tolerance
- **WARNING** `yield_identity` — sorghum: 101 of 6299 published yields differ from production/area beyond tolerance
- **WARNING** `yield_identity` — soybeans: 47 of 4950 published yields differ from production/area beyond tolerance
- **WARNING** `yield_identity` — wheat: 20 of 7088 published yields differ from production/area beyond tolerance

## Reconciliation sample

Deterministic stratified sample (seed 20261201): per indicator × item, one ordinary value, one estimated/imputed/external value, one zero and one missing value where present. Release values are compared with an independent standard-library read of the official bulk ZIP.

| Indicator | Item | Area code | Year | Raw value | Raw unit | Flag | Expected | Release | Result |
|---|---|---|---|---|---|---|---|---|---|
| cropland_share | total | 157 | 2023 |  | % | L | None | None | match |
| crop_yield | millet | 223 | 1990 | 1377.800000 | kg/ha | A | 1.3778 | 1.3778 | match |
| irrigation_equipped_share_cropland | total | 157 | 2024 |  | % | L | None | None | match |
| crop_production | maize | 131 | 2011 |  | t | M | None | None | match |
| water_use_efficiency_agriculture | total | 166 | 2007 |  | USD/m3 | O | None | None | match |
| water_use_efficiency_agriculture | total | 203 | 2009 | 0.32 | USD/m3 | A | 0.32 | 0.32 | match |
| crop_yield | potatoes | 226 | 1961 | 9090.900000 | kg/ha | E | 9.0909 | 9.0909 | match |
| crop_production | cassava | 86 | 2015 | 0.000000 | t | E | 0.0 | 0 | match |
| crop_yield | cassava | 55 | 2000 | 9534.400000 | kg/ha | E | 9.5344 | 9.5344 | match |
| crop_production | potatoes | 107 | 1974 | 0.000000 | t | A | 0.0 | 0 | match |
| pasture_area | total | 39 | 2009 | 45000.000000 | 1000 ha | I | 45000000.0 | 45000000 | match |
| water_use_efficiency | total | 134 | 2012 | 199.41 | USD/m3 | A | 199.41 | 199.41 | match |
| crop_area_harvested | sorghum | 212 | 1964 | 0.000000 | ha | A | 0.0 | 0 | match |
| cropland_area | total | 110 | 1982 | 5426.000000 | 1000 ha | A | 5426000.0 | 5426000 | match |
| irrigation_actual_share_agland | total | 162 | 2013 | 1.970000 | % | E | 1.97 | 1.97 | match |
| emissions_farm_gate | total | 190 | 2020 | 0.000000 | kt | E | 0.0 | 0 | match |
| agricultural_land_share | total | 65 | 2013 | 92.010000 | % | E | 92.01 | 92.01 | match |
| pasture_area | total | 212 | 2018 | 8189.365000 | 1000 ha | A | 8189365.0 | 8189365 | match |
| crop_area_harvested | cassava | 44 | 2011 | 174768.000000 | ha | A | 174768.0 | 174768 | match |
| crop_production | cassava | 23 | 1986 |  | t | M | None | None | match |
| irrigation_equipped_area | total | 157 | 2024 |  | 1000 ha | L | None | None | match |
| crop_yield | sorghum | 299 | 1999 | 0.000000 | kg/ha | A | 0.0 | 0 | match |
| agricultural_land_area | total | 214 | 2016 | 794.000000 | 1000 ha | A | 794000.0 | 794000 | match |
| crop_area_harvested | rice | 107 | 2018 | 734848.000000 | ha | I | 734848.0 | 734848 | match |
| cropland_area | total | 157 | 2024 |  | 1000 ha | L | None | None | match |
| crop_yield | rice | 176 | 2022 | 2169.800000 | kg/ha | E | 2.1698000000000004 | 2.1698 | match |
| crop_production | soybeans | 156 | 2008 |  | t | M | None | None | match |
| crop_production | sorghum | 198 | 2010 |  | t | M | None | None | match |
| cropland_share | total | 58 | 2001 | 11.230000 | % | E | 11.23 | 11.23 | match |
| temperature_change | total | 79 | 2021 | 1.319000 | °C | E | 1.319 | 1.319 | match |
| crop_production | rice | 250 | 1987 | 330000.000000 | t | A | 330000.0 | 330000 | match |
| crop_area_harvested | potatoes | 225 | 1967 | 0.000000 | ha | A | 0.0 | 0 | match |
| crop_area_harvested | maize | 225 | 1973 |  | ha | M | None | None | match |
| crop_yield | soybeans | 157 | 2019 | 2500.000000 | kg/ha | X | 2.5 | 2.5 | match |
| temperature_change | total | 21 | 1979 | 0.000000 | °C | E | 0.0 | 0 | match |
| water_use_efficiency | total | 251 | 2014 | 5.15 | USD/m3 | E | 5.15 | 5.15 | match |
| crop_yield | sorghum | 95 | 2013 | 1204.200000 | kg/ha | E | 1.2042000000000002 | 1.2042 | match |
| crop_production | rice | 201 | 1961 | 0.000000 | t | A | 0.0 | 0 | match |
| crop_area_harvested | potatoes | 133 | 1981 |  | ha | M | None | None | match |
| water_stress | total | 16 | 2003 |  | % | O | None | None | match |
| crop_yield | maize | 89 | 1983 | 1835.700000 | kg/ha | A | 1.8357 | 1.8357 | match |
| crop_area_harvested | cassava | 25 | 1996 | 120.000000 | ha | E | 120.0 | 120 | match |
| crop_yield | soybeans | 97 | 1981 | 1778.300000 | kg/ha | A | 1.7783 | 1.7783 | match |
| crop_production | sorghum | 235 | 2009 | 20000.000000 | t | X | 20000.0 | 20000 | match |
| crop_yield | potatoes | 166 | 1986 | 17522.400000 | kg/ha | A | 17.5224 | 17.5224 | match |
| crop_production | rice | 96 | 2021 |  | t | M | None | None | match |
| crop_area_harvested | rice | 251 | 1963 | 0.000000 | ha | A | 0.0 | 0 | match |
| crop_area_harvested | millet | 27 | 1980 | 0.000000 | ha | A | 0.0 | 0 | match |

## Informational checks

- `historical_entities` — historical entities kept but not mapped
- `status_mix` — agricultural_land_area/total
- `status_mix` — agricultural_land_share/total
- `status_mix` — crop_area_harvested/cassava
- `status_mix` — crop_area_harvested/maize
- `status_mix` — crop_area_harvested/millet
- `status_mix` — crop_area_harvested/potatoes
- `status_mix` — crop_area_harvested/rice
- `status_mix` — crop_area_harvested/sorghum
- `status_mix` — crop_area_harvested/soybeans
- `status_mix` — crop_area_harvested/wheat
- `status_mix` — crop_production/cassava
- `status_mix` — crop_production/maize
- `status_mix` — crop_production/millet
- `status_mix` — crop_production/potatoes
- `status_mix` — crop_production/rice
- `status_mix` — crop_production/sorghum
- `status_mix` — crop_production/soybeans
- `status_mix` — crop_production/wheat
- `status_mix` — crop_yield/cassava
- `status_mix` — crop_yield/maize
- `status_mix` — crop_yield/millet
- `status_mix` — crop_yield/potatoes
- `status_mix` — crop_yield/rice
- `status_mix` — crop_yield/sorghum
- `status_mix` — crop_yield/soybeans
- `status_mix` — crop_yield/wheat
- `status_mix` — crop_yield_recomputed/cassava
- `status_mix` — crop_yield_recomputed/maize
- `status_mix` — crop_yield_recomputed/millet
- `status_mix` — crop_yield_recomputed/potatoes
- `status_mix` — crop_yield_recomputed/rice
- `status_mix` — crop_yield_recomputed/sorghum
- `status_mix` — crop_yield_recomputed/soybeans
- `status_mix` — crop_yield_recomputed/wheat
- `status_mix` — cropland_area/total
- `status_mix` — cropland_share/total
- `status_mix` — emissions_agrifood/total
- `status_mix` — emissions_farm_gate/total
- `status_mix` — forest_area/total
- `status_mix` — forest_share/total
- `status_mix` — irrigation_actual_share_agland/total
- `status_mix` — irrigation_equipped_area/total
- `status_mix` — irrigation_equipped_share_cropland/total
- `status_mix` — landcover_cropland_modis/total
- `status_mix` — landcover_tree_modis/total
- `status_mix` — pasture_area/total
- `status_mix` — temperature_change/total
- `status_mix` — water_stress/total
- `status_mix` — water_use_efficiency/total
- `status_mix` — water_use_efficiency_agriculture/total
- `world_aggregate` — agricultural_land_area/total 2024: sum of 225 countries = 0.9989 x FAOSTAT World aggregate
- `world_aggregate` — crop_area_harvested/cassava 2024: sum of 97 countries = 0.9993 x FAOSTAT World aggregate
- `world_aggregate` — crop_area_harvested/maize 2024: sum of 168 countries = 0.9988 x FAOSTAT World aggregate
- `world_aggregate` — crop_area_harvested/millet 2024: sum of 76 countries = 1.0000 x FAOSTAT World aggregate
- `world_aggregate` — crop_area_harvested/potatoes 2024: sum of 154 countries = 0.9997 x FAOSTAT World aggregate
- `world_aggregate` — crop_area_harvested/rice 2024: sum of 135 countries = 0.9996 x FAOSTAT World aggregate
- `world_aggregate` — crop_area_harvested/sorghum 2024: sum of 116 countries = 0.9994 x FAOSTAT World aggregate
- `world_aggregate` — crop_area_harvested/soybeans 2024: sum of 109 countries = 1.0000 x FAOSTAT World aggregate
- `world_aggregate` — crop_area_harvested/wheat 2024: sum of 123 countries = 0.9999 x FAOSTAT World aggregate
- `world_aggregate` — crop_production/cassava 2024: sum of 97 countries = 0.9991 x FAOSTAT World aggregate
- `world_aggregate` — crop_production/maize 2024: sum of 169 countries = 0.9997 x FAOSTAT World aggregate
- `world_aggregate` — crop_production/millet 2024: sum of 76 countries = 1.0000 x FAOSTAT World aggregate
- `world_aggregate` — crop_production/potatoes 2024: sum of 154 countries = 0.9997 x FAOSTAT World aggregate
- `world_aggregate` — crop_production/rice 2024: sum of 135 countries = 0.9995 x FAOSTAT World aggregate
- `world_aggregate` — crop_production/sorghum 2024: sum of 116 countries = 0.9993 x FAOSTAT World aggregate
- `world_aggregate` — crop_production/soybeans 2024: sum of 108 countries = 1.0000 x FAOSTAT World aggregate
- `world_aggregate` — crop_production/wheat 2024: sum of 123 countries = 1.0000 x FAOSTAT World aggregate
- `world_aggregate` — cropland_area/total 2024: sum of 222 countries = 0.9989 x FAOSTAT World aggregate
- `world_aggregate` — emissions_agrifood/total 2024: sum of 231 countries = 0.9985 x FAOSTAT World aggregate
- `world_aggregate` — emissions_farm_gate/total 2024: sum of 230 countries = 0.9984 x FAOSTAT World aggregate
- `world_aggregate` — forest_area/total 2025: sum of 225 countries = 0.9988 x FAOSTAT World aggregate
- `world_aggregate` — irrigation_equipped_area/total 2024: sum of 191 countries = 0.9997 x FAOSTAT World aggregate
- `world_aggregate` — landcover_cropland_modis/total 2024: sum of 236 countries = 0.9997 x FAOSTAT World aggregate
- `world_aggregate` — landcover_tree_modis/total 2024: sum of 236 countries = 0.9979 x FAOSTAT World aggregate
- `world_aggregate` — pasture_area/total 2024: sum of 210 countries = 0.9989 x FAOSTAT World aggregate
- `reconciliation` — 48 sampled values match an independent read of the raw bulk files
