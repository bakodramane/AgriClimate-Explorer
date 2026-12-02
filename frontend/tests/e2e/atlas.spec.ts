import { expect, test, type Page } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

// Expected values are read from the published release itself, so the test checks that the UI shows
// exactly what the validated data files contain (no hard-coded statistics).
const DATA = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../public/data');
const releaseId: string = JSON.parse(readFileSync(path.join(DATA, 'current.json'), 'utf8')).release_id;
const chunk = (ind: string, item: string) =>
  JSON.parse(readFileSync(path.join(DATA, 'releases', releaseId, 'obs', ind, `${item}.json`), 'utf8'));

async function ready(page: Page, url = '/') {
  await page.goto(url);
  await expect(page.getByTestId('map-title-a')).toBeVisible();
  await page.waitForFunction(() => {
    const m = (window as unknown as { __acxMaps?: Record<string, { loaded(): boolean }> }).__acxMaps;
    return !!m?.a?.loaded();
  });
}

test('loads the real-data default view with the most recent broadly covered year', async ({ page }) => {
  const maize = chunk('crop_yield', 'maize');
  await ready(page);
  await expect(page.getByTestId('map-title-a')).toContainText('Crop yield (published)');
  await expect(page.getByTestId('map-title-a')).toContainText(String(maize.default_year));
  await expect(page.getByTestId('year-value-a')).toHaveText(String(maize.default_year));
  await expect(page.getByTestId('legend-a')).toContainText('No data');
  await expect(page.getByTestId('legend-a')).toContainText('t/ha');
});

test('year slider, crop selector and rapid switching end in a consistent state', async ({ page }) => {
  await ready(page);
  const slider = page.getByRole('slider');
  await slider.focus();
  await page.keyboard.press('ArrowLeft');
  const maize = chunk('crop_yield', 'maize');
  await expect(page.getByTestId('year-value-a')).toHaveText(String(maize.default_year - 1));
  for (const c of ['rice', 'wheat', 'sorghum', 'millet']) await page.getByTestId('crop-a').selectOption(c);
  await expect(page.getByTestId('map-title-a')).toContainText('Millet');
  await expect(page).toHaveURL(/c=millet/);
});

test('search selects a country and the profile shows the published value', async ({ page }) => {
  const maize = chunk('crop_yield', 'maize');
  const s = maize.series['854'];
  const v = s.v[maize.default_year - maize.first_year];
  await ready(page);
  await page.keyboard.press('/');
  await expect(page.getByTestId('search-input')).toBeFocused();
  await page.keyboard.type('burkina');
  await page.keyboard.press('Enter');
  await expect(page.getByTestId('country-panel')).toContainText('Burkina Faso');
  await expect(page.getByTestId('country-value-a')).toContainText(v.toFixed(2));
  await expect(page.getByTestId('series-chart')).toBeVisible();
  await expect(page.getByTestId('country-panel')).toContainText('Gaps are years without a published value');
});

test('hovering the map shows a tooltip with value, year and status', async ({ page }) => {
  await ready(page);
  const pt = await page.evaluate(() => {
    const m = (window as unknown as { __acxMaps: Record<string, { project(c: [number, number]): { x: number; y: number }; getCanvas(): HTMLCanvasElement }> }).__acxMaps.a;
    const p = m.project([-52, -10]); // central Brazil
    const r = m.getCanvas().getBoundingClientRect();
    return { x: r.left + p.x, y: r.top + p.y };
  });
  await page.mouse.move(pt.x, pt.y);
  await expect(page.getByTestId('tooltip')).toContainText('Brazil');
  await expect(page.getByTestId('tooltip')).toContainText('t/ha');
  await page.mouse.click(pt.x, pt.y);
  await expect(page.getByTestId('country-panel')).toContainText('Brazil');
});

