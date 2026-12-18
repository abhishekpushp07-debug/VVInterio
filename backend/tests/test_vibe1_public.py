# VIBE1 Home vibe boards — public-URL regression (VB3/VB4): list/filters/detail, best-match, by-board/codes,
# move+undo rights, report rights, reports owner-only, add-only pack, TV mirror, signed-out 401, no prices
import json
import os
import random
import re
import uuid

import pytest
import requests
from dotenv import dotenv_values

BASE = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"
PW = dotenv_values("/app/backend/.env")["SEED_STAFF_PASSWORD"]
PRICE = re.compile(r"₹|\bprice|\bGST\b|\bMRP\b|\blakh|\brupee", re.I)
VID, CODE = "VB-MB-099", "MB-099"


def sess(email):
    r = requests.post(f"{BASE}/auth/login", json={"email": email, "password": PW}, timeout=30)
    assert r.status_code == 200, r.text
    s = requests.Session()
    s.headers["Authorization"] = f"Bearer {r.json()['token']}"
    return s


@pytest.fixture(scope="module")
def own():
    return sess("owner@vvinterio.test")


@pytest.fixture(scope="module")
def des():
    return sess("designer@vvinterio.test")


@pytest.fixture(scope="module")
def con():
    return sess("consultant@vvinterio.test")


@pytest.fixture(scope="module")
def fd():
    return sess("frontdesk@vvinterio.test")


# List + facets + note
def test_boards_list(own):
    j = own.get(f"{BASE}/vibe/boards").json()
    assert j["total"] == 1 and j["count"] == 1
    v = j["items"][0]
    assert v["id"] == VID and v["title"] == "Ivory Neo-classical" and v["level"] == "royal" and v["source_room"] == "Master bedroom"
    assert j["note"] == "More home vibes coming"
    assert set(j["facets"]) == {"levels", "styles", "rooms", "colours"}
    assert not PRICE.findall(json.dumps(j, ensure_ascii=False))


# Filters
def test_filters(own):
    v = own.get(f"{BASE}/vibe/boards").json()["items"][0]
    for k, f in (("level", "level"), ("style", "style"), ("room", "source_room"), ("colour", "colour_family")):
        j = own.get(f"{BASE}/vibe/boards", params={k: v[f]}).json()
        assert j["count"] == 1, (k, v[f])
    for k in ("level", "style", "room", "colour"):
        j = own.get(f"{BASE}/vibe/boards", params={k: "zzz"}).json()
        assert j["count"] == 0 and j["total"] == 1


# Detail + 404 for unreviewed
def test_detail(own, fd):
    d = own.get(f"{BASE}/vibe/boards/{VID}")
    assert d.status_code == 200 and d.json()["rows"]
    assert not PRICE.findall(json.dumps(d.json(), ensure_ascii=False))
    assert fd.get(f"{BASE}/vibe/boards/{VID}").status_code == 200
    assert own.get(f"{BASE}/vibe/boards/VB-MB-206").status_code == 404
    assert own.get(f"{BASE}/vibe/boards/VB-NOPE").status_code == 404


# Best-match
def test_best_all(own):
    best = own.get(f"{BASE}/vibe/best-all").json()["best"]
    assert best
    for sid, v in best.items():
        if sid.startswith(("royal-", "luxe-")):
            assert v and v["id"] == VID, sid
        if sid.startswith(("minimal-", "modern-")):
            assert v is None, sid
    assert own.get(f"{BASE}/vibe/best", params={"style_id": "nope-9"}).status_code == 404


# by-board / codes
def test_by_board_codes(own):
    assert own.get(f"{BASE}/vibe/by-board/{CODE}").json()["vibe"]["id"] == VID
    assert own.get(f"{BASE}/vibe/by-board/MB-206").json()["vibe"] is None
    assert own.get(f"{BASE}/vibe/codes").json()["codes"] == [CODE]


# Move rights + undo (always undone)
def test_move_rights_and_undo(own, des, con, fd):
    assert con.post(f"{BASE}/vibe/boards/{VID}/move", json={"level": "modern"}).status_code == 403
    assert fd.post(f"{BASE}/vibe/boards/{VID}/move", json={"level": "modern"}).status_code == 403
    assert des.post(f"{BASE}/vibe/boards/{VID}/move", json={"level": "royal"}).status_code == 400
    assert des.post(f"{BASE}/vibe/boards/{VID}/move", json={"level": "bogus"}).status_code in (400, 422)
    m = des.post(f"{BASE}/vibe/boards/{VID}/move", json={"level": "modern"})
    assert m.status_code == 200
    mid = m.json()["move"]["id"]
    try:
        assert own.get(f"{BASE}/vibe/boards/{VID}").json()["level"] == "modern"
        best = own.get(f"{BASE}/vibe/best-all").json()["best"]
        assert all(v is None for k, v in best.items() if k.startswith("royal-"))
    finally:
        u = des.post(f"{BASE}/vibe/moves/{mid}/undo")
    assert u.status_code == 200
    assert des.post(f"{BASE}/vibe/moves/{mid}/undo").status_code == 400
    assert own.get(f"{BASE}/vibe/boards/{VID}").json()["level"] == "royal"
    # Owner move + undo
    m2 = own.post(f"{BASE}/vibe/boards/{VID}/move", json={"level": "minimal"})
    assert m2.status_code == 200
    assert own.post(f"{BASE}/vibe/moves/{m2.json()['move']['id']}/undo").status_code == 200
    assert own.get(f"{BASE}/vibe/boards/{VID}").json()["level"] == "royal"


