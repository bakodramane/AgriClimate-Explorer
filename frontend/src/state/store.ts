import { create } from 'zustand';
import type { Lang } from '../data/types';

export interface SideState {
  indicator: string;
  item: string;
  /** null = use the indicator's default (most recent broadly covered) year */
  year: number | null;
}

export type Panel = 'country' | 'ranking' | 'relationship' | 'sources' | null;

export interface AppState {
  lang: Lang;
  theme: string;
  a: SideState;
  b: SideState;
  compare: boolean;
  linkYears: boolean;
  linkCamera: boolean;
  selected: string | null;
  legendMode: 'fixed' | 'quantile';
  mode: 'value' | 'change';
  changeFrom: number | null;
  view: 'map' | 'table';
  panel: Panel;
  region: string | null;
  projection: 'mercator' | 'globe';
  notice: string | null;
  presetId: string | null;
  set: (patch: Partial<Omit<AppState, 'set' | 'setSide'>>) => void;
  setSide: (side: 'a' | 'b', patch: Partial<SideState>) => void;
}

export const DEFAULTS = {
  indicator: 'crop_yield',
  item: 'maize',
  compareIndicator: 'temperature_change',
  compareItem: 'total',
};

export const useApp = create<AppState>((set) => ({
  lang: 'en',
  theme: 'production',
  a: { indicator: DEFAULTS.indicator, item: DEFAULTS.item, year: null },
  b: { indicator: DEFAULTS.compareIndicator, item: DEFAULTS.compareItem, year: null },
  compare: false,
  linkYears: true,
  linkCamera: true,
  selected: null,
  legendMode: 'fixed',
  mode: 'value',
  changeFrom: null,
  view: 'map',
  panel: null,
  region: null,
  projection: 'mercator',
  notice: null,
  presetId: null,
  set: (patch) => set(patch),
  setSide: (side, patch) => set((s) => ({ [side]: { ...s[side], ...patch } }) as Partial<AppState>),
}));
