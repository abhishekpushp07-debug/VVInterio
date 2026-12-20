"""HRT1 Heart: completeness (one heart of each kind), counts, isolation, remove / move with Undo, Replace prompt, older families read-only, TV, labels."""
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import client_for  # noqa: E402
from uitest_card1_fixture import db  # noqa: E402
from uitest_hrt1_fixture import drop, make  # noqa: E402

NAME = "tscheck HRT1"
KINDS = {"design", "board", "vibe", "palette", "gallery_vibe", "pattern", "product", "picture", "poster", "specific", "starter", "item"}


@pytest.fixture(scope="module")
def fx():
    d = make(NAME)
    yield {"o": client_for("owner@vvinterio.test"), "d": d}
    drop(NAME)


def items(h):
    out = []
    for sp in h["rooms"]:
        out += sp["looks"] + ([sp["pattern"]] if sp["pattern"] else []) + sp["patterns"] + [i for c in sp["categories"] for i in c["items"]] + sp["products"] + sp["picks"]
    return out + h["whole"]["items"]


def heart(fx, who="vv_a"):
    return fx["o"].get(f"/hrt1/{fx['d'][who]['session']}/heart").json()


def test_every_kind_once_rooms_in_order_whole_last(fx):
    h = heart(fx)
    picked = [i for i in items(h) if i["state"] == "picked"]
    assert {i["kind"] for i in picked} == KINDS
    assert len(picked) == fx["d"]["vv_a"]["hearts"] == h["n"], "nothing hearted is missing from Heart"
    assert [r["name"] for r in h["rooms"]] == ["Living room", "Dining"]
    assert {i["title"] for i in h["whole"]["items"]} == {"Calm Teak design", "Your home balcony light"}
    woa = [i for i in picked if i["title"] in ("Art Deco Curved Velvet Sofa", "Velvet lounge board")]
    assert len(woa) == 2
    s = json.dumps(h)
    assert "₹" not in s and "price" not in s.lower()


def test_counts_and_default_not_chosen(fx):
    h = heart(fx)
    assert sum(r["n"] for r in h["rooms"]) + h["whole"]["n"] == h["n"]
    assert h["to_choose"] == sum(r["to_choose"] for r in h["rooms"])
    states = {i["state"] for r in h["rooms"] for i in ([r["pattern"]] + [x for c in r["categories"] for x in c["items"]])}
    assert "default" in states  # Dining pattern / Cushions default


def test_to_choose_matches_confirm_sheet(fx):
    """A VV copy with no Dining patterns and no Cushions products: Heart and the Confirm sheet agree (1 — Cushions; a room that
    offers no patterns has nothing to choose). One rule: pre5.missing_in."""
    o, sid = fx["o"], fx["d"]["vv_a"]["session"]
    site = fx["d"]["vv_a"]["project"]
    cush = db.vv_categories.distinct("id", {"site_id": site, "name": "Cushions"})
    q = {"site_id": site, "archived_at": None, "$or": [{"kind": "pattern", "space_key": "dining"}, {"kind": "product", "cat_id": {"$in": cush}}]}
    ids = [x["id"] for x in db.vv_items.find(q, {"id": 1})]
    assert ids
    db.vv_items.update_many({"id": {"$in": ids}}, {"$set": {"archived_at": "2026-12-20T00:00:00+00:00"}})
    try:
        hub, h = o.get(f"/card1/{sid}/hub").json(), heart(fx)
        assert hub["n_missing"] == h["to_choose"] == 1, (hub["n_missing"], h["to_choose"])
        assert [m["category"] for m in hub["missing"]] == ["Cushions"]
        din = next(r for r in h["rooms"] if r["name"] == "Dining")
        assert din["pattern"] is None and din["to_choose"] == 0
    finally:
        db.vv_items.update_many({"id": {"$in": ids}}, {"$set": {"archived_at": None}})
    hub, h = o.get(f"/card1/{sid}/hub").json(), heart(fx)
    assert hub["n_missing"] == h["to_choose"] == 0


def test_isolation_two_families_same_project(fx):
    a, b = heart(fx), heart(fx, "vv_b")
    ta, tb = {i["title"] for i in items(a)}, {i["title"] for i in items(b)}
    assert "Only family B's picture" in tb and "Only family B's picture" not in ta
    assert "Calm Teak design" not in tb


def test_remove_then_undo_exact(fx):
    o, sid = fx["o"], fx["d"]["vv_a"]["session"]
    before = sorted((r["id"], r["room_id"]) for r in db.card1_selections.find({"session_id": sid}, {"_id": 0}))
    it = next(i for i in items(heart(fx)) if i.get("title") == "Brass lamp corner")
    r = o.post(f"/hrt1/{sid}/remove", json={"id": it["id"]})
    assert r.status_code == 200 and "Brass lamp corner" not in {i["title"] for i in items(r.json())}
    other = db.card1_selections.find_one({"session_id": sid, "kind": "poster"}, {"_id": 0})
    db.card1_selections.insert_one({**other, "id": "hrt1tdmean01", "key": "poster:hrt1-meanwhile", "title": "Saved meanwhile"})  # from another device
    assert o.post(f"/hrt1/{sid}/undo", json={"undo_id": r.json()["undo_id"]}).status_code == 200
    assert db.card1_selections.find_one({"id": "hrt1tdmean01"}), "Undo touches only the rows it changed"
    db.card1_selections.delete_one({"id": "hrt1tdmean01"})
    assert sorted((r["id"], r["room_id"]) for r in db.card1_selections.find({"session_id": sid}, {"_id": 0})) == before


