"""CARD1 — cards, heart sheet saves, rules + Undo, legacy hearts read-only, isolation, TV ♥, book/share unchanged. Builds 'tscheck CARD1' via the uitest fixture."""
import os
import sys
import time
import uuid

import httpx
import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from conftest import BASE, client_for  # noqa: E402
from uitest_card1_fixture import db, drop, make  # noqa: E402
from scripts.card1_hearts_guard import snap  # noqa: E402

NAME = "tscheck CARD1"
SHARE = "iUFCyTjSnL9tFYaOJQ6uLMTIKDFyiPBk"
TEXTS = []


@pytest.fixture(scope="module")
def fx():
    drop(NAME)
    before = {"hearts": snap(), "share": httpx.get(f"{BASE}/public/share/{SHARE}", timeout=30).json()}
    d = make(NAME)
    o = client_for("owner@vvinterio.test")
    a = d["families"]["A"]["session"]
    rooms = o.get(f"/card1/{a}/cards/rooms").json()
    yield {"o": o, "d": d, "a": a, "b": d["families"]["B"]["session"], "rooms": rooms, "before": before, "seeded": snap()}
    drop(NAME)


def get(fx, path, sid=None):
    r = fx["o"].get(f"/card1/{sid or fx['a']}{path}")
    assert r.status_code == 200, r.text
    TEXTS.append(r.text)
    return r.json()


def heart(fx, c, rooms=None, whole=False, sid=None, code=200):
    r = fx["o"].post(f"/card1/{sid or fx['a']}/heart", json={"key": c["key"], "kind": c["kind"], "title": c["title"], "asset_id": c.get("asset_id"),
                                                             "category_id": c.get("category_id"), "allow_several": bool(c.get("allow_several")), "rooms": rooms or [], "whole": whole})
    assert r.status_code == code, r.text
    TEXTS.append(r.text)
    return r.json()


def cards(fx, kind, cat=None):
    return [c for c in fx["rooms"]["cards"] if c["kind"] == kind and (cat is None or c.get("category") == cat)]


def test_every_tab_is_image_cards_without_prices(fx):
    for tab in ("designs", "inspiration", "vibe", "rooms", "colours"):
        d = get(fx, f"/cards/{tab}")
        assert d["tab"] == tab and isinstance(d["cards"], list)
        for c in d["cards"]:
            assert c["key"] and c["kind"] and ("img" in c) and "price" not in str(c).lower()
    lr, dn = [s["id"] for s in fx["rooms"]["spaces"]]
    assert fx["rooms"]["room"] == lr and len(cards(fx, "pattern")) == 3 and len(cards(fx, "product")) == 6
    sofa = next(c for c in cards(fx, "product", "Sofa") if c["details"].get("material"))
    assert sofa["details"]["size"].endswith("2.10 × 0.90 × 0.80 m") and "′" in sofa["details"]["size"] and sofa["details"]["material"] == "Linen"
    assert not next(c for c in cards(fx, "pattern") if not c["details"].get("notes"))["details"].get("material")  # only fields that exist


def test_default_chip_until_space_has_a_selection(fx):
    assert sum(c["show_default"] for c in cards(fx, "pattern")) == 1


def test_two_rooms_chip_and_unheart(fx):
    lr, dn = [s["id"] for s in fx["rooms"]["spaces"]]
    board = cards(fx, "pattern")[2]
    r = heart(fx, board, [lr, dn])
    assert r["hearts"][board["key"]]["chip"] == "Living room +1" and len([s for s in r["selections"] if s["key"] == board["key"]]) == 2
    d = get(fx, "/cards/rooms")
    assert not any(c["show_default"] for c in d["cards"] if c["kind"] == "pattern")  # Living room now has a selection
    other = cards(fx, "product", "Cushions")[0]
    heart(fx, other, [lr])
    u = fx["o"].post(f"/card1/{fx['a']}/unheart", json={"key": board["key"]}).json()
    assert board["key"] not in u["hearts"] and other["key"] in u["hearts"]
    fx["o"].post(f"/card1/{fx['a']}/unheart", json={"key": other["key"]})


def test_whole_home_only_for_designs_boards_vibes_colours(fx):
    v = get(fx, "/cards/vibe")["cards"][0]
    r = heart(fx, v, whole=True)
    assert r["hearts"][v["key"]]["chip"] == "Whole home" and [s["room_id"] for s in r["selections"] if s["key"] == v["key"]] == [None]
    heart(fx, cards(fx, "pattern")[0], whole=True, code=400)
    heart(fx, cards(fx, "pattern")[0], ["not-a-room"], code=400)
    fx["o"].post(f"/card1/{fx['a']}/unheart", json={"key": v["key"]})


