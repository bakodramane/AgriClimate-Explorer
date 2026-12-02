import type { Localised, Release } from '../data/types';
import type { AppState } from './store';

export interface Preset {
  id: string;
  title: Localised;
  can: Localised;
  cannot: Localised;
  a: { indicator: string; item: string };
  b: { indicator: string; item: string };
  mode?: 'value' | 'change';
  changeFrom?: number;
  region?: string | null;
  /** Unlinked years: left map uses its default (latest broadly covered) year, right map `b`. */
  unlinkYears?: { b: number };
  /** Present when a required dataset is not yet available in this release. */
  unavailable?: Localised;
}

export const PRESETS: Preset[] = [
  {
    id: 'yield-temperature',
    title: { en: 'Crop yield vs temperature anomaly', fr: 'Rendement vs anomalie de température' },
    a: { indicator: 'crop_yield', item: 'maize' },
    b: { indicator: 'temperature_change', item: 'total' },
    can: { en: 'Where yields and annual temperature anomalies (vs 1951–1980) are both high or low in the same year.', fr: 'Où rendements et anomalies annuelles de température (vs 1951–1980) sont élevés ou faibles la même année.' },
    cannot: { en: 'Whether temperature caused yield differences. The anomaly is a December–November average, not the growing season; management, irrigation and prices also differ.', fr: 'Si la température a causé les écarts de rendement. L’anomalie est une moyenne décembre–novembre, pas la saison culturale.' },
  },
  {
    id: 'sahel-millet',
    title: { en: 'Sahel: millet yields and temperature', fr: 'Sahel : rendements du mil et température' },
    a: { indicator: 'crop_yield', item: 'millet' },
    b: { indicator: 'temperature_change', item: 'total' },
    region: 'Africa',
    can: { en: 'Spatial patterns of millet yields across Africa beside warming relative to 1951–1980; use the country profile to follow one country over time.', fr: 'Les répartitions des rendements du mil en Afrique à côté du réchauffement par rapport à 1951–1980.' },
    cannot: { en: 'A causal effect of temperature on yields. For rainfall, use the "Crop yield vs rainfall anomaly" comparison.', fr: 'Un effet causal de la température sur les rendements. Pour les pluies, utilisez la comparaison « Rendement vs anomalie de précipitations ».' },
  },
  {
    id: 'yield-rainfall',
    title: { en: 'Sahel: millet yield vs rainfall anomaly (pilot)', fr: 'Sahel : rendement du mil vs anomalie de pluies (pilote)' },
    a: { indicator: 'crop_yield', item: 'millet' },
    b: { indicator: 'precip_jjas_anomaly_pct', item: 'total' },
    region: 'Africa',
    can: {
      en: 'Whether low or high millet yields in the eight Sahel pilot countries coincide with drier or wetter June–September seasons than 1991–2020. Open a country profile to follow both series over time.',
      fr: 'Si des rendements faibles ou élevés du mil dans les huit pays pilotes du Sahel coïncident avec des saisons juin–septembre plus sèches ou plus humides que 1991–2020.',
    },
    cannot: {
      en: 'Whether rainfall caused yield changes. The rainfall value is a whole-country mean over a fixed season, not crop-area or crop-calendar specific; with eight countries no cross-country correlation is shown.',
      fr: 'Si les pluies ont causé les variations de rendement. La valeur est une moyenne nationale sur une saison fixe, sans calendrier cultural ; avec huit pays, aucune corrélation n’est affichée.',
    },
  },
  {
    id: 'irrigation-water-stress',
    title: { en: 'Irrigation coverage vs water stress', fr: 'Irrigation vs stress hydrique' },
    a: { indicator: 'irrigation_equipped_share_cropland', item: 'total' },
    b: { indicator: 'water_stress', item: 'total' },
    can: { en: 'Where a large share of cropland is equipped for irrigation in countries that already withdraw a high share of renewable freshwater (SDG 6.4.2).', fr: 'Où une grande part des terres cultivées est équipée pour l’irrigation dans des pays à fort stress hydrique (ODD 6.4.2).' },
    cannot: { en: 'Actual irrigated area or water use by agriculture alone (water stress covers all sectors); equipped area is not area irrigated.', fr: 'La superficie effectivement irriguée ou l’eau utilisée par la seule agriculture ; équipé n’est pas irrigué.' },
  },
  {
    id: 'cropland-forest-change',
    title: { en: 'Cropland change vs forest change', fr: 'Variation des terres cultivées vs des forêts' },
    a: { indicator: 'cropland_area', item: 'total' },
    b: { indicator: 'forest_area', item: 'total' },
    mode: 'change',
    changeFrom: 2000,
    can: { en: 'Where cropland expanded or contracted since 2000 alongside forest gains or losses, in per cent of each starting area.', fr: 'Où les terres cultivées ont progressé ou reculé depuis 2000, à côté des gains ou pertes de forêts.' },
    cannot: { en: 'Whether cropland replaced forest: national net totals hide gross transitions between land uses. Forest figures between FRA assessments may be interpolated by the source.', fr: 'Si les cultures ont remplacé la forêt : les soldes nationaux masquent les transitions brutes.' },
  },
  {
    id: 'production-emissions',
    title: { en: 'Crop production vs farm-gate emissions', fr: 'Production vs émissions à la ferme' },
    a: { indicator: 'crop_production', item: 'maize' },
    b: { indicator: 'emissions_farm_gate', item: 'total' },
    can: { en: 'Where large producers of a crop are also large farm-gate emitters, in absolute terms.', fr: 'Où les grands producteurs d’une culture sont aussi de grands émetteurs à la ferme, en valeur absolue.' },
    cannot: { en: 'Emissions caused by this crop: farm-gate emissions cover all crops and livestock. Never divide one by the other.', fr: 'Les émissions dues à cette culture : les émissions à la ferme couvrent toutes les cultures et l’élevage.' },
  },
  {
    id: 'same-indicator-years',
    title: { en: 'Same indicator, two years', fr: 'Même indicateur, deux années' },
    a: { indicator: 'crop_yield', item: 'maize' },
    b: { indicator: 'crop_yield', item: 'maize' },
    unlinkYears: { b: 2000 },
    can: { en: 'How the spatial pattern changed between two years on one shared colour scale. For a difference map, switch to "Show change".', fr: 'L’évolution de la répartition entre deux années sur une échelle commune.' },
    cannot: { en: 'Trends between the two years, or changes in country reporting practices.', fr: 'Les tendances entre les deux années ni les changements de pratiques de déclaration.' },
  },
];

/** Latest year covered by both indicators (common period by default). */
export function commonYear(release: Release, p: Preset): number | null {
  const ma = release.indicatorById.get(p.a.indicator)?.items[p.a.item];
  const mb = release.indicatorById.get(p.b.indicator)?.items[p.b.item];
  if (!ma || !mb) return null;
  const hi = Math.min(ma.default_year, mb.default_year);
  return hi >= Math.max(ma.first_year, mb.first_year) ? hi : null;
}

export function applyPreset(release: Release, p: Preset): Partial<AppState> {
  const y = commonYear(release, p);
  const theme = release.indicatorById.get(p.a.indicator)?.theme ?? 'production';
  if (p.unlinkYears) {
    return {
      compare: true, linkYears: false, presetId: p.id, theme, mode: p.mode ?? 'value', changeFrom: p.changeFrom ?? null, region: p.region ?? null,
      a: { ...p.a, year: null }, b: { ...p.b, year: p.unlinkYears.b },
    };
  }
  return {
    compare: true, linkYears: true, presetId: p.id, theme, mode: p.mode ?? 'value', changeFrom: p.changeFrom ?? null, region: p.region ?? null,
    a: { ...p.a, year: y }, b: { ...p.b, year: y },
  };
}
