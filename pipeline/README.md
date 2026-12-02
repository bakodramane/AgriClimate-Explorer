# AgriClimate Explorer pipeline

Reproducible ETL: FAOSTAT bulk/local acquisition → canonical facts (DuckDB/Parquet) → validated static
release → atomic publication to `frontend/public/data/`. Commands: `fetch`, `build`, `validate`, `publish`,
`validate-country`, `fixtures`. Run `uv run python -m pipeline --help`. See `../docs/ARCHITECTURE.md`.
