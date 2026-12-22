"""SDET SEL1 (iteration 139+): one room plan agrees everywhere (Heart plan, book JSON, TV, Confirm snapshot), draft PDF content,
older-family Confirm, TV mirror, isolation of two families on the same model, earlier versions / frozen PDFs unchanged.
Uses the standing fixture ids from /app/memory/product/sel1/fixture.json; isolation creates (and removes) its own tscheck flat + family."""
import hashlib
import json
import os
import random
import sys
import time

import fitz
import httpx
import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(1, "/app/backend")
from conftest import client_for  # noqa: E402
from uitest_card1_fixture import db  # noqa: E402

API = "http://localhost:8001/api"
FX = json.load(open("/app/memory/product/sel1/fixture.json"))
VV, LIV = FX["vv"]["session"], FX["vv"]["living"]
OLD, OLD_FAM = FX["older"]["session"], FX["older"]["family"]


@pytest.fixture(scope="module")
def o():
    db.present_sessions.update_many({"id": {"$in": [VV, OLD]}}, {"$set": {"ended_at": None}})  # REL3: the standing fixture's meetings may have been ended by another suite (Leave)
    return client_for("owner@vvinterio.test")


def plan_room(o, sid, rid):
    r = o.get(f"/roomplan/{sid}")
    assert r.status_code == 200, r.text
    return next(x for x in r.json()["rooms"] if x["id"] == rid)


def included(room):
    return sorted(p["title"] for p in room["products"] if p["source"] not in ("skipped", "off"))


def book_titles(book, name):
    pg = next(p for p in book["pages"] if p.get("kind") == "selections" and p["title"] == name)
    return sorted(i["title"] for i in pg["items"])


def test_vv_plan_book_tv_version_agree(o):
    room = plan_room(o, VV, LIV)
    inc = included(room)
    assert "Fluted Oak Drum Coffee Table" in inc and "Uitest Specific sofa" in inc
    assert not any("Loveseat" in t for t in inc) and "Jute rug" not in inc
    book = o.get(f"/book2/{VV}/book").json()
    assert book_titles(book, "Living room") == inc
    assert "₹" not in json.dumps(book, ensure_ascii=False)
    hub = o.get(f"/card1/{VV}/hub").json()
    if hub.get("version"):  # Confirm snapshot (made by the browser check) lists the same products
        v = o.get(f"/card1/{VV}/versions/{hub['version']['n']}").json()
        assert book_titles(v, "Living room") == inc
        snap = db.pre5_versions.find_one({"family_id": FX["vv"]["customer"], "n": hub["version"]["n"]}, {"_id": 0, "plan": 1})
        if snap and snap.get("plan"):
            assert included(next(r for r in snap["plan"] if r["id"] == LIV)) == inc


def test_vv_draft_pdf_living_page_and_plan_pages(o):
    r = o.get(f"/book2/{VV}/draft.pdf", timeout=180)
    assert r.status_code == 200 and r.content[:4] == b"%PDF"
    doc = fitz.open(stream=r.content, filetype="pdf")
    pages = [p.get_text() for p in doc]
    liv = next(t for t in pages if "Living room" in t and "Coffee" in t)
    assert "Uitest Specific sofa" in liv and "Fluted Oak Drum Coffee Table" in liv
    assert "Jute rug" not in liv and "Loveseat" not in liv
    assert any("2D plan" in t for t in pages) and any("3D plan" in t for t in pages)
    assert not any("₹" in t for t in pages)


def test_older_family_plan_and_confirm_keeps_sels(o):
    room = plan_room(o, OLD, "LIV")
    lab = {p["category"]: p["label"] for p in room["products"]}
    assert lab["sofa"] == "Your swap" and lab["tv unit"] == "Not included" and lab["coffee table"] == "You chose ♥"
    assert sum(1 for p in room["products"] if p["category"] == "coffee table") == 1
    before = json.dumps(db.projects.find_one({"id": OLD_FAM}, {"_id": 0, "sels": 1}), sort_keys=True, default=str)
    hub = o.get(f"/card1/{OLD}/hub").json()
    if hub.get("version") and not hub["version"].get("changed"):
        n = hub["version"]["n"]  # already confirmed by an earlier run of this test, nothing changed since
    else:
        r = o.post(f"/card1/{OLD}/confirm", json={"anyway": True}, timeout=180)
        assert r.status_code == 200, r.text
        n = r.json()["version"]["n"]
    v = o.get(f"/card1/{OLD}/versions/{n}").json()
    got = sorted(i["title"] for p in v["pages"] if p.get("kind") == "selections" and p["title"].startswith("Living") for i in p["items"])
    assert got == included(room)
    assert o.get(f"/card1/{OLD}/versions/{n}/pdf", timeout=120).content[:4] == b"%PDF"
    assert json.dumps(db.projects.find_one({"id": OLD_FAM}, {"_id": 0, "sels": 1}), sort_keys=True, default=str) == before


