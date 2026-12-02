// Derives what each map shows: resolved year, per-country values, legend breaks and colours.
import { useMemo } from 'react';
import { useChunk } from '../data/context';
import { useData } from '../data/context';
import { observation } from '../data/loader';
import type { Chunk, Indicator, Observation, StatusCode } from '../data/types';
import { colorsForBreaks } from '../utils/palettes';
import { change, changeUnit, classify, divergingBreaks, sequentialBreaks } from '../utils/stats';
import { useApp } from './store';

export interface CountryValue {
  geoId: string;
  value: number | null;
  status: StatusCode;
  flag: string;
  /** For change mode: the two underlying observations */
  start?: Observation;
  end?: Observation;
}

export interface Legend {
  breaks: number[];
  colors: string[];
  unit: string;
  type: 'sequential' | 'diverging';
  method: 'fixed' | 'quantile' | 'change';
  description: string;
  min: number | null;
  max: number | null;
}

export interface SideView {
  side: 'a' | 'b';
  indicator: Indicator;
  item: string;
  chunk: Chunk | undefined;
  status: 'loading' | 'ready' | 'error';
  error?: string;
  year: number;
  firstYear: number;
  lastYear: number;
  defaultYear: number;
  mode: 'value' | 'change';
  changeFrom: number | null;
  unit: string;
  values: Map<string, CountryValue>;
  legend: Legend | null;
  validCount: number;
  eligibleCount: number;
  yearOutOfRange: boolean;
}

/** Map values for one side (no legend yet). */
function computeValues(chunk: Chunk, ind: Indicator, year: number, mode: 'value' | 'change', from: number | null, eligible: string[]): Map<string, CountryValue> {
  const out = new Map<string, CountryValue>();
  for (const geoId of eligible) {
    const s = chunk.series[geoId];
    const end = observation(s, chunk, year);
    if (mode === 'change' && from !== null) {
      const start = observation(s, chunk, from);
      const v = change(start.value, end.value, ind.change);
      out.set(geoId, { geoId, value: v, status: v === null ? '-' : 'D', flag: [start.flag, end.flag].filter(Boolean).join('/'), start, end });
    } else {
      out.set(geoId, { geoId, value: end.value, status: end.status, flag: end.flag });
    }
  }
  return out;
}

export function useSideViews(): { a: SideView | null; b: SideView | null } {
  const { release } = useData();
  const st = useApp();
  const chunkA = useChunk(st.a.indicator, st.a.item);
  const chunkB = useChunk(st.compare ? st.b.indicator : null, st.compare ? st.b.item : null);
  const dark = useDarkMode();

  // Countries eligible for mapping and ranking: current countries only (no aggregates/historical).
  const eligible = useMemo(
    () => release.geographies.geographies.filter((g) => g.kind === 'country' && (!st.region || g.region === st.region)).map((g) => g.geo_id),
    [release, st.region],
  );

  return useMemo(() => {
    const build = (side: 'a' | 'b', cs: ReturnType<typeof useChunk>): SideView | null => {
      const sel = st[side];
      const ind = release.indicatorById.get(sel.indicator);
      if (!ind) return null;
      const meta = ind.items[sel.item] ?? Object.values(ind.items)[0];
      const aYear = st.a.year ?? release.indicatorById.get(st.a.indicator)?.items[st.a.item]?.default_year ?? meta.default_year;
      let year = side === 'b' && st.linkYears ? aYear : (sel.year ?? meta.default_year);
      const yearOutOfRange = year < meta.first_year || year > meta.last_year;
      if (side === 'a') year = Math.min(Math.max(year, meta.first_year), meta.last_year);
      const mode = st.mode;
      const from = mode === 'change' ? (st.changeFrom ?? Math.max(meta.first_year, year - 10)) : null;
      const base: SideView = {
        side,
        indicator: ind,
        item: sel.item,
        chunk: cs.chunk,
        status: cs.status,
        error: cs.error,
        year,
        firstYear: meta.first_year,
        lastYear: meta.last_year,
        defaultYear: meta.default_year,
        mode,
        changeFrom: from,
        unit: mode === 'change' ? changeUnit(ind.change, ind.unit) : ind.unit,
        values: new Map(),
        legend: null,
        validCount: 0,
        eligibleCount: eligible.length,
        yearOutOfRange,
      };
      if (!cs.chunk) return base;
      base.values = computeValues(cs.chunk, ind, year, mode, from, eligible);
      base.validCount = Array.from(base.values.values()).filter((v) => v.value !== null).length;
      return base;
    };
    const a = build('a', chunkA);
    const b = st.compare ? build('b', chunkB) : null;

    const legendFor = (v: SideView, shareWith: SideView | null): Legend | null => {
      if (!v.chunk) return null;
      const vals = (x: SideView) => Array.from(x.values.values()).map((c) => c.value).filter((n): n is number => n !== null);
      let breaks: number[];
      let method: Legend['method'];
      let type: Legend['type'] = v.indicator.scale.type;
      if (v.mode === 'change') {
        const pool = shareWith ? [...vals(v), ...vals(shareWith)] : vals(v);
        breaks = divergingBreaks(pool);
        method = 'change';
        type = 'diverging';
      } else if (st.legendMode === 'quantile') {
        const pool = shareWith ? [...vals(v), ...vals(shareWith)] : vals(v);
        breaks = type === 'diverging' ? divergingBreaks(pool) : sequentialBreaks(pool);
        method = 'quantile';
      } else {
        breaks = v.chunk.legend.breaks;
        method = 'fixed';
      }
      const all = vals(v);
      return {
        breaks,
        colors: colorsForBreaks(breaks, type, v.side === 'b' && !shareWith ? 'b' : 'a', dark, method === 'change' ? undefined : v.indicator.scale.palette),
        unit: v.unit,
        type,
        method,
        description: method === 'fixed' ? v.chunk.legend.method : method,
        min: all.length ? Math.min(...all) : null,
        max: all.length ? Math.max(...all) : null,
      };
    };
    const same = !!(a && b && a.indicator.id === b.indicator.id && a.item === b.item && a.unit === b.unit);
    if (a) a.legend = legendFor(a, same ? b : null);
    if (b) b.legend = same && a?.legend ? { ...a.legend, ...legendFor(b, a), breaks: a.legend.breaks, colors: a.legend.colors } : legendFor(b, null);
    return { a, b };
  }, [release, st, chunkA, chunkB, eligible, dark]);
}

export function colourFor(value: number | null, legend: Legend | null): string | null {
  if (value === null || !legend) return null;
  return legend.colors[classify(value, legend.breaks)] ?? null;
}

import { useSyncExternalStore } from 'react';
const mq = typeof window !== 'undefined' && window.matchMedia ? window.matchMedia('(prefers-color-scheme: dark)') : null;
export function useDarkMode(): boolean {
  return useSyncExternalStore(
    (cb) => {
      mq?.addEventListener('change', cb);
      const obs = new MutationObserver(cb);
      obs.observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
      return () => {
        mq?.removeEventListener('change', cb);
        obs.disconnect();
      };
    },
    () => {
      const forced = document.documentElement.dataset.theme;
      if (forced === 'dark') return true;
      if (forced === 'light') return false;
      return !!mq?.matches;
    },
    () => false,
  );
}
