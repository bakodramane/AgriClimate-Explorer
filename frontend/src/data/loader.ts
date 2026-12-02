import type { Chunk, ClimateSeasonsFile, GeographiesFile, IndicatorsFile, Manifest, Observation, Release, Series, StatusCode } from './types';

const BASE = `${import.meta.env.BASE_URL}data/`;
const SAFE_ID = /^[a-z0-9_-]{1,64}$/;

async function getJson<T>(url: string, signal?: AbortSignal): Promise<T> {
  const res = await fetch(url, { signal, credentials: 'same-origin' });
  if (!res.ok) throw new Error(`HTTP ${res.status} for ${url}`);
  return (await res.json()) as T;
}

export async function loadRelease(): Promise<Release> {
  const pointer = await getJson<{ release_id: string }>(`${BASE}current.json`);
  if (!/^[a-z]+-\d{8}-[0-9a-f]{8}$/.test(pointer.release_id)) throw new Error('invalid release pointer');
  const base = `${BASE}releases/${pointer.release_id}/`;
  const [manifest, indicators, geographies] = await Promise.all([
    getJson<Manifest>(`${base}manifest.json`),
    getJson<IndicatorsFile>(`${base}indicators.json`),
    getJson<GeographiesFile>(`${base}geographies.json`),
  ]);
  if (manifest.schema_version !== 1 || indicators.schema_version !== 1) throw new Error('unsupported data schema');
  if (manifest.release_id !== pointer.release_id) throw new Error('mixed release detected (stale cache?)');
  return {
    base,
    manifest,
    indicators,
    geographies,
    seasons: manifest.files['climate_seasons.json'] ? await getJson<ClimateSeasonsFile>(`${base}climate_seasons.json`) : null,
    geoById: new Map(geographies.geographies.map((g) => [g.geo_id, g])),
    indicatorById: new Map(indicators.indicators.map((i) => [i.id, i])),
  };
}

/** Bounded LRU cache of indicator×item chunks with request de-duplication. */
export class ChunkCache {
  private cache = new Map<string, Chunk>();
  private inflight = new Map<string, Promise<Chunk>>();
  constructor(
    private release: Release,
    private limit = 32,
  ) {}

  key(indicator: string, item: string) {
    return `${indicator}/${item}`;
  }

  peek(indicator: string, item: string): Chunk | undefined {
    return this.cache.get(this.key(indicator, item));
  }

  async get(indicator: string, item: string, signal?: AbortSignal): Promise<Chunk> {
    if (!SAFE_ID.test(indicator) || !SAFE_ID.test(item)) throw new Error('invalid identifier');
    const meta = this.release.indicatorById.get(indicator)?.items[item];
    if (!meta) throw new Error(`no data for ${indicator}/${item}`);
    const k = this.key(indicator, item);
    const hit = this.cache.get(k);
    if (hit) {
      this.cache.delete(k);
      this.cache.set(k, hit);
      return hit;
    }
    let p = this.inflight.get(k);
    if (!p) {
      p = getJson<Chunk>(`${this.release.base}${meta.file}`).then((chunk) => {
        if (chunk.release_id !== this.release.manifest.release_id) throw new Error('mixed release detected');
        this.cache.set(k, chunk);
        while (this.cache.size > this.limit) {
          const oldest = this.cache.keys().next().value as string;
          this.cache.delete(oldest);
        }
        return chunk;
      });
      this.inflight.set(k, p);
      p.finally(() => this.inflight.delete(k)).catch(() => undefined);
    }
    if (!signal) return p;
    return new Promise<Chunk>((resolve, reject) => {
      const onAbort = () => reject(new DOMException('aborted', 'AbortError'));
      if (signal.aborted) return onAbort();
      signal.addEventListener('abort', onAbort, { once: true });
      p!.then(resolve, reject).finally(() => signal.removeEventListener('abort', onAbort));
    });
  }
}

export function observation(series: Series | undefined, chunk: Chunk, year: number): Observation {
  const i = year - chunk.first_year;
  if (!series || i < 0 || i >= series.v.length) return { value: null, status: '.', flag: '', year };
  return { value: series.v[i] ?? null, status: (series.s[i] ?? '.') as StatusCode, flag: series.f?.[i] ?? '', year };
}

export function valuesForYear(chunk: Chunk, year: number, geoIds?: Iterable<string>): Map<string, Observation> {
  const out = new Map<string, Observation>();
  const ids = geoIds ? Array.from(geoIds) : Object.keys(chunk.series);
  for (const id of ids) out.set(id, observation(chunk.series[id], chunk, year));
  return out;
}

/** Most recent year with any data for a geography, at or before `year` (for "latest available" views). */
export function latestAtOrBefore(chunk: Chunk, geoId: string, year: number): Observation | null {
  const s = chunk.series[geoId] ?? chunk.refs[geoId];
  if (!s) return null;
  for (let y = Math.min(year, chunk.last_year); y >= chunk.first_year; y--) {
    const o = observation(s, chunk, y);
    if (o.value !== null) return o;
  }
  return null;
}
