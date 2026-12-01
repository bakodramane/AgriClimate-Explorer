import { lazy, Suspense, useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { DataTable } from './components/DataTable';
import { IndicatorPicker } from './components/IndicatorPicker';
import { LegendBox } from './components/Legend';
import { RankingPanel } from './components/RankingPanel';
import { Search } from './components/Search';
import { SourcesPanel } from './components/SourcesPanel';
import { Tooltip } from './components/Tooltip';
import { YearControl } from './components/YearControl';
import { DataProvider, loadBoundaries, useData, type DataCtx } from './data/context';
import { ChunkCache, loadRelease } from './data/loader';
import { translate, useT } from './i18n';
import { MapView, hasWebGL, resetCamera, type HoverInfo } from './maps/MapView';
import { PRESETS, applyPreset } from './state/presets';
import { DEFAULTS, useApp, type Panel } from './state/store';
import { parse, serialise } from './state/url';
import { useSideViews, type SideView } from './state/view';
import { downloadText } from './utils/csv';
import { viewToCsv, viewToJson } from './utils/exporters';

// Chart-heavy panels (ECharts) load on demand so the first map paint stays light.
const CountryPanel = lazy(() => import('./components/CountryPanel').then((m) => ({ default: m.CountryPanel })));
const RelationshipPanel = lazy(() => import('./components/RelationshipPanel').then((m) => ({ default: m.RelationshipPanel })));

const THEME_DEFAULT: Record<string, [string, string]> = {
  production: ['crop_yield', 'maize'],
  climate: ['temperature_change', 'total'],
  water: ['irrigation_equipped_share_cropland', 'total'],
  land: ['cropland_share', 'total'],
  emissions: ['emissions_farm_gate', 'total'],
};

export function App() {
  const [state, setState] = useState<{ ctx?: DataCtx; error?: string }>({});
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const release = await loadRelease();
        const boundaries = await loadBoundaries(release);
        if (!cancelled) setState({ ctx: { release, boundaries, cache: new ChunkCache(release) } });
      } catch (e) {
        if (!cancelled) setState({ error: String(e) });
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [attempt]);
  const lang = useApp((s) => s.lang);
  if (state.error)
    return (
      <div className="splash" role="alert">
        <p>{translate(lang, 'loadError')}</p>
        <p className="muted small">{state.error}</p>
        <button type="button" className="btn" onClick={() => { setState({}); setAttempt((n) => n + 1); }}>
          {translate(lang, 'retry')}
        </button>
      </div>
    );
  if (!state.ctx)
    return (
      <div className="splash" aria-busy="true">
        <p>{translate(lang, 'loading')}</p>
      </div>
    );
  return (
    <DataProvider value={state.ctx}>
      <Atlas />
    </DataProvider>
  );
}

function useUrlSync() {
  const { release } = useData();
  const st = useApp();
  const set = useApp((s) => s.set);
  const loaded = useRef(false);
  useEffect(() => {
    const apply = () => {
      const { state, rejected } = parse(window.location.hash, release);
      set({ ...state, notice: rejected.length ? translate(state.lang ?? 'en', 'urlRejected') : null });
    };
    apply();
    loaded.current = true;
    window.addEventListener('hashchange', apply);
    return () => window.removeEventListener('hashchange', apply);
  }, [release, set]);
  const hash = serialise(st);
  useEffect(() => {
    if (!loaded.current) return;
    if (window.location.hash !== hash) window.history.replaceState(null, '', hash);
  }, [hash]);
}

function useColourScheme(): [string, (v: string) => void] {
  const [scheme, setScheme] = useState<string>(() => {
    try {
      return localStorage.getItem('agriclimate-theme') ?? 'auto';
    } catch {
      return 'auto';
    }
  });
  useEffect(() => {
    if (scheme === 'auto') delete document.documentElement.dataset.theme;
    else document.documentElement.dataset.theme = scheme;
    try {
      localStorage.setItem('agriclimate-theme', scheme);
    } catch {
      /* storage unavailable: preference is per session only */
    }
  }, [scheme]);
  return [scheme, setScheme];
}

