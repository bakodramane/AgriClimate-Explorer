import { useEffect, useRef, useState } from 'react';
import * as maplibregl from 'maplibre-gl';
import type { Map as MlMap, MapLayerMouseEvent, MapMouseEvent, StyleSpecification } from 'maplibre-gl';
import 'maplibre-gl/dist/maplibre-gl.css';
// Bundle MapLibre's worker with Vite so it loads from our own origin (CSP: worker-src 'self' blob:).
import workerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?worker&url';

maplibregl.setWorkerUrl(workerUrl);
import { useData } from '../data/context';
import { colourFor, useDarkMode, type SideView } from '../state/view';
import { bounds } from './geometry';
import { cameraSync } from './sync';

export interface HoverInfo {
  side: 'a' | 'b';
  geoId: string | null;
  neName: string;
  x: number;
  y: number;
}

interface Props {
  view: SideView;
  label: string;
  selected: string | null;
  region: string | null;
  projection: 'mercator' | 'globe';
  linkCamera: boolean;
  focusRequest: { geoId: string; n: number } | null;
  onHover: (h: HoverInfo | null) => void;
  onSelect: (geoId: string | null) => void;
}

const SRC = 'countries';

function palette(dark: boolean) {
  return dark
    ? { ocean: '#0f1418', border: 'rgba(255,255,255,0.28)', nodata: '#2a2d31', hatch: '#4a4f55', sel: '#ffffff', hover: '#cfd8e3' }
    : { ocean: '#eef3f7', border: 'rgba(25,25,25,0.30)', nodata: '#f2f2f2', hatch: '#b9b9b9', sel: '#111111', hover: '#3a3a3a' };
}

function patternImage(kind: 'hatch' | 'dots', bg: string, ink: string) {
  const size = 8;
  const c = document.createElement('canvas');
  c.width = c.height = size;
  const ctx = c.getContext('2d')!;
  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, size, size);
  ctx.strokeStyle = ink;
  ctx.fillStyle = ink;
  if (kind === 'hatch') {
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(0, size);
    ctx.lineTo(size, 0);
    ctx.moveTo(-2, 2);
    ctx.lineTo(2, -2);
    ctx.moveTo(size - 2, size + 2);
    ctx.lineTo(size + 2, size - 2);
    ctx.stroke();
  } else {
    ctx.beginPath();
    ctx.arc(4, 4, 1.4, 0, Math.PI * 2);
    ctx.fill();
  }
  return ctx.getImageData(0, 0, size, size);
}

export function hasWebGL(): boolean {
  try {
    const c = document.createElement('canvas');
    return !!(c.getContext('webgl2') || c.getContext('webgl'));
  } catch {
    return false;
  }
}

