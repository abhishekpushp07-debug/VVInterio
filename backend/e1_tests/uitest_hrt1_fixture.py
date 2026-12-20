"""HRT1 fixture 'uitest HRT1' (its own names — other fixtures' reruns never delete it):
  · VV customer A (a real VV customer, project_scope; flat 103 on the model with Living room + Dining, Sofa / Cushions, patterns), one heart of each kind:
    design, board, vibe, palette, gallery vibe, pattern, product, picture, poster, specific, starter, WoA item, WoA board
  · VV customer B on flat 104, the SAME model, with one different heart (isolation)
  · an older family 'uitest HRT1 Older family' with earlier insp_hearts, favourites, swaps and extras (cloned from an older family's
    flat of the same layout) plus two native hearts (a board and a design) that Heart can move / remove.
Run: python e1_tests/uitest_hrt1_fixture.py  (prints ids)   ·   --drop removes exactly these records."""
import copy
import json
import os
import random
import sys
import uuid

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import client_for  # noqa: E402
from uitest_card1_fixture import db, drop as drop_card1, make as make_card1  # noqa: E402
from uitest_hrt1_ids import ids  # noqa: E402,F401  (re-exported)

NAME = "uitest HRT1"
SRC_FAMILY = "5eb53115e1ce"  # an older family with a chosen look, swaps and favourites (read only — its sels are copied)


def now(i=0):
    return f"2026-12-20T0{i % 10}:00:00+00:00"


def drop_older(name=NAME):
    for f in db.projects.find({"kind": "family", "name": f"{name} Older family", "project_scope": {"$exists": False}}, {"id": 1}):
        for c in ("present_sessions", "card1_selections", "card1_undo", "tv_links"):
            db[c].delete_many({"family_id": f["id"]})
        db.projects.delete_one({"id": f["id"]})


def drop(name=NAME):
    drop_card1(name)
    drop_older(name)


def assets(n):
    return [a["id"] for a in db.assets.find({"variants.card": {"$exists": True}, "mime": {"$regex": "^image/"}}, {"_id": 0, "id": 1}).sort("id", 1).limit(n)]


def sel_row(fid, uid, sid, key, kind, title, aid, room=None, **extra):
    return {"id": uuid.uuid4().hex[:12], "family_id": fid, "unit_id": uid, "key": key, "kind": kind, "title": title, "asset_id": aid, "img": None,
            "room_id": room[0] if room else None, "room": room[1] if room else "Whole home", "category_id": extra.pop("category_id", None),
            "category": extra.pop("category", None), "look": extra.pop("look", None), "source": extra.pop("source", None), "at": now(len(title)), "by": "uitest", "session_id": sid}


def vv_customers(d, name):
    """A and B: real VV customers (project_scope) on flats 103 / 104 of the same tower, both on flat A's model (same-model isolation)."""
    o = client_for("owner@vvinterio.test")
    ref = db.units.find_one({"id": db.projects.find_one({"id": d["families"]["A"]["family"]})["flats"][0]["unit_id"]}, {"_id": 0, "tower_id": 1, "model_id": 1})
    units = {u["number"]: u["id"] for u in db.units.find({"tower_id": ref["tower_id"]}, {"_id": 0, "id": 1, "number": 1})}
    if not {"103", "104"} <= set(units):
        assert o.post(f"/vv/towers/{ref['tower_id']}/paste", json={"text": "103\n104", "anyway": True}).status_code == 200
        units = {u["number"]: u["id"] for u in db.units.find({"tower_id": ref["tower_id"]}, {"_id": 0, "id": 1, "number": 1})}
    assert o.post(f"/vv/towers/{ref['tower_id']}/apply-model", json={"ids": [units["103"], units["104"]], "model_id": ref["model_id"]}).status_code == 200
    out = {}
    for case, num in (("A", "103"), ("B", "104")):
        c = o.post(f"/vv/projects/{d['project']}/customers", json={"name": f"{name} VV {case}", "mobile": f"62{random.SystemRandom().randint(10000000, 99999999)}", "unit_id": units[num]})
        assert c.status_code == 200, c.text
        s = o.post(f"/vv/customers/{c.json()['id']}/present", json={"unit_id": units[num]})
        assert s.status_code == 200, s.text
        sid = s.json().get("id") or s.json().get("session", {}).get("id")
        out[case] = {"family": c.json()["id"], "session": sid, "unit": units[num], "flat": num, "model": ref["model_id"], "meet": f"/vv/meet/{sid}", "present": f"/present/{sid}"}
    return out


