"""MAS1 retest (iteration 51): tower regenerate guard, duplicate numbers, orphan cleanup, restore parent/code checks, in_use films/pictures, duplicate site_id, search/bhk."""
import os
import time

import pytest
import requests
from dotenv import dotenv_values

BASE = os.environ["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"
PW = dotenv_values("/app/backend/.env")["SEED_STAFF_PASSWORD"]
OWNER3 = "34cc6ad467dd"
SID2 = "d119cef38f72"
TB = "40e77bd3a924"
ROOMS = [{"name": "Living", "area_type": "living", "L": 16, "W": 12}, {"name": "", "area_type": "foyer", "L": 7, "W": 5}]


def H(email):
    r = requests.post(f"{BASE}/auth/login", json={"email": email, "password": PW})
    if r.status_code != 200:
        pytest.skip(f"login failed {email}")
    return {"Authorization": "Bearer " + r.json()["token"]}


@pytest.fixture(scope="module")
def O():
    return H("owner@vvinterio.test")


def new_type(O, code, name):
    r = requests.post(f"{BASE}/flat-type-library", headers=O, json={"code": code, "name": name, "bhk": "2 BHK", "carpet_sqft": 900, "rooms": ROOMS})
    assert r.status_code == 200, r.text
    return r.json()


def rm(O, kind, rid):
    return requests.post(f"{BASE}/trash/delete/{kind}/{rid}", headers=O)


# --- tower regenerate (preview only, never confirm) ---
def test_tower_regenerate_preview_keeps_library_and_family_flats(O):
    t = next(x for x in requests.get(f"{BASE}/masters/projects/{SID2}/towers", headers=O).json()["towers"] if x["id"] == TB)
    body = {"code": t["code"], "name": t["name"], **t["master"], "confirm": False}
    r = requests.post(f"{BASE}/masters/projects/{SID2}/towers", headers=O, json=body)
    assert r.status_code == 200, r.text
    d = r.json()["diff"]
    print("regen diff:", d)
    assert d["remove"] == 0
    c = {x["label"]: x["reason"] for x in d["conflicts"]}
    assert "family selection" in c.get("B-503", "")
    for lab in ("B-501", "B-502", "B-504"):
        assert c.get(lab) == "Added from the flat-type library — not removed", (lab, c.get(lab))
    assert r.json()["applied"] is False


# --- duplicate numbers in one request ---
@pytest.mark.parametrize("nums,expect", [("911, 911", ["B-911"]), ("912-914, 913", ["B-912", "B-913", "B-914"])])
def test_add_flats_dedupes(O, nums, expect):
    lt = new_type(O, f"TSCHK-DD{len(expect)}", "TEST_tscheck-dd")
    r = requests.post(f"{BASE}/towers/{TB}/flats", headers=O, json={"layout_id": lt["id"], "floor": "9", "numbers": nums})
    try:
        assert r.status_code == 200, r.text
        labels = [f["label"] for f in r.json()["flats"]]
        assert sorted(labels) == expect
        assert r.json()["message"].startswith(f"{len(expect)} flat")
    finally:
        for f in (r.json().get("flats", []) if r.ok else []):
            rm(O, "flat", f["id"])
        fl = next((f for f in requests.get(f"{BASE}/towers/{TB}/floors", headers=O).json()["floors"] if f["label"] == "9"), None)
        if fl and fl["flats"] == 0:
            rm(O, "floor", fl["id"])
        time.sleep(1)
        rm(O, "flat_type", lt["id"])


# --- restore parent / code checks + orphan cleanup ---
def test_restore_flat_refused_when_floor_or_type_deleted(O):
    lt = new_type(O, "TSCHK-RP", "TEST_tscheck-rp")
    r = requests.post(f"{BASE}/towers/{TB}/flats", headers=O, json={"layout_id": lt["id"], "floor": "9", "numbers": "921"})
    assert r.status_code == 200, r.text
    fid = r.json()["flats"][0]["id"]
    tf = rm(O, "flat", fid).json()["trash_id"]
    fl = next(f for f in requests.get(f"{BASE}/towers/{TB}/floors", headers=O).json()["floors"] if f["label"] == "9")
    assert fl["flats"] == 0
    tfl = rm(O, "floor", fl["id"])
    assert tfl.status_code == 200, tfl.text
    x = requests.post(f"{BASE}/trash/restore/{tf}", headers=O)
    print("restore flat (floor gone):", x.status_code, x.text[:200])
    assert x.status_code == 409 and "floor first" in x.json()["error"]["message"]
    # restore the floor, then delete the type → flat restore refused for flat type
    assert requests.post(f"{BASE}/trash/restore/{tfl.json()['trash_id']}", headers=O).status_code == 200
    time.sleep(2)
    tl = rm(O, "flat_type", lt["id"])
    assert tl.status_code == 200, tl.text
    x = requests.post(f"{BASE}/trash/restore/{tf}", headers=O)
    print("restore flat (type gone):", x.status_code, x.text[:200])
    assert x.status_code == 409 and "flat type first" in x.json()["error"]["message"]
    assert rm(O, "floor", fl["id"]).status_code == 200


def test_restore_flat_type_code_taken_and_no_duplicate_looks(O):
    a = new_type(O, "TSCHK-RC", "TEST_tscheck-rc-a")
    time.sleep(1)  # delete while background looks job may still be running
    ta = rm(O, "flat_type", a["id"])
    assert ta.status_code == 200, ta.text
    b = new_type(O, "TSCHK-RC", "TEST_tscheck-rc-b")  # code now free → reused
    x = requests.post(f"{BASE}/trash/restore/{ta.json()['trash_id']}", headers=O)
    print("restore type (code taken):", x.status_code, x.text[:200])
    assert x.status_code == 409
    time.sleep(1)
    assert rm(O, "flat_type", b["id"]).status_code == 200
    # now restore works, and the looks are not duplicated
    x = requests.post(f"{BASE}/trash/restore/{ta.json()['trash_id']}", headers=O)
    assert x.status_code == 200, x.text
    d = requests.get(f"{BASE}/flat-type-library/{a['id']}", headers=O).json()
    assert d["code"] == "TSCHK-RC"
    time.sleep(1)
    assert rm(O, "flat_type", a["id"]).status_code == 200


def test_restore_tower_and_project_parent(O):
    p = requests.post(f"{BASE}/masters/projects", headers=O, json={"name": "TEST_tscheck-rp-project", "city": "Pune"}).json()
    t = requests.post(f"{BASE}/masters/projects/{p['id']}/towers", headers=O, json={"code": "Z", "name": "TEST Z", "floor_from": 1, "floor_to": 1, "flats_per_floor": 1, "confirm": True})
    print("tower create:", t.status_code, t.text[:200])
    towers = requests.get(f"{BASE}/masters/projects/{p['id']}/towers", headers=O).json()["towers"]
    if not towers:
        rm(O, "project", p["id"])
        pytest.skip("could not create tower without flat types")
    tz = towers[0]
    for f in requests.get(f"{BASE}/masters/projects/{p['id']}/flats", headers=O).json()["flats"]:
        assert rm(O, "flat", f["id"]).status_code == 200
    floors = requests.get(f"{BASE}/towers/{tz['id']}/floors", headers=O).json()["floors"]
    tfl = [rm(O, "floor", f["id"]).json()["trash_id"] for f in floors]
    tt = rm(O, "tower", tz["id"])
    assert tt.status_code == 200, tt.text
    if tfl:
        x = requests.post(f"{BASE}/trash/restore/{tfl[0]}", headers=O)
        assert x.status_code == 409 and "tower first" in x.json()["error"]["message"], x.text
    tp = rm(O, "project", p["id"])
    assert tp.status_code == 200, tp.text
    x = requests.post(f"{BASE}/trash/restore/{tt.json()['trash_id']}", headers=O)
    assert x.status_code == 409 and "project first" in x.json()["error"]["message"], x.text


def test_no_orphans_after_quick_delete(O):
    a = new_type(O, "TSCHK-ORF", "TEST_tscheck-orf")
    r = requests.patch(f"{BASE}/flat-type-library/{a['id']}/rooms", headers=O, json={"sizes": [{"room_id": a["rooms"][0]["id"], "L": 17, "W": 12}], "confirm": True})
    assert r.status_code == 200
    assert rm(O, "flat_type", a["id"]).status_code == 200
    time.sleep(45)
    from pymongo import MongoClient
    env = dotenv_values("/app/backend/.env")
    db = MongoClient(env["MONGO_URL"])[env["DB_NAME"]]
    n = {c: db[c].count_documents({"layout_id": a["id"]}) for c in ("packages", "package_revs", "fit_layouts")}
    print("orphans:", n)
    assert sum(n.values()) == 0


# --- in_use for film links + duplicate site_id + search ---
def test_duplicate_is_library_with_source(O):
    r = requests.post(f"{BASE}/flat-type-library/{OWNER3}/duplicate", headers=O, json={"code": "TSCHK-O3R", "name": "TEST_tscheck-o3r"})
    assert r.status_code == 200, r.text
    d = r.json()
    try:
        assert d["site_id"] is None
        assert d["first_used_in"].startswith("Duplicated from ")
        # a library type with this code → duplicate refused
        assert requests.post(f"{BASE}/flat-type-library/{OWNER3}/duplicate", headers=O, json={"code": "TSCHK-O3R", "name": "x"}).status_code == 409
    finally:
        time.sleep(1)
        rm(O, "flat_type", d["id"])


def test_search_any_project_and_bhk_norm(O):
    d = requests.get(f"{BASE}/flat-type-library", headers=O, params={"q": "MAS1 Proof"}).json()
    assert any(t["id"] == OWNER3 for t in d["flat_types"])
    allb = requests.get(f"{BASE}/flat-type-library", headers=O).json()
    assert "3BHK" not in allb["bhks"] and all(" BHK" in b or "BHK" not in b for b in allb["bhks"])
    b = requests.get(f"{BASE}/flat-type-library", headers=O, params={"bhk": "3 BHK"}).json()
    assert any(t["id"] == OWNER3 for t in b["flat_types"])
    b2 = requests.get(f"{BASE}/flat-type-library", headers=O, params={"bhk": "3BHK"}).json()
    assert b2["count"] == b["count"]


def _in_use(kind, coll, q):
    """Read-only: call mas1.in_use directly (never deletes real data)."""
    import asyncio, sys
    sys.path.insert(0, "/app/backend")
    from dotenv import load_dotenv
    load_dotenv("/app/backend/.env")

    async def go():
        import mas1
        from core import db
        doc = await db[coll].find_one(q, {"_id": 0})
        return doc and await mas1.in_use(kind, doc)
    global _LOOP
    _LOOP = globals().get('_LOOP') or asyncio.new_event_loop()
    return _LOOP.run_until_complete(go())


def test_film_linked_type_refused(O):
    lt = new_type(O, "TSCHK-FL", "TEST_tscheck-film")
    fid = "06ee8eeb9193"
    r = requests.post(f"{BASE}/films/{fid}/links", headers=O, json={"kind": "flat_type", "target_id": lt["id"], "level": "minimal"})
    assert r.status_code == 200, r.text
    link = next(x for x in r.json()["links"] if x.get("target_id") == lt["id"]) if "links" in r.json() else None
    try:
        d = rm(O, "flat_type", lt["id"])
        print("film-linked type:", d.status_code, d.text[:200])
        assert d.status_code == 409 and "film" in d.json()["error"]["message"]
    finally:
        from pymongo import MongoClient
        env = dotenv_values("/app/backend/.env")
        MongoClient(env["MONGO_URL"])[env["DB_NAME"]].film_links.delete_many({"kind": "flat_type", "target_id": lt["id"]})
        time.sleep(1)
        print("cleanup type", rm(O, "flat_type", lt["id"]).status_code, link and link.get("id"))


def test_picture_in_use_refused():
    from pymongo import MongoClient
    env = dotenv_values("/app/backend/.env")
    db = MongoClient(env["MONGO_URL"])[env["DB_NAME"]]
    pid = None
    for d in db.indesign_styles.find({}, {"_id": 0, "rooms": 1}):
        for v in (d.get("rooms") or {}).values():
            if isinstance(v, list) and v:
                pid = v[0]
                break
        if pid:
            break
    if not pid:
        pytest.skip("no picture used in a design")
    why = _in_use("picture", "pictures", {"id": pid})
    print("picture in design:", pid, why)
    assert why and "in designs" in why


def test_hearted_picture_refused():
    why = _in_use("picture", "pictures", {"id": "c14681e03202"})
    print("hearted picture:", why)
    if why is None:
        pytest.skip("picture c14681e03202 not present")
    assert why and "hearted by" in why
