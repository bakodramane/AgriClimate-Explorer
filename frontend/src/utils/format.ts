import type { Lang } from '../data/types';

const locales: Record<Lang, string> = { en: 'en-GB', fr: 'fr-FR' };

export function formatNumber(value: number | null | undefined, lang: Lang, precision = 2, opts: { compact?: boolean; signed?: boolean } = {}): string {
  if (value === null || value === undefined || !Number.isFinite(value)) return '–';
  const abs = Math.abs(value);
  let digits = precision;
  if (abs >= 1000) digits = Math.min(precision, 0);
  else if (abs >= 100) digits = Math.min(precision, 1);
  const fmt = new Intl.NumberFormat(locales[lang], {
    maximumFractionDigits: digits,
    minimumFractionDigits: 0,
    notation: opts.compact && abs >= 1e5 ? 'compact' : 'standard',
    signDisplay: opts.signed ? 'exceptZero' : 'auto',
  });
  return fmt.format(value);
}

export function formatValue(value: number | null | undefined, unit: string, lang: Lang, precision = 2, opts: { compact?: boolean; signed?: boolean } = {}): string {
  if (value === null || value === undefined || !Number.isFinite(value)) return '–';
  const n = formatNumber(value, lang, precision, opts);
  if (unit === '%') return lang === 'fr' ? `${n} %` : `${n}%`;
  if (unit === 'pp') return lang === 'fr' ? `${n} pt` : `${n} pp`;
  return `${n} ${unit}`;
}

export function formatDate(iso: string | null | undefined, lang: Lang): string {
  if (!iso) return '–';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return new Intl.DateTimeFormat(locales[lang], { day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC' }).format(d);
}

export function compareNames(lang: Lang) {
  const c = new Intl.Collator(locales[lang], { sensitivity: 'base' });
  return (a: string, b: string) => c.compare(a, b);
}

/** Accent- and case-insensitive search key. */
export function searchKey(s: string): string {
  return s.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();
}
