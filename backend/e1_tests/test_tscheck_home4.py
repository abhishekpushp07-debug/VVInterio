"""HOME H4 backend checks. Fixture: home1/fixture.json (A = T-site test model, B = real OLIVE test model, C = no link). TEST-ONLY families.
H3 closure: REQ-3092 / JRN-2302 (delete + Undo a Home link leaves a confirmed version and its PDF byte-identical), REQ-3093 / JRN-2303 (OLIVE capture is the room hero)."""
import hashlib
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(1, "/app/backend")
from conftest import client_for  # noqa: E402
from uitest_live1_fixture import db  # noqa: E402
from test_tscheck_home3 import probe  # noqa: E402

FX = json.load(open("/app/memory/product/home1/fixture.json"))
A, B = FX["a"], FX["b"]


@pytest.fixture(scope="module")
def o():
    return client_for("owner@vvinterio.test")


def frozen(o, fid):
    v = db.pre5_versions.find_one({"family_id": fid, "home.0": {"$exists": True}, "pdfs.0": {"$exists": True}}, {"_id": 0}, sort=[("n", -1)])
    assert v, "needs a confirmed version with Home designs and a PDF"
    rec = v["pdfs"][-1]
    pdf = o.get(f"/meet3/families/{fid}/versions/{v['id']}/pdf/{rec['rev']}")
    assert pdf.status_code == 200 and pdf.content[:4] == b"%PDF"
    return v["id"], json.dumps(v, sort_keys=True, default=str), hashlib.sha256(pdf.content).hexdigest()


def test_delete_and_undo_home_link_keeps_version_and_pdf(o):  # REQ-3092 / JRN-2302
    mid = A["model"]
    before = db.models.find_one({"id": mid}, {"_id": 0, "home_link": 1})["home_link"]
    assert before and db.models.find_one({"id": mid}, {"_id": 0, "site_id": 1})["site_id"] == FX["project"]  # the uitest HOME1 project only
    vid, doc0, pdf0 = frozen(o, A["family"])
    d = o.delete(f"/vv/models/{mid}/home-link")
    try:
        assert d.status_code == 200, d.text
        assert o.get(f"/home1/meetings/{A['session']}").json()["home"] is None
        _, doc1, pdf1 = frozen(o, A["family"])
        assert (doc1, pdf1) == (doc0, pdf0)
    finally:
        u = o.post(f"/vv/changes/{d.json()['undo_id']}/undo")
    assert u.status_code == 200, u.text
    assert db.models.find_one({"id": mid}, {"_id": 0, "home_link": 1})["home_link"] == before
    _, doc2, pdf2 = frozen(o, A["family"])
    assert (doc2, pdf2) == (doc0, pdf0)


def test_olive_capture_is_the_room_hero(o):  # REQ-3093 / JRN-2303 (review PNG: home4/olive_room.png)
    v = db.pre5_versions.find_one({"family_id": B["family"], "home.source": "capture"}, {"_id": 0}, sort=[("n", -1)])
    assert v, "confirm the Model B family after an OLIVE capture"
    cap = [b for b in v["home"] if b.get("source") == "capture"][-1]
    assert len(cap["colours"]) >= 3 and len(cap["finishes"]) >= 3 and cap["link"].startswith("https://vv-interio-olive")
    book = probe(v["id"], "design3")
    room = next(p for p in book["pages"] if p.get("home_hero") == cap["picture_asset"])
    assert room["look"] == cap["title"] and [f.get("finish") for f in room["home"]["finishes"]] == [f.get("finish") for f in cap["finishes"]]
    a = db.assets.find_one({"id": cap["picture_asset"]}, {"_id": 0, "variants": 1, "source": 1})
    assert a["source"] == "home3" and a["variants"]["large"]["w"] >= 640
    assert os.path.exists("/app/memory/product/home4/olive_room.png")


def test_tv_follows_presenter_home_design(o):  # REQ-3094 / REQ-3070 (the browser check measures Q-3037 with a real paired TV)
    import httpx
    from conftest import BASE
    sid, ts = A["session"], FX["tsite"].split("#")[0]
    o.patch(f"/present/{sid}", json={"chapter": "home"})
    code = o.post(f"/present/{sid}/tv").json()["code"]
    tok = httpx.post(f"{BASE}/public/tv/claim", json={"code": code}, timeout=30).json()["token"]
    try:
        link = f"{ts}#kitchen/3/c1-2-3-4"
        assert o.put(f"/home4/{sid}/tv-state", json={"link": link, "space": "Kitchen", "title": "Coastal Haze"}).status_code == 200
        st = httpx.get(f"{BASE}/public/tv/state", params={"token": tok}, timeout=30).json()
        hs = st["homesite"]
        assert hs["link"] == link and hs["origin"] == FX["tsite"].split("/api/")[0] and set(hs) == {"url", "origin", "connected", "link", "at"}
        bad = o.put(f"/home4/{sid}/tv-state", json={"link": "https://evil.example.org/#kitchen", "space": "Kitchen", "title": "x"})
        assert bad.status_code == 400 and httpx.get(f"{BASE}/public/tv/state", params={"token": tok}, timeout=30).json()["homesite"]["link"] == link
        assert httpx.put(f"{BASE}/home4/{sid}/tv-state", json={"link": link}, timeout=30).status_code == 401
        o.patch(f"/present/{sid}", json={"chapter": "review"})
        assert "homesite" not in httpx.get(f"{BASE}/public/tv/state", params={"token": tok}, timeout=30).json()
    finally:
        o.post(f"/present/{sid}/tv/end")
        o.patch(f"/present/{sid}", json={"chapter": "welcome"})


def test_home_step_notes(o):  # REQ-3098: a "Home" NOTE2 step, filed per flat space (the presenter picks the site space's matched space)
    sid, master = A["session"], next(m["match"] for m in A["matches"] if m["id"] == "master")
    try:
        r = o.put(f"/note2/{sid}/step", json={"step": "homesite", "room": master, "points": ["Wardrobe handles in brass"]})
        assert r.status_code == 200, r.text
        d = o.get(f"/note2/{sid}").json()
        assert d["labels"]["homesite"] == "Home" and list(d["labels"])[:3] == ["home", "homesite", "indesign"]
        assert d["steps"][f"homesite|{master}"]["points"] == ["Wardrobe handles in brass"]
    finally:
        o.put(f"/note2/{sid}/step", json={"step": "homesite", "room": master, "points": []})
    assert f"homesite|{master}" not in o.get(f"/note2/{sid}").json()["steps"]
