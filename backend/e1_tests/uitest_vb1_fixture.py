"""uitest VB1 — the "Moonlight" whole-home fixture and the "3 beds" fixture (exact IDs, made through the app).
Board UVB1M "uitest Moonlight" (test-only, never in the Vibe Board): bed, bedside table, sofa, dining table, pendant, jute rug.
  moonlight: a VV flat (Living room, Dining, Master bedroom, Bedroom 2, Guest bedroom) with Moonlight as the Whole home vibe.
  beds3:     the same flat shape, Moonlight Whole home + 3 different hearted beds (Master bedroom, Bedroom 2, Guest bedroom).
Idempotent: reuses the standing fixture in vb1/fixture.json; --reset recreates it, --drop removes it. Run: python uitest_vb1_fixture.py [--reset|--drop]"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uitest_card1_fixture import db  # noqa: E402

FILE = "/app/memory/product/vb1/fixture.json"
SPACES = ("Living room", "Dining", "Master bedroom", "Bedroom 2", "Guest bedroom")
BEDROOMS = ("Master bedroom", "Bedroom 2", "Guest bedroom")
BOARD = {"name": "uitest Moonlight", "style": "uitest Moonlight", "hidden": True, "test_only": True, "status": "hidden", "collection": "uitest",
         "furniture": ["Moonlight upholstered bed", "Moonlight bedside table", "Moonlight curved sofa", "Moonlight oak dining table"],
         "lighting": ["Moonlight paper pendant"], "decor": ["Moonlight jute rug"]}
MOON_BED = "Moonlight upholstered bed"


def board(own=""):
    return {**BOARD, "id": "uitest-vb1-moon" + own.lower(), "code": "UVB1M" + own}


def flat(o, tag):
    from gal2_borrow import borrow
    b = borrow(o, tag, spaces=SPACES)
    v = b["Olive"]
    sid = o.post(f"/vv/customers/{v['customer']}/present", json={"unit_id": v["unit"]}).json()["id"]
    rooms = {r["name"]: r["id"] for r in o.get(f"/roomplan/{sid}").json()["rooms"]}
    return {"borrow": b, "family": v["customer"], "unit": v["unit"], "session": sid, "rooms": rooms}


def whole(o, sid, code, title="uitest Moonlight", pic=None):
    r = o.post(f"/card1/{sid}/heart", json={"key": f"board:{code}", "kind": "board", "title": title, "whole": True, "look": True, "planner": "vb1", "asset_id": pic})
    assert r.status_code == 200, r.text
    return r.json()


def heart_bed(o, f, room, n, pic):
    r = o.post(f"/card1/{f['session']}/heart", json={"key": f"specific:uvb1-bed-{n}", "kind": "specific", "title": f"uitest Hearted bed {n}", "asset_id": pic,
                                                     "rooms": [f["rooms"][room]], "category_name": "Bed"})
    assert r.status_code == 200, r.text


def make(o, own=""):
    b = board(own)
    db.boards.delete_many({"id": b["id"]})
    db.boards.insert_one(dict(b))
    pic = db.assets.find_one({"source": "gal1", "width": {"$gte": 1200}}, {"_id": 0, "id": 1})["id"]
    moon = flat(o, "VB1 moonlight" + own)
    whole(o, moon["session"], b["code"], pic=pic)
    beds = flat(o, "VB1 beds3" + own)
    whole(o, beds["session"], b["code"], pic=pic)
    for n, room in enumerate(BEDROOMS, 1):
        heart_bed(o, beds, room, n, pic)
    return {"board": b["code"], "moonlight": moon, "beds3": beds, "pic": pic}


def drop(fx):
    from gal2_borrow import give_back
    fams = [fx[k]["family"] for k in ("moonlight", "beds3")]
    for c in ("card1_selections", "card1_vibe_skips", "card1_undo", "card1_audit", "roomplan_edits"):
        db[c].delete_many({"family_id": {"$in": fams}})
    for k in ("moonlight", "beds3"):
        give_back(fx[k]["borrow"])
    db.boards.delete_many({"code": fx["board"], "test_only": True})
    db.roomplan_board_map.delete_many({"code": fx["board"]})


def standing(o, reset=False):
    if os.path.exists(FILE) and not reset:
        fx = json.load(open(FILE))
        if db.present_sessions.find_one({"id": fx["moonlight"]["session"]}) and db.present_sessions.find_one({"id": fx["beds3"]["session"]}):
            return fx
    if os.path.exists(FILE):
        drop(json.load(open(FILE)))
    fx = make(o)
    json.dump(fx, open(FILE, "w"), indent=1, default=str)
    return fx


if __name__ == "__main__":
    from conftest import client_for
    if "--drop" in sys.argv:
        drop(json.load(open(FILE)))
        os.remove(FILE)
    else:
        print(json.dumps(standing(client_for("owner@vvinterio.test"), reset="--reset" in sys.argv), indent=1, default=str))
