import { numberCell, textCell, toCsv } from '../../src/utils/csv';

describe('CSV export safety', () => {
  it('neutralises spreadsheet formulas in text cells', () => {
    expect(textCell('=HYPERLINK("http://x")')).toBe(`"'=HYPERLINK(""http://x"")"`);
    expect(textCell('+1')).toBe("'+1");
    expect(textCell('-cmd')).toBe("'-cmd");
    expect(textCell('@SUM(A1)')).toBe("'@SUM(A1)");
  });
  it('keeps negative numbers numeric', () => {
    expect(numberCell(-12.5)).toBe('-12.5');
    expect(numberCell(null)).toBe('');
    expect(numberCell(Number.NaN)).toBe('');
  });
  it('quotes separators and preserves accents with a BOM', () => {
    const csv = toCsv(['name', 'value'], [[{ text: "Côte d'Ivoire, Rep." }, { num: 1 }]]);
    expect(csv.startsWith('\uFEFF')).toBe(true);
    expect(csv).toContain(`"Côte d'Ivoire, Rep.",1`);
  });
});
