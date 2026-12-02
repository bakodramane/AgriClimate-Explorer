#!/usr/bin/env node
// Builds the display boundary asset and the boundary id list used by the pipeline crosswalk.
//
// Inputs (both pinned, both Natural Earth 4.1.0):
//   - world-atlas@2.0.2 countries-50m.json (npm, ISC; Natural Earth public domain)
//   - optional: Natural Earth 4.1.0 ne_50m_admin_0_countries.geojson for UN region attributes
//     (https://raw.githubusercontent.com/nvkelso/natural-earth-vector/v4.1.0/geojson/ne_50m_admin_0_countries.geojson)
//
// Usage: node scripts/build-boundaries.mjs [path/to/ne_50m_admin_0_countries.geojson]
// Outputs:
//   public/data/geo/countries-ne50m-v4.1.0.topo.json
//   ../config/geographies/boundaries_ne50m_v4.1.0.csv
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { createRequire } from 'node:module';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const require = createRequire(import.meta.url);
const topoPath = require.resolve('world-atlas/countries-50m.json');
const topo = JSON.parse(readFileSync(topoPath, 'utf8'));
const atlasVersion = JSON.parse(readFileSync(require.resolve('world-atlas/package.json'), 'utf8')).version;

const regions = new Map();
const nePath = process.argv[2];
if (nePath) {
  const ne = JSON.parse(readFileSync(nePath, 'utf8'));
  for (const f of ne.features) {
    const p = f.properties;
    let id = p.ISO_N3;
    if (id === '-99' && p.NAME === 'Norway') id = '578';
    if (!id || id === '-99') continue;
    if (!regions.has(id)) regions.set(id, { region: p.REGION_UN, subregion: p.SUBREGION });
  }
}

const geoms = topo.objects.countries.geometries;
const rows = [['boundary_id', 'ne_name', 'region_un', 'subregion']];
const seen = new Set();
for (const g of geoms) {
  const id = g.id ?? null;
  const r = id ? regions.get(id) : undefined;
  g.properties = {
    ne_name: g.properties.name,
    region: r?.region ?? null,
    subregion: r?.subregion ?? null,
  };
  if (id && !seen.has(id)) {
    seen.add(id);
    rows.push([id, g.properties.ne_name, r?.region ?? '', r?.subregion ?? '']);
  }
}
// Drop the unused "land" object to save bytes.
delete topo.objects.land;

const outDir = path.join(here, '..', 'public', 'data', 'geo');
mkdirSync(outDir, { recursive: true });
const body = JSON.stringify(topo);
const outFile = path.join(outDir, 'countries-ne50m-v4.1.0.topo.json');
writeFileSync(outFile, body);
const csv = rows
  .map((r) => r.map((c) => (/[",\n]/.test(c) ? `"${String(c).replace(/"/g, '""')}"` : c)).join(','))
  .join('\n');
writeFileSync(path.join(here, '..', '..', 'config', 'geographies', 'boundaries_ne50m_v4.1.0.csv'), csv + '\n');
const sha = createHash('sha256').update(body).digest('hex');
console.log(
  JSON.stringify({ world_atlas: atlasVersion, features: geoms.length, ids: seen.size, regions: regions.size, bytes: body.length, sha256: sha }),
);
