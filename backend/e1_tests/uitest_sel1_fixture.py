"""uitest SEL1 — a VV flat (Living room board whose style lists sofa, coffee table and rug — the first two resolve to library items with pictures, the rug has none; a hearted Specific sofa; the rug unticked)
and an older family (chosen look, one swap, one off, a hearted coffee table). Run: python uitest_sel1_fixture.py [--drop]"""
import json
import os
import sys
import uuid
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uitest_card1_fixture import db  # noqa: E402

BOARD = {"id": "uitest-sel1-board", "code": "USEL1", "name": "uitest SEL1 board", "style": "uitest SEL1", "hidden": True, "test_only": True, "status": "hidden",
         "furniture": ["Modern bouclé curved loveseat", "Fluted oak drum coffee table", "Jute rug"], "lighting": [], "decor": []}
OLD = {}  # filled by make(): a real older family made through the app (Customise = Items & swaps)
OLD_NAME = "uitest SEL1 older family"
NOW = lambda: datetime.now(timezone.utc).isoformat()


def make(o, own=""):
    """own: a suffix for a test run — its own board, family and flat, so teardown never touches the standing fixture."""
    BOARD.update({"id": "uitest-sel1-board" + own.lower(), "code": "USEL1" + own})
    from gal2_borrow import borrow
    drop()
    db.boards.insert_one(dict(BOARD))
    b = borrow(o, "SEL1", spaces=("Living room", "Kitchen", "Master bedroom"))
    v = b["Olive"]
    from storage import get_object
    from uitest_gal1_fixture import glb
    f = db.gal1_files.find_one({"name": "Olive_Plan.pdf", "size": {"$gt": 100000}}, {"_id": 0, "path": 1})
    assert o.post(f"/vv/models/{v['model']}/plans/2d", files={"file": ("Olive_Plan.pdf", get_object(f["path"])[0], "application/pdf")}).status_code == 200
    assert o.post(f"/vv/models/{v['model']}/plans/3d", files={"file": ("olive-box.glb", glb(), "model/gltf-binary")}).status_code == 200
    sid = o.post(f"/vv/customers/{v['customer']}/present", json={"unit_id": v["unit"]}).json()["id"]
    living = next(r["id"] for r in o.get(f"/roomplan/{sid}").json()["rooms"] if r["name"] == "Living room")
    pic = db.assets.find_one({"source": "gal1", "width": {"$gte": 1200}}, {"_id": 0, "id": 1})["id"]
    assert o.post(f"/card1/{sid}/heart", json={"key": f"board:{BOARD['code']}", "kind": "board", "title": BOARD["name"], "rooms": [living], "look": True}).status_code == 200
    assert o.post(f"/card1/{sid}/heart", json={"key": "specific:usel1-sofa", "kind": "specific", "title": "uitest Specific sofa", "asset_id": pic, "rooms": [living]}).status_code == 200
    assert o.post(f"/roomplan/{sid}/skip", json={"room_id": living, "category": "rug", "item_ref": "board:USEL1:2"}).status_code == 200
    OLD.clear()
    OLD.update(older(o, pic))
    return {"vv": {**v, "session": sid, "living": living, "borrow": b}, "older": OLD}


def add_360(o, model_id):
    """The real Olive 360 plan PDF (stored by GAL1) as this model's 3D plan — the book's 3D pages then come from its pages."""
    from storage import get_object
    f = db.gal1_files.find_one({"name": "Olive_360_Plan.pdf", "size": {"$gt": 100000}}, {"_id": 0, "path": 1})
    r = o.post(f"/vv/models/{model_id}/plans/3d", files={"file": ("Olive_360_Plan.pdf", get_object(f["path"])[0], "application/pdf")})
    assert r.status_code == 200, r.text


