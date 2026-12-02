import { bounds, unwrapRing } from '../../src/maps/geometry';
import { formatValue, searchKey } from '../../src/utils/format';
import { colorsForBreaks } from '../../src/utils/palettes';

describe('formatting', () => {
  it('formats per locale and unit', () => {
    expect(formatValue(1234567, 't', 'en', 0)).toBe('1,234,567 t');
    expect(formatValue(1234567, 't', 'fr', 0).replace(/\s/g, ' ')).toBe('1 234 567 t');
    expect(formatValue(1.5, 'pp', 'en', 1, { signed: true })).toBe('+1.5 pp');
    expect(formatValue(12.3, '%', 'fr', 1).replace(/\s/g, ' ')).toBe('12,3 %');
    expect(formatValue(null, 't', 'en')).toBe('–');
  });
  it('builds accent-insensitive search keys', () => {
    expect(searchKey("Côte d'Ivoire")).toBe("cote d'ivoire");
  });
});

describe('antimeridian handling', () => {
  it('unwraps rings that jump across ±180', () => {
    const ring = unwrapRing([[179, 60], [-179, 60], [-179, 62], [179, 62], [179, 60]]);
    const xs = ring.map((p) => p[0]);
    for (let i = 1; i < xs.length; i++) expect(Math.abs(xs[i] - xs[i - 1])).toBeLessThanOrEqual(180);
  });
  it('computes a narrow bbox for a feature crossing the antimeridian', () => {
    const b = bounds({ type: 'MultiPolygon', coordinates: [[[[170, -20], [179.9, -20], [179.9, -15], [170, -20]]], [[[-179.9, -18], [-178, -18], [-178, -16], [-179.9, -18]]]] });
    expect(b).not.toBeNull();
    expect(b![1][0] - b![0][0]).toBeLessThan(20);
  });
});

describe('palettes', () => {
  it('returns one colour per class', () => {
    expect(colorsForBreaks([1, 2, 3], 'sequential', 'a', false)).toHaveLength(4);
    expect(colorsForBreaks([-2, -1, -0.5, 0.5, 1, 2], 'diverging', 'a', false)).toHaveLength(7);
    expect(colorsForBreaks([1, 2], 'sequential', 'b', false)[0]).not.toEqual(colorsForBreaks([1, 2], 'sequential', 'a', false)[0]);
  });
});
