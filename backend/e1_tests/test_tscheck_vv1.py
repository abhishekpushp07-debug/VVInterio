# VV1: Veena Vatika foundation (REQ-1600..1617) — every destructive step runs on a tscheck test project, never the real Veena Vatika.
import os
import time
import uuid

import httpx
import pytest
from dotenv import load_dotenv
from pymongo import MongoClient

from conftest import BASE, client_for

load_dotenv("/app/backend/.env")
import vv1  # noqa: E402


@pytest.fixture(scope="module")
def mdb():
    load_dotenv("/app/backend/.env")
    return MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


@pytest.fixture(scope="module")
def owner():
    return client_for("owner@vvinterio.test")


@pytest.fixture(scope="module")
def designer():
    return client_for("designer@vvinterio.test")


@pytest.fixture(scope="module")
def proj(owner, mdb):
    real_before = mdb.sites.count_documents({"vv1": True, "test_only": {"$ne": True}})
    focus_before = mdb.vv1_settings.find_one({"id": "focus"}, {"_id": 0})
    r = owner.post("/vv/projects", json={"name": f"tscheck VV1 {uuid.uuid4().hex[:6]}"})
    assert r.status_code == 200, r.text
    d = r.json()
    yield d
    sid = d["project"]["id"]
    tids = [t["id"] for t in d["towers"]]
    for ln in mdb.tour_links.find({"target_id": {"$in": tids + [sid]}, "vv1": True}):
        mdb.tours.delete_one({"id": ln["tour_id"], "vv1": True})
    mdb.tour_links.delete_many({"target_id": {"$in": tids + [sid]}, "vv1": True})
    mdb.projects.delete_many({"id": {"$regex": "^tscheck-vv1-"}})
    for c in ("units", "floors", "towers", "vv1_log"):
        mdb[c].delete_many({"site_id": sid})
    mdb.sites.delete_one({"id": sid, "test_only": True})
    mdb.vv1_settings.delete_one({"id": "focus"})
    if focus_before:
        mdb.vv1_settings.insert_one(focus_before)
    assert mdb.sites.count_documents({"vv1": True, "test_only": {"$ne": True}}) == real_before  # REQ-1617: the real project is never touched by tests


def tw(proj, name):
    return next(t for t in proj["towers"] if t["name"] == name)["id"]


def test_floor_from_code():  # REQ-1604: digits before the last two; G / 0 → Ground; unreadable → Floor not set
    assert [vv1.floor_from(c) for c in ("101", "1203", "G01", "001", "g 02", "A-101", "X?", "12", "")] == [1, 12, 0, 0, 0, 1, None, None, None]
    assert vv1.floor_label(0) == "Ground" and vv1.floor_label(None) == "Floor not set" and vv1.floor_label(12) == "Floor 12"


def test_roles():  # REQ-1600 / REQ-1616: Owner, Designer edit; Consultant, Front desk view; others none
    assert httpx.get(f"{BASE}/vv", timeout=20).status_code == 401
    for who in ("estimator", "publisher", "finance.maker"):
        assert client_for(f"{who}@vvinterio.test").get("/vv").status_code == 403
    for who in ("consultant", "frontdesk"):
        c = client_for(f"{who}@vvinterio.test")
        r = c.get("/vv")
        assert r.status_code == 200 and r.json()["can_edit"] is False
        assert c.post("/vv/projects", json={"name": "tscheck nope"}).status_code == 403
    assert client_for("designer@vvinterio.test").post("/vv/projects", json={"name": "tscheck nope"}).status_code == 403  # create is Owner only


def test_create_six_towers(proj):  # REQ-1601 / REQ-1602
    assert [(t["name"], t["target"], t["count"]) for t in proj["towers"]] == [("Aqua", 48, 0), ("Marine", 144, 0), ("Olive", 144, 0), ("Pearl", 72, 0), ("Aries", 72, 0), ("Orion", 48, 0)]
    assert proj["target"] == 528 and proj["project"]["test_only"] is True


