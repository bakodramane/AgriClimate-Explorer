import { useEffect, useMemo, useState } from 'react';
import { EChart, chartInk } from '../charts/EChart';
import { useChunk, useData } from '../data/context';
import { latestAtOrBefore, observation } from '../data/loader';
import type { Chunk, Indicator } from '../data/types';
import { useT } from '../i18n';
import { useApp } from '../state/store';
import type { SideView } from '../state/view';
import { downloadText } from '../utils/csv';
import { citationText, seriesToCsv } from '../utils/exporters';
import { formatValue } from '../utils/format';
import { change, changeUnit } from '../utils/stats';
import { statusLabel } from './status';

// UN M49 codes of the regions and sub-regions used by Natural Earth's REGION_UN / SUBREGION attributes.
// Used only to pick FAOSTAT's own published aggregate as a reference line; never to compute values.
export const REGION_M49: Record<string, string> = {
  Africa: '002', Americas: '019', Asia: '142', Europe: '150', Oceania: '009',
  'Eastern Africa': '014', 'Middle Africa': '017', 'Northern Africa': '015', 'Southern Africa': '018', 'Western Africa': '011',
  Caribbean: '029', 'Central America': '013', 'South America': '005', 'Northern America': '021',
  'Central Asia': '143', 'Eastern Asia': '030', 'Southern Asia': '034', 'South-Eastern Asia': '035', 'Western Asia': '145',
  'Eastern Europe': '151', 'Northern Europe': '154', 'Southern Europe': '039', 'Western Europe': '155',
  'Australia and New Zealand': '053', Melanesia: '054', Micronesia: '057', Polynesia: '061',
};

const CARD_INDICATORS: [string, string | null][] = [
  ['crop_yield', null],
  ['crop_production', null],
  ['cropland_share', 'total'],
  ['temperature_change', 'total'],
  ['emissions_farm_gate', 'total'],
  ['irrigation_equipped_share_cropland', 'total'],
  ['water_stress', 'total'],
  ['forest_share', 'total'],
  ['precip_annual_spi', 'total'],
  ['precip_jjas_anomaly_pct', 'total'],
];

function SeriesChart({ ind, chunk, geoId, label, refs }: { ind: Indicator; chunk: Chunk; geoId: string; label: string; refs: { id: string; name: string }[] }) {
  const { lang, loc } = useT();
  const ink = chartInk();
  const years = Array.from({ length: chunk.last_year - chunk.first_year + 1 }, (_, i) => chunk.first_year + i);
  const s = chunk.series[geoId];
  const colours = [ink.s1, ink.s2, ink.s3];
  // A reference line is only meaningful for intensive/share/anomaly indicators (not totals of a different size).
  const showRefs = ind.kind !== 'extensive';
  const series = [
    { name: label, data: s?.v ?? [], color: colours[0], width: 2 },
    ...(showRefs ? refs.filter((r) => chunk.refs[r.id]).map((r, i) => ({ name: r.name, data: chunk.refs[r.id].v, color: colours[i + 1], width: 1.5 })) : []),
  ];
  const option = {
    animation: false,
    grid: { left: 52, right: 12, top: 12, bottom: 56 },
    legend: { bottom: 0, left: 0, type: 'scroll', textStyle: { color: ink.muted, fontSize: 11 }, itemWidth: 14, itemHeight: 2 },
    tooltip: {
      trigger: 'axis',
      backgroundColor: ink.surface,
      borderColor: ink.grid,
      textStyle: { color: ink.text, fontSize: 12 },
      valueFormatter: (v: number | null) => (v === null || v === undefined ? '–' : formatValue(v, ind.unit, lang, ind.precision)),
    },
    xAxis: { type: 'category', data: years, axisLine: { lineStyle: { color: ink.axis } }, axisLabel: { color: ink.muted } },
    yAxis: {
      type: 'value',
      scale: ind.kind === 'anomaly',
      splitLine: { lineStyle: { color: ink.grid } },
      axisLabel: { color: ink.muted, formatter: (v: number) => new Intl.NumberFormat(lang === 'fr' ? 'fr-FR' : 'en-GB', { notation: 'compact', maximumFractionDigits: 2 }).format(v) },
    },
    series: series.map((x) => ({
      type: 'line',
      name: x.name,
      data: x.data,
      connectNulls: false, // gaps stay gaps
      showSymbol: false,
      symbolSize: 8,
      lineStyle: { width: x.width, color: x.color },
      itemStyle: { color: x.color },
      ...(ind.kind === 'anomaly' ? { markLine: { silent: true, symbol: 'none', data: [{ yAxis: 0 }], lineStyle: { color: ink.axis, type: 'solid' }, label: { show: false } } } : {}),
    })),
  };
  return (
    <>
      <p className="muted small chart-unit">{ind.unit}</p>
      <EChart option={option} height={220} ariaLabel={`${loc(ind.title)} (${ind.unit}) — ${label}`} testId="series-chart" />
    </>
  );
}