# Report + reports owner-only
def test_report_and_reports(own, des, con, fd):
    r = con.post(f"{BASE}/vibe/boards/{VID}/report", json={"note": "tscheck T1 report"})
    assert r.status_code == 200
    rid = r.json()["report"]["id"]
    assert any(x["id"] == rid for x in own.get(f"{BASE}/vibe/reports").json()["reports"])
    for s in (des, con, fd):
        assert s.get(f"{BASE}/vibe/reports").status_code == 403
    assert fd.post(f"{BASE}/vibe/boards/VB-NOPE/report", json={}).status_code == 404
    assert fd.post(f"{BASE}/vibe/boards/{VID}/report", json={"note": "x" * 300}).status_code in (400, 422)
    from pymongo import MongoClient  # cleanup: remove only the report this test created (no delete API)
    be = dotenv_values("/app/backend/.env")
    MongoClient(be["MONGO_URL"])[be["DB_NAME"]].vibe_reports.delete_one({"id": rid})


# Pack add-only
def test_pack_add_only(own, des):
    p = own.get(f"{BASE}/vibe/pack").json()
    assert p["count"] == 1 and p["boards"][0]["id"] == VID
    before = own.get(f"{BASE}/vibe/boards/{VID}").json()
    r = own.post(f"{BASE}/vibe/pack/import", json={"boards": [{**p["boards"][0], "title": "tscheck overwrite"}]})
    assert r.json() == {"added": 0, "kept": 1}
    assert own.get(f"{BASE}/vibe/boards/{VID}").json() == before
    assert des.get(f"{BASE}/vibe/pack").status_code == 403
    assert des.post(f"{BASE}/vibe/pack/import", json={"boards": []}).status_code == 403


# Pack import robustness: board without/with null id should not 500
def test_pack_import_bad_id(own):
    r = own.post(f"{BASE}/vibe/pack/import", json={"boards": [{"id": None, "title": "tscheck"}]})
    assert r.status_code in (200, 400, 422), r.status_code


# Signed out 401
def test_signed_out():
    for p in ("/vibe/boards", f"/vibe/boards/{VID}", "/vibe/best-all", "/vibe/best?style_id=royal-1", f"/vibe/by-board/{CODE}", "/vibe/codes", "/vibe/pack", "/vibe/reports", "/vibe/coverage"):
        assert requests.get(f"{BASE}{p}").status_code == 401, p
    for p in (f"/vibe/boards/{VID}/move", f"/vibe/boards/{VID}/report", "/vibe/pack/import"):
        assert requests.post(f"{BASE}{p}", json={"level": "modern", "boards": []}).status_code == 401, p


# TV mirror
def test_tv_mirror(own):
    f = own.post(f"{BASE}/families", json={"name": f"tscheck-T1-vibe {uuid.uuid4().hex[:5]}", "mobile": "9" + "".join(random.choice("0123456789") for _ in range(9)), "unit_id": "5c8e99951de3", "brief": "tscheck"})
    assert f.status_code == 200, f.text
    fid = f.json()["id"]
    sid = own.post(f"{BASE}/families/{fid}/present", json={}).json()["id"]
    code = own.post(f"{BASE}/present/{sid}/tv").json()["code"]
    tok = requests.post(f"{BASE}/public/tv/claim", json={"code": code}).json()["token"]
    v = own.get(f"{BASE}/vibe/boards/{VID}").json()
    assert own.patch(f"{BASE}/present/{sid}", json={"chapter": "indesign", "focus": {"vibe": VID}}).status_code == 200
    st = requests.get(f"{BASE}/public/tv/state", params={"token": tok}, timeout=60).json()
    assert st["vibe"] == {"title": v["title"], "asset_id": v["asset_id"]}
    assert not PRICE.findall(json.dumps(st, ensure_ascii=False))
    assert requests.get(f"{BASE}/public/tv/media/{v['asset_id']}/large", params={"token": tok}).status_code == 200
    assert requests.get(f"{BASE}/public/tv/media/{v['asset_id']}/large").status_code in (401, 403, 404, 422)
    own.patch(f"{BASE}/present/{sid}", json={"focus": {"vibe": None}})
    assert "vibe" not in requests.get(f"{BASE}/public/tv/state", params={"token": tok}, timeout=60).json()
    # non-approved vibe id on TV focus is ignored
    own.patch(f"{BASE}/present/{sid}", json={"focus": {"vibe": "VB-MB-206"}})
    assert "vibe" not in requests.get(f"{BASE}/public/tv/state", params={"token": tok}, timeout=60).json()
    own.patch(f"{BASE}/present/{sid}", json={"focus": {"vibe": None}})
    print("TV_TOKEN", tok, "SID", sid, "FID", fid)
