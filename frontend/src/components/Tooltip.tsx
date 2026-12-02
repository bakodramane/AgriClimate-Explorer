import { useData } from '../data/context';
import { useT } from '../i18n';
import type { HoverInfo } from '../maps/MapView';
import type { SideView } from '../state/view';
import { formatValue } from '../utils/format';
import { statusLabel } from './status';

interface Props {
  hover: HoverInfo;
  views: SideView[];
}

export function Tooltip({ hover, views }: Props) {
  const { release } = useData();
  const { t, loc, lang } = useT();
  const geo = hover.geoId ? release.geoById.get(hover.geoId) : undefined;
  const name = geo?.name ?? hover.neName;
  return (
    <div
      className="tooltip"
      style={{
        left: Math.min(hover.x + 14, window.innerWidth - 300),
        top: hover.y + 160 > window.innerHeight ? hover.y - 150 : hover.y + 14,
      }}
      role="status"
      data-testid="tooltip"
    >
      <strong>{name}</strong>
      {!geo && <div className="muted">{t('noData')}</div>}
      {geo &&
        views.map((v) => {
          const cv = v.values.get(geo.geo_id);
          const title = loc(v.indicator.title);
          return (
            <div key={v.side} className="tooltip-row">
              <div className="muted">
                {title}
                {v.indicator.item_dimension === 'crop' ? ` · ${loc(release.indicators.crops.find((c) => c.id === v.item)?.label)}` : ''} ·{' '}
                {v.mode === 'change' ? `${v.changeFrom}–${v.year}` : v.year}
              </div>
              <div className="tooltip-value">
                {cv && cv.value !== null ? formatValue(cv.value, v.unit, lang, v.mode === 'change' ? 1 : v.indicator.precision, { signed: v.mode === 'change' || v.indicator.kind === 'anomaly' }) : t('noData')}
              </div>
              {v.indicator.climate && v.indicator.item_dimension === 'crop' && release.seasons?.seasons[geo.geo_id]?.[v.item] && (
                <div className="muted small">
                  {t('cropSeason', { s: release.seasons.seasons[geo.geo_id][v.item].label, n: release.seasons.seasons[geo.geo_id][v.item].aez_count })}
                </div>
              )}
              {cv && (
                <div className="muted small">
                  {statusLabel(cv.status, t)}
                  {cv.flag ? ` (${t('flag')} ${cv.flag})` : ''}
                </div>
              )}
            </div>
          );
        })}
    </div>
  );
}