export function MapView({ view, label, selected, region, projection, linkCamera, focusRequest, onHover, onSelect }: Props) {
  const { boundaries } = useData();
  const container = useRef<HTMLDivElement>(null);
  const mapRef = useRef<MlMap | null>(null);
  const [ready, setReady] = useState(false);
  const dark = useDarkMode();
  const hoverId = useRef<string | null>(null);
  const handlers = useRef({ onHover, onSelect, side: view.side });
  handlers.current = { onHover, onSelect, side: view.side };

  // Create the map once.
  useEffect(() => {
    if (!container.current || !boundaries) return;
    const p = palette(dark);
    const style: StyleSpecification = {
      version: 8,
      sources: { [SRC]: { type: 'geojson', data: boundaries, promoteId: 'bid' } },
      layers: [
        { id: 'ocean', type: 'background', paint: { 'background-color': p.ocean } },
        { id: 'base', type: 'fill', source: SRC, paint: { 'fill-color': p.nodata } },
      ],
    };
    const map = new maplibregl.Map({
      container: container.current,
      style,
      center: [12, 18],
      zoom: 1.1,
      minZoom: 0.4,
      maxZoom: 7,
      renderWorldCopies: false,
      dragRotate: false,
      pitchWithRotate: false,
      attributionControl: false,
      fadeDuration: 0,
    });
    map.touchZoomRotate.disableRotation();
    map.keyboard.enable();
    map.addControl(new maplibregl.NavigationControl({ showCompass: false }), 'top-right');
    map.addControl(new maplibregl.AttributionControl({ compact: true, customAttribution: 'Boundaries: Natural Earth (public domain) · Data: FAOSTAT, CC BY 4.0' }), 'bottom-right');
    map.on('load', () => {
      map.addImage('nodata-hatch', patternImage('hatch', p.nodata, p.hatch));
      map.addImage('suppressed-dots', patternImage('dots', p.nodata, p.hatch));
      map.addLayer({ id: 'nodata', type: 'fill', source: SRC, paint: { 'fill-pattern': 'nodata-hatch' } });
      map.addLayer({
        id: 'data',
        type: 'fill',
        source: SRC,
        paint: {
          'fill-color': ['coalesce', ['feature-state', 'color'], p.nodata],
          'fill-opacity': ['case', ['boolean', ['feature-state', 'has'], false], ['case', ['boolean', ['feature-state', 'dim'], false], 0.25, 1], 0],
        },
      });
      map.addLayer({
        id: 'suppressed',
        type: 'fill',
        source: SRC,
        paint: { 'fill-pattern': 'suppressed-dots', 'fill-opacity': ['case', ['boolean', ['feature-state', 'sup'], false], 1, 0] },
      });
      map.addLayer({ id: 'borders', type: 'line', source: SRC, paint: { 'line-color': p.border, 'line-width': 0.5 } });
      map.addLayer({
        id: 'highlight',
        type: 'line',
        source: SRC,
        paint: {
          'line-color': ['case', ['boolean', ['feature-state', 'selected'], false], p.sel, p.hover],
          'line-width': ['case', ['boolean', ['feature-state', 'selected'], false], 2.4, ['boolean', ['feature-state', 'hover'], false], 1.6, 0],
        },
      });
      // Start the attribution collapsed behind its (i) button so it never sits under the legend;
      // sources and licences are also shown in the Sources panel and in every export.
      container.current?.querySelector('.maplibregl-ctrl-attrib')?.classList.remove('maplibregl-compact-show');
      setReady(true);
    });
    const setHover = (id: string | null) => {
      if (hoverId.current === id) return;
      if (hoverId.current) map.setFeatureState({ source: SRC, id: hoverId.current }, { hover: false });
      hoverId.current = id;
      if (id) map.setFeatureState({ source: SRC, id }, { hover: true });
    };
    map.on('mousemove', 'base', (e: MapLayerMouseEvent) => {
      const f = e.features?.[0];
      const bid = f ? String(f.properties?.bid) : null;
      setHover(bid);
      map.getCanvas().style.cursor = bid ? 'pointer' : '';
      handlers.current.onHover(bid ? { side: handlers.current.side, geoId: /^\d{3}$/.test(bid) ? bid : null, neName: String(f?.properties?.ne_name ?? ''), x: e.originalEvent.clientX, y: e.originalEvent.clientY } : null);
    });
    map.on('mouseleave', 'base', () => {
      setHover(null);
      map.getCanvas().style.cursor = '';
      handlers.current.onHover(null);
    });
    map.on('click', (e: MapMouseEvent) => {
      const f = map.getLayer('base') ? map.queryRenderedFeatures(e.point, { layers: ['base'] })[0] : undefined;
      const bid = f ? String(f.properties?.bid) : null;
      handlers.current.onSelect(bid && /^\d{3}$/.test(bid) ? bid : null);
    });
    map.getCanvas().setAttribute('aria-label', label);
    const unregister = cameraSync.register(map);
    mapRef.current = map;
    // Read-only test hook used by the Playwright suite to check camera synchronisation.
    const w = window as unknown as { __acxMaps?: Record<string, MlMap> };
    w.__acxMaps = { ...(w.__acxMaps ?? {}), [handlers.current.side]: map };
    const ro = new ResizeObserver(() => map.resize());
    ro.observe(container.current);
    return () => {
      ro.disconnect();
      unregister();
      const w2 = window as unknown as { __acxMaps?: Record<string, MlMap> };
      if (w2.__acxMaps?.[handlers.current.side] === map) delete w2.__acxMaps[handlers.current.side];
      map.remove();
      mapRef.current = null;
    };
    // The map is created once per mount; theme changes are applied below.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [boundaries]);

  useEffect(() => {
    mapRef.current?.getCanvas().setAttribute('aria-label', label);
  }, [label]);

  // Theme colours
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !ready) return;
    const p = palette(dark);
    map.setPaintProperty('ocean', 'background-color', p.ocean);
    map.setPaintProperty('base', 'fill-color', p.nodata);
    map.setPaintProperty('borders', 'line-color', p.border);
    map.setPaintProperty('highlight', 'line-color', ['case', ['boolean', ['feature-state', 'selected'], false], p.sel, p.hover]);
    map.updateImage('nodata-hatch', patternImage('hatch', p.nodata, p.hatch));
    map.updateImage('suppressed-dots', patternImage('dots', p.nodata, p.hatch));
  }, [dark, ready]);

  // Values → feature state
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !ready || !boundaries) return;
    for (const f of boundaries.features) {
      const bid = f.properties.bid;
      const cv = view.values.get(bid);
      const color = cv ? colourFor(cv.value, view.legend) : null;
      const dim = !!region && f.properties.region !== region;
      map.setFeatureState({ source: SRC, id: bid }, { color, has: color !== null, sup: cv?.status === 'S', dim });
    }
  }, [view.values, view.legend, ready, boundaries, region]);

  // Selection highlight (shared between linked maps)
  const prevSel = useRef<string | null>(null);
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !ready) return;
    if (prevSel.current) map.setFeatureState({ source: SRC, id: prevSel.current }, { selected: false });
    if (selected) map.setFeatureState({ source: SRC, id: selected }, { selected: true });
    prevSel.current = selected;
  }, [selected, ready]);

  useEffect(() => {
    cameraSync.linked = linkCamera;
    if (linkCamera && mapRef.current && view.side === 'a') cameraSync.alignTo(mapRef.current);
  }, [linkCamera, view.side]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || !ready) return;
    try {
      map.setProjection({ type: projection });
    } catch {
      /* projection unsupported: stay on mercator */
    }
  }, [projection, ready]);

  // Fly to a country on request (search / table / profile), only from the leading map.
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !focusRequest || !boundaries || view.side !== 'a') return;
    const f = boundaries.features.find((x) => x.properties.bid === focusRequest.geoId);
    const b = f ? bounds(f.geometry) : null;
    if (!b) return;
    const reduce = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
    map.fitBounds(b, { padding: 60, maxZoom: 5, duration: reduce ? 0 : 900 });
  }, [focusRequest, boundaries, view.side]);

  return <div ref={container} className="map-canvas" data-testid={`map-${view.side}`} />;
}

export function resetCamera() {
  const map = cameraSync.first();
  map?.jumpTo({ center: [12, 18], zoom: 1.1 });
}
