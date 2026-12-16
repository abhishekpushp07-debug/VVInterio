"""JRN-161..168 Masters + JRN-169..175 looks/activate + JRN-181..184 profile — on a tscheck-owned project; seeded projects read-only."""
import os
import time

import pytest
from dotenv import load_dotenv
from pymongo import MongoClient
from conftest import client_for

ROOMS = [{"name": "Master bedroom", "area_type": "master_bedroom", "L": 15, "W": 12}, {"name": "Bedroom 2", "area_type": "bedroom", "L": 12, "W": 10},
         {"name": "Living", "area_type": "living", "L": 18, "W": 12}, {"name": "Dining", "area_type": "dining", "L": 10, "W": 9},
         {"name": "Kitchen", "area_type": "kitchen", "L": 10, "W": 8}, {"name": "Balcony", "area_type": "balcony", "L": 10, "W": 5}]


@pytest.fixture(scope="module")
def mdb():
    load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
    return MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


def proj(c, name):
    return next(p for p in c.get("/masters/projects").json()["projects"] if p["name"] == name)


@pytest.fixture(scope="module")
def mine(designer, suffix_mod):
    r = designer.post("/masters/projects", json={"name": f"tscheck-p4b-{suffix_mod}", "city": "Pune"})
    assert r.status_code == 200, r.text
    sid = r.json()["id"]
    for code in ("2A", "3C", "3D", "2B"):
        f = designer.post(f"/societies/{sid}/flat-types", json={"code": code, "name": f"tscheck {code}", "bhk": "2 BHK", "carpet_sqft": 800, "rooms": ROOMS})
        assert f.status_code == 200, f.text
    return sid


@pytest.fixture(scope="module")
def suffix_mod():
    import uuid
    return uuid.uuid4().hex[:8]


def test_seeded_projects_and_search(designer, mdb):
    a, g = proj(designer, "Aranya Heights"), proj(designer, "Green Meadows")
    assert (a["towers"], a["flats"], a["flat_types"]) == (3, 528, 25)
    # QA1 (c): another worker's test can briefly add a flat type to Green Meadows; the seeded six must stay and the count must add up
    seeded = {"2A", "2B", "3C", "3D", "4E", "PH"}
    for _ in range(5):
        g = proj(designer, "Green Meadows")
        extra = mdb.layouts.count_documents({"site_id": g["id"], "variant_of": None, "code": {"$nin": list(seeded)}})
        if g["flat_types"] == 6 + extra:
            break
        time.sleep(2)
    assert {x["code"] for x in mdb.layouts.find({"site_id": g["id"], "variant_of": None}, {"code": 1})} >= seeded
    assert (g["towers"], g["flats"], g["flat_types"]) == (8, 512, 6 + extra)
    hits = designer.get("/masters/search", params={"q": "Green Meadows C 1102"}).json()["flats"]
    assert hits[0]["label"] == "C-1102"


def test_tower_preview_create_skip_regenerate(designer, publisher, mine):
    fts = designer.get(f"/societies/{mine}").json()
    ids = [f["id"] for f in (fts.get("flat_types") or fts.get("layouts") or []) if f.get("code") == "2A"]
    assert ids, list(fts)
    designer.post(f"/flat-types/{ids[0]}/looks", json={})
    publisher.post(f"/societies/{mine}/looks/activate")
    spec = {"code": "I", "name": "Iris", "floor_from": 1, "floor_to": 6, "flats_per_floor": 4, "stacks": {"01": "2A", "02": "3C", "03": "3D", "04": "2A"}}
    pv = designer.post(f"/masters/projects/{mine}/towers", json=spec).json()
    assert pv["total"] == 24 and pv["counts"] == {"2A": 12, "3C": 6, "3D": 6} and not pv["applied"]
    ap = designer.post(f"/masters/projects/{mine}/towers", json={**spec, "confirm": True}).json()
    assert ap["created"] == 24
    j = designer.post(f"/masters/projects/{mine}/towers", json={"code": "J", "name": "J", "floor_from": 1, "floor_to": 15, "skip": [13],
                                                                "flats_per_floor": 4, "stacks": {"01": "2A"}, "confirm": True}).json()
    assert j["total"] == 56 and "13" not in j["floors"]
    flats = designer.get(f"/masters/projects/{mine}/flats").json()
    items = flats.get("flats", flats) if isinstance(flats, dict) else flats
    i101 = next(f for f in items if f["label"] == "I-101")
    assert not any(f["label"].startswith("J-13") for f in items)
    pr = designer.post("/projects", json={"name": "tscheck-p4b family I-101", "unit": i101["id"], "theme": "modern"})
    for _ in range(30):  # QA1 (isolation): the HOT1 background preparer may still be filling 2A's looks; activate again once they are complete
        if pr.status_code == 200 or "No active package" not in pr.text:
            break
        time.sleep(1)
        publisher.post(f"/societies/{mine}/looks/activate")
        pr = designer.post("/projects", json={"name": "tscheck-p4b family I-101", "unit": i101["id"], "theme": "modern"})
    assert pr.status_code == 200, pr.text
    re_ = designer.post(f"/masters/projects/{mine}/towers", json={**spec, "stacks": {**spec["stacks"], "01": "2B"}}).json()
    assert [c["label"] for c in re_["diff"]["conflicts"]] == ["I-101"], re_["diff"]


