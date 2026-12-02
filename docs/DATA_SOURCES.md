# Data sources

Status of every source named in the brief, as verified from the build environment on **1 December 2026**.
"Used" means the data are in the current release; everything else states the exact blocker.

## Connectivity record

| Host | Default environment | After switching to the "AgriWorld" environment | Notes |
|---|---|---|---|
| `bulks-faostat.fao.org` | proxy 403 (CONNECT refused) | **200** | FAOSTAT bulk catalogue and ZIPs |
| `faostatservices.fao.org` | proxy 403 | **401** without credentials | FAOSTAT API requires authentication |
| `www.fao.org` | proxy 403 | **200** | Terms of use, portal |
| `karpathy.ai` | proxy 403 | **200** | Reference experience inspected for interaction style only |
| `raw.githubusercontent.com` | 200 | 200 | Natural Earth 4.1.0 GeoJSON (region attributes) |
| `registry.npmjs.org`, `pypi.org` | 200 | 200 | Dependencies |
| `data.chc.ucsb.edu` (CHIRPS) | proxy 403 | **200** after the maintainer approved adding it on 2 December 2026 | CHIRPS v3.0 monthly/annual GeoTIFFs; HTTP range requests supported |
| `www.chc.ucsb.edu` | — | proxy 403 | CHC data pages (licence statement) not reachable |
| `api-cropcalendar.apps.fao.org`, `cropcalendar.apps.fao.org` | — | **200** after approval on 2 December 2026 | FAO Crop Calendar API (Lesotho returns HTTP 503) |
| `api.figshare.com`, `ndownloader.figshare.com`, `s3-eu-west-1.amazonaws.com` | — | **200** after approval on 2 December 2026 | CROPGRIDS v1.08 (figshare downloads redirect to S3) |
| `cds.climate.copernicus.eu` (ERA5-Land) | proxy 403 | not allow-listed | Also needs a CDS account/API key |
| `power.larc.nasa.gov` | proxy 403 | not allow-listed | Optional validation source |
| `fra-data.fao.org`, `data.apps.fao.org` | proxy 403 | not allow-listed | FRA and AQUASTAT portals; equivalent series obtained from FAOSTAT |

## Sources in the current release (`faostat-20261202-4394e266`)

All files were downloaded by `python -m pipeline fetch --source faostat --mode bulk`, which reads the
official catalogue `https://bulks-faostat.fao.org/production/datasets_E.json` and refuses to download
if a file name differs from `config/sources/faostat.yml`.

| Domain | Dataset | Catalogue update | Retrieved (UTC) | ZIP SHA-256 (prefix) | Bytes | Used for |
|---|---|---|---|---|---|---|
| QCL | Production: Crops and livestock products | 2025-12-31 | 2026-12-01 23:02 | `c5835418c18f9322` | 33,921,825 | production, area harvested, yield (8 crops), 1961–2024 |
| RL | Land, Inputs and Sustainability: Land Use | 2026-10-02 | 2026-12-01 23:02 | `39b739fbfb694971` | 2,970,716 | agricultural land, cropland, pasture, irrigation, forest |
| ET | Temperature change on land | 2026-04-01 | 2026-12-01 23:02 | `1acf303d3d9463e4` | 3,541,208 | meteorological-year anomaly vs 1951–1980, 1961–2025 |
| GT | Agrifood systems emissions: Emissions totals | 2026-11-06 | 2026-12-01 23:02 | `b048ba37ed06d5f7` | 20,636,182 | farm-gate and agrifood-system CO2eq (AR5), 1990–2024 |
| SDGB | SDG Indicators | 2026-09-29 | 2026-12-01 23:02 | `ef0358f2cc8cb786` | 4,721,843 | SDG 6.4.1 and 6.4.2, 2000–2023 |
| LC | Land Cover | 2026-07-17 | 2026-12-01 23:02 | `c0e248125939841b` | 1,559,466 | MODIS tree-covered and herbaceous-crop area, 2001–2024 |
| CHIRPS | CHIRPS v3.0 monthly, Africa (540 files, 1981–2025) | — | 2026-12-02 | combined `c077ec5c42504ddb` | ≈ 2.8 GB | Precipitation for 53 African countries (see below) |
| CROPGRIDS | CROPGRIDS v1.08 NetCDF maps (maize, millet, sorghum used) | figshare v9 (2024-04-24) | 2026-12-02 | MD5 `2773d0b1f83518cf7a4e271a73e62a57` | 806,855,203 | Crop harvested-area weights (circa 2020) |
| CROP_CALENDAR | FAO Crop Calendar, 57 of 58 countries | per record (e.g. 2021-02-26) | 2026-12-02 | combined `7c54bf6aaa1fc7c3` | — | Main crop seasons (derived months only) |