def test_move_board_then_undo(fx):
    o, sid, rooms = fx["o"], fx["d"]["vv_a"]["session"], fx["d"]["vv_a"]["rooms"]
    it = next(i for i in items(heart(fx)) if i.get("title") == "Velvet lounge board")
    r = o.post(f"/hrt1/{sid}/move", json={"id": it["id"], "room_id": rooms["Living room"]})
    assert r.status_code == 200, r.text
    liv = next(x for x in r.json()["rooms"] if x["name"] == "Living room")
    assert "Velvet lounge board" in {i["title"] for i in liv["looks"] + liv["picks"]}
    o.post(f"/hrt1/{sid}/undo", json={"undo_id": r.json()["undo_id"]})
    din = next(x for x in heart(fx)["rooms"] if x["name"] == "Dining")
    assert "Velvet lounge board" in {i["title"] for i in din["looks"] + din["picks"]}


def test_move_pattern_asks_replace(fx):
    o, sid, rooms = fx["o"], fx["d"]["vv_a"]["session"], fx["d"]["vv_a"]["rooms"]
    a = db.card1_selections.find_one({"session_id": sid, "kind": "pattern"}, {"_id": 0})
    db.card1_selections.insert_one({**a, "id": "hrt1tdpat01", "key": "pattern:hrt1-dining", "title": "Dining pattern", "room_id": rooms["Dining"], "room": "Dining"})
    r = o.post(f"/hrt1/{sid}/move", json={"id": a["id"], "room_id": rooms["Dining"]})
    assert r.status_code == 409 and r.json()["error"]["message"] == "Replace Dining pattern in Dining?"
    assert db.card1_selections.find_one({"id": a["id"]})["room_id"] == rooms["Living room"], "Cancel keeps both rooms"
    r = o.post(f"/hrt1/{sid}/move", json={"id": a["id"], "room_id": rooms["Dining"], "replace": True})
    assert r.status_code == 200 and not db.card1_selections.find_one({"id": "hrt1tdpat01"})
    o.post(f"/hrt1/{sid}/undo", json={"undo_id": r.json()["undo_id"]})
    assert db.card1_selections.find_one({"id": "hrt1tdpat01"}) and db.card1_selections.find_one({"id": a["id"]})["room_id"] == rooms["Living room"]
    db.card1_selections.delete_one({"id": "hrt1tdpat01"})


def test_failures_change_nothing(fx):
    o, sid = fx["o"], fx["d"]["vv_a"]["session"]
    n = db.card1_selections.count_documents({"session_id": sid})
    assert o.post(f"/hrt1/{sid}/remove", json={"id": "nope"}).status_code == 404
    it = next(i for i in items(heart(fx)) if i.get("kind") == "product")
    assert o.post(f"/hrt1/{sid}/move", json={"id": it["id"], "room_id": None}).status_code == 400
    assert db.card1_selections.count_documents({"session_id": sid}) == n


def test_older_family_layout_rooms_earlier_picks_sels_untouched(fx):
    o, old = fx["o"], fx["d"]["older"]
    sels = db.projects.find_one({"id": old["family"]}, {"_id": 0, "sels": 1})
    h = heart(fx, "older")
    assert h["vv"] is False and len(h["rooms"]) >= 3 and h["to_choose"] == 0
    assert all(r["pattern"] is None and not r["categories"] for r in h["rooms"]), "no Default / Not chosen rows"
    legacy = [i for i in items(h) if i["legacy"]]
    assert len(legacy) == old["counts"]["insp_hearts"] + old["counts"]["favourites"] and all(i["locked"] and i["label"] != "Earlier pick" for i in legacy)
    favs = [i for i in legacy if i["favourite"]]
    assert favs and all(i["title"] != "Your pick" for i in favs), "favourites show the catalogue name"
    nat = [i for i in items(h) if not i["legacy"]]
    assert len(nat) == 2
    r = o.post(f"/hrt1/{old['session']}/move", json={"id": nat[0]["id"], "room_id": h["rooms"][2]["id"]})
    assert r.status_code == 200
    o.post(f"/hrt1/{old['session']}/undo", json={"undo_id": r.json()["undo_id"]})
    r = o.post(f"/hrt1/{old['session']}/remove", json={"id": nat[1]["id"]})
    assert r.status_code == 200
    o.post(f"/hrt1/{old['session']}/undo", json={"undo_id": r.json()["undo_id"]})
    assert o.post(f"/hrt1/{old['session']}/remove", json={"id": legacy[0]["id"]}).status_code == 404, "earlier picks are read only"
    assert db.projects.find_one({"id": old["family"]}, {"_id": 0, "sels": 1}) == sels, "Heart never writes sels.*"


def test_tv_heart_and_items_and_labels(fx):
    import httpx
    from conftest import BASE
    o, old = fx["o"], fx["d"]["older"]
    sid = old["session"]
    o.patch(f"/present/{sid}", json={"chapter": "customise", "sub": "hub", "focus": {"heart_room": "x"}})
    tok = o.post(f"/present/{sid}/tv").json()
    code = tok.get("code")
    pair = httpx.post(f"{BASE}/public/tv/claim", json={"code": code}, timeout=30)
    assert pair.status_code == 200, pair.text
    t = pair.json()["token"]
    st = httpx.get(f"{BASE}/public/tv/state?token={t}", timeout=30).json()
    assert st.get("hub", {}).get("heart") and st["hub"]["room"] == "x"
    o.patch(f"/present/{sid}", json={"sub": "items"})
    st = httpx.get(f"{BASE}/public/tv/state?token={t}", timeout=30).json()
    assert "hub" not in st and "customise" in st
    import vvc2
    assert vvc2.LABELS["customise"] == "Heart"


def test_health():
    o = client_for("owner@vvinterio.test")
    assert o.get("/health").status_code == 200 and o.get("/openapi.json").status_code == 200