def vv_hearts(d, vc):
    a = vc["A"]
    fid, sid, uid = a["family"], a["session"], a["unit"]
    site = d["project"]
    pat = db.vv_items.find_one({"site_id": site, "kind": "pattern", "space_key": "living room"}, {"_id": 0, "id": 1, "space_id": 1, "asset_id": 1}, sort=[("order", 1)])
    sofa = db.vv_items.find_one({"site_id": site, "kind": "product", "name": "Linen sofa"}, {"_id": 0, "id": 1, "cat_id": 1, "asset_id": 1})
    living = pat["space_id"]
    dining = db.vv_items.find_one({"site_id": site, "kind": "pattern", "space_key": "dining"}, {"_id": 0, "space_id": 1})["space_id"]
    L, D = (living, "Living room"), (dining, "Dining")
    im = assets(14)
    rows = [
        sel_row(fid, uid, sid, "design:hrt1-design", "design", "Calm Teak design", im[0], source="InDesign"),
        sel_row(fid, uid, sid, "board:MB-224", "board", "Kerala Teak Courtyard", im[1], L, look=True, source="InDesign"),
        sel_row(fid, uid, sid, "vibe:hrt1-vibe", "vibe", "Sunlit calm vibe", im[2], D, source="InDesign"),
        sel_row(fid, uid, sid, "palette:hrt1-palette", "palette", "Laterite palette", im[3], L, source="InDesign"),
        sel_row(fid, uid, sid, "gallery_vibe:hrt1-gal", "gallery_vibe", "Your home balcony light", im[4], source="Your home gallery"),
        sel_row(fid, uid, sid, f"pattern:{pat['id']}", "pattern", "Living room pattern", pat.get("asset_id"), L),
        sel_row(fid, uid, sid, f"product:{sofa['id']}", "product", "Linen sofa", sofa.get("asset_id"), L, category_id=sofa["cat_id"], category="Sofa"),
        sel_row(fid, uid, sid, "picture:pic:hrt1-pic", "picture", "Brass lamp corner", im[5], L, source="Inspirational"),
        sel_row(fid, uid, sid, "poster:hrt1-poster", "poster", "Monsoon poster", im[6], D, source="Inspirational"),
        sel_row(fid, uid, sid, "specific:hrt1-spec", "specific", "Cane dining chair", im[7], D, source="Inspirational"),
        sel_row(fid, uid, sid, "starter:hrt1-starter", "starter", "Starter reading nook", im[8], L, source="Inspirational"),
        sel_row(fid, uid, sid, "item:hrt1-woa-item", "item", "Art Deco Curved Velvet Sofa", im[9], L, source="World of Aesthetics", category="Sofa"),
        sel_row(fid, uid, sid, "board:hrt1-woa-board", "board", "Velvet lounge board", im[10], D, source="World of Aesthetics"),
    ]
    db.card1_selections.insert_many([dict(r) for r in rows])
    b = vc["B"]
    db.card1_selections.insert_one(sel_row(b["family"], b["unit"], b["session"], "picture:pic:hrt1-b-only", "picture", "Only family B's picture", im[11], L, source="Inspirational"))
    return {**a, "project": site, "rooms": {"Living room": living, "Dining": dining}, "hearts": len(rows), "kinds": sorted({r["kind"] for r in rows})}, b


def older(name=NAME):
    o = client_for("owner@vvinterio.test")
    drop_older(name)
    src = db.projects.find_one({"id": SRC_FAMILY}, {"_id": 0, "sels": 1, "flats": 1})
    su = src["flats"][0]["unit_id"]
    lay = db.units.find_one({"id": su}, {"layout_id": 1})["layout_id"]
    taken = set(db.projects.distinct("flats.unit_id", {"kind": "family"}))
    u = next(x for x in db.units.find({"layout_id": lay}, {"_id": 0, "id": 1, "label": 1}).sort("label", 1) if x["id"] not in taken)
    r = o.post("/families", json={"name": f"{name} Older family", "mobile": f"63{random.SystemRandom().randint(10000000, 99999999)}", "unit_id": u["id"], "consent": True})
    assert r.status_code == 200, r.text
    fid = r.json()["id"]
    sel = copy.deepcopy(src["sels"][su])
    im = assets(20)[14:]
    sel["insp_hearts"] = {f"picture:pic:hrt1-old-{i}": {"kind": "picture", "id": f"pic:hrt1-old-{i}", "title": f"Earlier heart {i + 1}", "asset_id": a,
                                                         "at": now(i), "by": "uitest"} for i, a in enumerate(im[:3])}
    theme = (sel.get("chosen") or {}).get("theme")
    it = db.items.find_one({"approved_themes": theme}, {"_id": 0, "key": 1}) if theme else None
    room = next(iter(sel.get("swaps") or {}), ":").split(":")[0]
    if it and room:
        sel.setdefault("extras", {}).setdefault(room, []).append({"id": uuid.uuid4().hex[:8], "item_key": it["key"], "at": now(5), "by": "uitest"})
    db.projects.update_one({"id": fid}, {"$set": {f"sels.{u['id']}": sel}})  # the fixture's own family — Heart itself never writes sels
    s = o.post(f"/families/{fid}/present").json()
    rooms = o.get(f"/hrt1/{s['id']}/heart").json()["targets"]
    r1, r2 = rooms[0], rooms[1]
    db.card1_selections.insert_many([sel_row(fid, u["id"], s["id"], "board:hrt1-old-board", "board", "Older family's board", im[3], (r1["id"], r1["name"]), source="InDesign"),
                                     sel_row(fid, u["id"], s["id"], "design:hrt1-old-design", "design", "Older family's design", im[4], (r2["id"], r2["name"]), source="InDesign")])
    return {"family": fid, "session": s["id"], "present": f"/present/{s['id']}", "unit": u["id"], "flat": u["label"], "cloned_from": SRC_FAMILY,
            "counts": {"insp_hearts": len(sel["insp_hearts"]), "favourites": len(sel.get("favourites") or []), "swaps": len(sel.get("swaps") or {}),
                       "extras": sum(len(x) for x in (sel.get("extras") or {}).values()), "native": 2}}


def make(name=NAME):
    d = make_card1(name)
    a, b = vv_hearts(d, vv_customers(d, name))
    return {"vv_a": a, "vv_b": b, "older": older(name), "book1": d["families"]["BOOK1"]}


if __name__ == "__main__":
    if "--drop" in sys.argv:
        drop()
        print(json.dumps({"dropped": NAME}))
    else:
        print(json.dumps(make(), indent=1))
