"""Phase 4 extended API tests (iteration 5): phase-3 fixes, sites/floors, layouts (on a variant to avoid mutating L05),
themes, package editor rules, copy-to (restored), project lines. Run with -n 0."""
import io
import os
import sys
import uuid

import pytest
import requests
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from smoke_api import A, call, login  # noqa: E402

D = login("designer@vvinterio.test")
P = login("publisher@vvinterio.test")
O = login("owner@vvinterio.test")
CREATED = {"projects": [], "layouts": []}


@pytest.fixture(scope="module", autouse=True)
def cleanup_created():
    """No delete API for projects/variants: remove only the ids this module created, directly in Mongo."""
    yield
    from dotenv import dotenv_values
    from pymongo import MongoClient
    env = dotenv_values("/app/backend/.env")
    db = MongoClient(env["MONGO_URL"])[env["DB_NAME"]]
    for pid in CREATED["projects"]:
        db.projects.delete_one({"id": pid})
    for lid in CREATED["layouts"]:
        db.layout_revs.delete_many({"layout_id": lid})
        db.layouts.delete_one({"id": lid})


def pkg(theme):
    p = call("GET", f"/packages?layout=L05&theme={theme}", token=D)[1]["packages"][0]
    return call("GET", f"/packages/{p['id']}", token=D)[1]


# Phase-3 fixes
def test_full_home_per_room_levels():
    s, d = call("POST", "/public/calc", {"flow": "full_home", "inputs": {"bhk": "3", "level_mode": "per_room", "level": "modern", "room_levels": {"living": "royal"}}})
    assert s == 200
    lv = {r["name"]: r["level"] for r in d["quantities"]["rooms"]}
    assert lv["Living"] == "royal" and all(v == "modern" for k, v in lv.items() if k != "Living")


def test_rates_not_reviewed_banner():
    s, r = call("GET", "/rates", token=O)
    assert s == 200 and r["reviewed"] is False and r["banner"] == "Starter rates — review before sharing with customers"


# Sites
def test_sites_search_floors_units():
    assert [x["name"] for x in call("GET", "/sites?q=Aranya", token=D)[1]["sites"]] == ["Aranya Heights"]
    site = call("GET", "/sites?q=AH", token=D)[1]["sites"][0]
    v = call("GET", f"/sites/{site['id']}", token=D)[1]
    assert v["coverage"] == {"total": 528, "mapped": 462, "unmapped": 66}
    assert [t["code"] for t in v["towers"]] == ["A", "B", "C"]
    labels = [f["label"] for f in v["towers"][1]["floors"]]
    assert labels == ["G", "UG"] + [str(i) for i in range(1, 12)] + ["Ref"] + [str(i) for i in range(12, 23)]
    f5 = next(f for f in v["towers"][1]["floors"] if f["label"] == "5")
    units = call("GET", f"/floors/{f5['id']}/units", token=D)[1]["units"]
    assert "0502" in [u["number"] for u in units] and all(isinstance(u["number"], str) for u in units)
    srch = call("GET", "/units/search?number=502", token=D)[1]
    assert srch["needs_tower"] and srch["towers"] == ["A", "B", "C"] and "choose a tower" in srch["message"]
    for name in ("Sharma Residence", "Northline Advisory"):
        s = call("GET", f"/sites?q={name.split()[0]}", token=D)[1]["sites"][0]
        sv = call("GET", f"/sites/{s['id']}", token=D)[1]
        assert sv["towers"] == [] and len(sv["standalone_units"]) == 1 and sv["standalone_units"][0]["number"] is None


# Layouts (variant used for mutating checks)
def test_layouts_grouped_and_l05():
    g = call("GET", "/layouts", token=D)[1]["groups"]
    assert sum(len(x["layouts"]) for x in g) == 25 and any(len(x["layouts"]) > 1 for x in g)
    lay = call("GET", "/layouts/L05", token=D)[1]
    assert lay["revision"]["rev"] == 2 and lay["provisional_banner"] == "Provisional plan — not measured"
    assert lay["revision"]["plan"]["source"] and lay["revision"]["plan"]["orientation"]
    w = next(x for x in lay["revision"]["walls"] if x["id"] == "W01")
    assert set(w["rooms"]) == {"LIV", "DIN"}


