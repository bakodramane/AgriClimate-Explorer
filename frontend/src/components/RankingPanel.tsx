import { useMemo, useState } from 'react';
import { useData } from '../data/context';
import { useT } from '../i18n';
import { useApp } from '../state/store';
import type { SideView } from '../state/view';
import { formatValue } from '../utils/format';
import { competitionRank } from '../utils/stats';

export function RankingPanel({ view }: { view: SideView }) {
  const { release } = useData();
  const { t, loc, lang } = useT();
  const set = useApp((s) => s.set);
  const [dir, setDir] = useState<'top' | 'bottom'>('top');
  const rows = useMemo(() => Array.from(view.values.values()).filter((v) => v.value !== null), [view.values]);
  const ranked = useMemo(() => competitionRank(rows, (r) => r.value as number, dir === 'top'), [rows, dir]);
  const missing = view.eligibleCount - rows.length;
  const ties = ranked.filter((r) => r.tied).length;
  return (
    <div className="ranking" data-testid="ranking-panel">
      <h2>
        {t('ranking')} — {loc(view.indicator.title)}
      </h2>
      <p className="muted small">
        {view.mode === 'change' ? `${view.changeFrom}–${view.year}` : view.year} · {rows.length} {t('eligible')} · {missing} {t('missing')}
        {ties ? ` · ${ties} ${t('ties')}` : ''}
      </p>
      <p className="note small">{t('notDesirable')}</p>
      <div className="segmented" role="group" aria-label={t('ranking')}>
        <button type="button" aria-pressed={dir === 'top'} onClick={() => setDir('top')}>
          {t('top')}
        </button>
        <button type="button" aria-pressed={dir === 'bottom'} onClick={() => setDir('bottom')}>
          {t('bottom')}
        </button>
      </div>
      <ol className="rank-list">
        {ranked.slice(0, 25).map(({ row, rank, tied }) => (
          <li key={row.geoId}>
            <button type="button" className="rank-row" onClick={() => set({ selected: row.geoId, panel: 'country' })}>
              <span className="rank">
                {rank}
                {tied ? '=' : ''}
              </span>
              <span className="rank-name">{release.geoById.get(row.geoId)?.name}</span>
              <span className="num">{formatValue(row.value, view.unit, lang, view.mode === 'change' ? 1 : view.indicator.precision, { compact: true, signed: view.mode === 'change' })}</span>
              {row.flag && <span className="flag-chip">{row.flag}</span>}
            </button>
          </li>
        ))}
      </ol>
      {ranked.length > 25 && <p className="muted small">+{ranked.length - 25} …</p>}
    </div>
  );
}
