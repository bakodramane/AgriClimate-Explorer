import { createContext, useContext, useEffect, useState } from 'react';
import type { FeatureCollection, Geometry } from 'geojson';
import { feature } from 'topojson-client';
import type { Topology, GeometryCollection } from 'topojson-specification';
import { unwrapGeometry } from '../maps/geometry';
import { ChunkCache } from './loader';
import type { Chunk, Release } from './types';

export interface DataCtx {
  release: Release;
  cache: ChunkCache;
  boundaries: FeatureCollection<Geometry, { bid: string; ne_name: string; region: string | null; subregion: string | null }> | null;
}

const Ctx = createContext<DataCtx | null>(null);
export const DataProvider = Ctx.Provider;

export function useData(): DataCtx {
  const v = useContext(Ctx);
  if (!v) throw new Error('DataProvider missing');
  return v;
}

export async function loadBoundaries(release: Release): Promise<DataCtx['boundaries']> {
  const res = await fetch(`${import.meta.env.BASE_URL}data/${release.geographies.boundary_file}`);
  if (!res.ok) throw new Error(`boundaries HTTP ${res.status}`);
  const topo = (await res.json()) as Topology<{ countries: GeometryCollection<{ ne_name: string; region: string | null; subregion: string | null }> }>;
  const fc = feature(topo, topo.objects.countries) as unknown as FeatureCollection<Geometry, { ne_name: string; region: string | null; subregion: string | null }>;
  fc.features.forEach((f, i) => {
    const id = f.id !== undefined ? String(f.id) : `x${i}`;
    (f.properties as unknown as Record<string, unknown>).bid = id;
    delete f.id;
    if (f.geometry) f.geometry = unwrapGeometry(f.geometry);
  });
  return fc as DataCtx['boundaries'];
}

export type ChunkState = { status: 'loading'; chunk?: undefined; error?: undefined } | { status: 'ready'; chunk: Chunk; error?: undefined } | { status: 'error'; chunk?: undefined; error: string };

/** Load one indicator×item chunk; cancels outdated requests when the selection changes. */
export function useChunk(indicator: string | null, item: string | null): ChunkState {
  const { cache } = useData();
  const cached = indicator && item ? cache.peek(indicator, item) : undefined;
  const [state, setState] = useState<{ key: string; s: ChunkState }>({ key: '', s: { status: 'loading' } });
  const key = `${indicator}/${item}`;
  useEffect(() => {
    if (!indicator || !item || cached) return;
    const ctl = new AbortController();
    cache
      .get(indicator, item, ctl.signal)
      .then((chunk) => setState({ key, s: { status: 'ready', chunk } }))
      .catch((e: unknown) => {
        if (e instanceof DOMException && e.name === 'AbortError') return;
        setState({ key, s: { status: 'error', error: String(e) } });
      });
    return () => ctl.abort();
  }, [cache, indicator, item, key, cached]);
  if (cached) return { status: 'ready', chunk: cached };
  return state.key === key ? state.s : { status: 'loading' };
}
