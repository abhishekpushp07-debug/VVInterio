"""Phase 4B rev 2 API tests: masters (project · tower · flat), flat profile, InDesign styles + recipes, looks, matrix, flat view, prices."""
import os
import sys
import time
from decimal import ROUND_HALF_UP, Decimal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from smoke_api import call, login  # noqa: E402

import pytest  # noqa: E402
from dotenv import load_dotenv  # noqa: E402
from pymongo import MongoClient  # noqa: E402

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


def live(theme=None):  # ID2: InDesign now has 24 numbered designs per level; looks are made for every Live design (was 5 styles per level)
    return db.indesign_styles.count_documents({"status": {"$ne": "Draft"}, **({"theme": theme} if theme else {})})
D = login("designer@vvinterio.test")
P = login("publisher@vvinterio.test")
REC = "modern-2:living"


def proj(name):
    return next(s for s in call("GET", "/masters/projects", token=D)[1]["projects"] if s["name"] == name)


def ftype(sid, code):
    return next(f for f in call("GET", f"/societies/{sid}", token=D)[1]["flat_types"] if f["code"] == code)


@pytest.fixture(scope="module", autouse=True)
def cleanup():
    snap = {p["id"]: p.get("draft_rev") for p in db.packages.find({}, {"_id": 0, "id": 1, "draft_rev": 1})}
    rec = db.room_styles.find_one({"id": REC}, {"_id": 0})
    yield
    gm = db.sites.find_one({"name": "Green Meadows"})
    for t in db.towers.find({"site_id": gm["id"], "code": {"$in": ["I", "J", "K"]}}):
        ids = [u["id"] for u in db.units.find({"tower_id": t["id"]})]
        db.projects.delete_many({"unit_id": {"$in": ids}})
        db.units.delete_many({"tower_id": t["id"]})
        db.floors.delete_many({"tower_id": t["id"]})
        db.towers.delete_one({"id": t["id"]})
    for lay in db.layouts.find({"name": {"$regex": "^TEST P4B"}}):
        for p in db.packages.find({"layout_id": lay["id"]}):
            db.package_revs.delete_many({"package_id": p["id"]})
            db.packages.delete_one({"id": p["id"]})
        db.layout_revs.delete_many({"layout_id": lay["id"]})
        db.layouts.delete_one({"id": lay["id"]})
    for pid, d in snap.items():
        p = db.packages.find_one({"id": pid})
        if p and p.get("draft_rev") != d:
            db.package_revs.delete_many({"package_id": pid, "status": "draft", "rev": {"$ne": d}})
            db.packages.update_one({"id": pid}, {"$set": {"draft_rev": d}})
    db.room_styles.replace_one({"id": REC}, rec)
    db.units.update_many({"label": "C-1102", "site_id": gm["id"]}, {"$unset": {"area_overrides": ""}})


def test_projects_and_search():
    a, g = proj("Aranya Heights"), proj("Green Meadows")
    assert (a["towers"], a["flats"], a["flat_types"]) == (3, 528, 25) and (g["towers"], g["flats"], g["flat_types"]) == (8, 512, 6)
    assert [x["name"] for x in call("GET", "/masters/projects?q=AH", token=D)[1]["projects"]] == ["Aranya Heights"]
    for q in ("C-1102", "1102%20C", "Green%20Meadows%201102"):
        hits = call("GET", f"/masters/search?q={q}", token=D)[1]["flats"]
        assert hits[0]["project"] == "Green Meadows" and any(h["label"] == "C-1102" and h["flat_type_name"] == "3 BHK Type C" for h in hits)
    assert call("GET", "/masters/search?q=Green%20Meadows%20C%201102", token=D)[1]["flats"][0]["label"] == "C-1102"


