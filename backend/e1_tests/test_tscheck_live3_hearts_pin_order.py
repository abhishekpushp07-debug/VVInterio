"""LIVE3 iteration check: Pinterest switch lowers N and restores; heart shows once; free sources after Pinterest/Owner; no data loss."""
import httpx

B = "http://localhost:8001/api"
SID = "5de46e07c8b8"  # tscheck Meas fixture family
FREE = ("unsplash", "pixabay", "wikimedia")


def owner():
    t = httpx.post(f"{B}/auth/login", json={"email": "owner@vvinterio.test", "password": "VVstudio#2026"}, timeout=30).json()["token"]
    return httpx.Client(base_url=B, headers={"Authorization": f"Bearer {t}"}, timeout=90)


def is_free(x):
    return any(f in (x.get("credit") or "").lower() for f in FREE)


def test_order_free_sources_last_within_row():
    c = owner()
    d = c.get(f"/hj3/{SID}/store").json()
    by = {x["key"]: x for x in d["items"]}
    for a in d["aisles"]:
        tiers = [by[k]["tier"] for k in a["keys"]]
        assert tiers == sorted(tiers), a["key"]  # Pinterest / Owner (tier 0) before free sources
        for k in a["keys"]:
            cr = (by[k].get("credit") or "").lower()
            if "pinterest" in cr:
                assert by[k]["tier"] == 0, (k, cr)
            if is_free(by[k]) or " cc " in f" {cr} " or "cc0" in cr:
                assert by[k]["tier"] >= 1, (k, cr)


def test_pinterest_switch_lowers_and_restores_n():
    c = owner()
    orig = c.get("/hj5/pinterest").json()["show"]
    base = c.get(f"/hj3/{SID}/store").json()
    pin = sum("pinterest" in (x.get("credit") or "").lower() for x in base["items"])
    try:
        assert c.put("/hj5/pinterest/show", json={"show": False}).status_code == 200
        off = c.get(f"/hj3/{SID}/store").json()
        assert not any("pinterest" in (x.get("credit") or "").lower() for x in off["items"])
        assert len(off["items"]) == len(base["items"]) - pin if orig else True
        n_on = {a["key"]: len(a["keys"]) for a in base["aisles"]}
        for a in off["aisles"]:
            assert len(a["keys"]) <= n_on.get(a["key"], 10**6)
    finally:
        c.put("/hj5/pinterest/show", json={"show": orig})
    back = c.get(f"/hj3/{SID}/store").json()
    assert len(back["items"]) == len(base["items"])


def test_heart_once_then_removed_no_side_effects():
    c = owner()
    d = c.get(f"/hj3/{SID}/store").json()
    before = sorted(h if isinstance(h, str) else h.get("key") for h in (d.get("hearts") or []))
    a = d["aisles"][0]
    j = next(x for x in d["items"] if x["key"] == a["keys"][0])
    already = j["key"] in before
    if not already:
        r = c.post(f"/card1/{SID}/heart", json={"key": j["key"], "kind": "jewel", "title": j["title"], "asset_id": j["asset_id"], "img": j["large"], "source": "Home Jewels", "rooms": [d["rooms"][0]["id"]]})
        assert r.status_code == 200, r.text[:300]
        hs = [h if isinstance(h, str) else h.get("key") for h in r.json()["hearts"]]
        assert hs.count(j["key"]) == 1
        r = c.post(f"/card1/{SID}/unheart", json={"key": j["key"]})
        assert r.status_code == 200
    after = sorted(h if isinstance(h, str) else h.get("key") for h in (c.get(f"/hj3/{SID}/store").json().get("hearts") or []))
    assert after == before