def test_tv_mirrors_plan_no_prices(o):
    o.patch(f"/present/{VV}", json={"chapter": "customise", "sub": "hub", "focus": {"heart_room": LIV}})  # own session on the Heart hub, never assumed
    r = o.post(f"/present/{VV}/tv")
    assert r.status_code == 200, r.text
    code = r.json()["code"]
    tok = httpx.post(f"{API}/public/tv/claim", json={"code": code}).json()["token"]
    t0 = time.time()
    st = httpx.get(f"{API}/public/tv/state", params={"token": tok}).json()
    assert time.time() - t0 < 2
    sp = next(s for s in st["hub"]["spaces"] if s["id"] == LIV)
    room = plan_room(o, VV, LIV)
    assert [(p["title"], p["label"]) for p in sp["plan"]] == [(p["title"], p["label"]) for p in room["products"]]
    assert any(p["asset_id"] for p in sp["plan"])
    assert "₹" not in json.dumps(st, ensure_ascii=False) and "price" not in json.dumps(st).lower()
    o.post(f"/present/{VV}/tv/end")


def test_two_families_same_model_isolated(o):
    model = FX["vv"]["model"]
    tower = db.units.find_one({"id": FX["vv"]["unit"]}, {"_id": 0, "tower_id": 1})["tower_id"]
    site = FX["vv"]["borrow"]["site"]
    num = str(random.randint(1000, 8999))
    while db.units.find_one({"tower_id": tower, "number": num}):
        num = str(random.randint(1000, 8999))
    assert o.post(f"/vv/towers/{tower}/paste", json={"text": num, "anyway": True}).status_code == 200
    uid = db.units.find_one({"tower_id": tower, "number": num}, {"_id": 0, "id": 1})["id"]
    fid = None
    try:
        assert o.post(f"/vv/towers/{tower}/apply-model", json={"ids": [uid], "model_id": model}).status_code == 200
        c = o.post(f"/vv/projects/{site}/customers", json={"name": f"tscheck-sel1iso-{num}", "mobile": f"63{int(time.time() * 1000) % 10**8:08d}", "unit_id": uid})
        assert c.status_code == 200, c.text
        fid = c.json()["id"]
        sid = o.post(f"/vv/customers/{fid}/present", json={"unit_id": uid}).json()["id"]
        liv = next(r["id"] for r in o.get(f"/roomplan/{sid}").json()["rooms"] if r["name"] == "Living room")
        h = o.post(f"/card1/{sid}/heart", json={"key": f"specific:tscheck-iso-{num}", "kind": "specific", "title": f"tscheck iso sofa {num}", "rooms": [liv]})
        assert h.status_code == 200, h.text
        mine = [p["title"].lower() for p in plan_room(o, sid, liv)["products"]]
        theirs = [p["title"].lower() for p in plan_room(o, VV, LIV)["products"]]
        assert f"tscheck iso sofa {num}" in mine and "uitest specific sofa" not in mine
        assert f"tscheck iso sofa {num}" not in theirs and "uitest specific sofa" in theirs
    finally:
        if fid:
            for col in ("card1_selections", "card1_undo", "card1_audit", "present_sessions", "card1_vibe_skips"):
                db[col].delete_many({"family_id": fid})
            db.projects.delete_many({"id": fid})
        db.units.delete_many({"id": uid})


def test_earlier_versions_and_frozen_pdfs_unchanged(o):
    from storage import get_object
    path = "/app/memory/product/sel1/before.json"  # durable baseline (/tmp is wiped); built once from the current frozen versions if missing
    if not os.path.exists(path):
        vs = {}
        for v in db.pre5_versions.find({"pdf_path": {"$nin": [None, ""]}}, {"_id": 0, "family_id": 1, "unit_id": 1, "n": 1, "pdf_path": 1, "pdf_sha256": 1}):
            try:
                vs[f"{v['family_id']}:{v['unit_id']}:v{v['n']}"] = {"bytes": hashlib.sha256(get_object(v["pdf_path"])[0]).hexdigest(), "stored": v.get("pdf_sha256")}
            except Exception:  # noqa: BLE001
                continue
        json.dump({"versions": vs, "frozen": {}}, open(path, "w"))
    base = json.load(open(path))
    changed = []
    for key, v0 in base["versions"].items():
        fam, unit, n = key.rsplit(":", 2)
        v = db.pre5_versions.find_one({"family_id": fam, "unit_id": unit, "n": int(n[1:])}, {"_id": 0, "pdf_path": 1, "pdf_sha256": 1})
        if not v:
            continue  # removed by its own suite's teardown (tscheck rows)
        data, _ = get_object(v["pdf_path"])
        if hashlib.sha256(data).hexdigest() != v0["bytes"] or v.get("pdf_sha256") != v0["stored"]:
            changed.append(key)
    for key, s0 in base["frozen"].items():
        fam, ref = key.split(":", 1)
        f = db.projects.find_one({"id": fam}, {"_id": 0, "sels": 1}) or {}
        uid = next((u for u, s in (f.get("sels") or {}).items() if isinstance(s, dict) and any(x.get("ref") == ref for x in s.get("versions") or [])), None)
        if uid:
            r = o.get(f"/families/{fam}/selections/{ref}/pdf", params={"unit_id": uid}, timeout=120)
            if hashlib.sha256(r.content).hexdigest() != s0:
                changed.append(key)
    assert not changed, changed