def test_tower_generation_skip_and_regenerate():
    gid = proj("Green Meadows")["id"]
    spec = {"code": "I", "name": "Iris", "floor_from": 1, "floor_to": 6, "flats_per_floor": 4, "stacks": {"01": "2A", "02": "3C", "03": "3D", "04": "2A"}}
    pv = call("POST", f"/masters/projects/{gid}/towers", spec, D)[1]
    assert pv["total"] == 24 and pv["counts"] == {"2A": 12, "3C": 6, "3D": 6} and not pv["applied"]
    ap = call("POST", f"/masters/projects/{gid}/towers", {**spec, "confirm": True}, D)[1]
    assert ap["created"] == 24 and db.units.count_documents({"site_id": gid, "label": {"$regex": "^I-"}}) == 24
    j = call("POST", f"/masters/projects/{gid}/towers", {"code": "J", "name": "Jasmine", "floor_from": 1, "floor_to": 15, "skip": [13], "flats_per_floor": 4,
                                                          "stacks": {"01": "2A"}, "special": [{"label": "Ref", "after": 7}], "confirm": True}, D)[1]
    assert j["total"] == 56 and "13" not in j["floors"] and "Ref" in j["special_floors"]
    assert not db.units.find_one({"site_id": gid, "label": {"$regex": "^J-13"}})
    pr = call("POST", "/projects", {"name": "TEST P4B I-101", "unit": db.units.find_one({"site_id": gid, "label": "I-101"})["id"], "theme": "modern"}, D)
    assert pr[0] == 200
    re_ = call("POST", f"/masters/projects/{gid}/towers", {**spec, "stacks": {**spec["stacks"], "01": "2B"}, "confirm": True}, D)[1]
    assert re_["diff"]["retype"] == 5 and [c["label"] for c in re_["diff"]["conflicts"]] == ["I-101"]
    t2a, t2b = ftype(gid, "2A")["id"], ftype(gid, "2B")["id"]
    assert db.units.find_one({"site_id": gid, "label": "I-101"})["layout_id"] == t2a and db.units.find_one({"site_id": gid, "label": "I-201"})["layout_id"] == t2b


def test_csv_import_and_status():
    gid = proj("Green Meadows")["id"]
    call("POST", f"/masters/projects/{gid}/towers", {"code": "K", "name": "Kadamb", "floor_from": 1, "floor_to": 1, "flats_per_floor": 1, "stacks": {"01": "2A"}, "confirm": True}, D)
    csv_ = "tower,floor,number,flat_type,status\nK,2,201,2A,Available\nK,2,202,3C,Sold\nK,3,301,3D,\nK,3,302,2B,Our client\nK,3,303,ZZ,Available"
    pv = call("POST", f"/masters/projects/{gid}/flats/import", {"csv": csv_}, D)[1]
    assert len(pv["valid"]) == 4 and len(pv["errors"]) == 1 and "Unknown flat type ZZ" in pv["errors"][0]["reason"]
    assert call("POST", f"/masters/projects/{gid}/flats/import", {"csv": csv_, "confirm": True}, D)[1]["imported"] == 4
    f = db.units.find_one({"site_id": gid, "label": "K-202"})
    assert f["status"] == "Sold" and call("PATCH", f"/masters/flats/{f['id']}", {"status": "Handed over"}, D)[1]["status"] == "Handed over"
    assert call("PATCH", f"/masters/flats/{f['id']}", {"status": "Gone"}, D)[0] == 400
    ex = call("PATCH", f"/masters/flats/{f['id']}", {"mirrored": True, "duplex_with": "K-302"}, D)[1]
    assert ex["exceptions"] == {"mirrored": True, "duplex_with": "K-302"} and db.units.find_one({"id": f["id"]})["verified"] is False
    ov = call("PATCH", f"/masters/flats/{f['id']}", {"flat_type": "3D"}, D)[1]
    assert ov["flat_type"]["code"] == "3D" and ov["exceptions"]["type_override"] == "3D"