def test_one_pattern_per_space_with_undo(fx):
    lr = fx["rooms"]["spaces"][0]["id"]
    p1, p2 = cards(fx, "pattern")[:2]
    heart(fx, p1, [lr])
    before = sorted((s["id"], s["key"]) for s in get(fx, "/selections")["selections"] if not s.get("legacy"))
    r = heart(fx, p2, [lr])
    assert r["replaced"] and p1["key"] not in r["hearts"] and p2["key"] in r["hearts"]
    u = fx["o"].post(f"/card1/{fx['a']}/undo", json={"undo_id": r["undo_id"]}).json()
    assert sorted((s["id"], s["key"]) for s in u["selections"] if not s.get("legacy")) == before  # exact previous selection
    fx["o"].post(f"/card1/{fx['a']}/unheart", json={"key": p1["key"]})


def test_product_rules_normal_vs_allow_several(fx):
    lr = fx["rooms"]["spaces"][0]["id"]
    s1, s2 = cards(fx, "product", "Sofa")[:2]
    c1, c2 = cards(fx, "product", "Cushions")[:2]
    heart(fx, s1, [lr])
    r = heart(fx, s2, [lr])
    assert r["replaced"] and s1["key"] not in r["hearts"] and s2["key"] in r["hearts"]
    heart(fx, c1, [lr])
    r = heart(fx, c2, [lr])
    assert not r["replaced"] and c1["key"] in r["hearts"] and c2["key"] in r["hearts"]
    for c in (s2, c1, c2):
        fx["o"].post(f"/card1/{fx['a']}/unheart", json={"key": c["key"]})


def test_undo_expires(fx):
    lr = fx["rooms"]["spaces"][0]["id"]
    r = heart(fx, cards(fx, "pattern")[0], [lr])
    db.card1_undo.update_one({"id": r["undo_id"]}, {"$set": {"expires_at": "2000-01-01T00:00:00+00:00"}})
    assert fx["o"].post(f"/card1/{fx['a']}/undo", json={"undo_id": r["undo_id"]}).status_code == 409


def test_family_isolation(fx):
    a = get(fx, "/selections")
    assert a["selections"]
    b = get(fx, "/selections", fx["b"])
    assert b["selections"] == [] and not set(a["hearts"]) & set(b["hearts"])
    assert not any(c["hearted"] for c in get(fx, "/cards/rooms", fx["b"])["cards"])


def test_tv_shows_heart_within_2s(fx):
    o, sid = fx["o"], fx["a"]
    lr = fx["rooms"]["spaces"][0]["id"]
    c = cards(fx, "pattern")[0]
    tok = uuid.uuid4().hex
    db.tv_links.insert_one({"id": uuid.uuid4().hex[:12], "session_id": sid, "code": None, "token": tok, "revoked": False, "expires_at": "2999-01-01T00:00:00+00:00", "created_at": "2026-12-01T00:00:00+00:00"})
    o.patch(f"/present/{sid}", json={"chapter": "indesign", "viewer": {"asset_id": c["asset_id"], "caption": c["title"], "key": c["key"]}})
    heart(fx, c, [lr])
    t0 = time.perf_counter()
    v = httpx.get(f"{BASE}/public/tv/state?token={tok}", timeout=30).json()["viewer"]
    assert v["hearted"] and v["chip"] == "Living room" and time.perf_counter() - t0 < 2 and "key" not in v
    o.post(f"/card1/{sid}/unheart", json={"key": c["key"]})
    assert not httpx.get(f"{BASE}/public/tv/state?token={tok}", timeout=30).json()["viewer"]["hearted"]


def test_earlier_hearts_read_as_selections_originals_untouched(fx):
    sid = fx["d"]["families"]["BOOK1"]["session"]
    sel = get(fx, "/selections", sid)
    legacy = [s for s in sel["selections"] if s.get("legacy")]
    bk = fx["d"]["families"]["BOOK1"]["family"]
    orig = sum(v["count"] for k, v in fx["seeded"].items() if k.startswith(f"{bk}:"))
    assert all(fx["seeded"][k]["sha"] == v["sha"] for k, v in snap().items() if k.startswith(f"{bk}:")), "BOOK1 hearts only read"
    assert len(legacy) == orig == 6 and all(sel["hearts"][s["key"]]["chip"] == "Whole home" for s in legacy)
    now = snap()
    for k, v in fx["before"]["hearts"].items():  # Q-1838: every family's original hearts unchanged
        if not v["name"].lower().startswith(("tscheck", "uitest")):
            assert now.get(k, {}).get("sha") == v["sha"], k
    norm = lambda d: {**d, "error": {k: v for k, v in d["error"].items() if k != "reference"}} if "error" in d else d  # noqa: E731 — TST1: error references are per request
    assert norm(httpx.get(f"{BASE}/public/share/{SHARE}", timeout=30).json()) == norm(fx["before"]["share"])


def test_no_price_anywhere_and_roles(fx):
    assert all("price" not in t.lower() and "₹" not in t for t in TEXTS)
    assert httpx.get(f"{BASE}/card1/{fx['a']}/selections", timeout=30).status_code == 401
