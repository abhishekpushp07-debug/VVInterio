"""SEL1 room plan (REQ SEL1 resolver): hearted wins, Items & swaps (read only), the vibe fills the rest, untick → Not included; speed; never writes projects.sels."""
import hashlib
import json
import os
import sys
import time
import uuid

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import client_for  # noqa: E402
from uitest_card1_fixture import db  # noqa: E402
import uitest_sel1_fixture as fxm  # noqa: E402


@pytest.fixture(scope="module")
def o():
    return client_for("owner@vvinterio.test")


@pytest.fixture(scope="module")
def fx(o):
    f = fxm.make(o)
    yield f
    fxm.drop(f["vv"]["borrow"])


def room(plan, name):
    return {p["category"]: p for p in next(r for r in plan["rooms"] if r["name"] == name)["products"]}


def test_vv_hearted_sofa_wins_vibe_fills_rest_rug_unticked(o, fx):
    p = room(o.get(f"/roomplan/{fx['vv']['session']}").json(), "Living room")
    assert p["sofa"]["label"] == "You chose ♥" and p["sofa"]["title"] == "uitest Specific sofa" and p["sofa"]["replaces"] == "Rounded linen sofa"
    assert p["coffee table"]["label"] == "From your vibe" and p["coffee table"]["unticked"] is False
    assert p["rug"]["label"] == "Not included" and p["rug"]["unticked"] is True


def test_tick_back_is_the_undo(o, fx):
    s, living = fx["vv"]["session"], fx["vv"]["living"]
    p = room(o.post(f"/roomplan/{s}/tick", json={"room_id": living, "category": "rug"}).json(), "Living room")
    assert p["rug"]["label"] == "From your vibe" and p["rug"]["title"] == "Jute rug"
    p = room(o.post(f"/roomplan/{s}/skip", json={"room_id": living, "category": "rug", "item_ref": "board:USEL1:2"}).json(), "Living room")
    assert p["rug"]["label"] == "Not included"


def test_older_family_look_swap_off_and_hearted(o, fx):
    before = hashlib.sha256(json.dumps(db.projects.find_one({"id": fxm.OLD["family"]}, {"_id": 0, "sels": 1}), sort_keys=True, default=str).encode()).hexdigest()
    d = o.get(f"/roomplan/{fxm.OLD['session']}").json()
    assert d["kind"] == "older" and len(d["rooms"]) >= 8
    p = room(d, "Living")
    assert p["coffee table"]["label"] == "You chose ♥" and p["coffee table"]["replaces"]
    assert p["sofa"]["label"] == "Your swap" and p["tv unit"]["label"] == "Not included"
    assert all(x["label"] == "From your vibe" for r in d["rooms"] if r["name"] == "Kitchen" for x in r["products"])
    after = hashlib.sha256(json.dumps(db.projects.find_one({"id": fxm.OLD["family"]}, {"_id": 0, "sels": 1}), sort_keys=True, default=str).encode()).hexdigest()
    assert before == after  # never writes projects.sels


def test_no_prices_and_every_row_has_a_source(o, fx):
    for s in (fx["vv"]["session"], fxm.OLD["session"]):
        d = o.get(f"/roomplan/{s}").json()
        assert "price" not in json.dumps(d).lower()
        assert all(x["source"] and x["label"] for r in d["rooms"] for x in r["products"])


def test_speed_14_rooms_and_40_hearts(o, fx):
    rows = [{"id": uuid.uuid4().hex[:12], "family_id": fxm.OLD["family"], "unit_id": fxm.OLD["unit"], "key": f"item:usel1-{i}", "kind": "item", "title": f"uitest chair {i}",
             "room_id": ["LIV", "DIN", "MBR", "KIT"][i % 4], "category": "Chair", "at": "2026-12-20T00:00:00+00:00", "by": "uitest"} for i in range(40)]
    db.card1_selections.insert_many(rows)
    try:
        ms = sorted(o.get(f"/roomplan/{fxm.OLD['session']}").json()["ms"] for _ in range(5))
        assert ms[2] <= 150, ms
    finally:
        db.card1_selections.delete_many({"id": {"$in": [r["id"] for r in rows]}})
    t = time.time()
    o.get(f"/roomplan/{fx['vv']['session']}")
    assert time.time() - t < 2


def test_another_meeting_cannot_untick_this_family(fx):
    fd = client_for("frontdesk@vvinterio.test")
    r = fd.post(f"/roomplan/{fx['vv']['session']}/skip", json={"room_id": fx["vv"]["living"], "category": "sofa"})
    assert r.status_code in (200, 403)  # front desk may run a meeting; the untick lands on this meeting's own family only
    if r.status_code == 200:
        assert db.card1_vibe_skips.count_documents({"category": "sofa", "family_id": {"$ne": db.present_sessions.find_one({"id": fx["vv"]["session"]})["family_id"]}, "session_id": fx["vv"]["session"]}) == 0
        fd.post(f"/roomplan/{fx['vv']['session']}/tick", json={"room_id": fx["vv"]["living"], "category": "sofa"})
