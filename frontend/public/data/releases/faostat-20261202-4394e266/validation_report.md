# Validation report — faostat-20261202-4394e266

Validated at 2026-12-02T11:38:53Z (production mode: True).

**Result: PASSED** — 0 critical, 14 warnings, 100 informational.

## Critical and warning checks

- **WARNING** `climate_centroid_crosscheck` — annual totals vs independent centroid-in-polygon unweighted means: median relative difference 0.0012, max 0.0984; above 0.05: ['Saint Helena (654)']
- **WARNING** `climate_area_check` — 11 of 53 analysis polygons differ from FAOSTAT country area by more than 5 %: W. Sahara (732) -65.9 %, Saint Helena (654) -52.2 %, Somalia (706) -25.7 %, Comoros (174) -15.4 %, Liberia (430) -14.1 %, Guinea-Bissau (624) -11.3 %, Gambia (270) -8.7 %, Libya (434) -7.6 %, Niger (562) -6.5 %, Djibouti (262) -6.5 %, Morocco (504) +30.4 %
- **WARNING** `climate_cropgrids_vs_faostat` — CROPGRIDS harvested area inside analysis polygons vs FAOSTAT 2020 (producers >= 10,000 ha): 16 outside 0.67–1.5 Burundi (108) maize 0.63, Central African Rep. (140) maize 0.40, Comoros (174) maize 0.00, Gambia (270) maize 1.52, Guinea-Bissau (624) maize 0.51, Sudan (729) maize 0.41, Uganda (800) maize 0.47, Gambia (270) millet 1.82, Guinea-Bissau (624) millet 0.61, S. Sudan (728) millet 0.23, Uganda (800) millet 2.95, Angola (024) sorghum 1.87, Botswana (072) sorghum 0.52, Lesotho (426) sorghum 1.78, Somalia (706) sorghum 0.15, Uganda (800) sorghum 1.76. Not independent (CROPGRIDS is calibrated to FAOSTAT 2020); weights are relative.
- **WARNING** `climate_licence_unverified` — CHIRPS licence not verified from reachable sources; confirm before any public deployment
- **WARNING** `crop_calendar_licence_unverified` — FAO Crop Calendar licence not stated in the application or API; only derived season months are published; confirm before any public deployment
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

Deterministic stratified sample (seed 20261201): per indicator × item, two ordinary values, one estimated/imputed/external value, one zero and one missing value where present. Release values are compared with an independent standard-library read of the official bulk ZIP.