def test_csv_import_and_dup_code(designer, mine):
    csv_ = "tower,floor,number,flat_type,status\nK,2,201,2A,Available\nK,2,202,3C,Sold\nK,3,301,3D,\nK,3,302,2B,Our client\nK,3,303,ZZ,Available"
    designer.post(f"/masters/projects/{mine}/towers", json={"code": "K", "name": "K", "floor_from": 1, "floor_to": 1, "flats_per_floor": 1, "stacks": {"01": "2A"}, "confirm": True})
    pv = designer.post(f"/masters/projects/{mine}/flats/import", json={"csv": csv_}).json()
    assert len(pv["valid"]) == 4 and len(pv["errors"]) == 1
    r = designer.post(f"/societies/{mine}/flat-types", json={"code": "3C", "name": "dup", "bhk": "3 BHK", "carpet_sqft": 1000, "rooms": ROOMS[:1]})
    assert r.status_code == 409 and r.json()["error"]["message"] == "This flat type code is already used in this project"


def test_create_15_looks_and_bulk_activate_roles(designer, publisher, mine, suffix_mod):
    ft = designer.post(f"/societies/{mine}/flat-types", json={"code": "9Z", "name": "tscheck 9Z", "bhk": "2 BHK", "carpet_sqft": 700, "rooms": ROOMS}).json()
    t0 = time.time()
    r = designer.post(f"/flat-types/{ft['id']}/looks", json={}).json()
    live = designer.get("/indesign-styles").json()["count"]  # ID2: one look per Live design (72), not 15
    # HOT1: the background preparer may create some of them first; together they cover every design exactly once
    assert time.time() - t0 < 30 and r["created"] + r["skipped"] == live == len(r["looks"]) and r["created"] >= 0
    assert designer.post(f"/flat-types/{ft['id']}/looks", json={}).json()["skipped"] == live
    assert designer.post(f"/societies/{mine}/looks/activate").status_code == 403
    a = publisher.post(f"/societies/{mine}/looks/activate")
    assert a.status_code == 200, a.text
    assert any(x["flat_type"] == "9Z" for x in a.json()["activated"])


def test_styles_15(designer):
    st = designer.get("/indesign-styles").json()
    assert st["count"] == 72 and [c["label"] for c in st["categories"]] == ["Minimal", "Modern", "Luxe"]  # ID2: 15 styles → 72 numbered designs


def test_matrix_and_flat_view_readonly(designer):
    aid, gid = proj(designer, "Aranya Heights")["id"], proj(designer, "Green Meadows")["id"]
    t0 = time.time()
    m = designer.get(f"/societies/{aid}/matrix").json()
    assert time.time() - t0 < 5 and len(m["rows"]) == 25
    c = m["rows"][0]["categories"][0]["cells"][0]
    assert c["price_label"] == "Indicative — GST extra — before site measurement"
    v = designer.get(f"/societies/{gid}/flats/C-1102", params={"theme": "modern"}).json()
    assert len(v["styles"]) == 24  # ID2: 24 designs per level
    ph = designer.get(f"/societies/{gid}/flats/A-1801", params={"theme": "royal"}).json()
    assert ph["styles"][0]["message"] == "This look is being prepared"


def test_profile_quick_entry_and_area_edit(designer, mine):
    gid = proj(designer, "Green Meadows")["id"]
    pf = designer.get(f"/masters/projects/{gid}/towers/C/flats/1102").json()
    assert pf["flat_type"]["code"] == "3C" and pf["areas"]
    r = designer.get(f"/masters/projects/{gid}/towers/C/flats/1199")
    assert r.status_code == 404 and r.json()["error"]["message"].startswith("Flat 1199 is not in Tower C")
    # edit only on own project
    own = designer.get(f"/masters/projects/{mine}/towers/I/flats/102").json()
    mbr = next(a for a in own["areas"] if a["area_type"] == "master_bedroom")
    after = designer.patch(f"/masters/flats/{own['id']}/areas/{mbr['room_id']}", json={"L": 13, "W": 14}).json()
    assert next(a for a in after["areas"] if a["room_id"] == mbr["room_id"])["differs"]
    other = designer.get(f"/masters/projects/{mine}/towers/I/flats/202").json()
    assert not any(a["differs"] for a in other["areas"])


def test_ledger_v4(owner):
    rows = [p for ph in owner.get("/ledger", params={"plan": "v4"}).json()["phases"] for p in ph["pockets"]]
    from collections import Counter
    c = Counter(p["status"] for p in rows)
    assert len(rows) >= 800, len(rows)
    print(dict(c))
    assert owner.get("/ledger", params={"plan": "pdf"}).status_code == 200