def test_variant_tour_pin_upload_revision():
    before = call("GET", "/layouts/L05", token=D)[1]
    v = call("POST", "/layouts/L05/variants", {"project_name": "TEST_variant"}, D)[1]
    vk = v["key"]
    CREATED["layouts"].append(v["id"])
    assert v["variant_of"] and v["revision"]["parent"]["layout"] == "L05"
    after = call("GET", "/layouts/L05", token=D)[1]
    assert after["current_rev"] == before["current_rev"] and after["revision"]["rooms"] == before["revision"]["rooms"]
    rooms = v["revision"]["rooms"]
    pins = {r["id"]: r.get("pin") for r in rooms}
    order = [r["id"] for r in rooms][::-1]
    t = call("PUT", f"/layouts/{vk}/revisions/1/tour", {"order": order}, D)[1]
    assert [r["id"] for r in t["revision"]["rooms"]] == order and {r["id"]: r.get("pin") for r in t["revision"]["rooms"]} == pins
    assert call("PATCH", f"/layouts/{vk}/revisions/1/rooms/BR01", {"pin": {"x": 1.5, "y": 0.2}}, D)[0] == 400
    r = call("PATCH", f"/layouts/{vk}/revisions/1/rooms/BR01", {"pin": {"x": 0.25, "y": 0.75}}, D)[1]
    assert r["pin"] == {"x": 0.25, "y": 0.75}
    buf = io.BytesIO(); Image.new("RGB", (40, 30), (uuid.uuid4().int % 255, 90, 120)).save(buf, "PNG")
    up = requests.post(f"{A}/studio/uploads", files={"file": ("TEST_plan.png", buf.getvalue(), "image/png")}, headers={"Authorization": f"Bearer {D}"}, timeout=60)
    assert up.status_code == 200
    nr = call("POST", f"/layouts/{vk}/revisions", {"asset_id": up.json()["asset_id"], "orientation": "North up", "provisional": True}, D)[1]
    assert nr["revision"]["rev"] == 2 and nr["revision"]["plan"]["source"] == "Uploaded plan"
    assert [x["rev"] for x in nr["revisions"]] == [1, 2]
    assert [r["id"] for r in nr["revision"]["rooms"]] == order


# Themes
def test_theme_label_rename_keeps_code():
    t = next(x for x in call("GET", "/themes", token=D)[1]["themes"] if x["code"] == "modern")
    r = call("PATCH", "/themes/modern", {"label": "TEST Modern Label"}, D)[1]
    assert r["code"] == "modern" and r["label"] == "TEST Modern Label"
    assert call("PATCH", "/themes/modern", {"label": " "}, D)[0] == 400
    call("PATCH", "/themes/modern", {"label": t["label"]}, D)


# Package editor
def test_package_editor_details():
    p = pkg("modern")
    rooms = {r["room_id"]: r for r in p["revision"]["rooms"]}
    assert len(rooms) == 15
    br01 = {s["id"]: s for s in rooms["BR01"]["slots"]}
    wr = next(s for s in br01.values() if "wardrobe" in s["id"])
    assert wr["constraints"].get("width_mm") == 1800 and wr["constraints"].get("hand") == "left"
    el = call("GET", f"/package-revs/{p['revision']['id']}/rooms/BR01/slots/{wr['id']}/eligible", token=D)[1]
    assert el["eligible_count"] == len(el["items"]) and el["eligible_count"] >= 1
    assert all(i["spec"]["width_mm"] <= 1800 and i["spec"].get("hand") in ("left", "either") for i in el["items"])
    foy = rooms["FOY"]["slots"]
    assert any(s["empty_extra"] and "Accent bench" in s["name"] for s in foy)
    deco = [h for r in rooms.values() for h in r["hotspots"] if h["kind"] == "Decorative"]
    assert any("Cushions & throws" in h["label"] for h in deco)
    kit = next(s for s in rooms["KIT"]["slots"] if s["id"] == "kitchen")
    assert kit["required"] and kit["components"]


