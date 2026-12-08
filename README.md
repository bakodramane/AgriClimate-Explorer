# AgriClimate Explorer

**Agriculture, climate and natural resources** — an interactive, map-first atlas of official agricultural
statistics, land use, temperature change, water and agrifood emissions, with side-by-side comparisons,
country profiles and auditable exports.

> **Independent prototype.** AgriClimate Explorer is not an FAO product. FAO has not participated in,
> sponsored, approved or endorsed it. Data are FAOSTAT data re-disseminated under CC BY 4.0 with citation.

**[Explore the live atlas](https://bakodramane.github.io/AgriClimate-Explorer/)** · [Developer portfolio](https://bakodramane.github.io/) · [Methodology](docs/METHODOLOGY.md)

Developed by Dramane Bako as an independent open-source statistical dissemination project, AgriClimate Explorer brings agricultural production and environmental indicators together for descriptive exploration, comparison and reproducible analysis. It is designed for statisticians, researchers, educators and policy analysts; associations shown do not establish causal climate impacts.

![Global maize yield, 2024](docs/screenshots/01-global-maize-yield.png)

| Comparison with country profile | Phone layout |
|---|---|
| ![Millet yield and temperature change with Burkina Faso profile](docs/screenshots/02-compare-yield-temperature-profile.png) | ![Stacked comparison on a phone](docs/screenshots/06-mobile-compare.png) |

![SPI-12 for African countries, 2024](docs/screenshots/09-africa-spi-2024.png)

Screenshots show the application running locally on the committed release.

## Feature status

| Area | Status |
|---|---|
| Global FAOSTAT atlas: 8 crops (production, area harvested, published and recomputed yield), land use, temperature change, farm-gate and agrifood emissions | **Verified** |
| Water: irrigation (equipped, actually irrigated), SDG 6.4.2 water stress, SDG 6.4.1 water-use efficiency | **Verified** |
| Forest land; EO land cover (MODIS via FAOSTAT) | Verified / **experimental** |
| Synchronised comparison, presets, change maps, country profile, ranking, scatter, table, CSV/JSON export, EN/FR | **Working** |
| Precipitation for 53 African countries (CHIRPS v3.0, 1981–2025): totals, anomalies vs 1991–2020 and SPI; crop-season rainfall for maize, millet and sorghum (FAO Crop Calendar seasons, CROPGRIDS crop weights) | **Experimental** — CHIRPS and crop-calendar licences to be confirmed before public deployment |
| Precipitation outside Africa, ERA5-Land | Planned |
| Country packs (ADM1/ADM2) | Validator **experimental**; synthetic example only; not rendered yet |
| Raster layers, map image export | Planned |

Full status and phase gates: [`docs/STATUS.md`](docs/STATUS.md).

## Data

Release `faostat-20261202-4394e266`, built on 2 December 2026 from six official FAOSTAT bulk domains
(QCL, RL, ET, GT, SDGB, LC) and CHIRPS v3.0 precipitation for 53 African countries (with CROPGRIDS crop weights
and FAO Crop Calendar seasons); 495,725 facts; validation passed with 120 of 120 sampled FAOSTAT values
reconciled against the raw files and all 15,030 climate values matching the climate output. See [`docs/VALIDATION_REPORT.md`](docs/VALIDATION_REPORT.md).

Citation format (per FAO terms): *FAO. [year of last update]. FAOSTAT: [dataset]. Accessed on [date].
https://www.fao.org/faostat/en/ Licence: CC-BY-4.0.* Exact citations are in each release manifest and in
every export. Boundaries: Natural Earth 1:50 m v4.1.0 (public domain); boundaries and names do not imply
any opinion on the legal status of any territory or the delimitation of frontiers.

## Quick start

Requirements: Node.js 22+, Python 3.11+, [uv](https://docs.astral.sh/uv/). Works on Linux, macOS and Windows.

```bash
npm --prefix frontend ci
```

```bash
npm --prefix frontend run dev
```

Open http://localhost:5173. The committed release is used; no network access to FAO is needed.

## Refresh the data

```bash
uv sync --project pipeline --locked
```

```bash
uv run --project pipeline python -m pipeline fetch --source faostat --mode bulk
```

```bash
uv run --project pipeline python -m pipeline build --profile global-mvp
```

```bash
uv run --project pipeline python -m pipeline validate --release staging
```

```bash
uv run --project pipeline python -m pipeline publish --target local
```

Without internet access to FAOSTAT, download the ZIPs listed in `config/sources/faostat.yml` elsewhere and
use `fetch --mode local --input <dir>`. Bounded smoke build: `build --crops maize --year-from 2015`.
Rollback: `publish --rollback`. Precipitation (optional, about 2.7 GB of CHIRPS rasters and 0.8 GB of CROPGRIDS, needs the
`geo` dependency group): `uv sync --project pipeline --group geo`, then `fetch --source chirps`,
`fetch --source cropgrids`, `fetch --source crop_calendar` and `climate --source chirps` before `build`. No credentials are required; the FAOSTAT API mode is disabled until its
authentication scheme is verified (`.env.example` lists the reserved variable names).

## Tests and checks

```bash
uv run --project pipeline pytest
```

```bash
npm --prefix frontend run lint && npm --prefix frontend run typecheck && npm --prefix frontend test
```

```bash
npm --prefix frontend run build && npm --prefix frontend run test:e2e
```

Country pack validation (synthetic example):

```bash
uv run --project pipeline python -m pipeline validate-country --path examples/country-pack
```

## Documentation

[Implementation plan](docs/IMPLEMENTATION_PLAN.md) · [Status](docs/STATUS.md) ·
[Architecture](docs/ARCHITECTURE.md) · [Data sources](docs/DATA_SOURCES.md) ·
[Methodology](docs/METHODOLOGY.md) · [Data dictionary](docs/DATA_DICTIONARY.md) ·
[Data quality](docs/DATA_QUALITY.md) · [Validation report](docs/VALIDATION_REPORT.md) ·
[Country adaptation](docs/COUNTRY_ADAPTATION.md) · [Capacity development](docs/FAO_CAPACITY_DEVELOPMENT.md) ·
[Deployment](docs/DEPLOYMENT.md) · [Security](docs/SECURITY.md) · [Limitations](docs/LIMITATIONS.md) ·
[Handover](docs/HANDOVER.md) · [Changelog](CHANGELOG.md)

## Deployment

The atlas has been deployed via the manual GitHub Pages workflow. See [the live atlas](https://bakodramane.github.io/AgriClimate-Explorer/) and [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md) for owner-authorised publication and data-licensing checks. A successful deployment is not evidence that experimental source redistribution rights have been cleared. For local preview: `npm --prefix frontend run build` then
`npm --prefix frontend run preview`.

## Licences

Code: MIT ([`LICENSE`](LICENSE)). Data: FAOSTAT, CC BY 4.0 under the FAO Statistical Database Terms of Use.
Boundaries: Natural Earth, public domain. Data terms are separate from the code licence.

## Contributing

See [`CONTRIBUTING.md`](CONTRIBUTING.md) and [`AGENTS.md`](AGENTS.md). Report security issues as described
in [`SECURITY.md`](SECURITY.md).
