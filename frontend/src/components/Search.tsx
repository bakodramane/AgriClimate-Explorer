import { useEffect, useId, useMemo, useRef, useState } from 'react';
import { useData } from '../data/context';
import { useT } from '../i18n';
import { useApp } from '../state/store';
import { searchKey } from '../utils/format';

interface Result {
  kind: 'country' | 'indicator';
  id: string;
  label: string;
  sub: string;
}

/** Combobox searching countries (FAOSTAT names) and indicators. Opens with "/" or Ctrl/Cmd+K. */
export function Search({ onFocusCountry }: { onFocusCountry: (geoId: string) => void }) {
  const { release } = useData();
  const { t, loc } = useT();
  const set = useApp((s) => s.set);
  const setSide = useApp((s) => s.setSide);
  const [q, setQ] = useState('');
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(0);
  const input = useRef<HTMLInputElement>(null);
  const listId = useId();

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const tag = (e.target as HTMLElement | null)?.tagName;
      const typing = tag === 'INPUT' || tag === 'SELECT' || tag === 'TEXTAREA';
      if ((e.key === '/' && !typing) || ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k')) {
        e.preventDefault();
        input.current?.focus();
        setOpen(true);
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, []);

  const results = useMemo<Result[]>(() => {
    const k = searchKey(q.trim());
    if (!k) return [];
    const countries = release.geographies.geographies
      .filter((g) => g.kind !== 'aggregate' && searchKey(g.name).includes(k))
      .slice(0, 8)
      .map((g) => ({ kind: 'country' as const, id: g.geo_id, label: g.name, sub: g.kind === 'historical' ? t('historical') : (g.subregion ?? '') }));
    const inds = release.indicators.indicators
      .filter((i) => searchKey(`${i.title.en} ${i.title.fr}`).includes(k))
      .slice(0, 6)
      .map((i) => ({ kind: 'indicator' as const, id: i.id, label: loc(i.title), sub: i.unit }));
    return [...countries, ...inds];
  }, [q, release, t, loc]);

  const choose = (r: Result) => {
    if (r.kind === 'country') {
      set({ selected: r.id, panel: 'country' });
      onFocusCountry(r.id);
    } else {
      const ind = release.indicatorById.get(r.id)!;
      const item = ind.item_dimension === 'crop' ? (ind.items.maize ? 'maize' : Object.keys(ind.items)[0]) : 'total';
      setSide('a', { indicator: r.id, item, year: null });
      set({ theme: ind.theme });
    }
    setQ('');
    setOpen(false);
    input.current?.blur();
  };

  return (
    <div className="search" role="search">
      <label htmlFor={`${listId}-in`} className="visually-hidden">
        {t('search')}
      </label>
      <input
        id={`${listId}-in`}
        ref={input}
        type="search"
        placeholder={`${t('search')} (/)`}
        value={q}
        autoComplete="off"
        spellCheck={false}
        role="combobox"
        aria-expanded={open && results.length > 0}
        aria-controls={listId}
        aria-autocomplete="list"
        aria-activedescendant={open && results[active] ? `${listId}-${active}` : undefined}
        onChange={(e) => {
          setQ(e.target.value);
          setOpen(true);
          setActive(0);
        }}
        onBlur={() => setTimeout(() => setOpen(false), 150)}
        onKeyDown={(e) => {
          if (e.key === 'ArrowDown') {
            e.preventDefault();
            setActive((a) => Math.min(a + 1, results.length - 1));
          } else if (e.key === 'ArrowUp') {
            e.preventDefault();
            setActive((a) => Math.max(a - 1, 0));
          } else if (e.key === 'Enter' && results[active]) {
            e.preventDefault();
            choose(results[active]);
          } else if (e.key === 'Escape') {
            setOpen(false);
            setQ('');
          }
        }}
        data-testid="search-input"
      />
      {open && q && (
        <ul id={listId} role="listbox" className="search-results">
          {results.length === 0 && <li className="muted">{t('noResults')}</li>}
          {results.map((r, i) => (
            <li
              key={`${r.kind}-${r.id}`}
              id={`${listId}-${i}`}
              role="option"
              aria-selected={i === active}
              className={i === active ? 'active' : ''}
              onMouseDown={(e) => {
                e.preventDefault();
                choose(r);
              }}
            >
              <span className="kind">{r.kind === 'country' ? t('country') : t('indicator')}</span>
              <span>{r.label}</span>
              <span className="muted small">{r.sub}</span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
