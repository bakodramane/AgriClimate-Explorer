# Known limitations

## Data
- Statistics come from FAOSTAT, plus a CHIRPS precipitation pilot for eight Sahel countries. SPI, ERA5-Land,
  raster layers (CROPGRIDS, WaPOR) and AQUASTAT-only variables are not available.
- The CHIRPS pilot uses whole-country means (not cropland-weighted), a fixed June–September season (not a
  validated crop calendar) and Natural Earth 1:50 m polygons whose areas differ from FAOSTAT country areas by
  more than 5 % for Gambia, Guinea-Bissau and Niger (see the validation report). Its licence could not be
  verified from reachable sources.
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
