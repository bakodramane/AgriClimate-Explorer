// Statistical rules shared with the pipeline (pipeline/pipeline/transforms/stats.py).
import type { ChangeRule } from '../data/types';

export function safeRatio(num: number | null, den: number | null, factor = 1): number | null {
  if (num === null || den === null || den === 0 || Number.isNaN(num) || Number.isNaN(den)) return null;
  return (num / den) * factor;
}

/** Change over an interval following the indicator's declared rule. */
export function change(start: number | null, end: number | null, rule: ChangeRule): number | null {
  if (start === null || end === null) return null;
  if (rule === 'percent') return start > 0 ? (100 * (end - start)) / start : null;
  return end - start;
}

export function changeUnit(rule: ChangeRule, unit: string): string {
  if (rule === 'percent') return '%';
  if (rule === 'percentage_point') return 'pp';
  return unit;
}

export function quantile(sorted: number[], q: number): number {
  if (!sorted.length) throw new Error('empty');
  const pos = (sorted.length - 1) * q;
  const lo = Math.floor(pos);
  const hi = Math.ceil(pos);
  return lo === hi ? sorted[lo] : sorted[lo] + (sorted[hi] - sorted[lo]) * (pos - lo);
}

export function niceRound(x: number, sig = 2): number {
  if (x === 0 || !Number.isFinite(x)) return x;
  const mag = Math.floor(Math.log10(Math.abs(x)));
  const f = 10 ** (sig - 1 - mag);
  return Math.round(x * f) / f;
}

export function sequentialBreaks(values: number[], classes = 7): number[] {
  const vals = values.filter((v) => Number.isFinite(v)).sort((a, b) => a - b);
  if (vals.length < classes) return Array.from(new Set(vals.map((v) => niceRound(v)))).sort((a, b) => a - b);
  const out: number[] = [];
  for (let i = 1; i < classes; i++) {
    const b = niceRound(quantile(vals, i / classes));
    if (!out.length || b > out[out.length - 1]) out.push(b);
  }
  return out;
}

/** Symmetric breaks with a neutral class straddling zero (±m/5, ±3m/5, ±m). */
export function divergingBreaks(values: number[], armClasses = 3): number[] {
  const vals = values.filter((v) => Number.isFinite(v)).map(Math.abs).sort((a, b) => a - b);
  if (!vals.length) return [0];
  const m = niceRound(quantile(vals, 0.98), 1) || 1;
  const step = (2 * m) / (2 * armClasses - 1);
  const pos = Array.from({ length: armClasses }, (_, i) => +(step / 2 + step * i).toFixed(10));
  return [...pos.map((p) => -p).reverse(), ...pos];
}

/** Class index for a value given ascending breaks: 0..breaks.length. */
export function classify(value: number, breaks: number[]): number {
  let i = 0;
  while (i < breaks.length && value >= breaks[i]) i++;
  return i;
}

export function pearson(xs: number[], ys: number[]): number | null {
  const n = xs.length;
  if (n !== ys.length || n < 3) return null;
  const mx = xs.reduce((a, b) => a + b, 0) / n;
  const my = ys.reduce((a, b) => a + b, 0) / n;
  let sxx = 0;
  let syy = 0;
  let sxy = 0;
  for (let i = 0; i < n; i++) {
    sxx += (xs[i] - mx) ** 2;
    syy += (ys[i] - my) ** 2;
    sxy += (xs[i] - mx) * (ys[i] - my);
  }
  if (sxx === 0 || syy === 0) return null;
  return sxy / Math.sqrt(sxx * syy);
}

export function ranks(values: number[]): number[] {
  const order = values.map((_, i) => i).sort((a, b) => values[a] - values[b]);
  const r = new Array<number>(values.length);
  let i = 0;
  while (i < order.length) {
    let j = i;
    while (j + 1 < order.length && values[order[j + 1]] === values[order[i]]) j++;
    const avg = (i + j) / 2 + 1;
    for (let k = i; k <= j; k++) r[order[k]] = avg;
    i = j + 1;
  }
  return r;
}

export function spearman(xs: number[], ys: number[]): number | null {
  if (xs.length !== ys.length || xs.length < 3) return null;
  return pearson(ranks(xs), ranks(ys));
}

/** Competition ranking ("1224"): equal values share a rank. Sorted descending by default. */
export function competitionRank<T>(rows: T[], value: (r: T) => number, descending = true): { row: T; rank: number; tied: boolean }[] {
  const sorted = [...rows].sort((a, b) => (descending ? value(b) - value(a) : value(a) - value(b)));
  const out: { row: T; rank: number; tied: boolean }[] = [];
  sorted.forEach((row, i) => {
    const prev = out[i - 1];
    const rank = prev && value(prev.row) === value(row) ? prev.rank : i + 1;
    out.push({ row, rank, tied: false });
  });
  const counts = new Map<number, number>();
  out.forEach((o) => counts.set(o.rank, (counts.get(o.rank) ?? 0) + 1));
  out.forEach((o) => (o.tied = (counts.get(o.rank) ?? 0) > 1));
  return out;
}

export const MIN_PAIRS_FOR_CORRELATION = 10;
