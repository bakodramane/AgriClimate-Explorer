import type { Geometry, Position } from 'geojson';

function eachPosition(g: Geometry, fn: (p: Position) => void) {
  switch (g.type) {
    case 'Point':
      fn(g.coordinates);
      break;
    case 'MultiPoint':
    case 'LineString':
      g.coordinates.forEach(fn);
      break;
    case 'MultiLineString':
    case 'Polygon':
      g.coordinates.forEach((r) => r.forEach(fn));
      break;
    case 'MultiPolygon':
      g.coordinates.forEach((p) => p.forEach((r) => r.forEach(fn)));
      break;
    case 'GeometryCollection':
      g.geometries.forEach((x) => eachPosition(x, fn));
      break;
  }
}

/**
 * Bounding box that copes with the antimeridian: if the plain longitude span exceeds 180°,
 * longitudes are shifted to [0, 360) and the narrower of the two boxes is returned.
 */
export function bounds(g: Geometry): [[number, number], [number, number]] | null {
  let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
  let minS = Infinity, maxS = -Infinity;
  eachPosition(g, ([x, y]) => {
    minX = Math.min(minX, x);
    maxX = Math.max(maxX, x);
    minY = Math.min(minY, y);
    maxY = Math.max(maxY, y);
    const s = x < 0 ? x + 360 : x;
    minS = Math.min(minS, s);
    maxS = Math.max(maxS, s);
  });
  if (!Number.isFinite(minX)) return null;
  if (maxX - minX > 180 && maxS - minS < maxX - minX) {
    return [[minS, Math.max(minY, -85)], [maxS, Math.min(maxY, 85)]];
  }
  return [[minX, Math.max(minY, -85)], [maxX, Math.min(maxY, 85)]];
}

/**
 * Make rings continuous across the antimeridian for planar (Web Mercator) rendering.
 * World-atlas rings jump from +180 to -180; a planar renderer then draws a stripe across the whole map.
 * Each ring is "unwrapped" so consecutive longitudes never differ by more than 180°; the ring is then
 * shifted so most of it lies within [-180, 180]. Geometry used for statistics is not affected:
 * values are joined by code, never computed from these polygons.
 */
export function unwrapRing(ring: Position[]): Position[] {
  if (ring.length < 2) return ring;
  const out: Position[] = [[ring[0][0], ring[0][1]]];
  let offset = 0;
  for (let i = 1; i < ring.length; i++) {
    const prev = ring[i - 1][0];
    const cur = ring[i][0];
    const d = cur - prev;
    if (d > 180) offset -= 360;
    else if (d < -180) offset += 360;
    out.push([cur + offset, ring[i][1]]);
  }
  const mean = out.reduce((s, p) => s + p[0], 0) / out.length;
  const shift = mean > 180 ? -360 : mean < -180 ? 360 : 0;
  return shift ? out.map(([x, y]) => [x + shift, y]) : out;
}

export function unwrapGeometry(g: Geometry): Geometry {
  switch (g.type) {
    case 'Polygon':
      return { ...g, coordinates: g.coordinates.map(unwrapRing) };
    case 'MultiPolygon':
      return { ...g, coordinates: g.coordinates.map((p) => p.map(unwrapRing)) };
    default:
      return g;
  }
}