test('comparison links cameras and years, and unlinking is explicit', async ({ page }) => {
  await ready(page);
  await page.getByTestId('compare-toggle').check();
  await expect(page.getByTestId('map-b')).toBeVisible();
  await page.waitForFunction(() => !!(window as unknown as { __acxMaps?: Record<string, { loaded(): boolean }> }).__acxMaps?.b?.loaded());
  await expect(page.getByTestId('scale-note')).toContainText('colours are not comparable');
  const centres = await page.evaluate(async () => {
    const maps = (window as unknown as { __acxMaps: Record<string, { jumpTo(o: object): void; getCenter(): { lng: number; lat: number }; getZoom(): number }> }).__acxMaps;
    maps.a.jumpTo({ center: [20, 10], zoom: 3 });
    await new Promise((r) => setTimeout(r, 100));
    return { a: maps.a.getCenter(), b: maps.b.getCenter(), za: maps.a.getZoom(), zb: maps.b.getZoom() };
  });
  expect(centres.b.lng).toBeCloseTo(centres.a.lng, 3);
  expect(centres.b.lat).toBeCloseTo(centres.a.lat, 3);
  expect(centres.zb).toBeCloseTo(centres.za, 3);
  await page.getByTestId('link-camera').uncheck();
  const after = await page.evaluate(async () => {
    const maps = (window as unknown as { __acxMaps: Record<string, { jumpTo(o: object): void; getCenter(): { lng: number } }> }).__acxMaps;
    maps.a.jumpTo({ center: [-60, -10], zoom: 3 });
    await new Promise((r) => setTimeout(r, 100));
    return { a: maps.a.getCenter().lng, b: maps.b.getCenter().lng };
  });
  expect(Math.abs(after.a - after.b)).toBeGreaterThan(10);
  await page.getByTestId('link-years').uncheck();
  await expect(page.getByTestId('year-b')).toBeVisible();
  await expect(page.getByText('Years are unlinked')).toBeVisible();
});

test('same indicator in both maps shares one scale; presets explain limits', async ({ page }) => {
  await ready(page);
  await page.getByText('Guided comparisons').click();
  await page.getByTestId('preset-same-indicator-years').click();
  await expect(page.getByTestId('scale-note')).toContainText('share one colour scale');
  await expect(page.getByTestId('preset-note')).toContainText('Cannot reveal');
  await expect(page.getByTestId('map-title-b')).toContainText('2000');
  await expect(page.getByTestId('preset-yield-rainfall')).toBeEnabled();
});

test('crop-season rainfall: preset, coverage legend, season label, published value and pairs rule', async ({ page }) => {
  const rain = chunk('precip_crop_season_anomaly_pct', 'millet');
  const millet = chunk('crop_yield', 'millet');
  const year = Math.min(rain.default_year, millet.default_year);
  const at = (c: { first_year: number; series: Record<string, { v: (number | null)[] }> }, g: string) => c.series[g]?.v[year - c.first_year] ?? null;
  const v = at(rain, '562');
  const pairs = Object.keys(rain.series).filter((g) => at(rain, g) !== null && at(millet, g) !== null).length;
  await ready(page);
  await page.getByText('Guided comparisons').click();
  await page.getByTestId('preset-yield-rainfall').click();
  await expect(page.getByTestId('map-title-b')).toContainText('Crop-season precipitation anomaly');
  await expect(page.getByTestId('map-title-b')).toContainText(String(year));
  await expect(page.getByTestId('legend-b')).toContainText('Coverage');
  await expect(page.getByTestId('legend-b')).toContainText('1991–2020');
  await expect(page.getByTestId('preset-note')).toContainText('Cannot reveal');
  await page.keyboard.press('/');
  await page.keyboard.type('niger');
  await page.getByRole('option', { name: /Niger/ }).filter({ hasNotText: 'Nigeria' }).first().click();
  if (v !== null) await expect(page.getByTestId('country-value-b')).toContainText(Math.abs(v).toFixed(1));
  await expect(page.getByTestId('crop-season-b')).toContainText('Crop season: Jun–Sep');
  await page.getByRole('tab', { name: 'Relationship' }).click();
  if (pairs >= 10) await expect(page.getByTestId('correlation')).toContainText('Pearson r');
  else await expect(page.getByTestId('correlation')).toContainText('Fewer than 10 pairs');
});

test('SPI uses the standard category legend', async ({ page }) => {
  await ready(page, '/#i=precip_annual_spi&c=total&t=climate');
  await expect(page.getByTestId('legend-a')).toContainText('-1.5 – -1');
  await expect(page.getByTestId('legend-a')).toContainText('≥ +2');
});

test('relationship panel reports pairs and a descriptive correlation', async ({ page }) => {
  await ready(page);
  await page.getByText('Guided comparisons').click();
  await page.getByTestId('preset-yield-temperature').click();
  await page.getByTestId('open-relationship').click();
  await expect(page.getByTestId('relationship-panel')).toContainText('matched country pairs');
  await expect(page.getByTestId('correlation')).toContainText('Pearson r');
  await expect(page.getByTestId('relationship-panel')).toContainText('does not show that one variable causes the other');
});

