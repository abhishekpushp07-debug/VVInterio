"""LIB1-W: LIB1 (board crops + filed library products) served through the one World of Aesthetics, reversible with the Owner switch."""
import json
import random
import time

import pytest
from pymongo import MongoClient
from conftest import client_for
SERIAL = "lib1"  # REL3: shares a live setting with other modules (see conftest.serial_shared_state)

_E = __import__("dotenv").dotenv_values("/app/backend/.env")
db = MongoClient(_E["MONGO_URL"])[_E["DB_NAME"]]
P = "/app/memory/product/lib1/"
HIDDEN_KINDS = {"off_topic", "technical", "test", "sketch"}


@pytest.fixture(scope="module")
def o():
    c = client_for("owner@vvinterio.test")
    assert c.put("/woa/lib1-switch", json={"on": True}).status_code == 200
    yield c
    c.put("/woa/lib1-switch", json={"on": True})


def keys(c, code):
    return [i["key"] for i in c.get("/woa/items", params={"category": code, "limit": 100000}).json()["items"]]


def test_old_aisles_keep_all_members_first_in_their_order(o):
    before = json.load(open(P + "woa_members_before.json"))
    grew = 0
    for code, ks in before.items():
        now = keys(o, code)
        assert now[:len(ks)] == ks, code  # every old member, same order, on top
        grew += len(now) > len(ks)
    assert grew >= 10
    menu = o.get("/woa/menu").json()
    codes = {c["code"] for c in menu["categories"]}
    assert set(before) <= codes and {"lib1:lights", "lib1:rug", "lib1:mirror", "lib1:wall_art", "lib1:planters", "lib1:curtains"} <= codes
    assert all(c["count"] >= 6 for c in menu["categories"] if c["code"].startswith("lib1:"))


def test_hidden_kinds_never_appear(o):
    lib = [k for code in ("coffee", "sofas", "lib1:lights", "lib1:rug") for k in keys(o, code) if k.startswith(("crop:", "lib:"))]
    assert lib
    ids = [d["inv_id"] for d in db.woa_lib1.find({}, {"_id": 0, "inv_id": 1})]
    bad = db.lib1_inventory.count_documents({"id": {"$in": ids}, "$or": [{"kind": {"$in": list(HIDDEN_KINDS)}}, {"kind": {"$ne": "product"}}, {"dup_of": {"$exists": True}},
                                                                           {"gate_rejected": True}, {"low_res": True}, {"meta.title": {"$regex": "^TEST_"}}]})
    assert bad == 0
    hid = db.lib1_inventory.find_one({"kind": "off_topic"}, {"_id": 0, "id": 1})["id"]
    assert not db.woa_lib1.find_one({"inv_id": hid})


def test_crop_item_detail_credit_and_search(o):
    d = db.woa_lib1.find_one({"source": "Board crop", "boards.1": {"$exists": True}}, {"_id": 0})
    r = o.get(f"/woa/items/{d['key']}").json()
    assert r["title"] == d["title"] and r["credit"].startswith("From the ") and r["family"] == d["family"]
    assert any(i["key"] == d["key"] for i in o.get("/woa/items", params={"q": d["boards"][0], "limit": 2000}).json()["items"])
    assert o.get("/woa/items", params={"category": "lib1:lights", "colour": "white"}).json()["count"] >= 1
    assert any(i["key"] == d["key"] for i in o.get("/woa/recent").json()["items"])


def test_heart_a_crop_and_undo(o):
    d = db.woa_lib1.find_one({"source": "Board crop", "family": "coffee"}, {"_id": 0, "key": 1})
    on = o.post("/woa/guest", json={"item_key": d["key"]}).json()
    if not on["favourite"]:
        on = o.post("/woa/guest", json={"item_key": d["key"]}).json()
    assert on["favourite"] and any(i["item_key"] == d["key"] and i.get("title") for i in o.get("/woa/guest").json()["items"])
    assert not o.post("/woa/guest", json={"item_key": d["key"]}).json()["favourite"]  # Undo
    # in a meeting: CARD1 heart on this test's own family, then Undo
    unit = db.units.find_one({"test_only": True, "layout_id": {"$ne": None}, "id": {"$nin": db.projects.distinct("flats.unit_id", {"kind": "family"})}}, {"_id": 0, "id": 1})
    f = o.post("/families", json={"name": "TSCHECK LIB1W family", "mobile": f"64{random.SystemRandom().randint(10000000, 99999999)}", "unit_id": unit["id"], "consent": True}).json()
    try:
        sid = o.post(f"/families/{f['id']}/present").json()["id"]
        w = o.get(f"/card1/{sid}/woa").json()
        card = next(c for g in w["groups"] for c in g["cards"] if c["key"].startswith("item:crop:"))
        room = o.get(f"/card1/{sid}/heart-rooms").json()["spaces"][-1]["id"]
        body = {"key": card["key"], "kind": "item", "title": card["title"], "asset_id": card.get("asset_id"), "source": "World of Aesthetics", "rooms": [room]}
        r = o.post(f"/card1/{sid}/heart", json=body)
        assert r.status_code == 200, r.text
        assert card["key"] in r.json()["hearts"]
        r = o.post(f"/card1/{sid}/unheart", json={"key": card["key"]})
        assert r.status_code == 200 and card["key"] not in r.json()["hearts"]
    finally:
        for c in ("present_sessions", "card1_selections", "card1_undo", "tv_links"):
            db[c].delete_many({"family_id": f["id"]})
        db.projects.delete_one({"id": f["id"]})
        db.test_registry.delete_one({"id": f["id"]})


TEST_BOARDS_IN_SNAPSHOT = ["USEL1"]  # test-only boards that existed when woa_menu_before.json was stored (UVB1M came later with VB1)


def test_switch_off_is_exactly_the_old_woa_then_on_again(o):
    assert o.put("/woa/lib1-switch", json={"on": False}).json()["on"] is False
    try:
        before = json.load(open(P + "woa_menu_before.json"))
        for e in before["entries"]:  # test-only rows excluded on both sides: on 20 Dec the stored count still held the one test board then present (USEL1)
            if e["key"] == "moodboards":
                e["count"] -= len(TEST_BOARDS_IN_SNAPSHOT)
        now = o.get("/woa/menu").json()  # REL3: the library keeps growing (CTO-approved imports) — nothing may vanish or shrink vs the 20 Dec snapshot
        nowc = {e["key"]: e.get("count") for e in now["entries"]}
        assert all(e["key"] in nowc and (nowc[e["key"]] or 0) >= (e.get("count") or 0) for e in before["entries"]) and now["total"] >= before["total"]
        assert keys(o, "coffee") == json.load(open(P + "woa_members_before.json"))["coffee"]
    finally:
        assert o.put("/woa/lib1-switch", json={"on": True}).json()["on"] is True
    assert any(c["code"] == "lib1:lights" for c in o.get("/woa/menu").json()["categories"])


def test_menu_and_an_aisle_open_fast_warm(o):
    o.get("/woa/menu")
    o.get("/woa/items", params={"category": "coffee"})
    t = time.time()
    o.get("/woa/menu")
    o.get("/woa/items", params={"category": "lib1:lights"})
    assert (time.time() - t) / 2 <= 0.8
