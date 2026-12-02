import { useId } from 'react';
import { useData } from '../data/context';
import { useT } from '../i18n';
import { useApp } from '../state/store';

interface Props {
  side: 'a' | 'b';
}

/** Indicator and crop selectors for one map. Indicators are grouped by theme; status is shown. */
export function IndicatorPicker({ side }: Props) {
  const { release } = useData();
  const { t, loc } = useT();
  const sel = useApp((s) => s[side]);
  const setSide = useApp((s) => s.setSide);
  const set = useApp((s) => s.set);
  const idInd = useId();
  const idCrop = useId();
  const ind = release.indicatorById.get(sel.indicator);

  const onIndicator = (id: string) => {
    const next = release.indicatorById.get(id);
    if (!next) return;
    const item = next.item_dimension === 'crop' ? (next.items[sel.item] ? sel.item : (Object.keys(next.items).includes('maize') ? 'maize' : Object.keys(next.items)[0])) : 'total';
    const meta = next.items[item];
    const year = sel.year !== null && sel.year >= meta.first_year && sel.year <= meta.last_year ? sel.year : null;
    setSide(side, { indicator: id, item, year });
    if (side === 'a') set({ theme: next.theme, presetId: null });
  };

  return (
    <div className="picker">
      <label htmlFor={idInd}>{t('indicator')}</label>
      <select id={idInd} value={sel.indicator} onChange={(e) => onIndicator(e.target.value)} data-testid={`indicator-${side}`}>
        {release.indicators.themes
          .filter((th) => release.indicators.indicators.some((i) => i.theme === th.id))
          .map((th) => (
            <optgroup key={th.id} label={loc(th.title)}>
              {release.indicators.indicators
                .filter((i) => i.theme === th.id)
                .map((i) => (
                  <option key={i.id} value={i.id}>
                    {loc(i.title)}
                    {i.status === 'experimental' ? ` — ${t('experimental')}` : ''}
                  </option>
                ))}
            </optgroup>
          ))}
      </select>
      {ind?.item_dimension === 'crop' && (
        <>
          <label htmlFor={idCrop}>{t('crop')}</label>
          <select
            id={idCrop}
            value={sel.item}
            onChange={(e) => {
              const meta = ind.items[e.target.value];
              const year = sel.year !== null && meta && sel.year >= meta.first_year && sel.year <= meta.last_year ? sel.year : null;
              setSide(side, { item: e.target.value, year });
            }}
            data-testid={`crop-${side}`}
          >
            {release.indicators.crops
              .filter((c) => ind.items[c.id])
              .map((c) => (
                <option key={c.id} value={c.id}>
                  {loc(c.label)}
                </option>
              ))}
          </select>
        </>
      )}
      {ind && (
        <p className="picker-desc">
          {ind.status === 'experimental' && <span className="badge badge-exp">{t('experimental')}</span>} {loc(ind.description)}
        </p>
      )}
    </div>
  );
}
