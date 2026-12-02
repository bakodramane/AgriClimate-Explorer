import { useEffect, useId, useRef, useState } from 'react';
import { useT } from '../i18n';
import { useApp } from '../state/store';
import type { SideView } from '../state/view';

interface Props {
  view: SideView;
  /** When years are unlinked, the right map gets its own control. */
  side: 'a' | 'b';
}

function prefersReducedMotion() {
  return typeof window !== 'undefined' && !!window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
}

export function YearControl({ view, side }: Props) {
  const { t } = useT();
  const setSide = useApp((s) => s.setSide);
  const [playing, setPlaying] = useState(false);
  const id = useId();
  const timer = useRef<number | null>(null);
  const coverage = view.chunk?.coverage;
  const year = view.year;

  const setYear = (y: number) => setSide(side, { year: Math.min(Math.max(y, view.firstYear), view.lastYear) });

  useEffect(() => {
    if (!playing) return;
    const delay = prefersReducedMotion() ? 1500 : 700;
    timer.current = window.setTimeout(() => {
      if (year >= view.lastYear) setPlaying(false);
      else setYear(year + 1);
    }, delay);
    return () => {
      if (timer.current) window.clearTimeout(timer.current);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [playing, year, view.lastYear]);

  const cov = coverage?.[String(year)];
  const gapYears = coverage ? Object.entries(coverage).filter(([, c]) => c.valid === 0).map(([y]) => Number(y)) : [];

  return (
    <div className="year-control" data-testid={`year-${side}`}>
      <button
        type="button"
        className="icon-btn"
        onClick={() => {
          if (!playing && year >= view.lastYear) setYear(view.firstYear);
          setPlaying((p) => !p);
        }}
        aria-label={playing ? t('pause') : t('play')}
        aria-pressed={playing}
      >
        {playing ? '❚❚' : '▶'}
      </button>
      <button type="button" className="icon-btn" onClick={() => setYear(year - 1)} aria-label={t('prevYear')} disabled={year <= view.firstYear}>
        ‹
      </button>
      <label htmlFor={id} className="visually-hidden">
        {t('year')}
      </label>
      <input
        id={id}
        type="range"
        min={view.firstYear}
        max={view.lastYear}
        step={1}
        value={year}
        onChange={(e) => setYear(Number(e.target.value))}
        aria-valuetext={`${year}${cov ? `, ${cov.valid} ${t('countries').toLowerCase()}` : ''}`}
        list={`${id}-ticks`}
      />
      <datalist id={`${id}-ticks`}>
        {Array.from(new Set([view.firstYear, view.defaultYear, view.lastYear])).map((y) => (
          <option key={y} value={y} />
        ))}
      </datalist>
      <button type="button" className="icon-btn" onClick={() => setYear(year + 1)} aria-label={t('nextYear')} disabled={year >= view.lastYear}>
        ›
      </button>
      <output className="year-value" aria-live="polite" data-testid={`year-value-${side}`}>
        {year}
      </output>
      <span className="year-range">
        {view.firstYear}–{view.lastYear}
        {gapYears.length > 0 && ` · ${gapYears.length} ${t('noData').toLowerCase()}`}
      </span>
    </div>
  );
}