| Indicator | Item | Area code | Year | Raw value | Raw unit | Flag | Expected | Release | Result |
|---|---|---|---|---|---|---|---|---|---|
| crop_production | millet | 133 | 1976 | 477000.000000 | t | A | 477000.0 | 477000 | match |
| irrigation_equipped_area | total | 27 | 1987 | 1257.000000 | 1000 ha | A | 1257000.0 | 1257000 | match |
| pasture_area | total | 157 | 2024 |  | 1000 ha | L | None | None | match |
| pasture_area | total | 106 | 2003 | 4368.000000 | 1000 ha | A | 4368000.0 | 4368000 | match |
| crop_production | soybeans | 195 | 2015 |  | t | M | None | None | match |
| crop_area_harvested | cassava | 91 | 1968 |  | ha | M | None | None | match |
| crop_area_harvested | wheat | 10 | 1972 | 7604082.000000 | ha | A | 7604082.0 | 7604082 | match |
| cropland_share | total | 97 | 2004 | 53.600000 | % | E | 53.6 | 53.6 | match |
| water_use_efficiency_agriculture | total | 158 | 2017 | 0 | USD/m3 | A | 0.0 | 0 | match |
| crop_area_harvested | rice | 81 | 2024 | 472900.000000 | ha | E | 472900.0 | 472900 | match |
| crop_yield | soybeans | 81 | 2023 | 1857.100000 | kg/ha | X | 1.8571 | 1.8571 | match |
| crop_production | soybeans | 38 | 1962 | 30.000000 | t | E | 30.0 | 30 | match |
| crop_yield | cassava | 35 | 2018 | 14901.900000 | kg/ha | A | 14.9019 | 14.9019 | match |
| water_use_efficiency_agriculture | total | 109 | 2014 | 0.64 | USD/m3 | A | 0.64 | 0.64 | match |
| crop_yield | cassava | 101 | 1961 | 7570.700000 | kg/ha | A | 7.5706999999999995 | 7.5707 | match |
| crop_area_harvested | rice | 208 | 2020 | 12900.000000 | ha | A | 12900.0 | 12900 | match |
| crop_yield | cassava | 86 | 2004 | 6558.900000 | kg/ha | E | 6.5588999999999995 | 6.5589 | match |
| crop_production | cassava | 132 | 1967 | 0.000000 | t | A | 0.0 | 0 | match |
| agricultural_land_area | total | 214 | 2016 | 794.000000 | 1000 ha | A | 794000.0 | 794000 | match |
| irrigation_actual_share_agland | total | 20 | 2006 | 0.000000 | % | E | 0.0 | 0 | match |
| crop_area_harvested | sorghum | 171 | 1968 | 0.000000 | ha | A | 0.0 | 0 | match |
| crop_production | maize | 189 | 2016 |  | t | M | None | None | match |
| crop_production | potatoes | 67 | 1987 | 490500.000000 | t | A | 490500.0 | 490500 | match |
| crop_production | maize | 220 | 2021 | 0.000000 | t | A | 0.0 | 0 | match |
| water_use_efficiency_agriculture | total | 16 | 2002 |  | USD/m3 | O | None | None | match |
| cropland_share | total | 205 | 1969 | 0.000000 | % | E | 0.0 | 0 | match |
| crop_yield | wheat | 7 | 1980 | 583.300000 | kg/ha | E | 0.5832999999999999 | 0.5833 | match |
| crop_area_harvested | cassava | 115 | 1973 | 2500.000000 | ha | A | 2500.0 | 2500 | match |
| crop_area_harvested | cassava | 28 | 1975 | 1654.000000 | ha | A | 1654.0 | 1654 | match |
| crop_yield | potatoes | 73 | 2019 | 11944.800000 | kg/ha | A | 11.944799999999999 | 11.9448 | match |
| crop_area_harvested | soybeans | 207 | 2010 | 15.000000 | ha | A | 15.0 | 15 | match |
| crop_production | cassava | 91 | 1962 |  | t | M | None | None | match |
| crop_area_harvested | sorghum | 3 | 2007 |  | ha | M | None | None | match |
| crop_area_harvested | maize | 182 | 1972 | 2800.000000 | ha | E | 2800.0 | 2800 | match |
| crop_yield | sorghum | 208 | 2011 | 798.100000 | kg/ha | A | 0.7981 | 0.7981 | match |
| crop_production | wheat | 249 | 1987 | 112527.000000 | t | A | 112527.0 | 112527 | match |
| water_use_efficiency | total | 108 | 2000 | 2.71 | USD/m3 | A | 2.71 | 2.71 | match |
| crop_production | maize | 165 | 1975 | 802476.000000 | t | A | 802476.0 | 802476 | match |
| irrigation_actual_share_agland | total | 28 | 2016 | 11.010000 | % | E | 11.01 | 11.01 | match |
| landcover_tree_modis | total | 157 | 2024 |  | 1000 ha | L | None | None | match |
| crop_area_harvested | millet | 215 | 1992 | 308557.000000 | ha | A | 308557.0 | 308557 | match |
| crop_production | wheat | 116 | 1983 | 124000.000000 | t | X | 124000.0 | 124000 | match |
| crop_production | millet | 113 | 1998 |  | t | M | None | None | match |
| crop_yield | millet | 38 | 2004 | 908.600000 | kg/ha | A | 0.9086000000000001 | 0.9086 | match |
| crop_area_harvested | sorghum | 114 | 1962 | 164000.000000 | ha | E | 164000.0 | 164000 | match |
| crop_area_harvested | wheat | 147 | 2007 | 2369.000000 | ha | A | 2369.0 | 2369 | match |
| crop_yield | wheat | 39 | 1973 | 2333.300000 | kg/ha | A | 2.3333000000000004 | 2.3333 | match |
| water_use_efficiency | total | 33 | 2007 | 30.78 | USD/m3 | A | 30.78 | 30.78 | match |
| irrigation_equipped_share_cropland | total | 37 | 1991 | 0.000000 | % | E | 0.0 | 0 | match |
| landcover_tree_modis | total | 196 | 2015 | 16.730000 | 1000 ha | E | 16730.0 | 16730 | match |
| crop_production | potatoes | 107 | 2008 |  | t | M | None | None | match |
| crop_production | soybeans | 184 | 1965 | 0.000000 | t | A | 0.0 | 0 | match |
| crop_area_harvested | cassava | 61 | 1961 | 15000.000000 | ha | E | 15000.0 | 15000 | match |
| crop_production | sorghum | 29 | 1969 | 21000.000000 | t | E | 21000.0 | 21000 | match |
| crop_yield | millet | 98 | 2000 | 3631.900000 | kg/ha | E | 3.6319000000000004 | 3.6319 | match |
| crop_yield | sorghum | 75 | 2019 | 629.600000 | kg/ha | E | 0.6296 | 0.6296 | match |
| crop_yield | potatoes | 165 | 1994 | 13317.100000 | kg/ha | A | 13.3171 | 13.3171 | match |
| irrigation_equipped_area | total | 119 | 2013 | 0.630000 | 1000 ha | A | 630.0 | 630 | match |
| crop_production | wheat | 272 | 2013 | 2690266.000000 | t | A | 2690266.0 | 2690266 | match |
| agricultural_land_share | total | 167 | 2023 | 45.800000 | % | E | 45.8 | 45.8 | match |
| crop_production | rice | 194 | 2002 |  | t | M | None | None | match |
| pasture_area | total | 52 | 1999 | 2630.600000 | 1000 ha | A | 2630600.0 | 2630600 | match |
| crop_area_harvested | millet | 68 | 1992 | 0.000000 | ha | A | 0.0 | 0 | match |
| crop_production | millet | 250 | 2001 | 35231.000000 | t | A | 35231.0 | 35231 | match |
| water_stress | total | 175 | 2015 | 1.5 | % | I | 1.5 | 1.5 | match |
| water_use_efficiency | total | 57 | 2010 |  | USD/m3 | O | None | None | match |
| crop_production | soybeans | 27 | 1977 | 89754.000000 | t | A | 89754.0 | 89754 | match |
| crop_area_harvested | maize | 10 | 1980 | 54063.000000 | ha | A | 54063.0 | 54063 | match |
| water_stress | total | 299 | 2021 | 53.29 | % | A | 53.29 | 53.29 | match |
| crop_area_harvested | sorghum | 250 | 1985 | 41000.000000 | ha | A | 41000.0 | 41000 | match |
| crop_area_harvested | soybeans | 103 | 2006 | 29.000000 | ha | I | 29.0 | 29 | match |
| water_use_efficiency_agriculture | total | 174 | 2017 | 0.48 | USD/m3 | A | 0.48 | 0.48 | match |
| temperature_change | total | 200 | 2016 |  | °C | O | None | None | match |
| crop_yield | maize | 181 | 1992 | 410.800000 | kg/ha | A | 0.4108 | 0.4108 | match |
| cropland_share | total | 157 | 2024 |  | % | L | None | None | match |
| crop_area_harvested | potatoes | 168 | 1967 | 30.000000 | ha | A | 30.0 | 30 | match |
| emissions_farm_gate | total | 91 | 1992 | 2882.467400 | kt | E | 2882.4674 | 2882.4674 | match |
| crop_area_harvested | potatoes | 90 | 1997 |  | ha | M | None | None | match |
| crop_area_harvested | potatoes | 184 | 2016 | 106236.000000 | ha | A | 106236.0 | 106236 | match |
| landcover_cropland_modis | total | 223 | 2004 | 21861.160000 | 1000 ha | E | 21861160.0 | 21861160 | match |
| crop_production | wheat | 225 | 2012 |  | t | M | None | None | match |
| agricultural_land_share | total | 157 | 2023 |  | % | L | None | None | match |
| agricultural_land_area | total | 68 | 1979 | 31834.000000 | 1000 ha | A | 31834000.0 | 31834000 | match |
| crop_area_harvested | wheat | 225 | 2011 |  | ha | M | None | None | match |
| crop_production | cassava | 58 | 2000 | 84971.000000 | t | A | 84971.0 | 84971 | match |
| crop_area_harvested | wheat | 179 | 1968 | 0.000000 | ha | A | 0.0 | 0 | match |
| cropland_area | total | 87 | 2010 | 22.391000 | 1000 ha | A | 22391.0 | 22391 | match |
| crop_yield | rice | 226 | 2024 | 1304.300000 | kg/ha | X | 1.3043 | 1.3043 | match |
| crop_area_harvested | millet | 90 | 2001 | 118000.000000 | ha | E | 118000.0 | 118000 | match |
| crop_area_harvested | soybeans | 89 | 1976 | 0.000000 | ha | A | 0.0 | 0 | match |
| forest_share | total | 85 | 2013 | 0.000000 | % | E | 0.0 | 0 | match |
| crop_area_harvested | potatoes | 233 | 1963 | 0.000000 | ha | A | 0.0 | 0 | match |
| irrigation_equipped_share_cropland | total | 157 | 2024 |  | % | L | None | None | match |
| pasture_area | total | 86 | 1973 | 2.000000 | 1000 ha | I | 2000.0 | 2000 | match |
| crop_production | potatoes | 176 | 2013 | 1174.450000 | t | I | 1174.45 | 1174.45 | match |
| crop_production | potatoes | 183 | 1971 | 3782900.000000 | t | A | 3782900.0 | 3782900 | match |
| crop_yield | wheat | 201 | 1980 | 0.000000 | kg/ha | E | 0.0 | 0 | match |
| crop_production | millet | 250 | 2015 | 43776.450000 | t | I | 43776.45 | 43776.45 | match |
| crop_area_harvested | soybeans | 48 | 2004 |  | ha | M | None | None | match |
| crop_production | sorghum | 110 | 2024 |  | t | M | None | None | match |
| emissions_agrifood | total | 260 | 2021 | 0.000000 | kt | E | 0.0 | 0 | match |
| crop_area_harvested | maize | 231 | 2001 | 27829720.000000 | ha | A | 27829720.0 | 27829720 | match |
| water_stress | total | 170 | 2003 |  | % | O | None | None | match |
| forest_share | total | 160 | 2008 | 72.240000 | % | E | 72.24 | 72.24 | match |
| irrigation_equipped_area | total | 157 | 2024 |  | 1000 ha | L | None | None | match |
| forest_area | total | 226 | 2013 | 2748.930000 | 1000 ha | I | 2748930.0 | 2748930 | match |
| crop_production | cassava | 109 | 2000 | 15371.000000 | t | A | 15371.0 | 15371 | match |
| crop_yield | soybeans | 184 | 2002 | 546.100000 | kg/ha | A | 0.5461 | 0.5461 | match |
| crop_area_harvested | rice | 191 | 2021 |  | ha | M | None | None | match |
| crop_yield | millet | 159 | 1974 | 932.700000 | kg/ha | A | 0.9327000000000001 | 0.9327 | match |
| crop_yield | sorghum | 112 | 2024 | 19953.700000 | kg/ha | A | 19.9537 | 19.9537 | match |
| crop_production | sorghum | 112 | 1970 | 0.000000 | t | A | 0.0 | 0 | match |
| cropland_area | total | 157 | 2023 |  | 1000 ha | L | None | None | match |
| crop_production | maize | 90 | 1972 | 67000.000000 | t | X | 67000.0 | 67000 | match |
| cropland_area | total | 203 | 1977 | 20604.000000 | 1000 ha | A | 20604000.0 | 20604000 | match |
| crop_production | rice | 168 | 1996 | 650.000000 | t | X | 650.0 | 650 | match |
| water_stress | total | 131 | 2015 | 3.19 | % | A | 3.19 | 3.19 | match |
| landcover_cropland_modis | total | 157 | 2024 |  | 1000 ha | L | None | None | match |
| crop_production | rice | 170 | 2020 | 3434199.000000 | t | A | 3434199.0 | 3434199 | match |
| crop_area_harvested | maize | 112 | 1997 | 0.000000 | ha | E | 0.0 | 0 | match |

