"""IND4 Home ♥ custom InDesign boards (REQ-2900..2920): roles, PDF cutter → boards (fixture), picture upload rules + 20 per space, name / order / replace /
move / hide / archive each with Undo, meeting Home ♥ (spaces with boards, model order, hidden per flat), heart → Confirm → version → book, COPY1 by space
name with the 20 limit + Undo, snapshot of everything else, 0 paid AI. Fixture: e1_tests/uitest_ind4_fixture.py (memory/product/ind4/fixture.json)."""
import asyncio
import io
import json
import os
import sys
import time

import pytest
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(1, "/app/backend")
from conftest import client_for  # noqa: E402
from uitest_live1_fixture import db  # noqa: E402

SERIAL = "ind4"
FX = json.load(open("/app/memory/product/ind4/fixture.json"))
MID, A, B, SP = FX["model"], FX["a"], FX["b"], FX["spaces"]
LIV, MBR, KIT = SP["Living room"], SP["Master bedroom"], SP["Kitchen"]


def jpg(seed):
    b = io.BytesIO()
    Image.new("RGB", (640, 480), ((seed * 37) % 255, (seed * 91) % 255, (seed * 53) % 255)).save(b, "JPEG")
    return b.getvalue()


def up(o, sid, seeds):
    return o.post(f"/vv/models/{MID}/spaces/{sid}/boards", files=[("files", (f"b{s}.jpg", jpg(s), "image/jpeg")) for s in seeds])


def home(o, who=A):
    return o.get(f"/vv/families/{who['family']}/home-boards", params={"unit_id": who["unit"]}).json()["spaces"]


def space(o, sid):
    return next(s for s in o.get(f"/vv/models/{MID}/boards").json()["spaces"] if s["id"] == sid)


@pytest.fixture(scope="module")
def o():
    return client_for("owner@vvinterio.test")


def snap():
    fam = [A["family"], B["family"]]
    return {"patterns": db.vv_items.count_documents({"kind": "pattern"}), "vibes": db.vibe_boards.count_documents({}), "packages": db.packages.count_documents({}),
            "hearts": db.card1_selections.count_documents({"family_id": {"$nin": fam}}), "versions": db.pre5_versions.count_documents({"family_id": {"$nin": fam}}),
            "books": db.pre5_versions.count_documents({"family_id": {"$nin": fam}, "pdfs.0": {"$exists": True}}),
            "boards_elsewhere": db.vv_items.count_documents({"kind": "board", "site_id": {"$ne": FX["site"]}})}


@pytest.fixture(scope="module", autouse=True)
def guard():
    s0, a0 = snap(), db.ai_calls.count_documents({"mock": {"$ne": True}})
    keep = {x["id"] for x in db.vv_items.find({"kind": "board", "owner_id": MID, "deleted_at": None}, {"id": 1})}
    yield
    db.vv_items.update_many({"kind": "board", "site_id": FX["site"], "id": {"$nin": list(keep)}, "deleted_at": None}, {"$set": {"deleted_at": "test-cleanup"}})
    assert snap() == s0
    assert db.ai_calls.count_documents({"mock": {"$ne": True}}) == a0


def test_pdf_cutter_made_boards_in_page_order(o):
    s = space(o, LIV)
    assert s["count"] == 4 and all(c["from_pdf"] for c in s["items"])
    assert [c["from_pdf"][-2:] for c in s["items"]] == sorted(c["from_pdf"][-2:] for c in s["items"])
    assert space(o, KIT)["count"] == 2  # whole pages ticked → boards
    j = o.get(f"/vv/pdfs/{FX['pdf_job']}").json()
    assert j["job"]["status"] == "done" and any(c["kind"] == "page" for g in j["pages"] for c in g["candidates"])


def test_roles_read_only(o):
    for who in ("frontdesk@vvinterio.test", "consultant@vvinterio.test"):
        c = client_for(who)
        assert c.get(f"/vv/models/{MID}/boards").json()["can_edit"] is False
        assert up(c, LIV, [1]).status_code == 403
        assert c.post(f"/vv/boards/{space(o, LIV)['items'][0]['id']}/archive", json={"archived": True}).status_code == 403


