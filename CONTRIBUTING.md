# Contributing

Thank you for helping. Please read [`AGENTS.md`](AGENTS.md) first: it lists the data-integrity rules that
apply to every change.

## Setup

- Python: `uv sync --project pipeline --locked`
- Frontend: `npm --prefix frontend ci`

## Before opening a pull request

```bash
uv run --project pipeline ruff check pipeline && uv run --project pipeline pytest
npm --prefix frontend run lint && npm --prefix frontend run typecheck && npm --prefix frontend test
npm --prefix frontend run build && npm --prefix frontend run test:e2e
python3 scripts/secret_scan.py
```

## Adding an indicator

1. Inspect the official source file; record domain, item/element codes, raw unit and flag meanings.
2. Add the entry to `config/indicators/registry.yml` (EN and FR texts, unit, kind, change rule, valid range,
   caveats). Add any new unit conversion to `pipeline/pipeline/transforms/units.py` with a test.
3. Rebuild, validate and review warnings; describe them in the pull request.

## Data changes

Never edit files under `frontend/public/data/releases/` by hand. Regenerate them with the pipeline and
include the validation summary in the pull request.