## Informational checks

- `climate_coverage` — CHIRPS chirps-africa: 53 countries processed, 3 excluded ['Cabo Verde: outside the CHIRPS Africa grid (polygon outside the grid)', 'Mauritius: outside the CHIRPS Africa grid (polygon outside the grid)', 'Seychelles: outside the CHIRPS Africa grid (polygon outside the grid)']; 28620 country-months, 0 rejected for valid share < 0.8
- `climate_jjas_regime` — June–September indicators published for 16 of 53 countries (June–September >= 60 % of mean annual rainfall)
- `climate_spi_fits` — SPI gamma fits: 95 accepted, 11 rejected (no SPI published for rejected series)
- `climate_spi_mle_crosscheck` — SPI with Thom's approximation vs exact maximum likelihood: max |difference| 0.00022 (tolerance 0.05)
- `climate_crop_seasons` — crop seasons (country x crop): {'no_calendar': 36, 'rejected': 52, 'used': 37, 'no_crop': 34}; rejected reasons are listed in detail
- `climate_annual_crosscheck` — sum of monthly country means vs CHC annual product: max relative difference 2.22e-08, median 4.20e-10 (tolerance 0.02)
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
- `status_mix` — precip_annual_anomaly_pct/total
- `status_mix` — precip_annual_spi/total
- `status_mix` — precip_annual_total/total
- `status_mix` — precip_crop_season_anomaly_pct/maize
- `status_mix` — precip_crop_season_anomaly_pct/millet
- `status_mix` — precip_crop_season_anomaly_pct/sorghum
- `status_mix` — precip_crop_season_spi/maize
- `status_mix` — precip_crop_season_spi/millet
- `status_mix` — precip_crop_season_spi/sorghum
- `status_mix` — precip_crop_season_total/maize
- `status_mix` — precip_crop_season_total/millet
- `status_mix` — precip_crop_season_total/sorghum
- `status_mix` — precip_jjas_anomaly_pct/total
- `status_mix` — precip_jjas_spi/total
- `status_mix` — precip_jjas_total/total
- `status_mix` — precip_jjas_zscore/total
- `status_mix` — temperature_change/total
- `status_mix` — water_stress/total
- `status_mix` — water_use_efficiency/total
- `status_mix` — water_use_efficiency_agriculture/total
- `climate_publication_match` — all 15030 CHIRPS pilot values match the climate output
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
- `reconciliation` — 120 sampled values match an independent read of the raw bulk files
