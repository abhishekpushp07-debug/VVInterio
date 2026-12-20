"""uitest SEL1 — a VV flat (Living room board whose style lists sofa, coffee table and rug; a hearted Specific sofa; the rug unticked)
and an older family (chosen look, one swap, one off, a hearted coffee table). Run: python uitest_sel1_fixture.py [--drop]"""
import json
import os
import sys
import uuid
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from uitest_card1_fixture import db  # noqa: E402

BOARD = {"id": "uitest-sel1-board", "code": "USEL1", "name": "uitest SEL1 board", "style": "uitest SEL1", "hidden": True, "test_only": True, "status": "hidden",
         "furniture": ["Rounded linen sofa", "Glass coffee table", "Jute rug"], "lighting": [], "decor": []}
OLD = {"family": "usel1-older", "unit": "usel1-older-unit", "session": "usel1-older-s", "rev": "8af6f9cd58f7", "package": "449e6382b201"}
NOW = lambda: datetime.now(timezone.utc).isoformat()


def make(o):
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
    assert o.post(f"/card1/{sid}/heart", json={"key": "board:USEL1", "kind": "board", "title": BOARD["name"], "rooms": [living], "look": True}).status_code == 200
    assert o.post(f"/card1/{sid}/heart", json={"key": "specific:usel1-sofa", "kind": "specific", "title": "uitest Specific sofa", "asset_id": pic, "rooms": [living]}).status_code == 200
    assert o.post(f"/roomplan/{sid}/skip", json={"room_id": living, "category": "rug", "item_ref": "board:USEL1:2"}).status_code == 200
    aranya = db.sites.find_one({"name": "Aranya Heights"}, {"_id": 0, "id": 1})
    db.units.insert_one({"id": OLD["unit"], "site_id": aranya["id"], "label": "uitest SEL1 A-1", "layout_id": "f89bb95d1957", "test_only": True})
    db.projects.insert_one({"id": OLD["family"], "kind": "family", "name": "uitest SEL1 older family", "test_only": True, "created_at": NOW(),
                            "flats": [{"unit_id": OLD["unit"], "label": "uitest SEL1 A-1", "project": aranya}],
                            "sels": {OLD["unit"]: {"chosen": {"style_id": "minimal-2", "package_id": OLD["package"], "rev_id": OLD["rev"], "theme": "minimal"},
                                                   "swaps": {"LIV:sofa": {"item_key": "sofas:10", "by": "uitest", "at": NOW()}}, "dropped": ["LIV:tv"]}}})
    db.present_sessions.insert_one({"id": OLD["session"], "family_id": OLD["family"], "unit_id": OLD["unit"], "started_at": NOW(), "ended_at": None, "test_only": True, "by": "uitest"})
    db.card1_selections.insert_one({"id": uuid.uuid4().hex[:12], "family_id": OLD["family"], "unit_id": OLD["unit"], "key": "item:coffee:10", "kind": "item", "title": "uitest Hearted coffee table",
                                    "asset_id": pic, "room_id": "LIV", "room": "Living", "category": "Coffee table", "at": NOW(), "by": "uitest", "session_id": OLD["session"], "source": "Pool"})
    return {"vv": {**v, "session": sid, "living": living, "borrow": b}, "older": OLD}


def drop(b=None):
    if b:
        from gal2_borrow import give_back
        db.card1_vibe_skips.delete_many({"family_id": {"$in": b["families"]}})
        give_back(b)
    db.boards.delete_many({"id": BOARD["id"]})
    for c in ("card1_selections", "card1_vibe_skips", "present_sessions", "pre5_versions"):
        db[c].delete_many({"family_id": OLD["family"]})
    db.projects.delete_many({"id": OLD["family"]})
    db.units.delete_many({"id": OLD["unit"]})


if __name__ == "__main__":
    from conftest import client_for
    print(json.dumps(make(client_for("owner@vvinterio.test")), indent=1, default=str) if "--drop" not in sys.argv else drop())
