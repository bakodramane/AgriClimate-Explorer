import { useCallback } from 'react';
import type { Lang, Localised } from '../data/types';
import { useApp } from '../state/store';
import { STRINGS, type StringKey } from './strings';

export function translate(lang: Lang, key: StringKey, vars?: Record<string, string | number>): string {
  let s: string = STRINGS[lang][key] ?? STRINGS.en[key];
  if (vars) for (const [k, v] of Object.entries(vars)) s = s.replaceAll(`{${k}}`, String(v));
  return s;
}

export function useT() {
  const lang = useApp((s) => s.lang);
  const t = useCallback((key: StringKey, vars?: Record<string, string | number>) => translate(lang, key, vars), [lang]);
  const loc = useCallback((l: Localised | undefined) => (l ? (l[lang] ?? l.en) : ''), [lang]);
  return { t, loc, lang };
}

export type { StringKey };