def test_add_paste_duplicates_and_view_only(proj, owner):  # REQ-1604..1606, REQ-1616 (JRN-1201/1202)
    t = tw(proj, "Aqua")
    r = owner.post(f"/vv/towers/{t}/flats", json={"code": "101"})
    assert r.status_code == 200 and r.json()["floor_label"] == "Floor 1" and r.json()["count"] == 1
    r = owner.post(f"/vv/towers/{t}/flats", json={"code": " 1 01 "})
    assert r.status_code == 409 and r.json()["error"]["message"] == "Already added"
    text = "102\n103\n101\n1203\nX?\nG01"
    p = owner.post(f"/vv/towers/{t}/paste/preview", json={"text": text}).json()
    assert (p["new"], p["duplicate"], p["unreadable"]) == (4, 1, 1)
    assert {r["code"]: r["floor_label"] for r in p["rows"] if r["status"] == "new"} == {"102": "Floor 1", "103": "Floor 1", "1203": "Floor 12", "G01": "Ground"}
    assert next(r for r in p["rows"] if r["code"] == "101")["note"] == "Already added"
    a = owner.post(f"/vv/towers/{t}/paste", json={"text": text})
    assert a.status_code == 200 and a.json()["added"] == 4 and a.json()["count"] == 5
    a = owner.post(f"/vv/towers/{t}/paste", json={"text": "X?", "include_unreadable": True})
    assert a.status_code == 200 and a.json()["added"] == 1
    page = owner.get(f"/vv/towers/{t}").json()
    assert [f["label"] for f in page["floors"]] == ["Ground", "Floor 1", "Floor 12", "Floor not set"] and page["tower"]["count"] == 6
    c = client_for("consultant@vvinterio.test")
    assert c.get(f"/vv/towers/{t}").status_code == 200
    assert c.post(f"/vv/towers/{t}/flats", json={"code": "104"}).status_code == 403
    assert client_for("frontdesk@vvinterio.test").delete(f"/vv/flats/{page['floors'][0]['flats'][0]['id']}").status_code == 403


def test_over_target_asks_first(proj, owner):  # REQ-1607 (JRN-1203)
    t = tw(proj, "Orion")
    assert owner.patch(f"/vv/towers/{t}", json={"target": 2}).json()["target"] == 2
    assert owner.post(f"/vv/towers/{t}/paste", json={"text": "101,102"}).status_code == 200
    r = owner.post(f"/vv/towers/{t}/flats", json={"code": "103"})
    assert r.status_code == 409 and r.json()["error"]["code"] == "over_target" and r.json()["error"]["message"] == "Orion already has 2 of 2 — add anyway?"
    r = owner.post(f"/vv/towers/{t}/paste", json={"text": "103\n104"})
    assert r.status_code == 409 and owner.get(f"/vv/towers/{t}").json()["tower"]["count"] == 2  # Cancel adds none past the target
    assert owner.post(f"/vv/towers/{t}/flats", json={"code": "103", "confirm_over": True}).json()["count"] == 3
    assert owner.patch(f"/vv/towers/{t}", json={"target": 48}).json()["target"] == 48


def test_edit_type_remove(proj, owner, designer, mdb):  # REQ-1609..1611 (JRN-1205/1206/1207)
    t = tw(proj, "Pearl")
    owner.post(f"/vv/towers/{t}/paste", json={"text": "1203\n1204\n501\n502"})
    flats = {x["code"]: x["id"] for f in owner.get(f"/vv/towers/{t}", params={"q": "12"}).json()["floors"] for x in f["flats"]}
    assert set(flats) == {"1203", "1204"}  # search
    all_ = {x["code"]: x["id"] for f in owner.get(f"/vv/towers/{t}").json()["floors"] for x in f["flats"]}
    r = designer.patch(f"/vv/flats/{all_['1203']}", json={"code": "1205"})
    assert r.status_code == 200 and r.json()["code"] == "1205" and r.json()["floor"] == 12
    r = designer.patch(f"/vv/flats/{all_['501']}", json={"code": "1204"})
    assert r.status_code == 409 and r.json()["error"]["message"] == "Already added"
    assert designer.patch(f"/vv/flats/{all_['502']}", json={"floor_not_set": True}).json()["floor_label"] == "Floor not set"
    assert designer.patch(f"/vv/flats/{all_['502']}", json={"floor": 5}).json()["floor_label"] == "Floor 5"
    r = designer.post(f"/vv/towers/{t}/flat-type", json={"ids": list(all_.values()), "flat_type": "l02"})
    assert r.json() == {"updated": 4, "flat_type": "L02"}
    assert {x["flat_type"] for f in owner.get(f"/vv/towers/{t}").json()["floors"] for x in f["flats"]} == {"L02"}
    mdb.projects.insert_one({"id": f"tscheck-vv1-{uuid.uuid4().hex[:6]}", "unit_id": all_["501"], "name": "tscheck Sharma family", "test_only": True})
    r = owner.delete(f"/vv/flats/{all_['501']}")
    assert r.status_code == 409 and r.json()["error"]["message"] == "Used by tscheck Sharma family — can't remove"
    r = owner.delete(f"/vv/flats/{all_['502']}")
    assert r.status_code == 200 and r.json()["count"] == 3


