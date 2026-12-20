# INSP1 acceptance: gallery API, Present preset + hearts, Move to… (rights, label-only, Undo, used-in confirm, placements unchanged), reports, recently moved.
# Moves are made on live library cards and always undone; this module's move / report rows are removed at the end.
import hashlib
import json

import pytest
from bson import json_util

from conftest import BASE, client_for
from cost1_helpers import UNIT, new_family
from fm2_helpers import DB

PIC = "a5cb641179fd"  # AI kids photo credited on approved boards
MINE = {"moves": [], "reports": []}


def board():
    """REL1: a live approved gallery board that is not in Study now (the library changes; MB-206 is no longer approved)."""
    if "board" not in MINE:
        rows = client_for("owner@vvinterio.test").get("/inspiration/boards", params={"per": 120}).json()["boards"]
        MINE["board"] = next(b["code"] for b in rows if b["room"] != "Study")
    return MINE["board"]


def to_room():
    return "Study"


@pytest.fixture(scope="module")
def o():
    c = client_for("owner@vvinterio.test")
    yield c
    for m in DB.card_moves.find({"id": {"$in": MINE["moves"]}, "undone_at": None}, {"_id": 0, "id": 1}):  # REL1: a failed run never leaves a live card moved
        c.post(f"/cards/moves/{m['id']}/undo")
    DB.card_moves.delete_many({"id": {"$in": MINE["moves"]}})
    DB.card_reports.delete_many({"id": {"$in": MINE["reports"]}})


@pytest.fixture(scope="module")
def d():
    return client_for("designer@vvinterio.test")


def snap():
    """Placements: boards' credits / photo pools / renders, fitted-option fills, assets — hashed."""
    h = {}
    for name, q, proj in (("boards", {}, {"_id": 0, "code": 1, "mb23_credits": 1, "poster_pool": 1, "mb23_credit_render": 1, "mb23_status": 1}),
                          ("fit_rooms", {}, {"_id": 0, "id": 1, "fill": 1}), ("assets", {}, {"_id": 0, "id": 1, "path": 1}), ("poster_renders", {}, {"_id": 0, "id": 1, "asset_id": 1, "outdated": 1})):
        h[name] = hashlib.sha256(json_util.dumps(list(DB[name].find(q, proj).sort("id" if name != "boards" else "code", 1))).encode()).hexdigest()
    return h


def test_signed_out_401():
    import httpx
    for p in ("/inspiration/boards", "/inspiration/boards/MB-001", "/inspiration/present/x", "/cards/rooms", "/cards/moves", "/cards/reports"):
        assert httpx.get(f"{BASE}{p}", timeout=30).status_code == 401, p
    assert httpx.post(f"{BASE}/cards/move", json={"kind": "board", "id": "MB-001", "room": "Study"}, timeout=30).status_code == 401
    assert httpx.post(f"{BASE}/cards/report", json={"kind": "board", "id": "MB-001"}, timeout=30).status_code == 401


def test_gallery_shows_approved_boards_with_posters(o):
    g = o.get("/inspiration/boards", params={"per": 120}).json()
    n = DB.boards.count_documents({"mb23": True, "mb23_status": "approved"})
    assert g["all"] == g["total"] >= n - 1 and len(g["order"]) == g["total"]  # a parallel test may briefly un-approve one board
    b = g["boards"][0]
    assert b["thumb_url"].endswith("/card") and b["large_url"].endswith("/large") and b["palette"] and b["room"] and b["level_label"]
    assert o.get(b["thumb_url"].replace("/api", "", 1)).status_code == 200
    assert "price" not in json.dumps(g).lower() and "₹" not in json.dumps(g)
    assert sum(g["counts"]["room"].values()) == g["total"] and sum(g["counts"]["level"].values()) == g["total"]
    assert [x["room"] for x in g["boards"]] == sorted(x["room"] for x in g["boards"])  # room_style sort


def test_filters_counts_and_order(o):
    k = o.get("/inspiration/boards", params={"room": "Kids room", "per": 120}).json()
    assert k["total"] == len(k["order"]) and all(x["room"] == "Kids room" for x in k["boards"]) and k["total"] < k["all"]
    lv = o.get("/inspiration/boards", params={"room": "Kitchen", "level": "minimal"}).json()
    assert lv["total"] == o.get("/inspiration/boards", params={"room": "Kitchen"}).json()["counts"]["level"].get("minimal", 0)
    j = o.get("/inspiration/boards", params={"q": "jaipur"}).json()
    assert j["total"] >= 1 and all("jaipur" in f"{x['title']} {x['style']}".lower() for x in j["boards"])
    m = o.get("/inspiration/boards", params={"rooms": "Kids room,Study", "per": 120}).json()
    assert {x["room"] for x in m["boards"]} <= {"Kids room", "Study"} and m["total"] == k["total"] + o.get("/inspiration/boards", params={"room": "Study"}).json()["total"]
    one = o.get(f"/inspiration/boards/{k['order'][0]}").json()
    assert one["code"] == k["order"][0] and one["credits"] is not None
    assert o.get("/inspiration/boards/NOPE-1").status_code == 404


