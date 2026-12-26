"""BOOK3 fixture 'uitest BOOK3': the BOOK2 rich VV family (8 rooms, ~40 hearts of every kind, gallery, 2D plan) + 6 Home Jewels,
NOTE1 room / whole-home notes + Remarks, NOTE2 step + item notes, then Confirm (version 1). 0 paid calls.
Run: python e1_tests/uitest_book3_fixture.py   ·   --drop removes exactly these records."""
import io
import json
import os
import sys
import uuid

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import client_for  # noqa: E402
from uitest_book2_fixture import db, drop as drop_book2, make as make_book2  # noqa: E402
from uitest_hrt1_fixture import sel_row  # noqa: E402

NAME = "uitest BOOK3"
OUT = "/app/memory/product/book3/fixture.json"


def drop():
    fids = [f["id"] for f in db.projects.find({"$or": [{"name": {"$regex": f"^{NAME}"}}, {"family.name": {"$regex": f"^{NAME}"}}]}, {"id": 1})]
    for c in ("pre5_versions", "meet3_pdf_jobs", "sum_notes", "sum_notes_audit", "step_notes", "step_notes_audit", "book2_options"):
        db[c].delete_many({"family_id": {"$in": fids}})
    drop_book2(NAME)


CLASS = ["living", "dining", "master_bedroom", "kids", "bedroom", "kitchen_l", "study", "balcony"]


def photos():
    """Real approved room photographs per room (BOOK2's room order): 5 for the hearts + a 6th for the model's gallery photo of that room."""
    hearts, gallery = [], []
    for c in CLASS:
        ok = []
        for p in db.pictures.find({"room_class": c, "status": "Approved", "asset_id": {"$ne": None}}, {"_id": 0, "asset_id": 1}).sort("id", 1):
            if db.assets.find_one({"id": p["asset_id"], "variants.large": {"$exists": True}}, {"_id": 1}):
                ok.append(p["asset_id"])
            if len(ok) == 6:
                break
        hearts += ok[:5]
        gallery.append(ok[5])
    return hearts, gallery


def photo_bytes(aid):
    sys.path.insert(1, "/app/backend")
    from storage import get_object
    a = db.assets.find_one({"id": aid}, {"_id": 0, "variants": 1})
    return get_object((a["variants"].get("large") or a["variants"]["original"])["path"])[0]


def plan_png(names):
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new("RGB", (1800, 1200), (250, 248, 243))
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype("/usr/share/fonts/truetype/freefont/FreeSans.ttf", 34)
    boxes = [(80, 80, 760, 620), (760, 80, 1180, 420), (1180, 80, 1720, 620), (760, 420, 1180, 760), (80, 620, 560, 1120), (1180, 620, 1720, 900), (560, 760, 1180, 1120), (1180, 900, 1720, 1120)]
    for (x0, y0, x1, y1), n in zip(boxes, names):
        d.rectangle([x0, y0, x1, y1], outline=(60, 56, 50), width=10)
        d.text((x0 + 30, y0 + 30), n[:22], fill=(60, 56, 50), font=f)
    b = io.BytesIO()
    im.save(b, "PNG")
    return b.getvalue()


def real_looks(fid, uid):
    """Look hearts get real InDesign style names (their pictures stay the room's own photos), so each room's look line reads like a real family's."""
    names = [x["name"] for x in db.indesign_styles.find({}, {"_id": 0, "name": 1}).sort("id", 1)]
    rows = db.card1_selections.find({"family_id": fid, "unit_id": uid, "kind": {"$in": ["design", "board", "vibe", "palette"]}}, {"_id": 0, "id": 1}).sort("key", 1)
    for i, r in enumerate(rows):
        db.card1_selections.update_one({"id": r["id"]}, {"$set": {"title": names[i % len(names)]}})


