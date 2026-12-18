"""PRE3 — Inspiration Pattern → Specific: chips in model order, one pattern per space + Undo, product rows (100 / allow several), progress,
archived items not offered (earlier heart → "No longer available"), non-VV fallback, isolation, no prices. Builds 'tscheck PRE3'."""
import os
import sys
import time

import httpx
import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import BASE, client_for  # noqa: E402
from uitest_pre3_fixture import SPACES, drop, make  # noqa: E402

NAME = "tscheck PRE3"


@pytest.fixture(scope="module")
def fx():
    drop(NAME)
    d = make(NAME)
    yield {"o": client_for("owner@vvinterio.test"), **d}
    drop(NAME)


def inspo(fx, who="A", space=None):
    r = fx["o"].get(f"/card1/{fx[who]['session']}/inspo", params={"space": space} if space else None)
    assert r.status_code == 200, r.text
    assert "price" not in r.text.lower() and "₹" not in r.text
    return r.json()


def heart(fx, c, room, who="A"):
    r = fx["o"].post(f"/card1/{fx[who]['session']}/heart", json={"key": c["key"], "kind": c["kind"], "title": c["title"], "asset_id": c.get("asset_id"),
                                                                 "category_id": c.get("category_id"), "allow_several": bool(c.get("allow_several")), "rooms": [room]})
    assert r.status_code == 200, r.text
    return r.json()


def test_chips_model_order_patterns_default_and_fallback(fx):
    d = inspo(fx)
    assert d["vv"] and [c["name"] for c in d["spaces"]] == SPACES
    assert all(c["patterns"] == 3 and c["default_pattern"] and c["pattern"] is None for c in d["spaces"])
    assert sum(c["show_default"] for c in d["space"]["patterns"]) == 1
    assert [c["name"] for c in inspo(fx, "B")["spaces"]] == ["Living room", "Bedroom"]  # flat B: its own model
    assert inspo(fx, "older_non_vv")["vv"] is False  # older non-VV family → existing Inspiration chapter


def test_one_pattern_per_space_progress_and_undo(fx):
    d = inspo(fx, space=None)
    sp = d["space"]["id"]
    p1, p2 = d["space"]["patterns"][:2]
    heart(fx, p1, sp)
    r = heart(fx, p2, sp)
    assert r["replaced"] and p1["key"] not in r["hearts"]
    after = inspo(fx)
    assert after["spaces"][0]["pattern"] == p2["key"] and not any(c["show_default"] for c in after["space"]["patterns"])
    u = fx["o"].post(f"/card1/{fx['A']['session']}/undo", json={"undo_id": r["undo_id"]}).json()
    assert p1["key"] in u["hearts"] and p2["key"] not in u["hearts"]
    other = inspo(fx, space=d["spaces"][1]["id"])
    assert other["space"]["name"] == SPACES[1] and other["spaces"][1]["pattern"] is None


def test_specific_rows_rules_and_progress(fx):
    d = inspo(fx)
    sp = d["space"]["id"]
    rows = {r["name"]: r for r in d["space"]["categories"]}
    assert len(rows["Tiles"]["cards"]) == 100 and rows["Cushions"]["allow_several"] and len(rows["Sofa"]["cards"]) == 2  # archived sofa not offered
    t0 = time.perf_counter()
    inspo(fx, space=sp)
    assert time.perf_counter() - t0 < 1.5
    t1, t2 = rows["Tiles"]["cards"][:2]
    c1, c2 = rows["Cushions"]["cards"][:2]
    heart(fx, t1, sp)
    assert heart(fx, t2, sp)["replaced"]
    heart(fx, c1, sp)
    r = heart(fx, c2, sp)
    assert not r["replaced"] and c1["key"] in r["hearts"] and c2["key"] in r["hearts"]
    assert inspo(fx)["spaces"][0]["chosen"] == 2  # Tiles + Cushions of 3 categories (archived sofa heart does not count)


