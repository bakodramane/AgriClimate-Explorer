import { ChunkCache, latestAtOrBefore, observation } from '../../src/data/loader';
import { useApp } from '../../src/state/store';
import { parse, serialise } from '../../src/state/url';
import { fakeChunk, fakeRelease } from './fixtures';

describe('URL state', () => {
  const release = fakeRelease();
  it('round-trips a comparison state', () => {
    const s = useApp.getState();
    const hash = serialise({ ...s, compare: true, linkYears: false, a: { indicator: 'crop_yield', item: 'maize', year: 2001 }, b: { indicator: 'temperature_change', item: 'total', year: 2010 }, selected: '854', lang: 'fr' });
    const { state, rejected } = parse(hash, release);
    expect(rejected).toEqual([]);
    expect(state.a).toEqual({ indicator: 'crop_yield', item: 'maize', year: 2001 });
    expect(state.b?.year).toBe(2010);
    expect(state.linkYears).toBe(false);
    expect(state.selected).toBe('854');
    expect(state.lang).toBe('fr');
  });
  it('rejects unknown or malicious parameters instead of trusting them', () => {
    const { state, rejected } = parse('#i=<script>&g=999&y=abc&r=Atlantis&from=x', release);
    expect(state.a).toBeUndefined();
    expect(state.selected).toBeUndefined();
    expect(rejected).toEqual(expect.arrayContaining(['i', 'g', 'r', 'from']));
    const r2 = parse('#i=crop_yield&c=maize&y=1800', release);
    expect(r2.state.a?.year).toBeNull();
    expect(r2.rejected).toContain('y');
  });
});

describe('chunk cache', () => {
  afterEach(() => vi.restoreAllMocks());
  it('de-duplicates requests and detects mixed releases', async () => {
    const release = fakeRelease();
    const fetchMock = vi.fn().mockResolvedValue({ ok: true, json: async () => fakeChunk() });
    vi.stubGlobal('fetch', fetchMock);
    const cache = new ChunkCache(release);
    const [a, b] = await Promise.all([cache.get('crop_yield', 'maize'), cache.get('crop_yield', 'maize')]);
    expect(a).toBe(b);
    expect(fetchMock).toHaveBeenCalledTimes(1);
    const other = new ChunkCache(release);
    fetchMock.mockResolvedValueOnce({ ok: true, json: async () => fakeChunk('faostat-20990101-ffffffff') });
    await expect(other.get('crop_yield', 'maize')).rejects.toThrow(/mixed release/);
  });
  it('supports cancellation of outdated requests', async () => {
    const release = fakeRelease();
    vi.stubGlobal('fetch', vi.fn().mockReturnValue(new Promise(() => undefined)));
    const cache = new ChunkCache(release);
    const ctl = new AbortController();
    const p = cache.get('crop_yield', 'maize', ctl.signal);
    ctl.abort();
    await expect(p).rejects.toThrow(/aborted/);
  });
  it('refuses unsafe identifiers', async () => {
    const cache = new ChunkCache(fakeRelease());
    await expect(cache.get('../secrets', 'x')).rejects.toThrow(/invalid/);
  });
  it('reads observations and latest available values without filling gaps', () => {
    const c = fakeChunk();
    expect(observation(c.series['854'], c, 2001)).toEqual({ value: null, status: '-', flag: '', year: 2001 });
    expect(latestAtOrBefore(c, '854', 2001)?.year).toBe(2000);
    expect(latestAtOrBefore(c, '854', 2002)?.value).toBe(1.5);
  });
});