function MiniCards({ geoId, crop }: { geoId: string; crop: string }) {
  const { release, cache } = useData();
  const { t, loc, lang } = useT();
  const setSide = useApp((s) => s.setSide);
  const set = useApp((s) => s.set);
  const [chunks, setChunks] = useState<Record<string, Chunk>>({});
  const list = useMemo(() => CARD_INDICATORS.map(([id, item]) => [id, item ?? crop] as const).filter(([id, item]) => release.indicatorById.get(id)?.items[item]), [release, crop]);
  useEffect(() => {
    const ctl = new AbortController();
    list.forEach(([id, item]) =>
      cache
        .get(id, item, ctl.signal)
        .then((c) => setChunks((prev) => ({ ...prev, [`${id}/${item}`]: c })))
        .catch(() => undefined),
    );
    return () => ctl.abort();
  }, [list, cache]);
  return (
    <section aria-labelledby="cards-h">
      <h3 id="cards-h">
        {t('otherIndicators')} <span className="muted small">({t('ownYear')})</span>
      </h3>
      <ul className="cards">
        {list.map(([id, item]) => {
          const ind = release.indicatorById.get(id)!;
          const c = chunks[`${id}/${item}`];
          const o = c ? latestAtOrBefore(c, geoId, c.last_year) : null;
          // Pilot-only indicators: no card for countries outside the pilot.
          if (ind.climate && c && !c.series[geoId]) return null;
          return (
            <li key={id}>
              <button
                type="button"
                className="card"
                onClick={() => {
                  setSide('a', { indicator: id, item, year: null });
                  set({ theme: ind.theme, mode: 'value' });
                }}
              >
                <span className="card-title">
                  {loc(ind.title)}
                  {ind.item_dimension === 'crop' ? ` · ${loc(release.indicators.crops.find((x) => x.id === item)?.label)}` : ''}
                </span>
                <span className="card-value">{c ? (o ? formatValue(o.value, ind.unit, lang, ind.precision, { compact: true, signed: ind.kind === 'anomaly' }) : t('noData')) : '…'}</span>
                <span className="card-year muted small">{o ? `${o.year}${o.flag ? ` · ${o.flag}` : ''}` : ''}</span>
              </button>
            </li>
          );
        })}
      </ul>
    </section>
  );
}