test('ranking states eligible, missing and that higher is not better', async ({ page }) => {
  await ready(page);
  await page.getByTestId('open-ranking').click();
  await expect(page.getByTestId('ranking-panel')).toContainText('eligible');
  await expect(page.getByTestId('ranking-panel')).toContainText('missing');
  await expect(page.getByTestId('ranking-panel')).toContainText('Higher is not necessarily better');
});

test('change mode uses percentage points for shares', async ({ page }) => {
  await ready(page, '/#i=cropland_share&c=total&t=land');
  await page.getByTestId('mode-change').check();
  await expect(page.getByTestId('legend-a')).toContainText('percentage points');
});

test('CSV export contains provenance and guards text cells', async ({ page }) => {
  await ready(page);
  const [download] = await Promise.all([page.waitForEvent('download'), page.getByTestId('export-csv').click()]);
  const body = readFileSync((await download.path())!, 'utf8');
  const lines = body.replace(/^\uFEFF/, '').split('\r\n');
  expect(lines[0]).toContain('geo_id_m49');
  expect(lines[0]).toContain('citation');
  expect(body).toContain('Burkina Faso');
  expect(body).toContain('CC-BY-4.0');
  expect(lines.slice(1).some((l) => /,=|,\+|,@/.test(l))).toBe(false);
});

test('share URL restores state and rejects invalid parameters', async ({ page }) => {
  await ready(page, '/#i=crop_production&c=wheat&y=2010&cmp=1&bi=temperature_change&bc=total&g=250&p=country');
  await expect(page.getByTestId('map-title-a')).toContainText('Wheat');
  await expect(page.getByTestId('map-title-a')).toContainText('2010');
  await expect(page.getByTestId('country-panel')).toContainText('France');
  await page.goto('/#i=not_real&g=999');
  await expect(page.getByText('Some link parameters were not recognised')).toBeVisible();
});

test('table view lists every country value; French interface', async ({ page }) => {
  await ready(page);
  await page.getByTestId('view-table').click();
  const rows = page.getByTestId('data-table').locator('tbody tr');
  expect(await rows.count()).toBeGreaterThan(150);
  await page.getByTestId('lang-fr').click();
  await expect(page.getByText('Tableau de données')).toBeVisible();
  await expect(page.locator('html')).toHaveAttribute('lang', 'fr');
});

test('sources panel shows provenance, module status and unavailable modules', async ({ page }) => {
  await ready(page);
  await page.getByRole('button', { name: 'Help & glossary' }).click();
  const panel = page.getByTestId('sources-panel');
  await expect(panel).toContainText(releaseId);
  await expect(panel).toContainText('not an FAO product');
  await expect(panel).toContainText('Planned');
  await expect(panel).toContainText('Licence to be confirmed before public redistribution');
  await expect(panel).toContainText('Licence: CC-BY-4.0');
});

test('reduced motion: playing years still advances', async ({ browser }) => {
  const ctx = await browser.newContext({ reducedMotion: 'reduce', viewport: { width: 1280, height: 800 } });
  const page = await ctx.newPage();
  await ready(page, '/#i=crop_yield&c=maize&y=2000');
  await page.getByRole('button', { name: 'Play years' }).click();
  await expect(page.getByTestId('year-value-a')).not.toHaveText('2000', { timeout: 5000 });
  await page.getByRole('button', { name: 'Pause' }).click();
  await ctx.close();
});

test('automated accessibility scan (axe) has no critical violations', async ({ page }) => {
  await ready(page);
  const results = await new AxeBuilder({ page }).exclude('.maplibregl-canvas').analyze();
  const serious = results.violations.filter((v) => v.impact === 'critical' || v.impact === 'serious');
  console.log(JSON.stringify(results.violations.map((v) => ({ id: v.id, impact: v.impact, nodes: v.nodes.length }))));
  expect(serious.filter((v) => v.impact === 'critical')).toEqual([]);
});

test('@mobile comparison stacks maps and keeps the profile reachable', async ({ page }) => {
  await ready(page, '/#i=crop_yield&c=maize&cmp=1&bi=temperature_change&bc=total&g=854&p=country');
  const a = await page.getByTestId('map-a').boundingBox();
  const b = await page.getByTestId('map-b').boundingBox();
  expect(a && b && b.y > a.y + 10).toBeTruthy();
  await expect(page.getByTestId('country-panel')).toContainText('Burkina Faso');
});
