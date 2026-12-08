# Deployment

**Deployment:** the manual GitHub Pages workflow has completed successfully. Before any further public deployment or redistribution, confirm the CHIRPS and FAO Crop Calendar
licences (see `DATA_SOURCES.md`) or remove the precipitation indicators from the release by setting
`include_in_release: false` in `config/sources/chirps.yml` and rebuilding. A successful deployment does not confirm these licences have been cleared. Review the current public release and remove any indicators whose redistribution rights cannot be established. Public deployments require the owner's explicit authorisation.

## Static build

```bash
npm --prefix frontend ci
npm --prefix frontend run build          # output: frontend/dist (relative base path './')
BASE_PATH=/AgriClimate-Explorer/ npm --prefix frontend run build   # for https://<user>.github.io/AgriClimate-Explorer/
npm --prefix frontend run preview        # local preview on http://localhost:4173
```

Routing uses the URL hash (`#i=…`), so no server rewrites are needed. The build includes the current
release (`frontend/public/data`), about 7.6 MB uncompressed and 1.8 MB gzip in total; the first map view
transfers about 0.68 MB gzip (measured).

## GitHub Pages (manual, owner-authorised)

1. Confirm the plan and repository visibility allow Pages, and that a public site is acceptable.
2. Settings → Pages → Source: **GitHub Actions**. Settings → Environments → `github-pages`: add required
   reviewers.
3. Actions → "Deploy to GitHub Pages (manual)" → run on `main` with input `DEPLOY`.

The workflow (`.github/workflows/deploy-pages.yml`) never runs automatically and only builds from `main`.

## Other static hosts / offline

Copy `frontend/dist/` to any HTTPS static host with gzip or Brotli enabled, or to a laptop for offline use.
The Content-Security-Policy is embedded in `index.html` at build time (`default-src 'self'`; workers from
`blob:`), so no external origins are contacted.

## Data refresh

1. Actions → "Data refresh (staging)" (manual) or locally:
   `python -m pipeline fetch … && build && validate`.
2. Review `validation_report.md` and the comparison with the committed release.
3. Locally: `python -m pipeline publish --target local`, commit the new release, open a pull request.
4. Rollback: `python -m pipeline publish --rollback` (points `current.json` at the previous release, which is
   kept on disk).

Storage and bandwidth (measured): one release ≈ 6.9 MB on disk; boundaries 0.76 MB; a typical session
transfers 0.7–1.5 MB gzip.
