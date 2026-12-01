// Shareable view state in the URL hash. Only selection state is encoded: never data, never secrets.
import type { Release } from '../data/types';
import type { AppState, Panel } from './store';

type UrlState = Partial<Pick<AppState, 'lang' | 'theme' | 'a' | 'b' | 'compare' | 'linkYears' | 'linkCamera' | 'selected' | 'legendMode' | 'mode' | 'changeFrom' | 'view' | 'panel' | 'region' | 'projection'>>;

const ID = /^[a-z0-9_-]{1,64}$/;
const GEO = /^\d{3}$/;
const PANELS: Panel[] = ['country', 'ranking', 'relationship', 'sources'];

export function serialise(s: AppState): string {
  const p = new URLSearchParams();
  p.set('i', s.a.indicator);
  p.set('c', s.a.item);
  if (s.a.year !== null) p.set('y', String(s.a.year));
  if (s.compare) {
    p.set('cmp', '1');
    p.set('bi', s.b.indicator);
    p.set('bc', s.b.item);
    if (!s.linkYears && s.b.year !== null) p.set('by', String(s.b.year));
    if (!s.linkYears) p.set('ly', '0');
    if (!s.linkCamera) p.set('lc', '0');
  }
  if (s.selected) p.set('g', s.selected);
  if (s.legendMode !== 'fixed') p.set('lg', 'q');
  if (s.mode === 'change' && s.changeFrom !== null) p.set('from', String(s.changeFrom));
  if (s.view !== 'map') p.set('v', s.view);
  if (s.panel) p.set('p', s.panel);
  if (s.region) p.set('r', s.region);
  if (s.projection !== 'mercator') p.set('pr', s.projection);
  if (s.lang !== 'en') p.set('lang', s.lang);
  p.set('t', s.theme);
  return '#' + p.toString();
}

function year(v: string | null, min: number, max: number): number | null | undefined {
  if (v === null) return undefined;
  const n = Number(v);
  return Number.isInteger(n) && n >= min && n <= max ? n : null;
}

/** Parse and validate against the loaded release. Returns the accepted state and whether anything was rejected. */
export function parse(hash: string, release: Release): { state: UrlState; rejected: string[] } {
  const p = new URLSearchParams(hash.replace(/^#\/?\??/, ''));
  const out: UrlState = {};
  const rejected: string[] = [];
  const side = (ik: string, ck: string, yk: string): AppState['a'] | undefined => {
    const ind = p.get(ik);
    if (ind === null) return undefined;
    const meta = ID.test(ind) ? release.indicatorById.get(ind) : undefined;
    if (!meta) {
      rejected.push(ik);
      return undefined;
    }
    let item = p.get(ck) ?? '';
    if (!meta.items[item]) {
      if (p.get(ck) !== null) rejected.push(ck);
      item = Object.keys(meta.items)[0];
    }
    const im = meta.items[item];
    const y = year(p.get(yk), im.first_year, im.last_year);
    if (y === null) rejected.push(yk);
    return { indicator: ind, item, year: y ?? null };
  };
  const a = side('i', 'c', 'y');
  if (a) out.a = a;
  if (p.get('cmp') === '1') {
    out.compare = true;
    const b = side('bi', 'bc', 'by');
    if (b) out.b = b;
    out.linkYears = p.get('ly') !== '0';
    out.linkCamera = p.get('lc') !== '0';
  }
  const g = p.get('g');
  if (g !== null) {
    if (GEO.test(g) && release.geoById.has(g)) out.selected = g;
    else rejected.push('g');
  }
  if (p.get('lg') === 'q') out.legendMode = 'quantile';
  const from = p.get('from');
  if (from !== null) {
    const n = Number(from);
    if (Number.isInteger(n) && n >= 1900 && n <= 2100) {
      out.mode = 'change';
      out.changeFrom = n;
    } else rejected.push('from');
  }
  const v = p.get('v');
  if (v === 'table') out.view = 'table';
  const panel = p.get('p') as Panel;
  if (panel && PANELS.includes(panel)) out.panel = panel;
  const r = p.get('r');
  if (r !== null) {
    const regions = new Set(release.geographies.geographies.map((x) => x.region).filter(Boolean));
    if (regions.has(r)) out.region = r;
    else rejected.push('r');
  }
  if (p.get('pr') === 'globe') out.projection = 'globe';
  const lang = p.get('lang');
  if (lang === 'fr' || lang === 'en') out.lang = lang;
  const t = p.get('t');
  if (t && release.indicators.themes.some((x) => x.id === t)) out.theme = t;
  return { state: out, rejected };
}