def test_flat_type_rules():
    gid, aid = proj("Green Meadows")["id"], proj("Aranya Heights")["id"]
    body = {"code": "3C", "name": "TEST P4B dup", "bhk": "3 BHK", "carpet_sqft": 1400, "rooms": [{"name": "Living", "area_type": "living", "L": 15, "W": 12}]}
    s, e = call("POST", f"/societies/{gid}/flat-types", body, D)
    assert s == 409 and e["error"]["message"] == "This flat type code is already used in this project"
    s, ok = call("POST", f"/societies/{aid}/flat-types", body, D)
    assert s == 200
    db.layout_revs.delete_many({"layout_id": ok["id"]})
    db.layouts.delete_one({"id": ok["id"]})
    ft = call("GET", f"/flat-types/{ftype(gid, '3D')['id']}", token=D)[1]
    assert all(r["area_type"] and r["size"]["L"] for r in ft["rooms"]) and any(r["area_name"] == "Study / home office" for r in ft["rooms"])


def test_profile_quick_entry_and_overrides():
    gid = proj("Green Meadows")["id"]
    pf = call("GET", f"/masters/projects/{gid}/towers/C/flats/1102", token=D)[1]
    assert pf["flat_type"]["code"] == "3C" and pf["carpet_sqft"] == 1450 and pf["facing"] and pf["ceiling_ft"] == 10 and not pf["carpet_flag"]
    s, e = call("GET", f"/masters/projects/{gid}/towers/C/flats/1199", token=D)
    assert s == 404 and e["error"]["message"].startswith("Flat 1199 is not in Tower C — nearest:")
    m = call("GET", f"/societies/{gid}/matrix", token=D)[1]
    cell = next(c for r in m["rows"] if r["code"] == "3C" for g in r["categories"] if g["theme"] == "minimal" for c in g["cells"] if c["style_id"] == "minimal-1")
    before = call("GET", f"/societies/{gid}/flats/C-1102?theme=minimal", token=D)[1]["styles"][0]["price"]
    mbr = next(a for a in pf["areas"] if a["area_type"] == "master_bedroom")
    after = call("PATCH", f"/masters/flats/{pf['id']}/areas/{mbr['room_id']}", {"L": mbr["L"] + 6, "W": mbr["W"] + 4}, D)[1]
    assert next(a for a in after["areas"] if a["room_id"] == mbr["room_id"])["differs"]
    other = call("GET", f"/masters/projects/{gid}/towers/C/flats/1202", token=D)[1]
    assert not any(a["differs"] for a in other["areas"])
    view = call("GET", f"/societies/{gid}/flats/C-1102?theme=minimal", token=D)[1]
    assert view["styles"][0]["price"]["high"] > before["high"] == cell["price"]["high"]


def test_styles_and_recipes():
    st = call("GET", "/indesign-styles", token=D)[1]
    assert st["count"] == 72 and [c["label"] for c in st["categories"]] == ["Minimal", "Modern", "Luxe"]
    assert [s["anchor"] for s in st["categories"][1]["styles"] if s["order"] <= 5] == ["M51", "M16", "M35", "M60", "M39"]  # ID2: designs 01–05 = the original styles
    for c in st["categories"]:
        for s in c["styles"]:
            assert s["name"] and len(s["story"]) == 2 and (not s.get("anchor") or "green" not in (db.boards.find_one({"code": s["anchor"]}).get("collection") or "").lower())
    m = call("GET", "/room-recipes", token=D)[1]
    assert m["counts"]["Ready"] == 20 * db.indesign_styles.count_documents({}) and m["violations"] == 0
    r = call("GET", "/room-recipes/modern-1:master_bedroom", token=D)[1]
    names = {s["name"]: s for s in r["slots"]}
    assert r["style"]["name"] == "Graphite Line" and {"Bed (King)", "Bedside tables", "Full-wall wardrobe", "Dresser", "False ceiling"} <= set(names)
    assert names["Full-wall wardrobe"]["size_rule"]["type"] == "wall" and names["False ceiling"]["size_rule"]["type"] == "area"
    o = call("GET", "/room-recipes/modern-1:master_bedroom/options?families=beds,sofas", token=D)[1]
    assert o["not_suited"] == ["sofas"] and all("modern" in db.items.find_one({"key": i["key"]})["approved_themes"] for i in o["items"])