def test_upload_rules_and_limit_20(o):
    dining = next(s for s in o.get(f"/vv/models/{MID}/boards").json()["spaces"] if s["name"] == "Dining")
    r = up(o, dining["id"], [2, 2, 3]).json()
    assert r["added"] == 2 and any(x.get("duplicate") for x in r["refused"])  # exact duplicate skipped
    heic = o.post(f"/vv/models/{MID}/spaces/{dining['id']}/boards", files=[("files", ("x.heic", b"\x00\x00\x00\x18ftypheic" + b"0" * 64, "image/heic"))]).json()
    assert heic["added"] == 0 and heic["refused"]
    r = up(o, dining["id"], list(range(10, 30))).json()
    assert r["added"] == 18 and r["limit_message"] == "20 boards is the limit for a space — 2 not added"
    assert space(o, dining["id"])["count"] == 20
    x = space(o, LIV)["items"][0]
    assert o.post(f"/vv/boards/{x['id']}/move", json={"space_id": dining["id"]}).json()["error"]["code"] == "board_limit"
    for c in space(o, dining["id"])["items"]:
        db.vv_items.update_one({"id": c["id"]}, {"$set": {"deleted_at": "test-cleanup"}})


def test_name_order_replace_move_hide_archive_each_undo(o):
    a, b = space(o, MBR)["items"][:2]
    r = o.patch(f"/vv/boards/{a['id']}", json={"title": "Warm teak bedroom"}).json()
    assert space(o, MBR)["items"][0]["title"] == "Warm teak bedroom"
    o.post(f"/vv/changes/{r['undo_id']}/undo")
    assert space(o, MBR)["items"][0]["title"] == a["title"]
    ids = [c["id"] for c in space(o, MBR)["items"]]
    r = o.put(f"/vv/models/{MID}/spaces/{MBR}/boards/order", json={"ids": list(reversed(ids))}).json()
    assert [c["id"] for c in space(o, MBR)["items"]] == list(reversed(ids))
    o.post(f"/vv/changes/{r['undo_id']}/undo")
    assert [c["id"] for c in space(o, MBR)["items"]] == ids
    r = o.post(f"/vv/boards/{a['id']}/replace", files={"file": ("n.jpg", jpg(77), "image/jpeg")}).json()
    assert space(o, MBR)["items"][0]["asset_id"] != a["asset_id"]
    o.post(f"/vv/changes/{r['undo_id']}/undo")
    assert space(o, MBR)["items"][0]["asset_id"] == a["asset_id"]
    r = o.post(f"/vv/boards/{b['id']}/move", json={"space_id": KIT}).json()
    assert b["id"] in [c["id"] for c in space(o, KIT)["items"]]
    o.post(f"/vv/changes/{r['undo_id']}/undo")
    assert b["id"] in [c["id"] for c in space(o, MBR)["items"]]
    r = o.post(f"/vv/boards/{a['id']}/hide", json={"unit_ids": [B["unit"]]}).json()
    assert a["id"] in [x["id"] for s in home(o) for x in s["boards"]] and a["id"] not in [x["id"] for s in home(o, B) for x in s["boards"]]
    o.post(f"/vv/changes/{r['undo_id']}/undo")
    assert a["id"] in [x["id"] for s in home(o, B) for x in s["boards"]]
    r = o.post(f"/vv/boards/{a['id']}/archive", json={"archived": True}).json()
    assert a["id"] in [c["id"] for c in space(o, MBR)["archived"]]
    o.post(f"/vv/changes/{r['undo_id']}/undo")
    assert a["id"] in [c["id"] for c in space(o, MBR)["items"]]


def test_meeting_home_layout(o):
    h = home(o)
    order = [s["name"] for s in o.get(f"/vv/models/{MID}/boards").json()["spaces"] if s["count"]]
    assert [s["name"] for s in h] == order and all(s["boards"] for s in h)  # model order, spaces with 0 boards hidden
    assert all(b["key"] == f"hboard:{b['id']}" for s in h for b in s["boards"])


def test_zero_board_flat_has_no_home_tab(o):
    assert home(o, FX["c"]) == []  # JRN-2150: the tab is hidden, World of Vibes only


