# Example country pack — SYNTHETIC "Testland"

**Every number, name and boundary in this directory is invented.** "Testland" does not exist; its
polygons sit in the open South Atlantic so they can never be mistaken for a real country. The pack
exists only to document the schema and to test `python -m pipeline validate-country`.

The validator refuses this pack in publication mode (`--publication`) because `synthetic: true`.

See `docs/COUNTRY_ADAPTATION.md` for the full specification and the NSO workflow.

```bash
uv run --project pipeline python -m pipeline validate-country --path examples/country-pack
uv run --project pipeline python -m pipeline validate-country --path examples/country-pack --publication  # refused
```
