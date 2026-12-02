import { useMemo } from 'react';
import { EChart, chartInk } from '../charts/EChart';
import { useData } from '../data/context';
import { useT } from '../i18n';
import { useApp } from '../state/store';
import type { SideView } from '../state/view';
import { formatNumber } from '../utils/format';
import { MIN_PAIRS_FOR_CORRELATION, pearson, spearman } from '../utils/stats';

/** Aligned country pairs for two compatible indicators; descriptive statistics only. */
export function RelationshipPanel({ a, b }: { a: SideView; b: SideView }) {
  const { release } = useData();
  const { t, loc, lang } = useT();
  const set = useApp((s) => s.set);
  const ink = chartInk();
  const { pairs, missing } = useMemo(() => {
    const out: { id: string; x: number; y: number; name: string }[] = [];
    let miss = 0;
    for (const [id, va] of a.values) {
      const vb = b.values.get(id);
      if (va.value === null || !vb || vb.value === null) {
        miss++;
        continue;
      }
      out.push({ id, x: va.value, y: vb.value, name: release.geoById.get(id)?.name ?? id });
    }
    return { pairs: out, missing: miss };
  }, [a.values, b.values, release]);
  const enough = pairs.length >= MIN_PAIRS_FOR_CORRELATION;
  const r = enough ? pearson(pairs.map((p) => p.x), pairs.map((p) => p.y)) : null;
  const rho = enough ? spearman(pairs.map((p) => p.x), pairs.map((p) => p.y)) : null;
  const xLabel = `${loc(a.indicator.title)} (${a.unit})`;
  const yLabel = `${loc(b.indicator.title)} (${b.unit})`;
  const option = {
    animation: false,
    grid: { left: 64, right: 16, top: 16, bottom: 52 },
    tooltip: {
      trigger: 'item',
      backgroundColor: ink.surface,
      borderColor: ink.grid,
      textStyle: { color: ink.text, fontSize: 12 },
      formatter: (p: { data: [number, number, string] }) => `${p.data[2]}<br/>${formatNumber(p.data[0], lang, 2)} ${a.unit} · ${formatNumber(p.data[1], lang, 2)} ${b.unit}`,
    },
    xAxis: { type: 'value', name: xLabel, nameLocation: 'middle', nameGap: 30, scale: true, nameTextStyle: { color: ink.muted }, axisLabel: { color: ink.muted }, splitLine: { lineStyle: { color: ink.grid } } },
    yAxis: { type: 'value', name: yLabel, nameLocation: 'middle', nameGap: 48, scale: true, nameTextStyle: { color: ink.muted }, axisLabel: { color: ink.muted }, splitLine: { lineStyle: { color: ink.grid } } },
    series: [
      {
        type: 'scatter',
        symbolSize: 8,
        itemStyle: { color: ink.s1, opacity: 0.8, borderColor: ink.surface, borderWidth: 1 },
        data: pairs.map((p) => [p.x, p.y, p.name, p.id]),
      },
    ],
  };
  const sameYear = a.year === b.year && a.mode === 'value';
  return (
    <div className="relationship" data-testid="relationship-panel">
      <h2>{t('relationship')}</h2>
      <p className="small">
        {sameYear ? t('sameYear', { y: a.year }) : t('differentYears', { a: a.mode === 'change' ? `${a.changeFrom}–${a.year}` : a.year, b: b.mode === 'change' ? `${b.changeFrom}–${b.year}` : b.year })}
      </p>
      <EChart option={option} height={300} ariaLabel={`${xLabel} / ${yLabel}`} testId="scatter-chart" />
      <p className="small">
        <strong>{t('pairs', { n: pairs.length })}</strong> · {t('missingPairs', { n: missing })}
      </p>
      <p className="small" data-testid="correlation">
        {enough && r !== null && rho !== null ? t('correlation', { p: formatNumber(r, lang, 2), s: formatNumber(rho, lang, 2) }) : t('tooFewPairs', { n: MIN_PAIRS_FOR_CORRELATION })}
      </p>
      <p className="note small">{t('associationCaveat')}</p>
      <details>
        <summary>{t('dataTable')}</summary>
        <ul className="plain small">
          {pairs.slice(0, 300).map((p) => (
            <li key={p.id}>
              <button type="button" className="link-btn" onClick={() => set({ selected: p.id, panel: 'country' })}>
                {p.name}
              </button>{' '}
              {formatNumber(p.x, lang, 2)} · {formatNumber(p.y, lang, 2)}
            </li>
          ))}
        </ul>
      </details>
    </div>
  );
}
