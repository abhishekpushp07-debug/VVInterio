"""HJ5 Pinterest source: mocked Pinterest API only (0 real calls, 0 paid AI). Reads only, cache, board filter/mapping, 736 px floor,
dry-run counts, bring → take() per new pin, 'Show Pinterest jewels' hides from meetings. Exact-ID settings restored after."""
import asyncio
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from uitest_card1_fixture import db  # noqa: E402
from test_tscheck_hj5 import pic  # noqa: E402

BOARDS = [{"id": "b1", "name": "VV · Lamps", "pin_count": 3}, {"id": "b2", "name": "Home Jewels vases", "pin_count": 1}, {"id": "b3", "name": "Recipes", "pin_count": 9}]


def img(w, h):
    return {"1200x": {"url": f"https://i.pinimg.com/{w}x{h}.jpg", "width": w, "height": h}, "600x": {"url": "x", "width": 600, "height": 400}}


PINS = {"b1": [{"id": "uitestp1", "title": "Brass lamp", "media": {"images": img(1200, 1500)}}, {"id": "uitestp2", "title": "tiny", "media": {"images": img(600, 500)}},
               {"id": "uitestp3", "title": "no image", "media": {}}],
        "b2": [{"id": "uitestp4", "title": "Vase", "media": {"images": img(1200, 900)}}]}


LOOP = asyncio.new_event_loop()  # one loop for the module: Motor binds to the loop of its first call


def run(coro):
    return LOOP.run_until_complete(coro)


@pytest.fixture
def ps(monkeypatch):
    import pinterest_src as p
    calls = []

    async def fake_get(path, **params):
        calls.append((path, params))
        assert "bookmark" not in params or params["bookmark"] == "next"
        if path == "/boards":
            return {"items": BOARDS[:2], "bookmark": "next"} if "bookmark" not in params else {"items": BOARDS[2:], "bookmark": None}
        bid = path.split("/")[2]
        return {"items": PINS.get(bid, []), "bookmark": None}

    async def no_http(*a, **k):
        raise AssertionError("real Pinterest call")

    monkeypatch.setattr(p, "get", fake_get)
    monkeypatch.setattr(p, "provider_token", no_http)
    saved = db.settings.find_one({"id": "pinterest"}, {"_id": 0})
    db.pinterest_cache.delete_many({})
    yield p, calls
    db.pinterest_cache.delete_many({})
    if saved:
        db.settings.replace_one({"id": "pinterest"}, saved, upsert=True)
    else:
        db.settings.delete_one({"id": "pinterest"})


def test_boards_filter_pagination_cache_and_map(ps):
    p, calls = ps
    bs = run(p.boards())
    assert [b["name"] for b in bs] == ["VV · Lamps", "Home Jewels vases"] and bs[0]["category"] == "lamps"
    n = len(calls)
    run(p.boards())
    assert len(calls) == n  # cached: no second read
    db.settings.update_one({"id": "pinterest"}, {"$set": {"map.b2": "lamps"}}, upsert=True)
    assert run(p.boards())[1]["category"] == "lamps"


def test_row_credit_licence_and_floor(ps):
    import hj5
    p, _ = ps
    r = p.row_of(PINS["b1"][0], "lamps")
    assert r["credit"]["text"] == "Pinterest · https://www.pinterest.com/pin/uitestp1/" and r["licence"]["code"] == "pinterest_agreement" and r["width"] == 1200
    from pdf1_filters import phash
    ok = pic(1200, 900)
    assert hj5.gate({"source": "pinterest", "width": 1200, "height": 900}, pic(1000, 750), "lamp", set(), [], "s", phash(ok)) is None  # 750 ≥ 736 for Pinterest
    assert hj5.gate({"source": "pixabay", "width": 1200, "height": 900}, pic(1000, 750), "lamp", set(), [], "s", phash(ok)) == "small"
    assert hj5.gate({"source": "pinterest", "width": 900, "height": 700}, pic(900, 700), "lamp", set(), [], "s", phash(ok)) == "small"


def test_check_and_bring_use_take(ps, monkeypatch):
    import hj5
    p, _ = ps
    rep, todo = run(p._sorted(False))
    assert (rep["new"], rep["small"]) == (2, 1) and {t["source_id"] for t in todo} == {"uitestp1", "uitestp4"}
    seen = []

    async def take(row, key, name, run_id, sha, ph):
        seen.append(row["source_id"])
        return "ready"

    async def no_stop():
        return None
    monkeypatch.setattr(hj5, "take", take)
    monkeypatch.setattr(hj5, "stop_reason", no_stop)
    db.hj_runs.insert_one({"id": "uitest-pin-run", "kind": "hj5_pinterest"})
    try:
        run(p.bring_run("uitest-pin-run", todo))
        r = db.hj_runs.find_one({"id": "uitest-pin-run"}, {"_id": 0})
        assert sorted(seen) == ["uitestp1", "uitestp4"] and r["ready"] == 2 and r["state"] == "done"
    finally:
        db.hj_runs.delete_one({"id": "uitest-pin-run"})


def test_show_switch_hides_pinterest_from_meetings(ps):
    import hj3
    iid = "uitest-pin-jewel"
    db.hj_items.insert_one({"id": iid, "status": "approved", "source": "pinterest", "asset_id": "uitest-a", "category": "lamps", "uitest": True})
    try:
        for show, want in ((True, True), (False, False), (True, True)):
            db.settings.update_one({"id": "pinterest"}, {"$set": {"show": show}}, upsert=True)
            hj3._CACHE["at"] = 0
            run(hj3.approved())
            assert any(r["id"] == iid for r in hj3._CACHE["rows"]) is want
    finally:
        db.hj_items.delete_one({"id": iid})
        hj3._CACHE["at"] = 0


def test_session_ended_is_a_calm_error_cached_10_min(monkeypatch):
    import httpx
    import pinterest_src as p
    n = []

    class R:
        status_code, content, headers = 401, b"{}", {}

        def json(self):
            return {"code": 2, "message": "Session is no longer valid for this access token."}

    class C:
        def __init__(self, *a, **k):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

        async def get(self, *a, **k):
            n.append(1)
            return R()

    async def tok(cid, fresh=False):
        return "t"
    monkeypatch.setattr(p, "provider_token", tok)
    monkeypatch.setattr(httpx, "AsyncClient", C)
    monkeypatch.setattr(p, "conf", lambda: _conf())
    p._FAIL.clear()
    calls0 = db.settings.find_one({"id": "pinterest_calls"}, {"_id": 0})
    for _ in range(3):
        with pytest.raises(p.ConnectorError) as e:
            run(p.cached("rel3-probe", lambda: p.pages("/boards")))
        assert e.value.code == "reconnect"
    assert len(n) == 2  # token retried once, then the failure is remembered: no more Pinterest calls
    p._FAIL.clear()
    db.settings.replace_one({"id": "pinterest_calls"}, calls0, upsert=True) if calls0 else db.settings.delete_one({"id": "pinterest_calls"})


async def _conf():
    return {"connection_id": "uitest-conn"}


def test_never_writes_to_pinterest():
    src = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "pinterest_src.py")).read()
    assert "c.get(f\"{API}" in src and not any(w in src for w in ("c.post(f\"{API}", "c.patch(", "c.delete(", "c.put("))