def test_fifteen_looks_and_no_duplicates():
    gid = proj("Green Meadows")["id"]
    rooms = [{"name": "Master bedroom", "area_type": "master_bedroom", "L": 15, "W": 12}, {"name": "Bedroom 2", "area_type": "bedroom", "L": 12, "W": 10},
             {"name": "Living", "area_type": "living", "L": 18, "W": 12}, {"name": "Dining", "area_type": "dining", "L": 10, "W": 9},
             {"name": "Kitchen", "area_type": "kitchen", "L": 10, "W": 8}, {"name": "Balcony", "area_type": "balcony", "L": 10, "W": 5}]
    ft = call("POST", f"/societies/{gid}/flat-types", {"code": "9Z", "name": "TEST P4B six rooms", "bhk": "2 BHK", "carpet_sqft": 700, "rooms": rooms}, D)[1]
    t0 = time.time()
    r = call("POST", f"/flat-types/{ft['id']}/looks", {}, D)[1]
    assert time.time() - t0 < 30 and r["created"] + r["skipped"] == live() == len(r["looks"])
    # QA1 (isolation): the HOT1 background preparer may still be filling the looks it created first — wait for it
    orig = lambda r: [x for x in r["looks"] if x.get("incomplete") and int(x["style_id"].split("-")[1]) <= 5]  # noqa: E731  (ID2 designs 6+ may lack items)
    for _ in range(40):
        if not orig(r):
            break
        time.sleep(1)
        r = call("POST", f"/flat-types/{ft['id']}/looks", {}, D)[1]
    assert not orig(r), orig(r)[:2]
    rev = call("GET", f"/packages/{r['looks'][7]['package_id']}", token=D)[1]["revision"]
    w = next(s for s in next(x for x in rev["rooms"] if x["room_id"] == "MBR01")["slots"] if s["id"] == "wardrobe")
    assert w["size"]["qty"] == 15 * 7
    assert call("POST", f"/flat-types/{ft['id']}/looks", {}, D)[1]["skipped"] == live() and db.packages.count_documents({"layout_id": ft["id"]}) == live()
    rd = call("GET", f"/flat-types/{ftype(gid, '3C')['id']}/readiness?theme=modern", token=D)[1]
    orig = {x["name"] for x in db.indesign_styles.find({"theme": "modern", "order": {"$lte": 5}}, {"name": 1})}
    # ID2: among the 5 original designs only kitchens repeat; the 19 new designs may reuse a hero piece (catalogue depth, reported in readiness)
    assert len(rd["styles"]) == live("modern") and all(d["area_type"] == "kitchen" for d in rd["duplicates"] if len(set(d["styles"]) & orig) > 1)


def test_bulk_activate():
    gid = proj("Green Meadows")["id"]
    assert call("POST", f"/societies/{gid}/looks/activate", token=D)[0] == 403
    r = call("POST", f"/societies/{gid}/looks/activate", token=P)[1]
    ph = next(x for x in r["not_ready"] if x["flat_type"] == "PH" and x["style"] == "Champagne Mist")
    assert any("Terrace has no included default" in w for w in ph["reasons"])
    assert {x["flat_type"] for x in r["activated"]} == {"9Z"}


