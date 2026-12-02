import { useData } from '../data/context';
import { useT } from '../i18n';
import type { SideView } from '../state/view';
import { formatNumber } from '../utils/format';

interface Props {
  view: SideView;
  title: string;
}

export function LegendBox({ view, title }: Props) {
  const { t, lang } = useT();
  const { release } = useData();
  const lg = view.legend;
  if (!lg) return null;
  const prec = view.mode === 'change' ? 1 : view.indicator.precision;
  const fmt = (n: number) => formatNumber(n, lang, prec, { compact: true, signed: lg.type === 'diverging' });
  const labels = lg.colors.map((_, i) => {
    if (i === 0) return `< ${fmt(lg.breaks[0])}`;
    if (i === lg.colors.length - 1) return `≥ ${fmt(lg.breaks[lg.breaks.length - 1])}`;
    return `${fmt(lg.breaks[i - 1])} – ${fmt(lg.breaks[i])}`;
  });
  const unitLabel = lg.unit === 'pp' ? (lang === 'fr' ? 'points de pourcentage' : 'percentage points') : lg.unit;
  const baseline = view.indicator.baseline;
  const pilot = view.indicator.climate ? release.manifest.sources.find((s) => s.pilot?.id === view.indicator.climate?.pilot)?.pilot : undefined;
  return (
    <details className="legend" open={typeof window === 'undefined' || window.innerWidth > 900} data-testid={`legend-${view.side}`}>
      <summary aria-label={`${title} — ${unitLabel}`}>
        <strong>{title}</strong> <span className="legend-unit">({unitLabel})</span>
      </summary>
      <div className="legend-head">
        {pilot && <span className="legend-note">{t('pilotNote', { p: pilot.title[lang] })}</span>}
        {baseline && view.mode === 'value' && (
          <span className="legend-note">
            {t('baseline')}: {baseline.period} ({baseline.provider})
          </span>
        )}
      </div>
      <ul className="legend-bins">
        {lg.colors.map((c, i) => (
          <li key={i}>
            <span className="swatch" style={{ background: c }} aria-hidden="true" />
            <span>{labels[i]}</span>
          </li>
        ))}
        <li>
          <span className="swatch swatch-nodata" aria-hidden="true" />
          <span>{t('noData')}</span>
        </li>
        {view.indicator.source?.domain === 'SDGB' && (
          <li>
            <span className="swatch swatch-suppressed" aria-hidden="true" />
            <span>{t('suppressed')}</span>
          </li>
        )}
      </ul>
      <p className="legend-meta">
        {lg.method === 'fixed' && t('legendFixed')}
        {lg.method === 'quantile' && (
          <>
            {t('legendQuantile')}. <em>{t('quantileWarning')}</em>
          </>
        )}
        {lg.method === 'change' && `${t('changeSince')} ${view.changeFrom}`}
        {lg.min !== null && lg.max !== null && (
          <>
            {' · '}min {fmt(lg.min)}, max {fmt(lg.max)}
          </>
        )}
      </p>
    </details>
  );
}
