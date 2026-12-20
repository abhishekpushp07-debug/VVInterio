import json, uuid, httpx
API = "http://localhost:8001/api"
SID = "b4bd4de8c33a"  # 'sdet INSP5 r2' VV meeting (briefing fixture for SDET)
MB, LR = "9170d40b8e", "1df63b1f6c"


def _h():
    r = httpx.post(f"{API}/auth/login", json={"email": "consultant@vvinterio.test", "password": "VVstudio#2026"})
    assert r.status_code == 200
    return {"Authorization": "Bearer " + r.json()["token"]}


def _heart(h, **b):
    r = httpx.post(f"{API}/card1/{SID}/heart", json=b, headers=h, timeout=30)
    assert r.status_code == 200, r.text[:300]
    return r.json()


def _keys(h):
    r = httpx.get(f"{API}/card1/{SID}/selections", headers=h, timeout=30)
    assert r.status_code == 200
    return [(s["key"], s.get("room_id")) for s in r.json()["selections"]]


def _unheart(h, key):
    httpx.post(f"{API}/card1/{SID}/unheart", json={"key": key}, headers=h, timeout=30)


def test_pattern_and_product_replace_with_undo():
    h, u = _h(), uuid.uuid4().hex[:6]
    a, b = f"pattern:tscheck-insp5-a-{u}", f"pattern:tscheck-insp5-b-{u}"
    try:
        _heart(h, key=a, kind="pattern", title="tscheck A", rooms=[LR])
        r = _heart(h, key=b, kind="pattern", title="tscheck B", rooms=[LR])
        assert "tscheck A" in r["replaced"] and r["undo_id"]
        ks = _keys(h)
        assert (b, LR) in ks and (a, LR) not in ks
        u2 = httpx.post(f"{API}/card1/{SID}/undo", json={"undo_id": r["undo_id"]}, headers=h, timeout=30)
        assert u2.status_code == 200
        ks = _keys(h)
        assert (a, LR) in ks and (b, LR) not in ks
        p1, p2, p3 = (f"product:tscheck-insp5-p{i}-{u}" for i in (1, 2, 3))
        _heart(h, key=p1, kind="product", title="tscheck P1", rooms=[LR], category_name="tscheck Cat")
        r = _heart(h, key=p2, kind="product", title="tscheck P2", rooms=[LR], category_name="tscheck Cat")
        assert "tscheck P1" in r["replaced"]
        ks = _keys(h)
        assert (p2, LR) in ks and (p1, LR) not in ks
    finally:
        for k in (a, b, f"product:tscheck-insp5-p1-{u}", f"product:tscheck-insp5-p2-{u}", f"product:tscheck-insp5-p3-{u}"):
            _unheart(h, k)


def test_woa_heart_master_bedroom_in_hub_and_undo():
    h, u = _h(), uuid.uuid4().hex[:6]
    key = f"item:tscheck-insp5-{u}"
    try:
        r = _heart(h, key=key, kind="item", title=f"tscheck WoA {u}", rooms=[MB], category_name="Bed Frames", source="World of Aesthetics")
        assert (key, MB) in _keys(h)
        hub = httpx.get(f"{API}/card1/{SID}/hub", headers=h, timeout=30)
        assert hub.status_code == 200
        mb = next(x for x in hub.json()["spaces"] if x["id"] == MB)
        assert any(e["key"] == key and e["title"].lower() == f"tscheck woa {u}" for e in mb["extras"])
        un = httpx.post(f"{API}/card1/{SID}/unheart", json={"key": key}, headers=h, timeout=30)
        assert un.status_code == 200
        assert (key, MB) not in _keys(h)
        rr = httpx.post(f"{API}/card1/{SID}/undo", json={"undo_id": un.json()["undo_id"]}, headers=h, timeout=30)
        assert rr.status_code == 200 and (key, MB) in _keys(h)
    finally:
        _unheart(h, key)
