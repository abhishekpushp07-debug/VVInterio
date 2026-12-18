# VIBE1 VB3/VB4 API: only approved + rendered boards are ever shown; filters; best match hides when none; See the whole home only where one exists;
# Move (Owner/Designer, Undo) + Report (staff); add-only pack; TV mirror; no prices
import json
import os
import re

import httpx
import pytest
from conftest import BASE, client_for
from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv("/app/backend/.env")
DB = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
PRICE = re.compile(r"₹|\bprice|\bGST\b|\bMRP\b|\blakh", re.I)
SHOWN = {"status": "approved", "render.asset_id": {"$ne": None}, "poster_checked_at": {"$ne": None},
         "$expr": {"$eq": ["$poster_checked_render", "$render.asset_id"]}}  # V2.9: only whole-poster-checked renders are shown


@pytest.fixture(scope="module")
def V(owner):
    j = owner.get("/vibe/boards").json()
    assert j["total"] == DB.vibe_boards.count_documents(SHOWN) >= 1
    return j


def test_only_reviewed_boards_are_listed(V):
    ok = {v["id"] for v in DB.vibe_boards.find(SHOWN, {"id": 1})}
    assert {x["id"] for x in V["items"]} == ok
    assert not PRICE.findall(json.dumps(V, ensure_ascii=False))
    assert V["note"] == ("More home vibes coming" if V["total"] < 12 else None)


def test_filters(owner, V):
    v = V["items"][0]
    for k, f in (("level", "level"), ("style", "style"), ("room", "source_room"), ("colour", "colour_family")):
        j = owner.get("/vibe/boards", params={k: v[f]}).json()
        assert j["count"] >= 1 and all(x[f] == v[f] for x in j["items"])
    assert owner.get("/vibe/boards", params={"level": "nope"}).json()["count"] == 0


def test_detail_credits_and_unreviewed_404(owner, V):
    d = owner.get(f"/vibe/boards/{V['items'][0]['id']}").json()
    assert d["rows"] and all(p["credit"] for r in d["rows"] for p in r["pictures"])
    waiting = DB.vibe_boards.find_one({"status": {"$ne": "approved"}}, {"id": 1})
    assert owner.get(f"/vibe/boards/{waiting['id']}").status_code == 404


def test_best_match_hides_without_approved(owner, V):
    best = owner.get("/vibe/best-all").json()["best"]
    levels = {x["level"] for x in V["items"]}
    for sid, v in best.items():
        lv = {"luxe": "royal"}.get(sid.split("-")[0], sid.split("-")[0])
        assert (v is None) == (lv not in levels)
        assert v is None or v["id"] in {x["id"] for x in V["items"]}
    assert owner.get("/vibe/best", params={"style_id": "minimal-1"}).json()["vibe"] == best["minimal-1"]


def test_see_whole_home_only_where_approved(owner, V):
    codes = set(owner.get("/vibe/codes").json()["codes"])
    assert codes == {x["source_code"] for x in V["items"]}
    other = DB.vibe_boards.find_one({"status": {"$ne": "approved"}}, {"source_code": 1})["source_code"]
    assert owner.get(f"/vibe/by-board/{other}").json()["vibe"] is None
    assert owner.get(f"/vibe/by-board/{V['items'][0]['source_code']}").json()["vibe"]["id"] == V["items"][0]["id"]


def test_move_undo_and_report_rights(owner, V):
    v = V["items"][0]
    to = "minimal" if v["level"] != "minimal" else "modern"
    assert client_for("consultant@vvinterio.test").post(f"/vibe/boards/{v['id']}/move", json={"level": to}).status_code == 403
    m = client_for("designer@vvinterio.test").post(f"/vibe/boards/{v['id']}/move", json={"level": to})
    assert m.status_code == 200
    assert DB.vibe_boards.find_one({"id": v["id"]})["level"] == to
    assert owner.post(f"/vibe/moves/{m.json()['move']['id']}/undo").status_code == 200
    assert DB.vibe_boards.find_one({"id": v["id"]})["level"] == v["level"]
    r = client_for("frontdesk@vvinterio.test").post(f"/vibe/boards/{v['id']}/report", json={"note": "tscheck report"})
    assert r.status_code == 200
    DB.vibe_reports.delete_one({"id": r.json()["report"]["id"]})  # test residue: tscheck report removed (reports are a plain queue)


def test_pack_is_add_only(owner, V):
    p = owner.get("/vibe/pack").json()
    assert p["count"] == V["total"]
    before = DB.vibe_boards.find_one({"id": p["boards"][0]["id"]}, {"_id": 0})
    changed = [{**p["boards"][0], "title": "tscheck overwrite"}]
    assert owner.post("/vibe/pack/import", json={"boards": changed}).json() == {"added": 0, "kept": 1}
    assert DB.vibe_boards.find_one({"id": before["id"]}, {"_id": 0}) == before
    assert client_for("designer@vvinterio.test").get("/vibe/pack").status_code == 403


def test_tv_mirror_full_screen(owner, V):
    from p7_helpers import p7_family
    import uuid
    f = p7_family(owner, f"tscheck-vibe1 {uuid.uuid4().hex[:5]}")
    sid = owner.post(f"/families/{f['id']}/present", json={}).json()["id"]
    code = owner.post(f"/present/{sid}/tv").json()["code"]
    tok = httpx.post(f"{BASE}/public/tv/claim", json={"code": code}).json()["token"]
    v = V["items"][0]
    owner.patch(f"/present/{sid}", json={"chapter": "indesign", "focus": {"vibe": v["id"]}})
    st = httpx.get(f"{BASE}/public/tv/state", params={"token": tok}, timeout=60).json()
    assert st["vibe"] == {"title": v["title"], "asset_id": v["asset_id"]}
    assert httpx.get(f"{BASE}/public/tv/media/{v['asset_id']}/large", params={"token": tok}).status_code == 200
    owner.patch(f"/present/{sid}", json={"focus": {"vibe": None}})
    assert "vibe" not in httpx.get(f"{BASE}/public/tv/state", params={"token": tok}, timeout=60).json()


def test_signed_out():
    for p in ("/vibe/boards", "/vibe/best-all", "/vibe/codes", "/vibe/pack"):
        assert httpx.get(f"{BASE}{p}").status_code == 401