Full hashes, citations and the code revision are in the release `manifest.json`.

### Verified codes (excerpt; full list in `config/indicators/registry.yml`)

- **QCL**: elements 5510 Production (t), 5312 Area harvested (ha), 5412 Yield (**kg/ha** in this release,
  converted to t/ha with factor 0.001). Items: maize 56, rice 27, wheat 15, sorghum 83, millet 79,
  cassava (fresh) 125, potatoes 116, soya beans 236 (CPC codes verified).
- **RL**: element 5110 Area (1000 ha), 7209 Share in land area (%), 7208 Share in agricultural land (%),
  7252 Share in cropland (%); items 6610, 6620, 6655, 6690, 6611, 6646.
- **ET**: months code 7020 "Meteorological year", element 7271 Temperature change (°C). Element 6078
  (standard deviation) is not used. Baseline 1951–1980 per FAOSTAT metadata (NASA GISS GISTEMP).
- **GT**: element 723113 Emissions (CO2eq) (AR5), unit kt; items 6996 Farm gate, 6518 Agrifood systems;
  source code 3050 FAO TIER 1 (UNFCCC series, code 3051, are not mixed in). Rows flagged `F` (FAO
  projections to 2050) are excluded.
- **SDGB**: 24027-_T level of water stress (%), 24028-_T and 24028-A water-use efficiency (USD/m3).
- **LC**: element 5007 Area from MODIS; items 6974 Tree-covered areas, 6971 Herbaceous crops.

### Flags (from each domain's `*_Flags.csv`)

A official, X external organisation, E estimated, I imputed by a receiving agency, U low reliability,
F forecast, M missing (cannot exist), O missing, L missing (exist but not collected), Q suppressed.
Raw flags are preserved per value; the app groups them only for labels.

## Licences

- **FAOSTAT**: FAO Statistical Database Terms of Use (<https://www.fao.org/contact-us/terms/db-terms-of-use/en>,
  read on 1 December 2026): datasets are licensed **CC BY 4.0** unless their metadata says otherwise, with
  mandatory citation format "FAO. [year of last update]. [database: dataset]. Accessed on [date]. [URL]
  Licence: CC-BY-4.0.", no implied endorsement, and third-party exceptions stated in metadata. The release
  manifest and every export carry this citation. Redistribution of derived JSON in this repository relies
  on CC BY 4.0.
- **Natural Earth 1:50m v4.1.0**: public domain. Packaging `world-atlas@2.0.2`: ISC.
- **Code**: MIT (repository `LICENSE`). Data terms are separate from the code licence.

## CHIRPS precipitation (Africa)

| Item | Value (verified 2 December 2026) |
|---|---|
| Product | CHIRPS v3.0 (released 1 January 2025), final monthly fields, Africa subset |
| Location | `https://data.chc.ucsb.edu/products/CHIRPS/v3.0/monthly/africa/tifs/chirps-v3.0.YYYY.MM.tif` |
| Files used | 540 (January 1981 – December 2025); the index also lists 2026 months, excluded as an incomplete year |
| Format | GeoTIFF, 1500 × 1600 cells, 0.05°, EPSG:4326, origin (−20°E, 40°N), float32, LZW; no declared NoData, ocean = −9999; ≈ 5 MB per file |
| Units | monthly precipitation total (mm) |
| Cross-check files | CHC annual Africa totals `v3.0/annual/africa/tifs/chirps-v3.0.YYYY.tif` for 1985, 1995, 2005, 2015, 2025 |
| Checksums | SHA-256 per file in `data/raw/chirps/v3.0/monthly/africa/source.json`; combined hash in the release manifest |
| Analysis boundaries | Natural Earth 1:50 m v4.1.0 GeoJSON, SHA-256 `ea0854513dbfa00b7dd1bceb6227037b292a881d10b364bd1947c6283630f815` |
| Licence | **Unverified.** The READMEs on `data.chc.ucsb.edu` contain citations but no licence; the CHC web pages on `www.chc.ucsb.edu` were not reachable. Only derived country aggregates are committed; raw rasters stay in the git-ignored `data/`. Confirm the licence before any public deployment. |
| Citation | Climate Hazards Center (2025), CHIRPS v3.0, UCSB, product URL above; method: Funk et al. (2015), *Scientific Data* 2, 150066. |

