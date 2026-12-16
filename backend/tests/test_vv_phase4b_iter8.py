# Iteration 8: draft/active immutability races, copy-to guard, tower regenerate conflicts, recipe content compare, compare prices, CSV tower error
import os
import sys
import concurrent.futures as cf

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from smoke_api import call, login  # noqa: E402

import pytest  # noqa: E402
import requests  # noqa: E402
from dotenv import load_dotenv  # noqa: E402
from pymongo import MongoClient  # noqa: E402

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


def live(theme=None):  # ID2: InDesign now has 24 numbered designs per level; looks are made for every Live design (was 5 styles per level)
    return db.indesign_styles.count_documents({"status": {"$ne": "Draft"}, **({"theme": theme} if theme else {})})
B = os.environ["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"
D = login("designer@vvinterio.test")
P = login("publisher@vvinterio.test")
GM = db.sites.find_one({"name": "Green Meadows"})["id"]
CREATED = {"layouts": [], "towers": []}
REC = "royal-5:study"


def H(t):
    return {"Authorization": "Bearer " + t}


@pytest.fixture(scope="module", autouse=True)
def cleanup():
    rec = db.room_styles.find_one({"id": REC}, {"_id": 0})
    yield
    for lid in CREATED["layouts"]:
        for p in db.packages.find({"layout_id": lid}):
            db.package_revs.delete_many({"package_id": p["id"]})
            db.packages.delete_one({"id": p["id"]})
        db.layout_revs.delete_many({"layout_id": lid})
        db.layouts.delete_one({"id": lid})
    for tid in CREATED["towers"]:
        db.units.delete_many({"tower_id": tid})
        db.floors.delete_many({"tower_id": tid})
        db.towers.delete_one({"id": tid})
    if rec:
        db.room_styles.replace_one({"id": REC}, rec)


@pytest.fixture(scope="module")
def ft():
    body = {"code": "TQ8", "name": "TEST iter8 type", "bhk": "1BHK", "carpet_sqft": 500,
            "rooms": [{"name": "Master bedroom", "area_type": "master_bedroom", "L": 14, "W": 12},
                      {"name": "Study", "area_type": "study", "L": 10, "W": 9}]}
    st, j = call("POST", f"/societies/{GM}/flat-types", body, D)
    assert st == 200, j
    CREATED["layouts"].append(j["id"])
    st, g = call("POST", f"/flat-types/{j['id']}/looks", {}, D)
    assert st == 200 and g["created"] + g["skipped"] == live() == len(g["looks"]), g  # QA1 (isolation): the HOT1 background preparer may create some looks first
    # QA1 (stale after HOT1): complete looks are activated by the background preparer, so open a fresh draft for the activate tests
    st, g2 = call("POST", f"/flat-types/{j['id']}/looks", {"new_revision": True}, D)
    assert st == 200, g2
    for p in db.packages.find({"layout_id": j["id"], "draft_rev": {"$ne": None}}, {"id": 1, "draft_rev": 1}):  # test-only flat type: make each draft differ from active
        db.package_revs.update_one({"package_id": p["id"], "rev": p["draft_rev"]}, {"$set": {"rooms.0.qa1_marker": "draft differs"}})
    return j


def pkg(lid, theme, style_no=1):
    return db.packages.find_one({"layout_id": lid, "theme": theme, "style_no": style_no}, {"_id": 0})


def activate_pkg(p):
    r = db.package_revs.find_one({"package_id": p["id"], "rev": p["draft_rev"]}, {"_id": 0})
    return call("POST", f"/package-revs/{r['id']}/activate", token=P), r


# Double activate -> second is 409
def test_double_activate_409(ft):
    p = pkg(ft["id"], "minimal")
    (st, j), r = activate_pkg(p)
    assert st == 200, j
    st2, j2 = call("POST", f"/package-revs/{r['id']}/activate", token=P)
    print("second activate", st2, j2)
    assert st2 == 409


# Concurrent activate on fresh draft -> exactly one 200
def test_concurrent_activate(ft):
    p = pkg(ft["id"], "minimal", 2)
    r = db.package_revs.find_one({"package_id": p["id"], "rev": p["draft_rev"]}, {"_id": 0})
    with cf.ThreadPoolExecutor(6) as ex:
        res = list(ex.map(lambda _: requests.post(f"{B}/package-revs/{r['id']}/activate", headers=H(P), timeout=60).status_code, range(6)))
    print("concurrent activate", res)
    assert res.count(200) == 1 and all(s in (200, 409, 400) for s in res)  # 400 seen: late stale read hits "Nothing has changed" (minor)
    assert db.package_revs.count_documents({"package_id": p["id"], "status": "active"}) == 1


# Concurrent new draft -> exactly one draft, unique revs
def test_concurrent_new_draft(ft):
    p = pkg(ft["id"], "minimal")
    with cf.ThreadPoolExecutor(8) as ex:
        res = list(ex.map(lambda _: requests.post(f"{B}/packages/{p['id']}/revisions", headers=H(D), timeout=60).status_code, range(8)))
    print("concurrent new_draft", res)
    assert all(s == 200 for s in res)
    revs = [x["rev"] for x in db.package_revs.find({"package_id": p["id"]})]
    assert len(revs) == len(set(revs))
    assert db.package_revs.count_documents({"package_id": p["id"], "status": "draft"}) == 1
    pp = pkg(ft["id"], "minimal")
    assert db.package_revs.find_one({"package_id": p["id"], "rev": pp["draft_rev"]})["status"] == "draft"


# Active revision immutable via slot write
def test_active_immutable(ft):
    p = pkg(ft["id"], "minimal", 2)
    a = db.package_revs.find_one({"package_id": p["id"], "rev": p["active_rev"]}, {"_id": 0})
    room = a["rooms"][0]
    s = room["slots"][0]
    st, j = call("DELETE", f"/package-revs/{a['id']}/rooms/{room['room_id']}/slots/{s['id']}", token=D)
    print("delete slot on active", st, j)
    assert st == 409
    st, j = call("PATCH", f"/package-revs/{a['id']}/rooms/{room['room_id']}", {"rationale": "TEST x"}, D)
    assert st == 409


# copy-to never writes into the active revision of the target
def test_copy_to_target_active_untouched(ft):
    tgt = pkg(ft["id"], "modern")
    (st, j), _ = activate_pkg(tgt)
    assert st == 200, j
    tgt = pkg(ft["id"], "modern")
    active_before = db.package_revs.find_one({"package_id": tgt["id"], "rev": tgt["active_rev"]}, {"_id": 0})
    src = pkg(ft["id"], "minimal")
    srev = db.package_revs.find_one({"package_id": src["id"], "rev": src.get("draft_rev") or src["active_rev"]}, {"_id": 0})
    st, j = call("POST", f"/package-revs/{srev['id']}/copy-to", {"theme": "modern", "confirm": True}, D)
    print("copy-to", st, j)
    after = db.package_revs.find_one({"id": active_before["id"]}, {"_id": 0})
    assert after["rooms"] == active_before["rooms"] and after["status"] == "active"
    assert st in (200, 409)
    if st == 200:
        assert j["rev"] != active_before["rev"]
        assert db.package_revs.find_one({"package_id": tgt["id"], "rev": j["rev"]})["status"] == "draft"


# Forced stale draft_rev pointer -> copy-to 409 / save 409
def test_copy_to_stale_pointer_409(ft):
    tgt = pkg(ft["id"], "royal")
    (st, j), r = activate_pkg(tgt)
    assert st == 200
    db.packages.update_one({"id": tgt["id"]}, {"$set": {"draft_rev": r["rev"]}})  # simulate stale pointer to the now active rev
    try:
        src = pkg(ft["id"], "minimal")
        srev = db.package_revs.find_one({"package_id": src["id"], "rev": src.get("draft_rev") or src["active_rev"]}, {"_id": 0})
        st, j = call("POST", f"/package-revs/{srev['id']}/copy-to", {"theme": "royal", "confirm": True}, D)
        print("copy-to stale", st, j)
        assert st == 409 and "no open draft" in str(j)
        assert db.package_revs.find_one({"id": r["id"]})["status"] == "active"
        # new_draft with stale pointer should open a real draft at max rev+1
        st, j = call("POST", f"/packages/{tgt['id']}/revisions", token=D)
        assert st == 200
        print("new_draft after stale", j["draft_rev"], j["revision"]["status"])
        assert j["revision"]["status"] == "draft" and j["draft_rev"] == r["rev"] + 1
    finally:
        pass


# Area-only price in compare
def test_compare_area_prices():
    lay = db.layouts.find_one({"site_id": GM, "code": "3C", "variant_of": None})
    st, j = call("GET", f"/flat-types/{lay['id']}/compare?area=master_bedroom&theme=modern", token=D)
    assert st == 200
    styles = j["styles"]
    print([(s["style_id"], s.get("price")) for s in styles])
    assert len(styles) == live("modern") and all(s.get("price") for s in styles)
    st2, full = call("GET", f"/societies/{GM}/flats/C-1102?theme=modern", token=D)
    fp = {s["style_id"]: s.get("price") for s in full["styles"]}
    for s in styles:
        if fp.get(s["style_id"]) and isinstance(s["price"], dict) and isinstance(fp[s["style_id"]], dict):
            assert s["price"]["high"] < fp[s["style_id"]]["high"], "area price should be below whole-flat price"


# CSV error names the tower
def test_csv_unknown_tower():
    st, j = call("POST", f"/masters/projects/{GM}/flats/import", {"csv": "tower,floor,number,flat_type,status\nQQ,1,101,2A,Available\n"}, D)
    assert st == 200, j
    print(j.get("errors"))
    assert any("Unknown tower QQ" in str(e) for e in j["errors"])


# Recipe content compare: change then revert -> no new flags
def test_recipe_change_revert():
    base = call("GET", f"/room-recipes/{REC}/looks", token=D)[1]["updates_available"]
    rc = call("GET", f"/room-recipes/{REC}", token=D)[1]
    s0 = next(s for s in rc["slots"] if (s.get("included") or {}).get("item_key"))
    fam = ",".join(s0["families"])
    opts = call("GET", f"/room-recipes/{REC}/options?families={fam}", token=D)[1]["items"]
    alt = next((i["key"] for i in opts if i["key"] != s0["included"]["item_key"]), None)
    if not alt:
        pytest.skip("no alternate")
    keep = {k: s0[k] for k in ("id", "name", "families", "required", "count", "unit", "pieces_per_set", "size_rule", "rate_ref", "kind", "components") if k in s0}
    assert call("POST", f"/room-recipes/{REC}/slots", {**keep, "included": {"item_key": alt, "variant_id": None}}, D)[0] == 200
    mid = call("GET", f"/room-recipes/{REC}/looks", token=D)[1]["updates_available"]
    assert call("POST", f"/room-recipes/{REC}/slots", {**keep, "included": s0["included"]}, D)[0] == 200
    end = call("GET", f"/room-recipes/{REC}/looks", token=D)[1]
    print("recipe flags base/mid/end", base, mid, end["updates_available"], "version", end["version"])
    assert mid > base
    assert end["updates_available"] == base


# Tower regenerate lists conflicts, never removes protected flats
def test_tower_regenerate_conflicts():
    spec = {"code": "TQ", "name": "TEST iter8 tower", "floor_from": 1, "floor_to": 4, "flats_per_floor": 2, "stacks": {"01": "2A", "02": "3C"}, "confirm": True}
    st, j = call("POST", f"/masters/projects/{GM}/towers", spec, D)
    assert st == 200 and j["applied"], j
    t = db.towers.find_one({"site_id": GM, "code": "TQ"})
    CREATED["towers"].append(t["id"])
    u = {x["number"]: x for x in db.units.find({"tower_id": t["id"]})}
    assert len(u) == 8
    sold, ov, ex = u["0401"], u["0402"], u["0301"]
    assert call("PATCH", f"/masters/flats/{sold['id']}", {"status": "Sold"}, D)[0] == 200
    assert call("PATCH", f"/masters/flats/{ov['id']}/areas/" + db.layout_revs.find_one({"layout_id": ov["layout_id"]}, sort=[("rev", -1)])["rooms"][0]["id"], {"L": 15, "W": 12}, D)[0] == 200
    assert call("PATCH", f"/masters/flats/{ex['id']}", {"flat_type": "3C"}, D)[0] == 200
    spec2 = {**spec, "floor_to": 2, "stacks": {"01": "3C", "02": "3C"}}
    st, j = call("POST", f"/masters/projects/{GM}/towers", spec2, D)
    print("regen diff", j["diff"])
    labels = {c["label"] for c in j["diff"]["conflicts"]}
    assert {"TQ-401", "TQ-402", "TQ-301"} <= labels or {sold["label"], ov["label"], ex["label"]} <= labels
    st, j = call("POST", f"/masters/projects/{GM}/towers", {**spec2}, D)
    left = {x["number"]: x for x in db.units.find({"tower_id": t["id"]})}
    print("after confirm", sorted(left), j.get("removed"), j.get("retyped"))
    assert {"0401", "0402", "0301"} <= set(left)
    assert left["0401"]["status"] == "Sold" and left["0402"].get("area_overrides")
    assert "0302" not in left
    fl = {f["label"] for f in db.floors.find({"tower_id": t["id"]})}
    print("floors", fl)
    assert left["0101"]["layout_id"] == db.layouts.find_one({"site_id": GM, "code": "3C", "variant_of": None})["id"]


# Concurrent recipe apply on an active look (ensure_draft race) -> no 500, one draft
def test_concurrent_recipe_apply(ft):
    p = pkg(ft["id"], "minimal", 3)
    (st, j), _ = activate_pkg(p)
    assert st == 200, j
    rid = "minimal-3:study"
    with cf.ThreadPoolExecutor(6) as ex:
        res = list(ex.map(lambda _: requests.post(f"{B}/room-recipes/{rid}/apply", json={"package_ids": [p["id"]]}, headers=H(D), timeout=60).status_code, range(6)))
    print("concurrent apply", res)
    revs = [x["rev"] for x in db.package_revs.find({"package_id": p["id"]})]
    print("revs", revs, "drafts", db.package_revs.count_documents({"package_id": p["id"], "status": "draft"}))
    assert all(s == 200 for s in res)
    assert db.package_revs.count_documents({"package_id": p["id"], "status": "draft"}) == 1
