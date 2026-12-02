import type { Chunk, Crop, Indicator, Lang, Release } from '../data/types';
import type { SideView } from '../state/view';
import { toCsv, type Cell } from './csv';

const HEADER = [
  'release_id', 'indicator_id', 'indicator_title', 'item_id', 'item_source_name', 'geo_id_m49', 'faostat_area_code',
  'geography_name', 'geography_kind', 'period', 'value', 'unit', 'status', 'raw_flag', 'source_domain',
  'source_codes', 'source_last_update', 'method', 'citation', 'licence',
];

function sourceInfo(release: Release, ind: Indicator) {
  const domain = ind.climate ? 'CHIRPS' : ind.source?.domain ?? (ind.derived ? release.indicatorById.get(ind.derived.numerator)?.source?.domain : undefined) ?? '';
  const src = release.manifest.sources.find((s) => s.domain === domain);
  const codes = ind.source
    ? Object.entries(ind.source).filter(([k]) => k.endsWith('_code')).map(([k, v]) => `${k}=${v}`).join(';')
    : ind.derived ? `derived=${ind.derived.numerator}/${ind.derived.denominator}`
      : ind.climate ? `chirps-v${src?.version ?? '?'};${ind.climate.period};${ind.climate.method};baseline=${ind.baseline?.id ?? 'none'}` : '';
  return { domain, src, codes };
}

export function citationText(release: Release, lang: Lang): string {
  const lines = release.manifest.sources.map((s) => s.citation);
  const app = lang === 'fr'
    ? `AgriClimate Explorer (prototype indépendant), publication de données ${release.manifest.release_id}.`
    : `AgriClimate Explorer (independent prototype), data release ${release.manifest.release_id}.`;
  return [app, ...lines].join('\n');
}

function itemName(release: Release, ind: Indicator, item: string): string {
  if (ind.item_dimension !== 'crop') return '';
  return release.indicators.crops.find((c: Crop) => c.id === item)?.source_name ?? item;
}

/** One row per eligible country for the current map selection (value or change mode). */
export function viewToCsv(release: Release, view: SideView, lang: Lang): string {
  const { domain, src, codes } = sourceInfo(release, view.indicator);
  const rows: Cell[][] = [];
  const method = view.mode === 'change'
    ? `change ${view.changeFrom}-${view.year} (${view.indicator.change})`
    : 'published value';
  for (const [geoId, cv] of view.values) {
    const g = release.geoById.get(geoId);
    if (!g) continue;
    const suppressed = cv.status === 'S';
    rows.push([
      { text: release.manifest.release_id }, { text: view.indicator.id }, { text: view.indicator.title[lang] },
      { text: view.item }, { text: itemName(release, view.indicator, view.item) }, { text: geoId },
      { text: g.faostat_area_code }, { text: g.name }, { text: g.kind },
      { text: view.mode === 'change' ? `${view.changeFrom}-${view.year}` : String(view.year) },
      { num: suppressed ? null : cv.value }, { text: view.unit }, { text: cv.status }, { text: cv.flag },
      { text: domain }, { text: codes }, { text: src?.catalogue_date_update ?? '' }, { text: method },
      { text: src?.citation ?? '' }, { text: src?.licence ?? '' },
    ]);
  }
  rows.sort((a, b) => String((a[7] as { text: string }).text).localeCompare(String((b[7] as { text: string }).text)));
  return toCsv(HEADER, rows);
}

/** Full time series for one geography (all years of one chunk). */
export function seriesToCsv(release: Release, ind: Indicator, chunk: Chunk, geoId: string, lang: Lang): string {
  const { domain, src, codes } = sourceInfo(release, ind);
  const g = release.geoById.get(geoId);
  const s = chunk.series[geoId] ?? chunk.refs[geoId];
  const rows: Cell[][] = [];
  if (s && g) {
    s.v.forEach((v, i) => {
      const status = s.s[i];
      if (status === '.') return;
      rows.push([
        { text: release.manifest.release_id }, { text: ind.id }, { text: ind.title[lang] }, { text: chunk.item_id },
        { text: itemName(release, ind, chunk.item_id) }, { text: geoId }, { text: g.faostat_area_code }, { text: g.name },
        { text: g.kind }, { text: String(chunk.first_year + i) }, { num: status === 'S' ? null : v }, { text: ind.unit },
        { text: status }, { text: s.f?.[i] ?? '' }, { text: domain }, { text: codes },
        { text: src?.catalogue_date_update ?? '' }, { text: 'published value' }, { text: src?.citation ?? '' },
        { text: src?.licence ?? '' },
      ]);
    });
  }
  return toCsv(HEADER, rows);
}

export function viewToJson(release: Release, view: SideView, lang: Lang): string {
  const { domain, src, codes } = sourceInfo(release, view.indicator);
  return JSON.stringify(
    {
      release_id: release.manifest.release_id,
      generated_from: 'AgriClimate Explorer (independent prototype; not an FAO product)',
      indicator: {
        id: view.indicator.id, title: view.indicator.title[lang], description: view.indicator.description[lang],
        unit: view.indicator.unit, caveats: view.indicator.caveats?.[lang], baseline: view.indicator.baseline ?? null,
        aggregation: view.indicator.aggregation, source_domain: domain, source_codes: codes,
      },
      item: { id: view.item, source_name: itemName(release, view.indicator, view.item) || null },
      period: view.mode === 'change' ? { from: view.changeFrom, to: view.year, rule: view.indicator.change } : { year: view.year },
      unit: view.unit,
      source: src ?? null,
      boundary_disclaimer: release.geographies.boundary.disclaimer[lang],
      records: Array.from(view.values.entries()).map(([geoId, cv]) => ({
        geo_id_m49: geoId, faostat_area_code: release.geoById.get(geoId)?.faostat_area_code, name: release.geoById.get(geoId)?.name,
        value: cv.status === 'S' ? null : cv.value, status: cv.status, raw_flag: cv.flag || null,
      })),
    },
    null,
    1,
  );
}
