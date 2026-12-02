// Colour ramps. Sequential: one hue light→dark. Diverging: blue ↔ red with a neutral grey midpoint class.
// The blue ramp is the validated reference ramp; orange is a single-hue OKLCH ramp (hue 50°) used for the
// second map in a comparison of different indicators, so colours are never read as equivalent.

export const SEQ_BLUE = ['#cce3fd', '#9dc8f7', '#6aabf1', '#338ced', '#2370cd', '#1757ac', '#0e3d7e'];
export const SEQ_ORANGE = ['#ffdfcb', '#ffbd99', '#f39762', '#dc7533', '#be5a0a', '#984500', '#743100'];
const DIV_COOL = ['#0e3d7e', '#2370cd', '#84b9f3'];
const DIV_WARM = ['#f4928a', '#cb4644', '#7c2524'];

// Rainfall anomalies: dry (negative) in browns, wet (positive) in blues, so colour follows meaning.
const DRY = ['#743100', '#be5a0a', '#f39762'];
const WET = ['#84b9f3', '#2370cd', '#0e3d7e'];

export function divergingRamp(dark: boolean, palette?: string): string[] {
  const mid = dark ? '#4a4a4a' : '#e2e2e2';
  if (palette === 'precipitation') return [...DRY, mid, ...WET];
  return [...DIV_COOL, mid, ...DIV_WARM];
}

/** Return `n` colours from a 7-step ramp, spread evenly (n ≤ 7). */
export function pick(ramp: string[], n: number): string[] {
  if (n <= 0) return [];
  if (n >= ramp.length) return ramp.slice(0, n);
  if (n === 1) return [ramp[Math.floor(ramp.length / 2)]];
  return Array.from({ length: n }, (_, i) => ramp[Math.round((i * (ramp.length - 1)) / (n - 1))]);
}

export function colorsForBreaks(breaks: number[], type: 'sequential' | 'diverging', variant: 'a' | 'b', dark: boolean, palette?: string): string[] {
  const classes = breaks.length + 1;
  if (type === 'diverging') {
    const r = divergingRamp(dark, palette);
    if (classes === r.length) return r;
    return pick(r, classes);
  }
  return pick(variant === 'a' ? SEQ_BLUE : SEQ_ORANGE, classes);
}