def test_paste_144_speed_and_undo(proj, owner, mdb):  # Q-1600 / Q-1601 / REQ-1614 (JRN-1204/1208)
    t = tw(proj, "Marine")
    codes = "\n".join(f"{f}{n:02d}" for f in range(1, 25) for n in range(1, 7))
    t0 = time.time()
    r = owner.post(f"/vv/towers/{t}/paste", json={"text": codes})
    page = owner.get(f"/vv/towers/{t}").json()
    assert r.json()["added"] == 144 and page["tower"]["count"] == 144 and time.time() - t0 < 5
    t1 = time.time()
    assert owner.get(f"/vv/towers/{t}").status_code == 200 and time.time() - t1 < 1.5
    assert len(page["floors"]) == 24
    ch = next(c for c in page["changes"] if c["kind"] == "paste")
    assert ch["can_undo"] and ch["by"] == "Meera Kapoor" and ch["text"] == "Pasted 144 flats into Marine"
    used = next(x["id"] for f in page["floors"] for x in f["flats"] if x["code"] == "101")
    mdb.projects.insert_one({"id": f"tscheck-vv1-{uuid.uuid4().hex[:6]}", "unit_id": used, "name": "tscheck Undo family", "test_only": True})
    u = owner.post(f"/vv/changes/{ch['id']}/undo")
    assert u.json() == {"removed": 143, "kept": 1, "count": 1}
    assert owner.post(f"/vv/changes/{ch['id']}/undo").status_code == 409
    assert client_for("consultant@vvinterio.test").post(f"/vv/changes/{ch['id']}/undo").status_code == 403


def test_walkthrough_links(proj, owner, mdb):  # REQ-1612 / REQ-1613 (JRN-1209)
    t = tw(proj, "Olive")
    w = owner.put(f"/vv/towers/{t}/walkthrough", json={"url": "http://not-https.example/tour/?room=2"}).json()
    assert w["ok"] is False and w["message"] == "Couldn't open this link — check it"
    assert w["auto_walk"] == "http://not-https.example/tour/?view=walk&auto=1" and w["gallery"] == "http://not-https.example/tour/?view=gallery"
    ln = mdb.tour_links.find_one({"kind": "tower", "target_id": t, "vv1": True})
    assert ln and mdb.tours.find_one({"id": ln["tour_id"]})["type"] == "Walkthrough"
    owner.put(f"/vv/towers/{t}/walkthrough", json={"url": "https://not-a-real-host.invalid/x"})
    assert mdb.tour_links.count_documents({"kind": "tower", "target_id": t, "vv1": True}) == 1  # saving again replaces, never duplicates
    sid = proj["project"]["id"]
    p = owner.put(f"/vv/projects/{sid}/walkthrough", json={"url": "https://not-a-real-host.invalid/p"}).json()
    assert p["ok"] is False and mdb.tour_links.count_documents({"kind": "project", "target_id": sid, "vv1": True}) == 1
    card = next(x for x in owner.get(f"/vv/projects/{sid}").json()["towers"] if x["id"] == t)
    assert card["walkthrough"]["url"] == "https://not-a-real-host.invalid/x"


def test_rename_everywhere(proj, owner):  # REQ-1603 (JRN-1210)
    t, sid = tw(proj, "Aries"), proj["project"]["id"]
    assert owner.patch(f"/vv/towers/{t}", json={"name": "Aries Tower"}).json()["name"] == "Aries Tower"
    assert "Aries Tower" in [x["name"] for x in owner.get(f"/cus/places/societies/{sid}/towers").json()["towers"]]
    assert owner.patch(f"/vv/towers/{t}", json={"name": "aqua"}).status_code == 409
    assert owner.patch(f"/vv/towers/{t}", json={"name": "Aries"}).json()["name"] == "Aries"
    assert owner.patch(f"/vv/projects/{sid}", json={"name": proj["project"]["name"] + " R"}).json()["project"]["name"].endswith(" R")


def test_focus_project(owner, designer):  # REQ-1615 (JRN-1211): default ON, Owner only
    assert designer.put("/vv/focus", json={"on": False}).status_code == 403
    assert owner.put("/vv/focus", json={"on": False}).json()["on"] is False
    assert designer.get("/vv/focus").json()["active"] is False
    assert owner.put("/vv/focus", json={"on": True}).json()["on"] is True


def test_log_and_openapi(proj, owner):  # REQ-1614 + OpenAPI stays on /api/openapi.json
    rows = owner.get(f"/vv/projects/{proj['project']['id']}/changes").json()["changes"]
    assert {"add", "paste", "edit", "remove", "link", "rename", "type", "undo"} <= {r["kind"] for r in rows} and all(r["by"] and r["at"] for r in rows)
    paths = httpx.get(f"{BASE}/openapi.json", timeout=20).json()["paths"]
    assert {"/api/vv", "/api/vv/projects", "/api/vv/towers/{tid}/paste", "/api/vv/focus", "/api/vv/changes/{cid}/undo"} <= set(paths)
