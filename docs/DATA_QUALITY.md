# Data quality framework

`python -m pipeline validate` writes `validation_report.json` (machine-readable) and
`validation_report.md` (human-readable) into the release directory. Any **critical** finding blocks
`publish`. **Warnings** must be reviewed and recorded; they are never silently suppressed.

## Checks

| Stage | Check | Severity |
|---|---|---|
| Fetch | Catalogue file name equals configured `expected_file`; HTTPS host allow-list; size caps; SHA-256 recorded | blocks fetch |
| Fetch | ZIP safety: traversal, absolute paths, symlinks, unexpected file types, bombs, corrupt archives | blocks fetch/build |
| Build | Every configured item/element/months/source code selects rows | critical |
| Build | Raw unit equals the registry's `raw_unit`; conversion factor equals the unit dictionary | critical |
| Build | Unknown flags (not in documented flag list) | critical |
| Build | Code conflicts in the geography crosswalk (one M49 for two area codes or vice versa) | critical |
| Build | Duplicate fact keys | critical |
| Build | Synthetic sources under the production profile | refused |
| Release | Manifest and chunk JSON schemas; file hashes match the manifest | critical |
| Release | Synthetic data in a production release | critical |
| Release | Values outside the indicator's valid range | warning |
| Release | Published vs recomputed yield beyond tolerance | warning |
| Release | Sum of countries vs FAOSTAT World aggregate in the default year (> 1 % gap) | warning |
| Release | Countries without polygons; boundaries without data; historical entities | warning / info |
| Release | Status mix, zeros, default-year coverage, excluded projections | info |
| Release | Independent reconciliation of ≥ 30 sampled values against the raw ZIP (standard-library CSV reader, not DuckDB) | critical if any mismatch or < 30 records |

## Reconciliation design

- Deterministic stratified sample (seed `20261201`): for each indicator × item, two ordinary values, one
  estimated/imputed/external value, one zero and one missing value where present; at most four per
  indicator × item; up to 120 records.
- Expected value = raw CSV value × unit factor; compared with the value in the **published browser
  JSON** (end to end), tolerance relative 1e-6 plus storage rounding. Missing must stay missing.
- **Limitation:** both paths read the same official bulk file. An independent check against the FAOSTAT
  web API was not possible (HTTP 401) and the web portal was not scripted. The published-vs-recomputed
  yield identity and the comparison with FAOSTAT's own World aggregates provide internal consistency
  checks that do not share code with the main transformation.

## Country packs

`python -m pipeline validate-country --path <pack> [--publication]` — see `COUNTRY_ADAPTATION.md`.

## Review workflow for warnings

1. Read `validation_report.md` for the staged release.
2. For yield-identity warnings, inspect examples (country, year, published, recomputed); typical causes
   are imputed or external values and rounding of small areas. Record the decision in the PR.
3. For world-aggregate warnings, check whether FAOSTAT includes territories without country rows.
4. Only then run `python -m pipeline publish`.