def older(o, pic):
    """A free Aranya 3 BHK flat: choose a look, swap the Living sofa, take the TV unit off (Customise ops), heart a coffee table in the meeting."""
    from uitest_ind2_fixture import older_unit
    u = older_unit()
    f = o.post("/families", json={"name": OLD_NAME, "mobile": f"64{int(datetime.now().timestamp() * 1000) % 10**8:08d}", "unit_id": u["id"], "consent": True})
    assert f.status_code == 200, f.text
    fid = f.json()["id"]
    d = o.get(f"/families/{fid}/indesign", params={"theme": "minimal", "unit_id": u["id"]}).json()
    op = lambda **k: o.patch(f"/families/{fid}/selection", json={"unit_id": u["id"], "version": o.get(f"/families/{fid}/customise", params={"unit_id": u["id"]}).json().get("version", d["version"]), **k})  # noqa: E731
    r = op(op="choose", style_id=d["styles"][0]["style_id"], confirm=True)
    assert r.status_code == 200, r.text
    cus = o.get(f"/families/{fid}/customise", params={"unit_id": u["id"]}).json()
    liv = next(x for x in cus["rooms"] if x["name"].lower().startswith("living"))
    sofa = next(x for x in liv["lines"] if "sofa" in x["slot"].lower())
    alt = o.get(f"/families/{fid}/customise/alternatives", params={"unit_id": u["id"], "room_id": liv["room_id"], "slot_id": sofa["slot_id"]}).json()
    other = next(i["key"] for i in alt["items"] if i["key"] != (sofa["included"] or {}).get("key"))
    assert op(op="swap", room_id=liv["room_id"], slot_id=sofa["slot_id"], item_key=other).status_code == 200
    tv = next(x for x in liv["lines"] if "tv" in x["slot"].lower() or "media" in x["slot"].lower())
    assert op(op="item_off", target_id=tv["key"]).status_code == 200
    sid = o.post(f"/families/{fid}/present", params={"unit_id": u["id"]}).json()["id"]
    db.card1_selections.insert_one({"id": uuid.uuid4().hex[:12], "family_id": fid, "unit_id": u["id"], "key": "item:coffee:10", "kind": "item", "title": "uitest Hearted coffee table",
                                    "asset_id": pic, "room_id": liv["room_id"], "room": liv["name"], "category": "Coffee table", "at": NOW(), "by": "uitest", "session_id": sid, "source": "Pool"})
    return {"family": fid, "unit": u["id"], "session": sid, "living": liv["room_id"], "living_name": liv["name"], "swapped_to": other, "off": tv["key"]}


def drop(b=None, fams=None):
    """Removes only what one make() created: its borrowed flat (b), its board and the older families passed by id."""
    if b:
        from gal2_borrow import give_back
        db.card1_vibe_skips.delete_many({"family_id": {"$in": b["families"]}})
        give_back(b)
    db.boards.delete_many({"id": BOARD["id"]})
    db.roomplan_board_map.delete_many({"code": BOARD["code"]})
    db.roomplan_board_overrides.delete_many({"code": BOARD["code"]})
    fams = fams if fams is not None else ([OLD["family"]] if OLD.get("family") else [])
    for c in ("card1_selections", "card1_vibe_skips", "present_sessions", "pre5_versions", "card1_undo", "card1_audit", "roomplan_edits"):
        db[c].delete_many({"family_id": {"$in": fams}})
    db.projects.delete_many({"id": {"$in": fams}})


if __name__ == "__main__":
    from conftest import client_for
    if "--drop" in sys.argv:  # the standing fixture, by the ids recorded in sel1/fixture.json
        fx = json.load(open("/app/memory/product/sel1/fixture.json"))
        drop(fx["vv"]["borrow"], [fx["older"]["family"]])
    else:
        c = client_for("owner@vvinterio.test")
        fx = make(c)
        add_360(c, fx["vv"]["model"])  # the standing fixture's 3D plan is the real 360 plan PDF (tests cover the GLB poster first)
        print(json.dumps(fx, indent=1, default=str))