def test_override_and_recipe_update():
    gid = proj("Green Meadows")["id"]
    t3c = ftype(gid, "3C")
    pk = next(p for p in call("GET", f"/packages?layout={t3c['key']}&theme=modern", token=D)[1]["packages"] if p["style_id"] == "modern-2")
    active_before = db.package_revs.find_one({"package_id": pk["id"], "rev": pk["active_rev"]}, {"_id": 0, "rooms": 1})
    d = call("POST", f"/packages/{pk['id']}/revisions", token=D)[1]["revision"]
    sofa = next(s for s in next(x for x in d["rooms"] if x["room_id"] == "LIV01")["slots"] if s["id"] == "sofa")
    alts = call("GET", f"/package-revs/{d['id']}/rooms/LIV01/slots/sofa/eligible", token=D)[1]["items"]
    mine = next(i["key"] for i in alts if i["key"] != sofa["included"]["item_key"])
    body = {k: sofa[k] for k in ("id", "name", "families", "required", "count", "unit", "pieces_per_set", "constraints", "empty_extra", "components", "kind")}
    assert call("POST", f"/package-revs/{d['id']}/rooms/LIV01/slots", {**body, "included": {"item_key": mine, "variant_id": None}}, D)[0] == 200
    rc = call("GET", f"/room-recipes/{REC}", token=D)[1]
    s0 = next(s for s in rc["slots"] if s["id"] == "sofa")
    new = next(i["key"] for i in call("GET", f"/room-recipes/{REC}/options?families=sofas", token=D)[1]["items"] if i["key"] not in (s0["included"]["item_key"], mine))
    keep = {k: s0[k] for k in ("id", "name", "families", "required", "count", "unit", "pieces_per_set", "size_rule", "rate_ref", "kind", "components")}
    assert call("POST", f"/room-recipes/{REC}/slots", {**keep, "included": {"item_key": new, "variant_id": None}}, D)[0] == 200
    try:
        lu = call("GET", f"/room-recipes/{REC}/looks", token=D)[1]
        def holds_new(x):  # QA1 (c): looks made by earlier runs while the recipe already had `new` (this test toggles between two sofas) are rightly up to date
            p = db.packages.find_one({"id": x["package_id"]})
            r = db.package_revs.find_one({"package_id": p["id"], "rev": p.get("draft_rev") or p.get("active_rev")}) or {}
            return any(sl.get("style_slot") == "sofa" and (sl.get("included") or {}).get("item_key") == new for rm in r.get("rooms", []) for sl in rm["slots"])
        assert lu["updates_available"] >= 30 and all(x["update_available"] or holds_new(x) for x in lu["looks"] if x["package_id"] != pk["id"])
        other = next(x for x in lu["looks"] if x["flat_type"] == "2A")
        ap = call("POST", f"/room-recipes/{REC}/apply", {"package_ids": [pk["id"], other["package_id"]]}, D)[1]["applied"]
        assert len(ap) == 2
        s3c = next(s for s in next(x for x in call("GET", f"/packages/{pk['id']}", token=D)[1]["revision"]["rooms"] if x["room_id"] == "LIV01")["slots"] if s["id"] == "sofa")
        assert s3c["included"]["item_key"] == mine and s3c["overridden"]
        o = call("GET", f"/packages/{other['package_id']}", token=D)[1]["revision"]
        assert o["status"] == "draft" and next(s for s in next(x for x in o["rooms"] if x["area_type"] == "living")["slots"] if s["id"] == "sofa")["included"]["item_key"] == new
        assert db.package_revs.find_one({"package_id": pk["id"], "rev": pk["active_rev"]}, {"_id": 0, "rooms": 1}) == active_before
        drafts = {x["package_id"] for x in lu["looks"] if db.packages.find_one({"id": x["package_id"]}).get("draft_rev")}
        assert {a["package_id"] if isinstance(a, dict) else a for a in ap} <= drafts or len(drafts) >= 2  # QA1 (isolation): HOT1 may hold other drafts too
    finally:  # QA1 (c): put the seeded recipe sofa back — left changed, it duplicated another original style's hero sofa (test_fifteen_looks_and_no_duplicates)
        call("POST", f"/room-recipes/{REC}/slots", {**keep, "included": s0["included"]}, D)