def test_archived_heart_kept_as_no_longer_available(fx):
    h = inspo(fx)["hearts"]
    gone = [v for v in h.values() if v.get("unavailable")]
    assert len(gone) == 1 and gone[0]["chip"] == "No longer available"
    sel = fx["o"].get(f"/card1/{fx['A']['session']}/selections").json()["selections"]
    assert any(s.get("unavailable") for s in sel) and all("family_id" not in s for s in sel)


def test_isolation_and_roles(fx):
    b = inspo(fx, "B")
    assert b["hearts"] == {}
    assert httpx.get(f"{BASE}/card1/{fx['A']['session']}/inspo", timeout=30).status_code == 401


def test_r1_tv_follows_tab_and_space_and_reopen_restores(fx):
    o, sa = fx["o"], fx["A"]["session"]
    d = inspo(fx)
    sp = d["spaces"][1]
    tok = httpx.post(f"{BASE}/public/tv/claim", json={"code": o.post(f"/present/{sa}/tv").json()["code"]}).json()["token"]
    t0 = time.time()
    assert o.patch(f"/present/{sa}", json={"chapter": "inspiration", "sub": "pattern", "focus": {"p3_space": sp["id"]}}).status_code == 200
    tv = httpx.get(f"{BASE}/public/tv/state", params={"token": tok}).json()
    assert time.time() - t0 < 2 and tv["p3"]["tab"] == "Pattern" and tv["p3"]["space"] == sp["name"] and len(tv["p3"]["cards"]) == 3
    assert "staff" not in str(tv["p3"]).lower() and "price" not in str(tv["p3"]).lower()
    img = httpx.get(f"{BASE}/public/tv/media/{tv['p3']['cards'][0]['asset_id']}/card", params={"token": tok})
    assert img.status_code == 200
    o.patch(f"/present/{sa}", json={"sub": "specific", "focus": {"p3_space": d["spaces"][0]["id"]}})
    tv = httpx.get(f"{BASE}/public/tv/state", params={"token": tok}).json()
    assert tv["p3"]["tab"] == "Specific" and tv["p3"]["space"] == "Living room" and len(tv["p3"]["cards"]) > 12
    s = o.get(f"/present/{sa}").json()
    assert s["sub"] == "specific" and s["focus"]["p3_space"] == d["spaces"][0]["id"]  # reopening resumes tab + space
    o.patch(f"/present/{sa}", json={"sub": "woa"})
    assert httpx.get(f"{BASE}/public/tv/state", params={"token": tok}).json()["p3"]["tab"] == "World of Aesthetics"  # PRE4 supersedes: WoA mirrors too
    o.post(f"/present/{sa}/tv/end")


def test_r3_product_heart_keeps_pattern_default_and_r4_no_details(fx):
    d = inspo(fx)
    liv = d["spaces"][0]["id"]
    sofa = next(r for r in d["space"]["categories"] if r["name"] == "Sofa")
    cush = next(r for r in d["space"]["categories"] if r["name"] == "Cushions")
    heart(fx, cush["cards"][1], liv)
    d = inspo(fx)
    if not any(c["key"] in d["hearts"] for c in d["space"]["patterns"]):
        assert any(c["show_default"] for c in d["space"]["patterns"])  # a hearted product never hides the default pattern
    sofa2 = next(r for r in d["space"]["categories"] if r["name"] == "Sofa")
    if not any(c["key"] in d["hearts"] and not d["hearts"][c["key"]].get("unavailable") for c in sofa2["cards"]):
        assert any(c["show_default"] for c in sofa2["cards"])  # nor another category's default
    assert d["spaces"][0]["chosen"] >= 1
    bare = [c for c in sofa["cards"] if not any(c["details"].get(k) for k in ("name", "size", "material", "finish", "notes"))]
    assert bare, "fixture must include a no-details item"
    fx["o"].post(f"/card1/{fx['A']['session']}/unheart", json={"key": cush["cards"][1]["key"]})


def test_r6_vv_flat_has_no_flat_type(fx):
    f = fx["o"].get(f"/families/{fx['A']['family']}").json()
    assert not f["flats"][0].get("flat_type")  # Present shows picks inline for Choose items / Summary instead of calling these
