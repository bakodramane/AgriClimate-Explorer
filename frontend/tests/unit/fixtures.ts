// SYNTHETIC test data for unit tests only (not FAOSTAT values).
import type { Chunk, Release } from '../../src/data/types';

export function fakeRelease(): Release {
  const indicators = [
    { id: 'crop_yield', theme: 'production', item_dimension: 'crop', items: { maize: { first_year: 2000, last_year: 2002, default_year: 2002, countries_with_data: 2, file: 'obs/crop_yield/maize.json' } } },
    { id: 'temperature_change', theme: 'climate', item_dimension: 'none', items: { total: { first_year: 1961, last_year: 2025, default_year: 2025, countries_with_data: 2, file: 'obs/temperature_change/total.json' } } },
  ];
  const geos = [
    { geo_id: '854', faostat_area_code: '233', name: 'Burkina Faso', kind: 'country', boundary_id: '854', region: 'Africa', subregion: 'Western Africa', note: null },
    { geo_id: '250', faostat_area_code: '68', name: 'France', kind: 'country', boundary_id: '250', region: 'Europe', subregion: 'Western Europe', note: null },
    { geo_id: '001', faostat_area_code: '5000', name: 'World', kind: 'aggregate', boundary_id: null, region: null, subregion: null, note: null },
  ];
  return {
    base: '/data/releases/fixture-20260101-00000000/',
    seasons: null,
    manifest: { schema_version: 1, release_id: 'fixture-20260101-00000000' } as Release['manifest'],
    indicators: { schema_version: 1, registry_version: 't', themes: [{ id: 'production', title: { en: 'P', fr: 'P' } }, { id: 'climate', title: { en: 'C', fr: 'C' } }], crops: [], indicators } as unknown as Release['indicators'],
    geographies: { geographies: geos } as unknown as Release['geographies'],
    geoById: new Map(geos.map((g) => [g.geo_id, g])) as Release['geoById'],
    indicatorById: new Map(indicators.map((i) => [i.id, i])) as unknown as Release['indicatorById'],
  };
}

export function fakeChunk(releaseId = 'fixture-20260101-00000000'): Chunk {
  return {
    schema_version: 1, release_id: releaseId, indicator_id: 'crop_yield', item_id: 'maize', unit: 't/ha',
    first_year: 2000, last_year: 2002, default_year: 2002,
    legend: { method: 'fixed', breaks: [1, 2], min: 0.5, max: 3 },
    coverage: {}, series: { '854': { v: [1, null, 1.5], s: 'A-E' } }, refs: {},
  };
}
