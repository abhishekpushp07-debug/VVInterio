# FM5: private 7-day share links (no prices, revocable, WhatsApp tap only) and staff-only meeting notes → Timeline.
import json
import re
import os
from datetime import datetime, timedelta, timezone

import httpx
import pytest
from dotenv import load_dotenv
from pymongo import MongoClient

from conftest import BASE, client_for

FID = "efa12c7b5c58"  # the suites' own Present test family (GM C-1102)
NOTE = "tscheck-note: wants more storage in the kids' room"


@pytest.fixture(scope="module")
def mdb():
    load_dotenv("/app/backend/.env")
    d = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    made = []
    yield d, made
    d.share_links.update_many({"id": {"$in": made}}, {"$set": {"revoked_at": datetime.now(timezone.utc).isoformat(), "archived": True, "archived_reason": "tscheck"}})


@pytest.fixture(scope="module")
def owner():
    return client_for("owner@vvinterio.test")


def test_share_link_private_no_prices_expires_revokes(mdb, owner):
    d, made = mdb
    r = owner.post(f"/families/{FID}/shares", json={})
    assert r.status_code == 200
    s = r.json()
    made.append(s["id"])
    tok = s["token"]
    assert s["path"] == f"/s/{tok}" and s["status"] == "Active"
    days = (datetime.fromisoformat(s["expires_at"]) - datetime.fromisoformat(s["created_at"])).total_seconds() / 86400
    assert abs(days - 7) < 0.01
    assert d.share_links.count_documents({"token_hash": {"$exists": True}, "id": s["id"]}) == 1 and not d.share_links.find_one({"token": tok})  # only the hash is stored
    pub = httpx.get(f"{BASE}/public/share/{tok}", timeout=60)
    assert pub.status_code == 200 and "noindex" in pub.headers.get("x-robots-tag", "")
    txt = json.dumps(pub.json()).lower()
    for bad in ("price", "₹", "rate", "quantity", "meera", "rohan", "consultant", "token_hash", "created_by"):
        assert bad not in txt, bad
    p = pub.json()
    assert p["designs"] and re.fullmatch(r"[A-Z]+-\d+", p["flat"])  # REL3: the shared family's flat label (it moved flats since FM5)
    aid = next((x["image"]["asset_id"] for x in p["designs"] if x.get("image") and x["image"].get("asset_id")), None)
    if aid:
        assert httpx.get(f"{BASE}/public/share/{tok}/media/{aid}", timeout=60).status_code == 200
    other = d.assets.find_one({"audience": {"$ne": "Public"}, "id": {"$ne": aid}}, {"id": 1})
    assert httpx.get(f"{BASE}/public/share/{tok}/media/{other['id']}", timeout=60).status_code == 404  # only this page's images
    assert httpx.get(f"{BASE}/public/share/not-a-real-token", timeout=30).status_code == 410
    assert httpx.post(f"{BASE}/families/{FID}/shares", json={}, timeout=30).status_code == 401
    d.share_links.update_one({"id": s["id"]}, {"$set": {"expires_at": (datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat()}})
    assert httpx.get(f"{BASE}/public/share/{tok}", timeout=30).status_code == 410  # expired
    s2 = owner.post(f"/families/{FID}/shares", json={}).json()
    made.append(s2["id"])
    assert owner.post(f"/families/{FID}/shares/{s2['id']}/revoke").json()["status"] == "Revoked"
    assert httpx.get(f"{BASE}/public/share/{s2['token']}", timeout=30).status_code == 410
    rows = {x["id"]: x["status"] for x in owner.get(f"/families/{FID}/shares").json()["shares"]}
    assert rows[s["id"]] == "Expired" and rows[s2["id"]] == "Revoked"
    tl = json.dumps(d.projects.find_one({"id": FID}, {"timeline": {"$slice": -10}})["timeline"])
    assert "Shared a private summary link" in tl and "Revoked the shared summary link" in tl


def test_note_staff_only_to_timeline(mdb, owner):
    d, _ = mdb
    assert httpx.post(f"{BASE}/families/{FID}/notes", json={"text": NOTE}, timeout=30).status_code == 401
    assert owner.post(f"/families/{FID}/notes", json={"text": "   "}).status_code in (400, 422)  # 422 in practice (accepted)
    r = owner.post(f"/families/{FID}/notes", json={"text": NOTE})
    assert r.status_code == 200 and r.json()["message"] == "Saved to Timeline"
    assert any(NOTE in (e.get("text") or "") for e in d.projects.find_one({"id": FID}, {"timeline": {"$slice": -5}})["timeline"])
    s = owner.post(f"/families/{FID}/shares", json={}).json()
    _[0:0] = [s["id"]]
    assert NOTE not in json.dumps(httpx.get(f"{BASE}/public/share/{s['token']}", timeout=60).json())  # never on the share page
