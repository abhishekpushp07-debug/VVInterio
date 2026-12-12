"""Phase 4 API tests: sites, layouts, packages, projects (run with REACT_APP_BACKEND_URL set)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from smoke_api import call, login  # noqa: E402

import pytest  # noqa: E402
from dotenv import load_dotenv  # noqa: E402
from pymongo import MongoClient  # noqa: E402

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
D = login("designer@vvinterio.test")
P = login("publisher@vvinterio.test")


@pytest.fixture(scope="module", autouse=True)
def cleanup():
    yield
    db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    db.projects.delete_many({"name": {"$regex": "^TEST P4"}})
    for v in db.layouts.find({"variant_of": {"$ne": None}, "name": {"$regex": "TEST P4"}}):
        db.layout_revs.delete_many({"layout_id": v["id"]})
        db.layouts.delete_one({"id": v["id"]})


def pkg(theme="modern"):
    p = call("GET", f"/packages?layout=L05&theme={theme}", token=D)[1]["packages"][0]
    return call("GET", f"/packages/{p['id']}", token=D)[1]


def test_seed_counts_and_unit_search():
    s = call("GET", "/sites?q=AH", token=D)[1]["sites"]
    assert [x["name"] for x in s] == ["Aranya Heights"]
    site = call("GET", f"/sites/{s[0]['id']}", token=D)[1]
    assert site["coverage"]["total"] == 528 and site["coverage"]["mapped"] + site["coverage"]["unmapped"] == 528
    labels = [f["label"] for f in site["towers"][0]["floors"]]
    assert labels[:3] == ["G", "UG", "1"] and "Ref" in labels and labels[-1] == "22"
    assert call("GET", "/units/search?number=502", token=D)[1]["needs_tower"]
    u = call("GET", "/units/search?number=502&tower=B", token=D)[1]["units"][0]
    assert u["number"] == "0502" and u["layout_key"] == "L05" and u["layout_rev"] == 2
    names = {x["name"] for x in call("GET", "/sites", token=D)[1]["sites"]}
    assert {"Sharma Residence", "Northline Advisory"} <= names
    assert call("GET", "/layout-grid", token=D)[1]["cell_count"] == 75


def test_layout_rooms_and_measurements():
    lay = call("GET", "/layouts/L05", token=D)[1]
    ids = [r["id"] for r in lay["revision"]["rooms"]]
    assert len(ids) == 15 and {"BR01", "LIV", "KIT", "PUJ", "FOY"} <= set(ids)
    var = call("POST", "/layouts/L05/variants", {"project_name": "TEST P4 measure"}, D)[1]
    assert var["parent_key"] == "L05" and len(var["revision"]["rooms"]) == 15
    vk = var["key"]
    m = call("POST", f"/layouts/{vk}/revisions/1/measurements", {"target": "LIV", "value": 4200, "unit": "mm", "status": "Measured"}, D)[1]
    assert m["status"] == "Estimated"
    c = call("POST", f"/layouts/{vk}/revisions/1/measurements/{m['id']}/confirm", {}, D)[1]
    assert c["status"] == "Measured" and c["confirmed_by"]
    r = call("PATCH", f"/layouts/{vk}/revisions/1/rooms/BR03", {"display_name": "Grandparents"}, D)[1]
    assert r["id"] == "BR03" and r["display_name"] == "Grandparents"
    assert next(x for x in call("GET", "/layouts/L05", token=D)[1]["revision"]["rooms"] if x["id"] == "BR03")["display_name"] == "Parents"


def test_package_rules_and_activation():
    p = pkg()
    assert call("POST", "/packages", {"layout_key": "L05", "theme": "modern"}, D)[1]["error"]["message"] == "A package already exists for this layout and theme"
    ready = call("GET", "/layouts/L05/readiness", token=D)[1]
    assert all(t["summary"] == "Ready" for t in ready["themes"])
    side = next(s for room in p["revision"]["rooms"] if room["room_id"] == "BR01" for s in room["slots"] if s["id"] == "side-tables")
    assert side["count_label"] == "1 pair (2 pieces)"
    kit = next(s for room in p["revision"]["rooms"] if room["room_id"] == "KIT" for s in room["slots"] if s["id"] == "kitchen")
    assert kit["count_label"] == "1 set (1 piece)"
    F = login("frontdesk@vvinterio.test")
    assert call("POST", "/projects", {"name": "TEST P4 frontdesk", "unit": "B-502", "theme": "modern"}, F)[0] == 403
    pv = call("GET", f"/package-revs/{p['revision']['id']}/preview", token=D)[1]
    assert len(pv["rooms"]) == 15 and pv["ms"] < 1000
    assert all(line["item"] for room in pv["rooms"] for line in room["lines"] if not line["status"].startswith("Empty"))


def test_project_five_bed_case_and_digest():
    pr = call("POST", "/projects", {"name": "TEST P4 five beds", "unit": "B-502", "theme": "modern"}, D)[1]
    pid = pr["id"]
    beds = [line for room in pr["resolution"]["rooms"] for line in room["lines"] if line["slot_id"] == "bed"]
    assert len(beds) == 5
    pk = pkg()
    alt = call("GET", f"/package-revs/{pk['revision']['id']}/rooms/BR02/slots/bed/eligible", token=D)[1]["items"]
    other = next(i["key"] for i in alt if i["key"] != beds[1]["default_item_key"])
    rs = call("POST", f"/projects/{pid}/overrides", {"line_key": "BR02:bed", "action": "replace", "item_key": other}, D)
    assert rs[0] == 200, rs
    v = call("POST", f"/projects/{pid}/overrides", {"line_key": "BR05:bed", "action": "retain"}, D)[1]
    st = {line["key"]: line["status"] for room in v["resolution"]["rooms"] for line in room["lines"] if line["slot_id"] == "bed"}
    assert sorted(st.values()) == ["Included · Modern"] * 3 + ["Replaced", "Retained"]
    est = call("GET", f"/projects/{pid}/estimator-lines", token=D)[1]
    assert est["counts"]["Bed"]["supplied_pieces"] == 4 and est["counts"]["Bed"]["retained"] == 1
    ret = call("GET", f"/projects/{pid}/retained", token=D)[1]["retained"]
    assert [x["line_key"] for x in ret] == ["BR05:bed"] and ret[0]["new_supply"] == 0
    assert call("POST", f"/projects/{pid}/overrides", {"line_key": "KIT:kitchen", "action": "omit"}, D)[0] == 400
    v = call("POST", f"/projects/{pid}/scope", {"room_id": "BAL", "in_scope": False}, D)[1]
    bal = next(r for r in v["resolution"]["rooms"] if r["room_id"] == "BAL")
    assert all(line["supplied_pieces"] == 0 and line["status"] == "Out of scope" for line in bal["lines"])
    assert len(v["changes"]) == 3 and v["changes"][0]["actor"]
    d = call("POST", f"/projects/{pid}/digest", {}, D)[1]
    a = call("GET", f"/projects/{pid}/digests/{d['id']}", token=D)[1]
    b = call("GET", f"/projects/{pid}/digests/{d['id']}", token=D)[1]
    assert a["content"] == b["content"] and a["sha256"] == b["sha256"] == d["sha256"]


def test_revision_immutability_compare_upgrade():
    pk = call("GET", "/packages?layout=L05&theme=royal", token=D)[1]["packages"][0]
    pr = call("POST", "/projects", {"name": "TEST P4 upgrade", "unit": "B-502", "theme": "royal"}, D)[1]
    cur = call("GET", f"/packages/{pk['id']}", token=D)[1]
    active = next(r for r in cur["revisions"] if r["status"] == "active")
    assert call("POST", f"/package-revs/{active['id']}/rooms/LIV/slots", {"name": "x", "families": ["coffee"]}, D)[0] == 409
    dr = call("POST", f"/packages/{pk['id']}/revisions", {}, D)[1]["revision"]
    liv = next(r for r in dr["rooms"] if r["room_id"] == "LIV")
    coffee = next(s for s in liv["slots"] if s["id"] == "coffee")
    alts = call("GET", f"/package-revs/{dr['id']}/rooms/LIV/slots/coffee/eligible", token=D)[1]["items"]
    new = next(i["key"] for i in alts if i["key"] != coffee["included"]["item_key"])
    call("POST", f"/package-revs/{dr['id']}/rooms/LIV/slots", {**{k: coffee[k] for k in ("id", "name", "families", "required", "count", "unit", "constraints", "kind")}, "included": {"item_key": new}}, D)
    assert call("POST", f"/package-revs/{dr['id']}/activate", {}, D)[0] == 403
    act = call("POST", f"/package-revs/{dr['id']}/activate", {}, P)[1]
    n = act["revision"]["rev"]
    cmp = call("GET", f"/packages/{pk['id']}/compare?a={n - 1}&b={n}", token=D)[1]
    assert any(c["type"] == "default" and c["slot_id"] == "coffee" for c in cmp["changes"])
    up = call("POST", f"/projects/{pr['id']}/upgrade", {"rev": n}, D)[1]
    assert not up["applied"] and any(c["key"] == "LIV:coffee" for c in up["conflicts"])
    done = call("POST", f"/projects/{pr['id']}/upgrade", {"rev": n, "confirm": [c["key"] for c in up["conflicts"]]}, D)[1]
    assert done["applied"] and done["project"]["package_rev"] == n


def test_mapping_change_flags_project_and_mirrored_unit():
    pr = call("POST", "/projects", {"name": "TEST P4 mapping", "unit": "B-502", "theme": "minimal"}, D)[1]
    pre = call("POST", "/units/B-502/assign", {"layout_key": "L05", "rev": 1}, D)[1]
    assert not pre["applied"] and pre["before"]["rev"] == 2 and pre["after"]["rev"] == 1
    call("POST", "/units/B-502/assign", {"layout_key": "L05", "rev": 1, "confirm": True}, D)
    v = call("GET", f"/projects/{pr['id']}", token=D)[1]
    assert v["layout_rev"] == 2 and v["flags"]
    call("POST", "/units/B-502/assign", {"layout_key": "L05", "rev": 2, "confirm": True}, D)
    u = call("PATCH", "/units/A-1203", {"mirrored": True}, D)[1]
    assert u["needs_verification"] and not u["packages_available"]
    assert call("POST", "/projects", {"name": "TEST mirrored", "unit": "A-1203", "theme": "modern"}, D)[0] == 400
    u = call("PATCH", "/units/A-1203", {"verified": True}, D)[1]
    assert u["packages_available"]
    call("PATCH", "/units/A-1203", {"mirrored": False}, D)
