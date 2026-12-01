import { change, changeUnit, classify, competitionRank, divergingBreaks, niceRound, pearson, safeRatio, sequentialBreaks, spearman } from '../../src/utils/stats';

describe('statistical rules (mirror pipeline/transforms/stats.py)', () => {
  it('returns null for zero or missing denominators', () => {
    expect(safeRatio(5, 0)).toBeNull();
    expect(safeRatio(null, 2)).toBeNull();
    expect(safeRatio(6, 3)).toBe(2);
  });
  it('applies change rules', () => {
    expect(change(100, 150, 'percent')).toBeCloseTo(50);
    expect(change(0, 10, 'percent')).toBeNull();
    expect(change(-0.5, 0.5, 'percent')).toBeNull();
    expect(change(-0.5, 0.5, 'absolute')).toBeCloseTo(1);
    expect(change(10, 12, 'percentage_point')).toBeCloseTo(2);
    expect(changeUnit('percentage_point', '%')).toBe('pp');
    expect(changeUnit('absolute', '°C')).toBe('°C');
  });
  it('builds monotone breaks and classifies values', () => {
    const b = sequentialBreaks(Array.from({ length: 100 }, (_, i) => i + 1));
    expect(b).toEqual([...b].sort((x, y) => x - y));
    expect(classify(-1, b)).toBe(0);
    expect(classify(1000, b)).toBe(b.length);
    const d = divergingBreaks([-3, -1, 0, 2, 4]);
    expect(d).toHaveLength(6);
    expect(d[0]).toBeCloseTo(-d[5]);
    expect(classify(0, d)).toBe(3); // neutral middle class
  });
  it('rounds to significant figures', () => {
    expect(niceRound(12345)).toBe(12000);
    expect(niceRound(0.01234)).toBeCloseTo(0.012);
  });
  it('computes correlations with guards', () => {
    expect(pearson([1, 2, 3, 4], [2, 4, 6, 8])).toBeCloseTo(1);
    expect(pearson([1, 2, 3], [5, 5, 5])).toBeNull();
    expect(spearman([1, 2, 3, 4], [1, 8, 27, 1000])).toBeCloseTo(1);
    expect(pearson([1, 2], [1, 2])).toBeNull();
  });
  it('ranks with ties', () => {
    const r = competitionRank([{ v: 5 }, { v: 9 }, { v: 5 }, { v: 1 }], (x) => x.v);
    expect(r.map((x) => x.rank)).toEqual([1, 2, 2, 4]);
    expect(r.filter((x) => x.tied)).toHaveLength(2);
  });
});
