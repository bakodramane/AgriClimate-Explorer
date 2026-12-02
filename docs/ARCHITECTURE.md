# Architecture

```
 official sources                    offline pipeline (Python)                       static site (TypeScript)
 ─────────────────                   ─────────────────────────                       ─────────────────────────
 FAOSTAT bulk ZIPs ──fetch──▶ data/raw/faostat/<DOMAIN>/  ──build──▶ data/processed/<build>/facts.parquet
   (or local ZIPs)            + source.json (sha256, dates)          (canonical facts, DuckDB)
                                                                        │
                                                                   release ▼
                                         data/releases/<release_id>/ manifest.json, indicators.json,
                                                                     geographies.json, obs/<ind>/<item>.json
                                                                        │ validate (JSON + Markdown report,
                                                                        │ independent reconciliation)
                                                                   publish ▼ (atomic, keeps previous)
                                         frontend/public/data/current.json ─▶ releases/<release_id>/
                                                                        │
                                                         browser: React + MapLibre + ECharts (lazy)
```

## Decisions

| Area | Choice | Alternatives considered | Reason |
|---|---|---|---|
| Hosting | Static files, no backend | API + database | P0 needs no server; cheap, cacheable, offline-capable; no auth surface |
| Pipeline | Python 3.11+, DuckDB, PyArrow, httpx; `uv` lockfile | pandas/Polars | DuckDB filters 545 MB CSV in seconds with low memory; few dependencies |
| Canonical store | Parquet (offline only) | CSV | Typed, compact; never shipped to the browser |
| Browser data | One JSON per indicator × item, all years | per-year files, Arrow, PMTiles | Measured: ≤ 50 KB gzip per chunk; year animation without further requests; no range-request hosting needed |
| Map | MapLibre GL JS 6, no basemap, local boundaries | Leaflet/SVG, d3-geo | WebGL performance, feature-state styling, linked cameras, globe option; no API keys |
| Boundaries | Natural Earth 1:50 m v4.1.0 via `world-atlas` TopoJSON (236 KB gzip) | GAUL, UN SALB | Reachable, public domain, ISO numeric ids equal to M49 |
| Charts | ECharts 6, tree-shaken, lazy-loaded | Recharts, Vega | Line + scatter + good a11y hooks; loaded only when a panel opens |
| State | zustand + URL hash | Redux, router | Small; hash routing works on GitHub Pages without rewrites |
| i18n | Typed dictionaries (EN default, FR) + localised registry text | i18next | No runtime dependency; `Intl` for numbers and dates |

## Frontend structure

- `src/data/` release loader, bounded LRU chunk cache with request de-duplication, abort of stale
  requests and mixed-release detection; boundary loading.
- `src/state/` store, validated URL serialisation, presets, per-map view model (`view.ts`) that derives
  year, values, legend and colours, including shared scales and change mode.
- `src/maps/` MapLibre view, feature-state colouring, hatch/dot patterns, loop-safe camera sync.
- `src/components/` controls, legend, year control, tooltip, country/ranking/relationship/sources panels,
  accessible data table, search combobox.
- `src/utils/` statistics, formatting, palettes, CSV/JSON exporters.

## Pipeline structure

- `adapters/faostat.py` bulk (catalogue-verified), local import, refusing API stub.
- `archive.py` safe ZIP inspection/extraction. `net.py` bounded downloads with retries and allow-list.
- `build.py` standardisation into the fact table; `transforms/` geography, units, statistics.
- `release.py` browser assets + manifest. `validation/checks.py` release QA and reconciliation.
  `validation/country_pack.py` country-pack validator. `publish.py` atomic promotion and rollback.
- `fixtures.py` deterministic synthetic sources for offline tests.

## Release identity

`build_id` = SHA-256 over source ZIP hashes, all configuration files and the profile.
`release_id` = `faostat-<YYYYMMDD>-<build_id[:8]>`; fixture builds use the `fixture-` prefix and are refused
by validation in production mode and by `publish`. The browser verifies that every chunk carries the
same `release_id` as the manifest, so stale caches cannot mix releases.