function Atlas() {
  const { release } = useData();
  const { t, loc, lang } = useT();
  const st = useApp();
  const set = st.set;
  useUrlSync();
  const { a, b } = useSideViews();
  const [hover, setHover] = useState<HoverInfo | null>(null);
  const [focus, setFocus] = useState<{ geoId: string; n: number } | null>(null);
  const [copied, setCopied] = useState(false);
  const [controlsOpen, setControlsOpen] = useState(() => typeof window === 'undefined' || window.innerWidth > 900);
  const [scheme, setScheme] = useColourScheme();
  const webgl = useMemo(() => hasWebGL(), []);
  const focusCountry = useCallback((geoId: string) => setFocus((f) => ({ geoId, n: (f?.n ?? 0) + 1 })), []);
  const views = [a, b].filter((v): v is SideView => !!v);

  useEffect(() => {
    document.documentElement.lang = lang === 'fr' ? 'fr' : 'en-GB';
    document.title = `${t('appName')} — ${a ? loc(a.indicator.title) : ''}`;
  }, [lang, a, t, loc]);

  const onSelect = useCallback((geoId: string | null) => set({ selected: geoId, panel: geoId ? 'country' : useApp.getState().panel === 'country' ? null : useApp.getState().panel }), [set]);

  const regions = useMemo(() => Array.from(new Set(release.geographies.geographies.map((g) => g.region).filter((r): r is string => !!r))).sort(), [release]);

  const title = (v: SideView) =>
    `${loc(v.indicator.title)}${v.indicator.item_dimension === 'crop' ? ` · ${loc(release.indicators.crops.find((c) => c.id === v.item)?.label)}` : ''} · ${v.mode === 'change' ? `${v.changeFrom}–${v.year}` : v.year}`;

  const sameScale = !!(a && b && a.indicator.id === b.indicator.id && a.item === b.item);
  const preset = PRESETS.find((p) => p.id === st.presetId);

  const setTheme = (id: string) => {
    if (id === 'country') {
      set({ theme: id, panel: st.selected ? 'country' : 'ranking' });
      return;
    }
    const d = THEME_DEFAULT[id];
    set({ theme: id, mode: 'value', presetId: null });
    if (d) st.setSide('a', { indicator: d[0], item: d[1], year: null });
  };

  const panelTabs: { id: Exclude<Panel, null>; label: string; disabled?: boolean }[] = [
    { id: 'country', label: t('country'), disabled: !st.selected },
    { id: 'ranking', label: t('ranking') },
    { id: 'relationship', label: t('relationship'), disabled: !st.compare },
    { id: 'sources', label: t('sources') },
  ];

  return (
    <div className={`app ${st.compare ? 'is-compare' : ''} ${st.panel ? 'has-panel' : ''}`}>
      <a href="#controls" className="skip-link">
        {lang === 'fr' ? 'Aller aux commandes' : 'Skip to controls'}
      </a>
      <header className="topbar">
        <div className="brand">
          <span className="logo" aria-hidden="true" />
          <div>
            <h1>{t('appName')}</h1>
            <p className="tagline">
              {t('tagline')} · <span className="independent">{t('independent')}</span>
            </p>
          </div>
        </div>
        <nav className="themes" aria-label={t('theme')}>
          {release.indicators.themes.map((th) => (
            <button key={th.id} type="button" aria-pressed={st.theme === th.id} onClick={() => setTheme(th.id)} data-testid={`theme-${th.id}`}>
              {loc(th.title)}
            </button>
          ))}
        </nav>
        <div className="top-actions">
          <Search onFocusCountry={focusCountry} />
          <div className="segmented" role="group" aria-label={t('language')}>
            <button type="button" aria-pressed={lang === 'en'} onClick={() => set({ lang: 'en' })} lang="en">
              EN
            </button>
            <button type="button" aria-pressed={lang === 'fr'} onClick={() => set({ lang: 'fr' })} lang="fr" data-testid="lang-fr">
              FR
            </button>
          </div>
          <select aria-label="Colour scheme" value={scheme} onChange={(e) => setScheme(e.target.value)} className="scheme">
            <option value="auto">Auto</option>
            <option value="light">{lang === 'fr' ? 'Clair' : 'Light'}</option>
            <option value="dark">{lang === 'fr' ? 'Sombre' : 'Dark'}</option>
          </select>
          <button type="button" className="btn" onClick={() => set({ panel: st.panel === 'sources' ? null : 'sources' })} aria-pressed={st.panel === 'sources'}>
            {t('help')}
          </button>
        </div>
      </header>

      <div className="stage">
        <aside id="controls" className={`controls ${controlsOpen ? 'open' : 'closed'}`} aria-label={t('indicator')} tabIndex={-1}>
          <button type="button" className="controls-toggle" aria-expanded={controlsOpen} onClick={() => setControlsOpen((o) => !o)}>
            {controlsOpen ? '◂' : '▸'} {t('indicator')}
          </button>
          <div className="controls-body">
            <h2 className="visually-hidden">{t('indicator')}</h2>
            {st.compare && <h3 className="side-label side-a">{t('leftMap')}</h3>}
            <IndicatorPicker side="a" />
            <label className="check">
              <input type="checkbox" checked={st.compare} onChange={(e) => set({ compare: e.target.checked, presetId: null })} data-testid="compare-toggle" />
              {t('compareOn')}
            </label>
            {st.compare && (
              <>
                <h3 className="side-label side-b">{t('rightMap')}</h3>
                <IndicatorPicker side="b" />
                <label className="check">
                  <input
                    type="checkbox"
                    checked={st.linkYears}
                    onChange={(e) => set({ linkYears: e.target.checked, b: { ...st.b, year: e.target.checked ? null : (b?.year ?? null) } })}
                    data-testid="link-years"
                  />
                  {t('linkYears')}
                </label>
                <label className="check">
                  <input type="checkbox" checked={st.linkCamera} onChange={(e) => set({ linkCamera: e.target.checked })} data-testid="link-camera" />
                  {t('linkCamera')}
                </label>
                <p className="small note" data-testid="scale-note">{sameScale ? t('sharedScale') : t('differentUnits')}</p>
                {!st.linkYears && <p className="small warn" role="status">{t('yearsUnlinked')}</p>}
              </>
            )}
            <fieldset className="mode">
              <legend className="small">{t('values')}</legend>
              <label className="check">
                <input type="radio" name="mode" checked={st.mode === 'value'} onChange={() => set({ mode: 'value' })} />
                {t('valueMode')}
              </label>
              <label className="check">
                <input type="radio" name="mode" checked={st.mode === 'change'} onChange={() => set({ mode: 'change', changeFrom: st.changeFrom ?? (a ? Math.max(a.firstYear, a.year - 10) : null) })} data-testid="mode-change" />
                {t('changeMode')}
              </label>
              {st.mode === 'change' && a && (
                <label className="inline">
                  {t('changeSince')}{' '}
                  <input type="number" min={a.firstYear} max={a.year - 1} value={a.changeFrom ?? ''} onChange={(e) => set({ changeFrom: Number(e.target.value) })} />
                </label>
              )}
              {st.mode === 'value' && (
                <label className="inline">
                  <select value={st.legendMode} onChange={(e) => set({ legendMode: e.target.value as 'fixed' | 'quantile' })} aria-label="Legend">
                    <option value="fixed">{t('legendFixed')}</option>
                    <option value="quantile">{t('legendQuantile')}</option>
                  </select>
                </label>
              )}
            </fieldset>
            <label className="inline">
              {t('region')}{' '}
              <select value={st.region ?? ''} onChange={(e) => set({ region: e.target.value || null })} data-testid="region">
                <option value="">{t('allRegions')}</option>
                {regions.map((r) => (
                  <option key={r} value={r}>
                    {r}
                  </option>
                ))}
              </select>
            </label>
            <div className="segmented" role="group" aria-label={`${t('map')} / ${t('table')}`}>
              <button type="button" aria-pressed={st.view === 'map'} onClick={() => set({ view: 'map' })}>
                {t('map')}
              </button>
              <button type="button" aria-pressed={st.view === 'table'} onClick={() => set({ view: 'table' })} data-testid="view-table">
                {t('table')}
              </button>
            </div>
            <label className="check">
              <input type="checkbox" checked={st.projection === 'globe'} onChange={(e) => set({ projection: e.target.checked ? 'globe' : 'mercator' })} />
              {t('projection')}
            </label>
            <details className="presets" open={!!preset}>
              <summary>{t('presets')}</summary>
              <ul>
                {PRESETS.map((p) => (
                  <li key={p.id}>
                    <button type="button" className="link-btn" disabled={!!p.unavailable} aria-describedby={p.unavailable ? `${p.id}-why` : undefined} onClick={() => set(applyPreset(release, p))} data-testid={`preset-${p.id}`}>
                      {p.title[lang]}
                    </button>
                    {p.unavailable && (
                      <span id={`${p.id}-why`} className="small muted">
                        {' '}
                        — {t('unavailable')}: {p.unavailable[lang]}
                      </span>
                    )}
                  </li>
                ))}
              </ul>
              {preset && (
                <div className="preset-note" data-testid="preset-note">
                  <p className="small">
                    <strong>{t('canReveal')}:</strong> {preset.can[lang]}
                  </p>
                  <p className="small">
                    <strong>{t('cannotReveal')}:</strong> {preset.cannot[lang]}
                  </p>
                </div>
              )}
            </details>
            <div className="row wrap actions">
              {a && (
                <button type="button" className="btn" onClick={() => downloadText(`agriclimate_${a.indicator.id}_${a.item}_${a.mode === 'change' ? `${a.changeFrom}-` : ''}${a.year}.csv`, viewToCsv(release, a, lang), 'text/csv')} data-testid="export-csv">
                  {t('exportCsv')}
                </button>
              )}
              {a && (
                <button type="button" className="btn" onClick={() => downloadText(`agriclimate_${a.indicator.id}_${a.item}_${a.year}.json`, viewToJson(release, a, lang), 'application/json')}>
                  {t('exportJson')}
                </button>
              )}
              <button
                type="button"
                className="btn"
                onClick={() => {
                  navigator.clipboard?.writeText(window.location.href).then(() => {
                    setCopied(true);
                    setTimeout(() => setCopied(false), 1500);
                  }, () => undefined);
                }}
              >
                {copied ? t('copied') : t('share')}
              </button>
              <button
                type="button"
                className="btn"
                onClick={() => {
                  set({ selected: null, region: null, mode: 'value', legendMode: 'fixed', compare: false, presetId: null, projection: 'mercator', a: { indicator: DEFAULTS.indicator, item: DEFAULTS.item, year: null } });
                  resetCamera();
                }}
              >
                {t('reset')}
              </button>
            </div>
          </div>
        </aside>

        <main className="maps" aria-label={t('map')}>
          {(!webgl || st.view === 'table') && a ? (
            <>
              {!webgl && <p className="warn" role="alert">{t('webglMissing')}</p>}
              <DataTable views={views} />
            </>
          ) : (
            views.map((v) => (
              <section key={v.side} className={`map-pane pane-${v.side}`} aria-label={title(v)}>
                <div className="map-title" data-testid={`map-title-${v.side}`}>
                  {title(v)}
                  <span className="coverage small">
                    {' '}
                    · {t('countriesWithData', { n: v.validCount, m: v.eligibleCount })}
                  </span>
                </div>
                {v.status === 'error' && <p className="warn" role="alert">{v.error}</p>}
                {v.yearOutOfRange && v.side === 'b' && (
                  <p className="warn small map-warn" role="status">
                    {loc(v.indicator.title)}: {v.firstYear}–{v.lastYear}. {t('noData')} {v.year}.
                  </p>
                )}
                <MapView
                  view={v}
                  label={title(v)}
                  selected={st.selected}
                  region={st.region}
                  projection={st.projection}
                  linkCamera={st.linkCamera}
                  focusRequest={focus}
                  onHover={setHover}
                  onSelect={onSelect}
                />
                <LegendBox view={v} title={loc(v.indicator.title)} />
              </section>
            ))
          )}
        </main>

        {st.panel && a && (
          <aside className="panel" aria-label={t(st.panel === 'sources' ? 'sources' : st.panel)} data-testid="side-panel">
            <div className="panel-tabs" role="tablist">
              {panelTabs.map((p) => (
                <button key={p.id} role="tab" type="button" aria-selected={st.panel === p.id} disabled={p.disabled} onClick={() => set({ panel: p.id })}>
                  {p.label}
                </button>
              ))}
              <button type="button" className="icon-btn" onClick={() => set({ panel: null })} aria-label={t('close_panel')}>
                ✕
              </button>
            </div>
            <div className="panel-body" role="tabpanel">
              <Suspense fallback={<p className="muted">{t('loading')}</p>}>
              {st.panel === 'country' && st.selected && <CountryPanel geoId={st.selected} views={views} />}
              {st.panel === 'country' && !st.selected && <p>{t('selectCountry')}</p>}
              {st.panel === 'ranking' && <RankingPanel view={a} />}
              {st.panel === 'relationship' && b && <RelationshipPanel a={a} b={b} />}
              {st.panel === 'sources' && <SourcesPanel views={views} />}
              </Suspense>
            </div>
          </aside>
        )}
      </div>

      <footer className="yearbar">
        {a && <YearControl view={a} side="a" />}
        {b && !st.linkYears && <YearControl view={b} side="b" />}
        {!st.panel && (
          <div className="quick">
            <button type="button" className="btn" onClick={() => set({ panel: 'ranking' })} data-testid="open-ranking">
              {t('ranking')}
            </button>
            {st.compare && (
              <button type="button" className="btn" onClick={() => set({ panel: 'relationship' })} data-testid="open-relationship">
                {t('relationship')}
              </button>
            )}
          </div>
        )}
      </footer>

      {hover && st.view === 'map' && <Tooltip hover={hover} views={views} />}
      {st.notice && (
        <div className="toast" role="status">
          {st.notice}
          <button type="button" className="icon-btn" onClick={() => set({ notice: null })} aria-label={t('close')}>
            ✕
          </button>
        </div>
      )}
    </div>
  );
}
