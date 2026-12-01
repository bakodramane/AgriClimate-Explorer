# Country adaptation guide (NSO implementation)

Status: **experimental**. The pack schema and the offline validator are implemented and tested. No real
country pack is included; the example is the conspicuously synthetic "Testland". Subnational maps are
not yet rendered by the web app (planned next step, see `STATUS.md`).

## 1. What a country pack is

A directory of authorised **aggregate** statistics and approved boundaries for one country, validated
offline before anything is published. Microdata, holding identifiers, coordinates of farms or any
personal data are never part of a pack; the validator refuses columns that suggest them.

```
my-country-pack/
  country.yml               identity, levels, flags, disclosure policy, publication approvals
  indicators.yml            indicators (id, unit, kind, valid_range, titles)
  sources.yml               sources (id, title, publisher, licence, url)
  geography_crosswalk.csv   geo_id, geo_level, boundary_version, parent_geo_id, name, valid_from, valid_to
  boundaries.geojson        approved boundaries; properties: geo_id, boundary_version (EPSG:4326)
  observations.csv          long-format observations (columns below)
  i18n/<lang>.yml           translations
  LICENCE.md                data licence and redistribution terms
```

### `observations.csv` columns

`geo_id, geo_level, boundary_version, period_start, period_end, year, indicator_id, crop_id, value, unit,
source_id, source_flag, estimate_type, standard_error, ci_lower, ci_upper, cv, suppression_status,
release_version`

- `estimate_type`: census, survey, administrative, model, eo, official_aggregate.
- `suppression_status`: published, suppressed, not_available. Suppressed rows **must have an empty value**
  (the value is removed from the asset, not merely hidden).
- Empty optional fields mean "not available". Do not write 0 for unknown.
- `year` is the harvest/reference year; `period_start`/`period_end` give the actual reference period, so
  seasons crossing calendar years are explicit.

## 2. Validation

```bash
uv run --project pipeline python -m pipeline validate-country --path path/to/pack
uv run --project pipeline python -m pipeline validate-country --path path/to/pack --publication
```

Checks: required files; crosswalk levels, duplicates and parent links per boundary version; GeoJSON ring
validity and coordinate ranges; geography ids, levels and versions in observations; indicator ids, units
and valid ranges; allowed flags; estimate types; ISO dates and year/period consistency; SE/CV
non-negative and value inside its confidence interval; duplicate keys; disclosure rules:

- `max_cv_publish`: survey estimates with a higher CV must be suppressed;
- differencing: if a parent total and all but one child are published, the remaining suppressed child can
  be derived by subtraction — the pack is refused until a second cell (or the total) is suppressed;
- personal-data columns are refused.

Publication mode additionally refuses synthetic packs and requires `publication_approval`
(`data_owner_approved`, `boundaries_approved`, `disclosure_review_completed`) set to `true` by the
responsible authority.

## 3. Workflow for an NSO

1. **Inventory**: list published census/survey tables, boundary versions and climate/EO layers; record
   licences in `sources.yml`.
2. **Dictionary**: map national indicator definitions to `indicators.yml`; keep national names; note where
   definitions differ from FAOSTAT (e.g. harvested vs physical area). Align with WCA 2020/2030 concepts
   where the national census follows them; do not claim comparability otherwise.
3. **Harmonise geography**: one `boundary_version` per set of units; never apply today's boundaries to
   historical units without an explicit crosswalk.
4. **Export aggregates** from the secure statistical environment after the NSO's own disclosure control
   (minimum cell counts, dominance rules). Survey estimates keep design-based SE/CV/CI.
5. **Validate** with the command above; fix every error; review warnings.
6. **Approve**: data owner, mapping authority and disclosure officer sign off; record approvals in
   `country.yml`.
7. **Publish** (future app step): build the country release and deploy to an approved host.
8. **Refresh and ownership**: name an owner, a refresh calendar and a rollback contact.

## 4. Low-connectivity deployment

The built site is static. Copy `frontend/dist/` to any web server or a laptop and serve it locally
(`npx vite preview` or any static server); no internet access is needed at run time.

## 5. Translation

UI strings live in `frontend/src/i18n/strings.ts` (EN, FR). Add a language by adding a dictionary with the
same keys; indicator texts come from the registry (`title`, `description`, `caveats` per language).
Right-to-left layouts are not yet tested.
