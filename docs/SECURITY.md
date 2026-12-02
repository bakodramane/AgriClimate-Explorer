# Security and privacy review

## Threat surface

- **Browser app**: static files only; no accounts, cookies, analytics, tracking or third-party requests.
  Only `localStorage` is used, for the colour-scheme preference (wrapped in try/catch).
- **Pipeline**: downloads from an HTTPS allow-list (`bulks-faostat.fao.org`); parses untrusted ZIP/CSV;
  validates user-supplied country packs.
- **CI**: GitHub Actions with read-only token by default.

## Controls implemented

| Risk | Control | Where |
|---|---|---|
| Secrets in code or bundles | No credentials used; `.env*` ignored; `.env.example` placeholders only; no `VITE_*` secrets; secret scan in CI | `.gitignore`, `scripts/secret_scan.py` |
| Malicious archives | Traversal, absolute paths, symlinks, unexpected types, size caps, compression-ratio limit, CRC test, corruption handling | `pipeline/pipeline/archive.py` (tested) |
| Download misuse | HTTPS only, host allow-list, size caps, timeouts, bounded retries | `pipeline/pipeline/net.py` (tested) |
| SQL built from config | Codes validated against a strict pattern before interpolation; config is repository-controlled | `pipeline/pipeline/build.py` |
| XSS | React escaping; `dangerouslySetInnerHTML` banned by lint rule; ECharts tooltips only render numeric values and FAOSTAT names from the release | `frontend/eslint.config.js` |
| URL manipulation | Hash parameters validated against the release (ids, years, geo codes); unknown values rejected with a notice | `frontend/src/state/url.ts` (tested) |
| Path injection in data fetches | Identifier regex before building file URLs; release id pattern check | `frontend/src/data/loader.ts` (tested) |
| CSV formula injection | Text cells starting with `= + - @` or control characters prefixed | `frontend/src/utils/csv.ts` (tested) |
| Mixed/stale releases | Every chunk must carry the manifest's release id | `frontend/src/data/loader.ts` |
| Content injection | CSP `default-src 'self'`, `object-src 'none'`, `base-uri 'self'`, `form-action 'none'`, no-referrer | `frontend/vite.config.ts` |
| Confidential country data | Suppressed values must be absent; differencing check; personal-data columns refused; publication approvals | `pipeline/pipeline/validation/country_pack.py` (tested) |
| Supply chain | Lockfiles (`uv.lock`, `package-lock.json`); `npm audit`, `pip-audit`; Actions pinned to commit SHAs; `persist-credentials: false` | `.github/workflows/` |

## Results (1 December 2026)

- `npm audit --audit-level=high`: 0 vulnerabilities. `pip-audit`: no known vulnerabilities.
- Secret scan: 0 findings across all tracked files.
- Runtime licences: MIT (React, zustand, DuckDB, PyYAML, jsonschema), BSD-3-Clause (MapLibre, zrender,
  httpx), Apache-2.0 (ECharts, PyArrow), ISC (topojson-client, world-atlas), MPL-2.0 (certifi, pipeline only).

## Residual risks

- `style-src 'unsafe-inline'` is allowed for inline style attributes (positioning, legend swatches).
- The secret scanner is pattern-based; enable GitHub secret scanning and push protection as well.
- GitHub Actions workflows have not yet run in GitHub; first runs should be watched.
- Action SHAs were resolved from public tags on 1 December 2026; review upstream release notes when updating.
