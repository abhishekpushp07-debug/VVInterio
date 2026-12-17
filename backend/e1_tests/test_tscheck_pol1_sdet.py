"""POL1 SDET: compare, WhatsApp links, public page, revoke, rights, review queue."""
import hashlib
import sys
import uuid
import urllib.parse

import httpx
import pytest
from bson import json_util
from dotenv import dotenv_values
from pymongo import MongoClient

sys.path.insert(0, "/app/backend/e1_tests")
from conftest import client_for  # noqa: E402
from cost1_helpers import new_family  # noqa: E402

E = dotenv_values("/app/backend/.env")
DB = MongoClient(E["MONGO_URL"])[E["DB_NAME"]]
API = "http://localhost:8001/api"


@pytest.fixture(scope="module")
def fam():
    o = client_for("owner@vvinterio.test")
    fid = new_family(o, "pol1sdet", measure=False)
    v1 = o.post(f"/families/{fid}/quotations", json={}).json()
    assert o.post(f"/quotations/{v1['id']}/send").status_code == 200
    line = next(x for x in v1["lines"] if x["basis"] == "nos" and x["rate"] > 0)
    v2 = o.patch(f"/quotations/{v1['id']}/lines/{line['id']}", json={"qty": line["qty"] + 1}).json()
    return dict(fid=fid, v1=v1["id"], v2=v2["id"], line=line, v1_total=v1["total"])


def test_compare_versions(fam):
    c = client_for("consultant@vvinterio.test")
    r = c.get(f"/quotations/{fam['v1']}/compare/{fam['v2']}")
    assert r.status_code == 200, r.text
    d = r.json()
    ln = next(x for x in d["lines"] if x["id"] == fam["line"]["id"])
    assert ln["change"] == "changed" and ln["qty_old"] == fam["line"]["qty"] and ln["qty_new"] == fam["line"]["qty"] + 1
    assert d["totals"]["total"]["diff"] == d["to"]["total"] - d["from"]["total"] != 0
    # cross-quotation
    o = client_for("owner@vvinterio.test")
    fid2 = new_family(o, "pol1sdet-x", measure=False)
    q2 = o.post(f"/families/{fid2}/quotations", json={}).json()
    assert c.get(f"/quotations/{fam['v1']}/compare/{q2['id']}").status_code == 400


def test_whatsapp_public_revoke(fam):
    c = client_for("consultant@vvinterio.test")
    r = c.post(f"/quotations/{fam['v2']}/links", json={})
    assert r.status_code == 400 and "Send the quotation first" in r.text
    r = c.post(f"/quotations/{fam['v1']}/links", json={})
    assert r.status_code == 200, r.text
    d = r.json()
    tok = d["token"]
    assert d["url"].startswith("https://wa.me/")
    text = urllib.parse.unquote(d["url"])
    assert "/q/" in text
    # only hash stored
    raw = json_util.dumps(list(DB.list_collection_names()))
    for n in DB.list_collection_names():
        if "link" in n or "quot" in n:
            assert DB[n].count_documents({"$or": [{"token": tok}, {"raw_token": tok}]}) == 0, n
    p = httpx.get(f"{API}/public/q/{tok}")
    assert p.status_code == 200, p.text
    assert p.json() and "total" in p.text
    pdf = httpx.get(f"{API}/public/q/{tok}/pdf")
    assert pdf.status_code == 200 and pdf.content[:4] == b"%PDF"
    tl = c.get(f"/families/{fam['fid']}").text
    assert "WhatsApp" in tl or "whatsapp" in tl.lower()
    rv = c.post(f"/quotations/{fam['v1']}/links/{d['id']}/revoke")
    assert rv.status_code == 200, rv.text
    g = httpx.get(f"{API}/public/q/{tok}")
    assert g.status_code == 410 and "This link is no longer active" in g.text
    assert raw


def test_rights(fam):
    c = client_for("consultant@vvinterio.test")
    lid = c.post(f"/quotations/{fam['v1']}/links", json={}).json()["id"]
    for who in ("designer@vvinterio.test", "frontdesk@vvinterio.test"):
        x = client_for(who)
        assert x.post(f"/quotations/{fam['v1']}/links", json={}).status_code == 403, who
        assert x.post(f"/quotations/{fam['v1']}/links/{lid}/revoke").status_code == 403, who
        assert x.get(f"/quotations/{fam['v1']}/compare/{fam['v2']}").status_code == 403, who
    assert httpx.post(f"{API}/quotations/{fam['v1']}/links", json={}).status_code == 401
    assert httpx.get(f"{API}/quotations/{fam['v1']}/compare/{fam['v2']}").status_code == 401


PLACED = ["fit_rooms", "boards", "pictures", "assets", "packages", "present_sessions", "share_links", "tv_links", "slot_claims"]


def snap(cid=None):
    """Parallel-safe (MBR3): with a card id, hash only the placement docs that reference that card — other workers re-render boards meanwhile."""
    out = {}
    for n in PLACED:
        h = hashlib.sha256()
        for d in DB[n].find({}).sort("_id", 1):
            j = json_util.dumps(d, sort_keys=True)
            if cid is None or cid in j:
                h.update(j.encode())
        out[n] = h.hexdigest()
    return out


def test_review_queue_edit_undo():
    o = client_for("owner@vvinterio.test")
    q = o.get("/asset1/review")
    assert q.status_code == 200 and q.json()["count"] >= 100
    cid = f"tscheck-pol1sdet-{uuid.uuid4().hex[:8]}"
    DB.fit_cards.insert_one({"id": cid, "kind": "db", "room": "living", "level": "modern", "style": "modern-1", "camera_angle": "wide", "quality": 0.8,
                             "india_fit": 0.6, "materials": [], "colours": ["Greige"], "needs_review": ["materials", "colours"]})
    before = snap(cid)
    for who in ("consultant@vvinterio.test", "designer@vvinterio.test"):
        assert client_for(who).post(f"/asset1/review/{cid}", json={"field": "materials", "value": ["brass"]}).status_code == 403
    r = o.post(f"/asset1/review/{cid}", json={"field": "materials", "value": ["teak wood"]})
    assert r.status_code == 200 and r.json()["by"] and r.json()["at"] and r.json()["left"] == ["colours"]
    r = o.post(f"/asset1/review/{cid}", json={"field": "colours", "confirm": True})
    assert r.status_code == 200 and r.json()["done"] is True
    assert DB.fit_cards.find_one({"id": cid})["needs_review"] == []
    u = o.post(f"/asset1/review/{cid}/undo")
    assert u.status_code == 200, u.text
    assert "colours" in DB.fit_cards.find_one({"id": cid})["needs_review"]
    assert snap(cid) == before
