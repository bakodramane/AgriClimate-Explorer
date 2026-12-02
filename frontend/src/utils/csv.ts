// CSV export helpers with spreadsheet formula-injection protection.

const FORMULA_START = /^[=+\-@\t\r]/;

/** Escape a text cell: neutralise formula triggers, quote when needed. */
export function textCell(value: string | null | undefined): string {
  if (value === null || value === undefined) return '';
  let s = String(value);
  if (FORMULA_START.test(s)) s = `'${s}`;
  if (/[",\n\r;]/.test(s) || s !== s.trim()) s = `"${s.replace(/"/g, '""')}"`;
  return s;
}

/** Numeric cells are written as plain numbers (negative values must keep their sign). */
export function numberCell(value: number | null | undefined): string {
  if (value === null || value === undefined || !Number.isFinite(value)) return '';
  return String(value);
}

export type Cell = { text: string | null | undefined } | { num: number | null | undefined };

export function toCsv(header: string[], rows: Cell[][]): string {
  const head = header.map((h) => textCell(h)).join(',');
  const body = rows.map((r) => r.map((c) => ('num' in c ? numberCell(c.num) : textCell(c.text))).join(','));
  // UTF-8 BOM so spreadsheet software detects the encoding of accented country names.
  return '\uFEFF' + [head, ...body].join('\r\n') + '\r\n';
}

export function downloadText(filename: string, content: string, mime: string): void {
  const safe = filename.replace(/[^A-Za-z0-9._-]/g, '_');
  const blob = new Blob([content], { type: `${mime};charset=utf-8` });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = safe;
  a.rel = 'noopener';
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