def test_required_slot_blocks_activation_and_copy_to():
    p = pkg("minimal")
    dr = call("POST", f"/packages/{p['id']}/revisions", {}, D)[1]["revision"]
    assert dr["status"] == "draft"
    s = call("POST", f"/package-revs/{dr['id']}/rooms/LIV/slots", {"id": "testreq", "name": "TEST required", "families": ["coffee"], "required": True}, D)
    assert s[0] == 200
    a = call("POST", f"/package-revs/{dr['id']}/activate", {}, P)
    assert a[0] == 400 and "TEST required" in a[1]["error"]["message"]
    call("DELETE", f"/package-revs/{dr['id']}/rooms/LIV/slots/testreq", None, D)
    # copy modern -> royal draft, then restore royal draft from its active revision
    roy = pkg("royal")
    active = next(r for r in roy["revisions"] if r["status"] == "active")
    act = call("GET", f"/packages/{roy['id']}?rev={active['rev']}", token=D)[1]["revision"]
    m = pkg("modern")
    cp = call("POST", f"/package-revs/{m['revision']['id']}/copy-to", {"theme": "royal"}, D)
    assert cp[0] == 200 and cp[1]["preview"] is True
    cp = call("POST", f"/package-revs/{m['revision']['id']}/copy-to", {"theme": "royal", "confirm": True}, D)
    assert cp[0] == 200 and cp[1]["slots_copied"] > 0 and isinstance(cp[1]["options_not_copied"], list)
    rid = call("GET", f"/packages/{roy['id']}", token=D)[1]["revision"]
    keys = ("id", "name", "families", "required", "included", "count", "unit", "pieces_per_set", "constraints", "empty_extra", "components", "kind")
    for room in rid["rooms"]:
        for s in room["slots"]:
            call("DELETE", f"/package-revs/{rid['id']}/rooms/{room['room_id']}/slots/{s['id']}", None, D)
        src = next(x for x in act["rooms"] if x["room_id"] == room["room_id"])
        for s in src["slots"]:
            rs = call("POST", f"/package-revs/{rid['id']}/rooms/{room['room_id']}/slots", {k: s.get(k) for k in keys if s.get(k) is not None}, D)
            assert rs[0] == 200, rs
    ready = call("GET", "/layouts/L05/readiness", token=D)[1]
    assert all(t["summary"] == "Ready" for t in ready["themes"]), ready


# Projects
def test_project_lines_and_replace_rules():
    pr = call("POST", "/projects", {"name": "TEST_P4 lines", "unit": "B-502", "theme": "modern"}, D)[1]
    CREATED["projects"].append(pr["id"])
    assert pr["layout_rev"] == 2 and pr["package_rev"]
    keys = [x["key"] for r in pr["resolution"]["rooms"] for x in r["lines"]]
    assert "BR02:bed" in keys and len(keys) == len(set(keys))
    assert any(x["status"].startswith("Included · ") for r in pr["resolution"]["rooms"] for x in r["lines"])
    bad = call("POST", f"/projects/{pr['id']}/overrides", {"line_key": "BR02:bed", "action": "replace", "item_key": "nonexistent-key"}, D)
    assert bad[0] == 400
    v = call("POST", f"/projects/{pr['id']}/overrides", {"line_key": "BR02:bed", "action": "retain"}, D)[1]
    v = call("POST", f"/projects/{pr['id']}/overrides", {"line_key": "BR02:bed", "action": "reset"}, D)[1]
    line = next(x for r in v["resolution"]["rooms"] for x in r["lines"] if x["key"] == "BR02:bed")
    assert line["status"].startswith("Included") and v["changes"][-1]["at_label"] and v["changes"][-1]["before"]["status"] == "Retained"
    assert call("POST", "/projects", {"name": " ", "unit": "B-502", "theme": "modern"}, D)[0] == 400
