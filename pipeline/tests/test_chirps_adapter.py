"""CHIRPS adapter: rate-limit handling and resumable downloads (mock transport, no network)."""

import json

import httpx
import pytest

from pipeline.adapters import chirps
from pipeline.net import _retry_wait

TIFF = b"II*\x00" + b"\x00" * 64


def _index(names):
    return "".join(f'<a href="{n}">{n}</a>' for n in names).encode()


def test_retry_wait_honours_retry_after_and_rate_limits():
    req = httpx.Request("GET", "https://data.chc.ucsb.edu/x")
    e429 = httpx.HTTPStatusError("x", request=req, response=httpx.Response(429, headers={"Retry-After": "12"}))
    assert _retry_wait(e429, 1, 2.0) == 12
    e429b = httpx.HTTPStatusError("x", request=req, response=httpx.Response(429))
    assert _retry_wait(e429b, 2, 2.0) == 60
    e500 = httpx.HTTPStatusError("x", request=req, response=httpx.Response(500))
    assert _retry_wait(e500, 3, 2.0) == 8


def test_resume_adopts_complete_files_and_survives_429(tmp_path, monkeypatch):
    names = [f"chirps-v3.0.2020.{m:02d}.tif" for m in range(1, 13)]
    dest = chirps.raw_dir_for(tmp_path)
    dest.mkdir(parents=True)
    for n in names[:5]:                       # complete files left by an interrupted run
        (dest / n).write_bytes(TIFF)
    (dest / (names[5] + ".part")).write_bytes(b"partial")  # never adopted
    calls = {"n": 0}

    def handler(request):
        calls["n"] += 1
        if calls["n"] == 1:
            return httpx.Response(429, headers={"Retry-After": "1"})
        return httpx.Response(200, content=TIFF)

    real = httpx.Client
    monkeypatch.setattr("pipeline.net.httpx.Client",
                        lambda *a, **k: real(transport=httpx.MockTransport(handler), **{x: v for x, v in k.items() if x != "transport"}))
    monkeypatch.setattr("pipeline.net.time.sleep", lambda s: None)
    monkeypatch.setattr("pipeline.adapters.chirps.time.sleep", lambda s: None)
    res = chirps.fetch_chirps(raw_dir=tmp_path, year_from=2020, year_to=2020, index_bytes=_index(names))
    assert res["adopted"] == 5 and res["downloaded"] == 7
    meta = json.loads((dest / "source.json").read_text())
    assert meta["complete"] is True and len(meta["files"]) == 12
    assert sum(1 for v in meta["files"].values() if v.get("adopted_from_interrupted_run")) == 5
    again = chirps.fetch_chirps(raw_dir=tmp_path, year_from=2020, year_to=2020, index_bytes=_index(names))
    assert again["skipped"] == 12 and again["downloaded"] == 0


def test_missing_months_in_index_refused(tmp_path):
    with pytest.raises(chirps.SourceAccessError, match="missing"):
        chirps.fetch_chirps(raw_dir=tmp_path, year_from=2020, year_to=2020,
                            index_bytes=_index(["chirps-v3.0.2020.01.tif"]))