def make():
    import uitest_book2_fixture as b2
    pool, gal = photos()
    b2.good_assets = lambda n: (pool * 2)[:n]
    real_png = b2.png
    b2.png = lambda seed, w=1600, h=1000, label="": plan_png(b2.ROOMS) if seed == 900 else photo_bytes(gal[seed - 500]) if 500 <= seed < 508 else real_png(seed, w, h, label)
    d = make_book2(NAME)
    a = d["vv_a"]
    o = client_for("owner@vvinterio.test")
    sid, fid, uid = a["session"], a["family"], a["unit"]
    real_looks(fid, uid)
    rooms = {r["name"]: r["id"] for r in o.get(f"/note1/{sid}").json()["rooms"] if r["id"] != "whole"}
    jw = list(db.hj_items.find({"status": "approved", "asset_id": {"$ne": None}, "uitest": {"$exists": False}, "source": {"$ne": "pinterest"}},
                               {"_id": 0, "id": 1, "jewel_title": 1, "asset_id": 1}).sort("id", 1).limit(6))
    names = list(rooms)
    db.card1_selections.insert_many([sel_row(fid, uid, sid, f"jewel:{j['id']}", "jewel", j.get("jewel_title") or "Home jewel", j["asset_id"],
                                             (rooms[names[i % 3]], names[i % 3]), source="Home Jewels") for i, j in enumerate(jw)])
    notes = {names[0]: ["Keep the sofa wall calm — one large artwork only", "Family wants warm 2700K lights in the evening", "TV unit must hide the set-top box and wires"],
             names[2]: ["Wardrobe shutters in a soft fluted finish", "Mrs Sharma prefers a reading corner by the window"],
             names[5]: ["Tall unit for the microwave and OTG", "Quartz top in a light colour, no high gloss"]}
    for n, pts in notes.items():
        assert o.put(f"/note1/{sid}/{rooms[n]}", json={"points": pts}).status_code == 200
    assert o.put(f"/note1/{sid}/whole", json={"points": ["Brass and cane accents through the home", "Low-maintenance finishes — two young children"]}).status_code == 200
    assert o.put(f"/note1/{sid}/remarks", json={"points": ["Site measurement on Saturday", "Share the final book with both parents on WhatsApp"]}).status_code == 200
    for step, room, pts in (("indesign", "whole", ["They liked the warm teak looks the most"]), ("colours", rooms[names[0]], ["Sage and ivory for the living room"]),
                            ("products", rooms[names[2]], ["King bed, storage underneath"]), ("jewels", "whole", ["Brass pieces over ceramic ones"])):
        assert o.put(f"/note2/{sid}/step", json={"step": step, "room": room, "points": pts}).status_code == 200
    its = list(db.card1_selections.find({"family_id": fid, "unit_id": uid, "room_id": {"$ne": None}}, {"_id": 0, "key": 1, "title": 1, "room_id": 1}).sort("key", 1).limit(4))
    for i, it in enumerate(its):
        assert o.put(f"/note2/{sid}/item", json={"key": it["key"], "title": it["title"], "text": f"Family note {i + 1}: keep this one", "step": "heart", "room": it["room_id"]}).status_code == 200
    r = o.post(f"/card1/{sid}/confirm", json={"anyway": True}, timeout=120)
    assert r.status_code == 200, r.text[:300]
    v = db.pre5_versions.find_one({"family_id": fid, "unit_id": uid}, {"_id": 0, "id": 1, "n": 1}, sort=[("n", -1)])
    out = {"family": fid, "unit": uid, "session": sid, "version": v["id"], "n": v["n"], "jewels": len(jw), "rooms": names, "model": d["model"], "run": uuid.uuid4().hex[:6]}
    json.dump(out, open(OUT, "w"), indent=1)
    return out


if __name__ == "__main__":
    if "--drop" in sys.argv:
        drop()
        print(json.dumps({"dropped": NAME}))
    else:
        print(json.dumps(make(), indent=1))
