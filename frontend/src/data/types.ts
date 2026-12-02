// Types mirroring the static release produced by `python -m pipeline` (schema_version 1).

export type Lang = 'en' | 'fr';
export type Localised = Record<Lang, string>;

export type ChangeRule = 'percent' | 'percentage_point' | 'absolute';
export type IndicatorKind = 'extensive' | 'intensive' | 'share' | 'anomaly';

export interface ItemMeta {
  first_year: number;
  last_year: number;
  default_year: number;
  countries_with_data: number;
  file: string;
}

export interface Indicator {
  id: string;
  theme: string;
  priority: string;
  status: 'verified' | 'experimental' | 'planned';
  item_dimension: 'crop' | 'none';
  title: Localised;
  description: Localised;
  caveats?: Localised;
  unit: string;
  kind: IndicatorKind;
  change: ChangeRule;
  scale: { type: 'sequential' | 'diverging'; palette: string; log_allowed?: boolean; centre?: number };
  precision: number;
  valid_range: [number, number];
  aggregation: string;
  source?: { domain: string; element_code: string; item_code?: string; months_code?: string; source_code?: string; raw_unit: string };
  derived?: { formula: string; numerator: string; denominator: string };
  baseline?: { id: string; period: string; provider: string; derived_here: boolean; min_valid_years?: number };
  /** Present for indicators derived here from gridded climate data (e.g. the CHIRPS pilot). */
  climate?: { source: string; pilot: string; period: string; method: string };
  gwp_basis?: string;
  scope?: string;
  items: Record<string, ItemMeta>;
}

export interface Crop {
  id: string;
  faostat_item_code: string;
  cpc: string;
  source_name: string;
  label: Localised;
}

export interface Theme {
  id: string;
  title: Localised;
}

export interface IndicatorsFile {
  schema_version: number;
  registry_version: string;
  themes: Theme[];
  crops: Crop[];
  indicators: Indicator[];
}

export interface Geography {
  geo_id: string;
  faostat_area_code: string;
  name: string;
  kind: 'country' | 'aggregate' | 'historical';
  boundary_id: string | null;
  region: string | null;
  subregion: string | null;
  note: string | null;
}

export interface GeographiesFile {
  schema_version: number;
  geography_version: string;
  boundary: { id: string; name: string; licence: string; url: string; level: string; disclaimer: Localised };
  boundary_file: string;
  geographies: Geography[];
}

export interface SourceRecord {
  domain: string;
  title: string;
  url: string;
  catalogue_date_update: string | null;
  retrieved_at_utc: string | null;
  sha256: string;
  licence: string;
  citation: string;
  synthetic: boolean;
  source_id?: string;
  version?: string;
  licence_status?: string;
  pilot?: { id: string; title: Localised; countries: string[] };
}

export interface Manifest {
  schema_version: number;
  release_id: string;
  generated_at_utc: string;
  synthetic: boolean;
  code_revision: string | null;
  registry_version: string;
  geography_version: string;
  disclaimer: string;
  sources: SourceRecord[];
  transformations: string[];
  quality: { passed: boolean; critical: number; warning: number; info: number; reconciled_records: number; reconciliation_failures: number } | null;
  files: Record<string, string>;
}

/** Status codes per year (see pipeline/release.py STATUS_CODES). "." = no record. */
export type StatusCode = 'A' | 'X' | 'E' | 'I' | 'U' | 'D' | '-' | 'S' | 'N' | 'F' | '.' | '?';

export interface Series {
  v: (number | null)[];
  s: string;
  f?: string[];
}

export interface Chunk {
  schema_version: number;
  release_id: string;
  indicator_id: string;
  item_id: string;
  unit: string;
  first_year: number;
  last_year: number;
  default_year: number;
  legend: { method: string; breaks: number[]; min: number | null; max: number | null };
  coverage: Record<string, { valid: number; missing: number }>;
  series: Record<string, Series>;
  refs: Record<string, Series>;
}

export interface Observation {
  value: number | null;
  status: StatusCode;
  flag: string;
  year: number;
}

export interface CropSeason {
  label: string;
  months: number[];
  crosses_year: boolean;
  aez_count: number;
  plausibility: string;
  crop_area_ha_cropgrids: number | null;
}

export interface ClimateSeasonsFile {
  schema_version: number;
  description: string;
  jjas_published: string[];
  seasons: Record<string, Record<string, CropSeason>>;
}

export interface Release {
  base: string;
  /** Crop seasons used for crop-season rainfall indicators (absent when the release has no climate data). */
  seasons: ClimateSeasonsFile | null;
  manifest: Manifest;
  indicators: IndicatorsFile;
  geographies: GeographiesFile;
  geoById: Map<string, Geography>;
  indicatorById: Map<string, Indicator>;
}