def test_matrix_flat_view_and_l05():
    aid, gid = proj("Aranya Heights")["id"], proj("Green Meadows")["id"]
    t0 = time.time()
    m = call("GET", f"/societies/{aid}/matrix", token=D)[1]
    assert time.time() - t0 < 5 and len(m["rows"]) == 25 and m["coverage"] == {"active": 25 * live(), "cells": 25 * live()}
    for c in (c for r in m["rows"] for g in r["categories"] for c in g["cells"]):
        assert c["rooms_filled"] == c["rooms_in_scope"] and c["cover_asset"] and c["price"]["low"] > 0 and c["price_label"] == "Indicative — GST extra — before site measurement"
    l05 = next(r for r in m["rows"] if r["code"] == "L05")
    modern = next(g for g in l05["categories"] if g["theme"] == "modern")["cells"][0]
    assert modern["style"] == "Graphite Line" and modern["package_id"] == db.packages.find_one({"layout_key": "L05", "theme": "modern", "style_no": 1})["id"]
    v = call("GET", f"/societies/{gid}/flats/C-1102?theme=modern", token=D)[1]
    assert v["flat_type"]["name"] == "3 BHK Type C" and [c["label"] for c in v["categories"]] == ["Minimal", "Modern", "Luxe"] and len(v["styles"]) == live("minimal")
    for s in v["styles"]:
        assert s["prepared"] and s["price"]["low"] > 0 and all(r["cover"]["kind"] in ("board", "render") for r in s["rooms"])
    ref = next(r["cover"]["reference"] for r in v["styles"][0]["rooms"] if r["cover"].get("reference"))
    assert ref["label"] == "Illustrative reference"
    ph = call("GET", f"/societies/{gid}/flats/A-1801?theme=royal", token=D)[1]
    assert [s["prepared"] for s in ph["styles"]][:5] == [False, True, True, True, True] and ph["styles"][0]["message"] == "This look is being prepared"


def rate(rb, ref, level, key):
    if ref == "ceiling":
        d = next((x for x in rb["ceiling"]["designs"] if x["key"] == key), None)
        return d if d else rb["ceiling"]["levels"][level]
    node = rb
    for part in ref.split("."):
        node = next(x for x in node if x.get("key") == part) if isinstance(node, list) else node[part]
    return node.get("rates", node)[level]


def test_price_recompute_and_sweeps():
    rb = db.rate_books.find_one({"version": db.rate_meta.find_one({"id": "rates"})["current"]})["data"]
    m = call("GET", f"/societies/{proj('Green Meadows')['id']}/matrix", token=D)[1]
    for c in (m["rows"][0]["categories"][0]["cells"][0], m["rows"][2]["categories"][1]["cells"][3], m["rows"][4]["categories"][2]["cells"][4]):
        p = call("GET", f"/packages/{c['package_id']}/indicative-price", token=D)[1]
        for k in ("low", "high"):
            mine = sum(round(x["qty"] * rate(rb, x["rate_ref"], p["theme"], x["item_key"])[k]) for x in p["lines"])
            step = Decimal(rb["round_to_paise"])
            assert int((Decimal(mine) * p["city_factor_pct"] / 100 / step).quantize(Decimal("1"), rounding=ROUND_HALF_UP) * step) == c["price"][k] == p["total"][k]
    for p in db.packages.find({"active_rev": {"$ne": None}, "style_id": {"$ne": None}}):
        lay = db.layouts.find_one({"id": p["layout_id"]})
        if not lay or str(lay.get("name", "")).startswith("TEST"):
            continue
        lr = db.layout_revs.find_one({"layout_id": lay["id"], "rev": lay["current_rev"]})
        scope = {x["id"] for x in lr["rooms"] if x.get("in_scope_default", True)}
        for room in db.package_revs.find_one({"package_id": p["id"], "rev": p["active_rev"]})["rooms"]:
            if room["room_id"] in scope:
                assert any((x.get("included") or {}).get("item_key") for x in room["slots"]), (lay["key"], p["style_id"], room["room_id"])


def test_phase4_unchanged_and_luxe():
    assert call("GET", "/layout-grid", token=D)[1]["cell_count"] == 75
    assert call("GET", "/units/B-502", token=D)[1]["layout_rev"] == 2
    assert next(t for t in call("GET", "/themes", token=D)[1]["themes"] if t["code"] == "royal")["label"] == "Luxe"
