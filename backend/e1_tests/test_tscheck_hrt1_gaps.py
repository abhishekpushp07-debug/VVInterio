"""HRT1 retest gaps: Not chosen rows (JRN-1643), isolation (1654), Confirm v1->v2 via Heart change (1655), empty (1657), TV Heart state (1653)."""
import hashlib
import json
import os
import sys

import httpx
import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import BASE, client_for  # noqa: E402
from uitest_card1_fixture import db  # noqa: E402
from uitest_hrt1_fixture import drop, make  # noqa: E402

NAME = "tscheck HRT1 gaps"


@pytest.fixture(scope="module")
def fx():
    drop(NAME)
    d = make(NAME)
    a = d["vv_a"]
    site = db.models.find_one({"spaces.id": a["rooms"]["Dining"]})["site_id"]
    # fixture-copy only: no Dining patterns, no Cushions products, no pattern/product hearts
    db.vv_items.update_many({"site_id": site, "$or": [{"space_id": a["rooms"]["Dining"], "kind": "pattern"}, {"cat_key": "cushions"}]},
                            {"$set": {"deleted_at": "2026-12-20T00:00:00+00:00"}})
    db.card1_selections.delete_many({"session_id": a["session"], "kind": {"$in": ["pattern", "product"]}})
    yield {"o": client_for("owner@vvinterio.test"), "d": d}
    drop(NAME)


def heart(fx, sid):
    r = fx["o"].get(f"/hrt1/{sid}/heart")
    assert r.status_code == 200, r.text
    return r.json()


def test_not_chosen_rows_and_counts(fx):
    h = heart(fx, fx["d"]["vv_a"]["session"])
    rooms = {r["name"]: r for r in h["rooms"]}
    # REL2: live HRT1 rule (root-accepted): a room that offers no patterns has no pattern row and nothing to choose
    assert rooms["Dining"]["pattern"] is None and rooms["Dining"]["to_choose"] == 0
    cush = next(c for c in rooms["Living room"]["categories"] if c["name"] == "Cushions")
    assert cush["state"] == "missing"
    assert h["to_choose"] == sum(r["to_choose"] for r in h["rooms"]) == 1  # Cushions only
    assert h["n"] == sum(r["n"] for r in h["rooms"]) + h["whole"]["n"] == 11


def test_isolation_same_model(fx):
    a, b = heart(fx, fx["d"]["vv_a"]["session"]), heart(fx, fx["d"]["vv_b"]["session"])
    ja, jb = json.dumps(a), json.dumps(b)
    assert "Only family B's picture" in jb and "Only family B's picture" not in ja
    assert "Calm Teak design" in ja and "Calm Teak design" not in jb and b["n"] == 1


def test_confirm_v1_then_heart_change_v2_share_latest(fx):
    o, a = fx["o"], fx["d"]["vv_a"]
    sid = a["session"]
    r1 = o.post(f"/card1/{sid}/confirm", json={"anyway": True})
    assert r1.status_code == 200 and r1.json()["version"]["n"] == 1, r1.text
    v1 = db.pre5_versions.find_one({"family_id": a["family"], "n": 1}, {"_id": 0})
    snap = hashlib.sha256(json.dumps(v1, sort_keys=True, default=str).encode()).hexdigest()
    it = next(i for r in heart(fx, sid)["rooms"] for i in r["picks"] + r["looks"] if i["title"] == "Brass lamp corner")
    assert o.post(f"/hrt1/{sid}/remove", json={"id": it["id"]}).status_code == 200
    assert o.get(f"/card1/{sid}/hub").json()["version"]["changed"] is True
    r2 = o.post(f"/card1/{sid}/confirm", json={"anyway": True})
    assert r2.status_code == 200 and r2.json()["version"]["n"] == 2
    v1b = db.pre5_versions.find_one({"family_id": a["family"], "n": 1}, {"_id": 0})
    assert hashlib.sha256(json.dumps(v1b, sort_keys=True, default=str).encode()).hexdigest() == snap, "v1 immutable"
    tok = o.post(f"/families/{a['family']}/shares", json={"unit_id": a["unit"]}).json()["token"]
    sb = httpx.get(f"{BASE}/public/share/{tok}/book", timeout=60).json()
    assert sb["version"] == 2 and "₹" not in json.dumps(sb, ensure_ascii=False)


def test_tv_heart_hub_follows_room_and_viewer(fx):
    o, a = fx["o"], fx["d"]["vv_a"]
    sid, liv = a["session"], a["rooms"]["Living room"]
    o.patch(f"/present/{sid}", json={"chapter": "customise", "sub": "hub", "focus": {"heart_room": liv}})
    code = o.post(f"/present/{sid}/tv").json()["code"]
    t = httpx.post(f"{BASE}/public/tv/claim", json={"code": code}, timeout=30).json()["token"]
    st = httpx.get(f"{BASE}/public/tv/state", params={"token": t}, timeout=30).json()
    assert st["hub"]["heart"] and st["hub"]["room"] == liv
    assert "₹" not in json.dumps(st, ensure_ascii=False)


def test_empty_family_still_lists_rows(fx):
    sb = fx["d"]["vv_a"]["session"]  # VV B fixture unit has no model; empty the VV A copy last
    db.card1_selections.delete_many({"session_id": sb})
    h = heart(fx, sb)
    assert h["n"] == 0 and h["vv"] is True and len(h["rooms"]) == 2
    assert all(r["pattern"] is not None for r in h["rooms"] if r["name"] != "Dining"), "Default rows still listed"  # Dining offers no patterns (fixture)
