import { useMemo, useState } from 'react';
import { useData } from '../data/context';
import { useT } from '../i18n';
import { useApp } from '../state/store';
import type { SideView } from '../state/view';
import { compareNames, formatValue } from '../utils/format';
import { statusLabel } from './status';

type SortKey = 'name' | 'a' | 'b';

/** Accessible table alternative to the map(s): every mapped value, sortable, keyboard-operable. */
export function DataTable({ views }: { views: SideView[] }) {
  const { release } = useData();
  const { t, loc, lang } = useT();
  const set = useApp((s) => s.set);
  const [sort, setSort] = useState<{ key: SortKey; desc: boolean }>({ key: 'name', desc: false });
  const cmp = compareNames(lang);
  const rows = useMemo(() => {
    const ids = Array.from(views[0].values.keys());
    const r = ids.map((id) => ({ id, name: release.geoById.get(id)?.name ?? id, a: views[0].values.get(id), b: views[1]?.values.get(id) }));
    const val = (x: (typeof r)[number], k: 'a' | 'b') => x[k]?.value ?? null;
    r.sort((x, y) => {
      let d: number;
      if (sort.key === 'name') d = cmp(x.name, y.name);
      else {
        const vx = val(x, sort.key);
        const vy = val(y, sort.key);
        if (vx === null && vy === null) d = 0;
        else if (vx === null) return 1; // missing always last
        else if (vy === null) return -1;
        else d = vx - vy;
      }
      return sort.desc ? -d : d;
    });
    return r;
  }, [views, release, sort, cmp]);
  const header = (key: SortKey, label: string) => (
    <th scope="col" aria-sort={sort.key === key ? (sort.desc ? 'descending' : 'ascending') : 'none'}>
      <button type="button" className="th-btn" onClick={() => setSort((s) => ({ key, desc: s.key === key ? !s.desc : key !== 'name' }))}>
        {label}
        {sort.key === key ? (sort.desc ? ' ▼' : ' ▲') : ''}
      </button>
    </th>
  );
  const colLabel = (v: SideView) =>
    `${loc(v.indicator.title)}${v.indicator.item_dimension === 'crop' ? ` · ${loc(release.indicators.crops.find((c) => c.id === v.item)?.label)}` : ''} (${v.unit}, ${v.mode === 'change' ? `${v.changeFrom}–${v.year}` : v.year})`;
  return (
    <div className="table-wrap" data-testid="data-table">
      <table className="data-table">
        <caption>
          {t('dataTable')} — {rows.length} {t('countries').toLowerCase()}
        </caption>
        <thead>
          <tr>
            {header('name', t('country'))}
            {header('a', colLabel(views[0]))}
            <th scope="col">{t('flag')}</th>
            {views[1] && header('b', colLabel(views[1]))}
            {views[1] && <th scope="col">{t('flag')}</th>}
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.id}>
              <th scope="row">
                <button type="button" className="link-btn" onClick={() => set({ selected: r.id, panel: 'country' })}>
                  {r.name}
                </button>
              </th>
              <td className="num">{formatValue(r.a?.value, views[0].unit, lang, views[0].mode === 'change' ? 1 : views[0].indicator.precision)}</td>
              <td title={r.a ? statusLabel(r.a.status, t) : ''}>{r.a?.flag ?? ''}</td>
              {views[1] && <td className="num">{formatValue(r.b?.value, views[1].unit, lang, views[1].mode === 'change' ? 1 : views[1].indicator.precision)}</td>}
              {views[1] && <td title={r.b ? statusLabel(r.b.status, t) : ''}>{r.b?.flag ?? ''}</td>}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
