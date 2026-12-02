# Capacity-development concept (one page)

*AgriClimate Explorer is an independent prototype. FAO has not adopted, endorsed or reviewed it. This
page describes how an organisation such as FAO could use an open tool of this kind; country authorities
always retain approval of their data, boundaries and releases.*

## Purpose

Help national statistical offices and ministries turn published agricultural statistics, census tables and
validated Earth-observation summaries into an accessible, reproducible, map-first dissemination product,
using the same quality rules as the global atlas.

## Possible uses

1. **Technical assistance**: a ready pipeline (download, validate, publish) and an atlas template that
   country teams adapt rather than build from scratch.
2. **EOSTAT-linked capacity development**: a worked path from EO-derived aggregates (e.g. land cover,
   crop area) to clearly labelled, uncertainty-aware dissemination next to official statistics.
3. **Agricultural census dissemination**: ADM1/ADM2 maps of census aggregates with disclosure control
   enforced at validation time.
4. **Survey/EO integration**: side-by-side comparison of survey estimates (with SE/CV) and climate or EO
   layers, with descriptive association only.
5. **Harmonised indicator catalogues**: the declarative registry documents codes, units, baselines and
   caveats in several languages.
6. **Reproducible open tools and peer learning**: MIT code, documented commands and synthetic test packs
   that can be shared between countries without sharing data.

## Short training walkthrough (half a day)

1. Explore the global atlas: select an indicator, a crop and a year; open a country profile; read flags.
2. Compare two indicators; discuss what the preset can and cannot reveal.
3. Export a CSV and read its provenance columns and citation.
4. Run the pipeline on the synthetic fixtures (`uv run --project pipeline pytest`).
5. Validate the synthetic country pack; introduce an error (e.g. publish a suppressed value) and read the
   validator's message; try `--publication` and discuss the approval gates.
6. Map national tables to the pack schema for one indicator.

## Handover checklist for a country deployment

- [ ] Data owner and contacts named; licence and redistribution terms recorded per source
- [ ] Indicator dictionary reviewed by subject-matter statisticians
- [ ] Boundary version approved by the mapping authority; disclaimer text agreed
- [ ] Disclosure policy documented and applied upstream; validator passes in publication mode
- [ ] Translations reviewed by native speakers
- [ ] Hosting approved; refresh calendar, owner and rollback procedure documented
- [ ] Training delivered; issue-reporting route agreed