def test_present_preset_and_family_hearts(o):
    fid = new_family(o, tag="insp1")
    p = o.get(f"/inspiration/present/{fid}", params={"unit_id": UNIT}).json()
    assert "Kitchen" in p["rooms"] and "Living room" in p["rooms"] and (p["style"] or p["level"])
    b = o.get("/inspiration/boards", params={"rooms": ",".join(p["rooms"]), "family_id": fid}).json()["boards"][0]
    assert b["hearted"] is False
    v = o.get(f"/families/{fid}/favourites", params={"unit_id": UNIT}).json()["version"]
    r = o.patch(f"/families/{fid}/selection", json={"unit_id": UNIT, "version": v, "op": "insp_heart",
                                                    "value": json.dumps({"kind": "poster", "id": b["render_id"], "title": b["title"], "asset_id": b["asset_id"]})})
    assert r.status_code == 200, r.text
    h = o.get("/inspiration/boards", params={"family_id": fid, "hearted_only": True}).json()
    assert [x["code"] for x in h["boards"]] == [b["code"]] and h["boards"][0]["hearted"]
    assert any(b["render_id"] in x for x in o.get(f"/families/{fid}/posters", params={"unit_id": UNIT}).json()["hearts"])  # the same hearts Present + Summary read


def test_move_rights():
    for e in ("consultant@vvinterio.test", "frontdesk@vvinterio.test", "estimator@vvinterio.test"):
        c = client_for(e)
        assert c.post("/cards/move", json={"kind": "board", "id": "MB-206", "room": "Study"}).status_code == 403, e
        assert c.get("/cards/moves").status_code == 403 and c.get("/cards/reports").status_code == 403


def test_board_move_label_only_and_undo(o, d):
    before, room = DB.boards.find_one({"code": board()}, {"_id": 0}), to_room()
    r = d.post("/cards/move", json={"kind": "board", "id": board(), "room": room})
    assert r.status_code == 200 and r.json()["message"] == f"Moved to {room}", r.text
    m = r.json()["move"]
    MINE["moves"].append(m["id"])
    assert m["old"] == {"hero_room": before["hero_room"]} and m["by"] and m["at"]
    after = DB.boards.find_one({"code": board()}, {"_id": 0})
    assert {k for k in set(before) | set(after) if before.get(k) != after.get(k)} == {"hero_room"}
    assert o.get(f"/inspiration/boards/{board()}").json()["room"] == room
    assert any(x["id"] == m["id"] for x in o.get("/cards/moves").json()["moves"])
    assert d.post(f"/cards/moves/{m['id']}/undo").status_code == 200
    assert DB.boards.find_one({"code": board()}, {"_id": 0}) == before
    assert d.post(f"/cards/moves/{m['id']}/undo").status_code == 400


def test_picture_move_asks_then_keeps_placements(o):
    used = o.get(f"/cards/used/{PIC}").json()["used_in"]
    assert used and all(u["where"] in ("Board", "Fitted options") for u in used)
    pic = DB.pictures.find_one({"id": PIC}, {"_id": 0})
    s0 = snap()
    assert o.post("/cards/move", json={"kind": "picture", "id": PIC, "room": "study"}).status_code == 409
    r = o.post("/cards/move", json={"kind": "picture", "id": PIC, "room": "study", "section": "Beds", "confirm": True})
    assert r.status_code == 200, r.text
    MINE["moves"].append(r.json()["move"]["id"])
    now = DB.pictures.find_one({"id": PIC}, {"_id": 0})
    assert now["room_class"] == "study" and now["section"] == "Beds" and now["asset_id"] == pic["asset_id"] and now["status"] == pic["status"] and now.get("credit") == pic.get("credit")
    assert snap() == s0  # placements unchanged
    assert o.post(f"/cards/moves/{r.json()['move']['id']}/undo").status_code == 200
    back = DB.pictures.find_one({"id": PIC}, {"_id": 0})
    assert back == pic  # Undo restores the card exactly (a field the move added is removed again)
    assert o.post("/cards/move", json={"kind": "picture", "id": PIC, "room": "nowhere", "confirm": True}).status_code == 400


def test_reports_dismiss_and_move(o):
    e = client_for("estimator@vvinterio.test")
    room = to_room()
    r1 = e.post("/cards/report", json={"kind": "board", "id": board(), "suggested_room": room}).json()["report"]
    r2 = client_for("frontdesk@vvinterio.test").post("/cards/report", json={"kind": "board", "id": board()}).json()["report"]
    MINE["reports"] += [r1["id"], r2["id"]]
    assert {r1["id"], r2["id"]} <= {x["id"] for x in o.get("/cards/reports").json()["reports"]}
    assert o.post(f"/cards/reports/{r2['id']}", json={"action": "dismiss"}).json()["message"] == "Report dismissed"
    res = o.post(f"/cards/reports/{r1['id']}", json={"action": "move"}).json()
    MINE["moves"].append(res["move"]["id"])
    assert res["message"] == f"Moved to {room}" and res["move"]["report_id"] == r1["id"]
    assert o.post(f"/cards/moves/{res['move']['id']}/undo").status_code == 200
    st = {x["id"]: x["status"] for x in o.get("/cards/reports", params={"status": "all"}).json()["reports"]}
    assert st[r1["id"]] == "moved" and st[r2["id"]] == "dismissed"
    assert o.post(f"/cards/reports/{r2['id']}", json={"action": "dismiss"}).status_code == 404


def test_old_contracts_kept(o):
    lb = o.get("/library/boards")
    assert lb.status_code == 200
    from uitest_card1_fixture import db  # REL2: the C-1102 family was deleted — the posters contract on any live family
    fid = db.projects.find_one({"kind": "family"}, {"_id": 0, "id": 1}, sort=[("created_at", -1)])["id"]
    assert o.get(f"/families/{fid}/posters").status_code == 200
    assert o.get("/woa/menu").status_code == 200