export function CountryPanel({ geoId, views }: { geoId: string; views: SideView[] }) {
  const { release } = useData();
  const { t, loc, lang } = useT();
  const geo = release.geoById.get(geoId);
  const primary = views[0];
  const chunkState = useChunk(primary.indicator.id, primary.item);
  const chunk = chunkState.chunk;
  const [from, setFrom] = useState<number | null>(null);
  const [to, setTo] = useState<number | null>(null);
  if (!geo) return null;
  const refs = [
    { id: '001', name: t('worldRef') },
    ...(geo.subregion && REGION_M49[geo.subregion] ? [{ id: REGION_M49[geo.subregion], name: t('regionRef', { r: geo.subregion }) }] : []),
  ];
  const cropLabel = primary.indicator.item_dimension === 'crop' ? loc(release.indicators.crops.find((c) => c.id === primary.item)?.label) : '';
  const s = chunk?.series[geoId];
  const available = s && chunk ? s.v.map((v, i) => (v !== null ? chunk.first_year + i : null)).filter((y): y is number => y !== null) : [];
  const a = from ?? available[0] ?? null;
  const b = to ?? available[available.length - 1] ?? null;
  const oa = chunk && a !== null ? observation(s, chunk, a) : null;
  const ob = chunk && b !== null ? observation(s, chunk, b) : null;
  const ch = oa && ob ? change(oa.value, ob.value, primary.indicator.change) : null;
  const src = release.manifest.sources.find((x) => x.domain === (primary.indicator.source?.domain ?? 'QCL'));

  return (
    <div className="country-panel" data-testid="country-panel">
      <header className="panel-head">
        <div>
          <h2>{geo.name}</h2>
          <p className="muted small">
            M49 {geo.geo_id} · FAOSTAT {geo.faostat_area_code}
            {geo.subregion ? ` · ${geo.subregion}` : ''}
          </p>
          {geo.kind === 'historical' && <p className="note">{t('historical')}</p>}
          {geo.kind === 'country' && !geo.boundary_id && <p className="note">{t('noPolygon')}</p>}
          {geo.note && geo.kind === 'country' && geo.boundary_id && <p className="muted small">{geo.note}</p>}
        </div>
      </header>

      {views.map((v) => {
        const cv = v.values.get(geoId);
        return (
          <section key={v.side} className="current-value">
            <h3>
              {loc(v.indicator.title)}
              {v.indicator.item_dimension === 'crop' ? ` · ${loc(release.indicators.crops.find((c) => c.id === v.item)?.label)}` : ''}
            </h3>
            <p className="big-value" data-testid={`country-value-${v.side}`}>
              {cv?.value !== null && cv?.value !== undefined ? formatValue(cv.value, v.unit, lang, v.mode === 'change' ? 1 : v.indicator.precision, { signed: v.mode === 'change' || v.indicator.kind === 'anomaly' }) : t('noDataCountry')}
            </p>
            <p className="muted small">
              {v.mode === 'change' ? `${v.changeFrom}–${v.year}` : v.year}
              {cv ? ` · ${statusLabel(cv.status, t)}` : ''}
              {cv?.flag ? ` · ${t('flag')} ${cv.flag}` : ''}
            </p>
            {v.indicator.climate && v.indicator.item_dimension === 'crop' && release.seasons?.seasons[geoId]?.[v.item] && (
              <p className="muted small" data-testid={`crop-season-${v.side}`}>
                {t('cropSeason', { s: release.seasons.seasons[geoId][v.item].label, n: release.seasons.seasons[geoId][v.item].aez_count })}
              </p>
            )}
          </section>
        );
      })}

      <section aria-labelledby="ts-h">
        <h3 id="ts-h">
          {t('timeSeries')} — {loc(primary.indicator.title)}
          {cropLabel ? ` · ${cropLabel}` : ''}
        </h3>
        {chunk ? <SeriesChart ind={primary.indicator} chunk={chunk} geoId={geoId} label={geo.name} refs={refs} /> : <p className="muted">…</p>}
        <p className="muted small">{t('gapsNote')}</p>
        {views[1] && <CompareSeries view={views[1]} geoId={geoId} label={geo.name} refs={refs} />}
      </section>

      {chunk && available.length > 1 && (
        <section className="change-box" aria-labelledby="chg-h">
          <h3 id="chg-h">{t('changeOver', { a: a ?? '', b: b ?? '' })}</h3>
          <div className="row">
            <select aria-label="Start year" value={a ?? ''} onChange={(e) => setFrom(Number(e.target.value))}>
              {available.map((y) => (
                <option key={y} value={y}>
                  {y}
                </option>
              ))}
            </select>
            <span aria-hidden="true">→</span>
            <select aria-label="End year" value={b ?? ''} onChange={(e) => setTo(Number(e.target.value))}>
              {available.map((y) => (
                <option key={y} value={y}>
                  {y}
                </option>
              ))}
            </select>
            <strong data-testid="country-change">
              {formatValue(ch, changeUnit(primary.indicator.change, primary.indicator.unit), lang, 1, { signed: true })}
            </strong>
          </div>
          {primary.indicator.change === 'percent' && oa && ob && (
            <p className="muted small">
              {formatValue(oa.value, primary.indicator.unit, lang, primary.indicator.precision)} → {formatValue(ob.value, primary.indicator.unit, lang, primary.indicator.precision)}
            </p>
          )}
        </section>
      )}

      {chunk && s && (
        <details className="mini-table">
          <summary>{t('dataTable')}</summary>
          <table>
            <thead>
              <tr>
                <th scope="col">{t('year')}</th>
                <th scope="col">{t('value')}</th>
                <th scope="col">{t('status')}</th>
                <th scope="col">{t('flag')}</th>
              </tr>
            </thead>
            <tbody>
              {s.v
                .map((v, i) => ({ v, i }))
                .filter(({ i }) => s.s[i] !== '.')
                .reverse()
                .map(({ v, i }) => (
                  <tr key={i}>
                    <td>{chunk.first_year + i}</td>
                    <td className="num">{formatValue(v, primary.indicator.unit, lang, primary.indicator.precision)}</td>
                    <td>{statusLabel(s.s[i], t)}</td>
                    <td>{s.f?.[i] ?? ''}</td>
                  </tr>
                ))}
            </tbody>
          </table>
        </details>
      )}

      <div className="row actions">
        {chunk && (
          <button
            type="button"
            className="btn"
            onClick={() => downloadText(`agriclimate_${primary.indicator.id}_${primary.item}_${geo.geo_id}.csv`, seriesToCsv(release, primary.indicator, chunk, geoId, lang), 'text/csv')}
          >
            {t('exportCsv')}
          </button>
        )}
        <details className="citation">
          <summary>{t('citation')}</summary>
          <pre>{citationText(release, lang)}</pre>
        </details>
      </div>
      {src && (
        <p className="muted small">
          {t('source')}: {src.title} ({src.domain}) · {t('sourceUpdated')} {src.catalogue_date_update?.slice(0, 10) ?? '–'}
        </p>
      )}
      <MiniCards geoId={geoId} crop={primary.indicator.item_dimension === 'crop' ? primary.item : 'maize'} />
    </div>
  );
}

function CompareSeries({ view, geoId, label, refs }: { view: SideView; geoId: string; label: string; refs: { id: string; name: string }[] }) {
  const { loc } = useT();
  const cs = useChunk(view.indicator.id, view.item);
  if (!cs.chunk) return null;
  return (
    <>
      <h4 className="small-multiple-title">{loc(view.indicator.title)}</h4>
      <SeriesChart ind={view.indicator} chunk={cs.chunk} geoId={geoId} label={label} refs={refs} />
    </>
  );
}
