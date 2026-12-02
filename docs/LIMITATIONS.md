# Known limitations

## Data
- Statistics come from FAOSTAT plus CHIRPS precipitation for 53 African countries. Precipitation outside
  Africa, ERA5-Land, raster layers (CROPGRIDS display, WaPOR) and AQUASTAT-only variables are not available.
- Precipitation means use Natural Earth 1:50 m polygons. Several differ from FAOSTAT's country areas:
  Natural Earth draws much of Western Sahara inside Morocco and separates Somaliland from Somalia, so those
  countries' rainfall means cover a different territory from FAOSTAT's statistics; small islands (Saint
  Helena, Comoros) are poorly resolved. The licences of CHIRPS and the FAO Crop Calendar could not be
  verified from reachable pages.
- SPI is a precipitation-only index (no evaporation, soil moisture or crop stage); it is withheld where the
  gamma fit fails its goodness-of-fit test (11 of 106 series).
- Crop seasons come from AEZ-level calendars aggregated by a majority rule; seasons are rejected when longer
  than 8 months or holding under half of annual rainfall. Grain-maize calendars are rare in the FAO Crop
  Calendar (only Zimbabwe passes), so maize crop-season rainfall is almost absent. Crop weights are a single
  2020 CROPGRIDS map applied to all years.
- Precipitation anomalies use a 1991–2020 baseline computed here; temperature anomalies use FAOSTAT's
  1951–1980 baseline. The two are never compared as if they shared a baseline.
- Temperature anomalies use the provider's 1951–1980 baseline and the meteorological year; they are not
  growing-season indicators.
- Reconciliation reads the same official bulk files as the pipeline (through an independent code path).
  No external check against the FAOSTAT API or portal was possible.
- FAOSTAT country series include estimated and imputed values; flags are shown, but the app does not
  assess their quality beyond what FAOSTAT publishes.
- Land-cover values (MODIS) are EO classifications and are labelled experimental.

## Geography
- Natural Earth 1:50 m de facto boundaries are a display layer; 18 small territories have no polygon;
  France's polygon includes French Guiana. A disclaimer is shown.
- Web Mercator distorts area at global scale; a globe view is offered.
- No subnational maps in the app yet; country packs are validated offline only.

## Analysis
- Associations are descriptive (Pearson, Spearman, ≥ 10 pairs); no significance testing, detrending,
  anomaly correlation over time, or causal analysis.
- No regional aggregates are computed by the app; FAOSTAT's published aggregates are shown as references
  in profiles only.

## Product
- Map PNG/SVG export is not implemented (licence and attribution layout not validated).
- French is the only second language; translations have not been reviewed by a native editor.
- WCAG 2.2 AA is a target: automated axe checks and keyboard paths pass, but no full manual audit with
  assistive technologies was done. The map canvas itself is not screen-reader accessible; the table view is
  the accessible equivalent.
- Performance figures were measured in headless Chromium with software WebGL; real devices will differ.