def test_many_board_hearts_per_space_confirm_version_book(o):
    s = home(o)[0]
    b1, b2 = s["boards"][:2]
    sp = o.get(f"/card1/{A['session']}/heart-rooms").json()["spaces"]
    rid = next(x["id"] for x in sp if x["name"] == s["name"])
    h = lambda b, **k: o.post(f"/card1/{A['session']}/heart", json={"key": b["key"], "kind": "design", "title": b["title"] or f"{s['name']} board", "asset_id": b["asset_id"],  # noqa: E731
                                                                    "source": "Home ♥", **k})
    assert h(b1, whole=True).status_code == 200  # even "Whole home" files a board under its own space
    time.sleep(1.1)
    assert h(b2, rooms=[rid]).status_code == 200
    rows = {r["key"]: r for r in db.card1_selections.find({"family_id": A["family"], "key": {"$in": [b1["key"], b2["key"]]}}, {"_id": 0})}
    assert len(rows) == 2 and all(r["room_id"] == rid for r in rows.values())  # many per space, the first is not pushed out
    hd = o.get(f"/hrt1/{A['session']}/heart").json()
    room = next(r for r in hd["rooms"] if r["name"] == s["name"])
    assert {b1["key"], b2["key"]} <= {i["key"] for i in room["looks"]} and not any(i["key"].startswith("hboard:") for i in hd["whole"]["items"])
    assert o.post(f"/card1/{A['session']}/confirm", json={"anyway": True}, timeout=120).status_code == 200
    v = db.pre5_versions.find_one({"family_id": A["family"], "unit_id": A["unit"]}, {"_id": 0}, sort=[("n", -1)])
    vr = next(r for r in v["rich"]["heart"]["rooms"] if r["name"] == s["name"])
    assert {b1["key"], b2["key"]} <= {i["key"] for i in vr["looks"]}
    from dotenv import load_dotenv
    load_dotenv("/app/backend/.env")
    import design3
    book = asyncio.new_event_loop().run_until_complete(design3.compose(v))
    page = next(p for p in book["pages"] if p["kind"] == "d3_room" and p["title"] == s["name"])
    assert page["heroes"][0] == b2["asset_id"]  # the most recently hearted board is the room's hero
    items = [i["asset_id"] for p in book["pages"] if p["kind"] == "d3_items" and p["title"].startswith(s["name"]) for i in p["items"]]
    assert b1["asset_id"] in items and b2["asset_id"] in items  # the others are shown in that room's section


def test_copy_by_space_name_limit_undo(o):
    homes = o.get(f"/vv/copy/targets/{FX['site']}").json()["homes"]
    assert homes, "the fixture tower needs a flat with no model"
    body = {"source_kind": "model", "source_id": MID, "targets": [{"kind": "home", "id": homes[0]["id"]}], "mode": "copy", "conflict": "skip", "links": False, "plans": False,
            "pick": {"categories": [f"{s['name'].lower()}/boards" for s in home(o)]}}
    src = {s["name"]: s["boards"] for s in home(o)}
    pv = o.post("/vv/copy/preview", json=body).json()["targets"][0]
    assert pv["counts"]["boards"] == sum(len(v) for v in src.values()) and pv["counts"]["patterns"] == 0
    r = o.post("/vv/copy/apply", json=body).json()
    t0 = time.time()
    while (bt := o.get(f"/vv/copy/batches/{r['id']}").json())["done"] < bt["total"]:
        assert time.time() - t0 < 60
        time.sleep(0.5)
    nm = db.units.find_one({"id": homes[0]["id"]}, {"_id": 0, "model_id": 1})["model_id"]
    got = {s["name"]: s["items"] for s in o.get(f"/vv/models/{nm}/boards").json()["spaces"] if s["items"]}
    assert {k: [x["asset_id"] for x in v] for k, v in got.items()} == {k: [x["asset_id"] for x in v] for k, v in src.items()}  # same files, by space name
    again = o.post("/vv/copy/preview", json={**body, "targets": [{"kind": "model", "id": nm}]}).json()["targets"][0]
    assert again["counts"]["boards"] == 0  # Skip same
    side = o.post("/vv/copy/preview", json={**body, "targets": [{"kind": "model", "id": nm}], "conflict": "alongside"}).json()["targets"][0]
    assert side["counts"]["boards"] == sum(len(v) for v in src.values()) and side["limited"] == []
    liv = next(s for s in o.get(f"/vv/models/{nm}/boards").json()["spaces"] if s["name"] == "Living room")
    db.vv_items.insert_many([{"id": f"ind4fill{i}", "kind": "board", "owner_kind": "model", "owner_id": nm, "space_id": liv["id"], "space_key": "living room", "site_id": FX["site"],
                              "asset_id": src["Living room"][0]["asset_id"], "sha": f"fill{i}", "title": f"fill {i}", "order": 10 + i, "hidden_units": [], "archived_at": None,
                              "deleted_at": None} for i in range(16)])
    try:
        full = o.post("/vv/copy/preview", json={**body, "targets": [{"kind": "model", "id": nm}], "conflict": "alongside"}).json()["targets"][0]
        assert len([x for x in full["limited"] if x.startswith("Living room")]) == len(src["Living room"])  # never past 20 per space: extras skipped + named
    finally:
        db.vv_items.delete_many({"id": {"$regex": "^ind4fill"}})
    assert o.post(f"/vv/copy/batches/{r['id']}/undo").status_code == 200
    assert db.units.find_one({"id": homes[0]["id"]}, {"_id": 0, "model_id": 1}).get("model_id") is None