Reproduce:

```bash
uv sync --project pipeline --locked --group geo
uv run --project pipeline python -m pipeline fetch --source chirps
uv run --project pipeline --group geo python -m pipeline climate --source chirps
```

## CROPGRIDS v1.08 (crop area weights)

| Item | Value (verified 2 December 2026) |
|---|---|
| Record | figshare article 22491997, version 9, DOI 10.6084/m9.figshare.22491997.v9, published 2024-04-24 |
| Licence | **CC BY 4.0** (from the figshare record) |
| File | `CROPGRIDSv1.08_NC_maps.zip`, 806,855,203 bytes, MD5 `2773d0b1f83518cf7a4e271a73e62a57` (matches figshare metadata) |
| Content used | `CROPGRIDSv1.08_{maize,millet,sorghum}.nc`, layer `harvarea` (ha per cell), 3600 × 7200, 0.05°, origin (−180°, 90°), north-up; −1 = no crop |
| Plausibility | Global millet harvested area 31.3 Mha; inside-polygon areas match FAOSTAT 2020 for major producers (e.g. Niger millet 1.002, Mali 0.98) |
| Caveat | Modelled/fused single reference year calibrated to FAOSTAT 2020; used only as relative weights |

## FAO Crop Calendar (crop seasons)

| Item | Value (verified 2 December 2026) |
|---|---|
| API | `GET https://api-cropcalendar.apps.fao.org/api/v1/countries` (58 countries) and `/countries/{ISO2}/cropCalendar?language=en` |
| Retrieved | 57 countries (39 African); Lesotho returned HTTP 503 repeatedly and is recorded as a failure |
| Content | sowing and harvest windows (month, day) per crop, agro-ecological zone and session |
| Licence | **Unverified**: no statement in the application or API. Only derived season months enter the release. |
| Data-quality notes | id 0009 "Anis" carries the scientific name *Pennisetum glaucum* (treated as pearl millet); grain maize ("Corn", 0338) is rare, while "Corn, sweet" (0113) has 201 records and is not used for grain maize |

Reproduce:

```bash
uv run --project pipeline python -m pipeline fetch --source cropgrids
uv run --project pipeline python -m pipeline fetch --source crop_calendar
uv run --project pipeline --group geo python -m pipeline climate --source chirps
```

## Sources not used, with reasons

| Source | Status | Reason / next step |
|---|---|---|
| FAOSTAT API | Implemented as a refusing adapter | HTTP 401; authentication scheme not verified. The maintainer chose bulk-only. |
| AQUASTAT portal | Not needed for current indicators | Irrigation and SDG 6.4.x series are disseminated in FAOSTAT RL/SDGB. AQUASTAT-only variables (e.g. agricultural withdrawal in km³) would need `data.apps.fao.org` or a manual export. |
| CHIRPS outside Africa | Not yet | Needs the global monthly files (≈ 22 MB each, about 12 GB for 1981–2025) and a re-run of the validation. |
| ERA5-Land | **Blocked** | Host not allowed and CDS credentials required. |
| NASA POWER | Not attempted | Optional validation only; host not allowed. |
| FRA platform | Not needed | Forest land from FRA is disseminated in FAOSTAT RL (item 6646). |
| WaPOR, CROPGRIDS, GAEZ, SoilGrids | Planned (P2/P4) | Raster pipeline not implemented; hosts not allowed. |
| GAUL / UN SALB | Not used | Hosts unreachable; licence restricts redistribution. Natural Earth used with a neutral disclaimer. |

## Reproducing the download

```bash
uv run --project pipeline python -m pipeline fetch --source faostat --mode bulk
```

Offline or restricted networks: download the six ZIPs named in `config/sources/faostat.yml` from
<https://bulks-faostat.fao.org/production/> on another machine, then:

```bash
uv run --project pipeline python -m pipeline fetch --source faostat --mode local --input /path/to/zips
```
