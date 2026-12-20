"""VVC2 — Present from inside Veena Vatika (REQ-2094..2110): the meeting is always for the chosen VV flat (Olive / Pearl / Marine models with their own
spaces and walkthrough), flat chooser, VV meeting bar, meetings, hearts, versions, next step + Due today / Overdue, tower counts, CSV export, visits →
Visit booked, malformed walkthrough links refused. No paid AI."""
import csv
import io
import os
import sys
from datetime import datetime, timedelta, timezone

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import client_for  # noqa: E402
from uitest_card1_fixture import db  # noqa: E402

NAME = "tscheck VVC2"
IST = timezone(timedelta(hours=5, minutes=30))


@pytest.fixture(scope="module")
def fx():
    from uitest_vvc1_fixture import drop, make
    out = make(NAME, n=40)
    yield out
    drop(NAME)


@pytest.fixture(scope="module")
def fd():
    return client_for("frontdesk@vvinterio.test")


@pytest.fixture(scope="module")
def o():
    return client_for("owner@vvinterio.test")


def spaces(c, sid):
    return [x["name"] for x in c.get(f"/card1/{sid}/hub").json()["spaces"]]


def test_present_is_always_for_the_chosen_flat(fx, fd):  # REQ-2094..2096, Q-1913
    r = fd.post(f"/vv/customers/{fx['two_flat']}/present", json={})
    assert r.status_code == 400 and r.json()["error"]["code"] == "choose_flat"
    seen = []
    for fid, unit, tower in ((fx["two_flat"], fx["olive_121"], "Olive"), (fx["two_flat"], fx["pearl_205"], "Pearl"), (fx["marine"], None, "Marine")):
        m = fd.post(f"/vv/customers/{fid}/present", json={"unit_id": unit}).json()
        assert m["flat"].startswith(tower)
        assert db.present_sessions.find_one({"id": m["id"]})["unit_id"] == (unit or fx["marine_101"])
        assert spaces(fd, m["id"]) == ["Living room", fx[tower]["space"]]  # that tower's model — never another flat's
        w = fd.get(f"/present2/{m['id']}/welcome").json()
        assert w["tower"] == tower and fx[tower]["walk"].rstrip("/") in str(w["walkthrough"])
        bar = fd.get(f"/vv/meet/{m['id']}").json()
        assert bar["family"].startswith(NAME) and bar["flat"] == m["flat"] and bar["family_id"] == fid
        seen.append(m["id"])
    # REL2 (root, iteration_134 fix): switching flats ends the previous meeting and opens exactly one new meeting for the chosen flat
    assert seen[0] != seen[1] and db.present_sessions.find_one({"id": seen[0]})["ended_at"] and not db.present_sessions.find_one({"id": seen[1]})["ended_at"]
    assert fd.post(f"/vv/customers/{fx['two_flat']}/present", json={"unit_id": fx["olive_116"]}).status_code == 404
    non_vv = db.present_sessions.find_one({"family_id": {"$nin": db.projects.distinct("id", {"project_scope": {"$exists": True}})}}, {"id": 1})
    assert fd.get(f"/vv/meet/{non_vv['id']}").status_code == 404


def test_meetings_hearts_versions(fx, fd):  # REQ-2099..2101
    m = fd.get(f"/vv/customers/{fx['two_flat']}/meetings").json()["meetings"]
    assert m and m[0]["flat"] in ("Olive 121", "Pearl 205") and m[0]["by"] and m[0]["furthest"]
    h = fd.get(f"/vv/customers/{fx['two_flat']}/hearts").json()["flats"]
    assert sorted(x["flat"] for x in h) == ["Olive 121", "Pearl 205"] and all("rooms" in x for x in h)
    v = fd.get(f"/vv/customers/{fx['kapoor_confirmed']}/versions").json()["versions"]
    assert [x["n"] for x in v] == [1] and v[0]["flat"] == "Olive 102" and v[0]["pdf"] is True  # GAL1: the fixture version now has its PDF
    pdf = fd.get(f"/vv/customers/{fx['kapoor_confirmed']}/versions/{v[0]['id']}/pdf")
    assert pdf.status_code == 200 and pdf.content[:4] == b"%PDF"


def test_next_step_due_chips(fx, fd, o):  # REQ-2103
    today = datetime.now(IST).date()
    assert fd.post(f"/vv/customers/{fx['mehta']}/next", json={"date": today.isoformat(), "note": "Call back"}).json()["next"]["due"] == "Due today"
    fd.post(f"/vv/customers/{fx['marine']}/next", json={"date": (today - timedelta(days=2)).isoformat(), "note": "Send plan"})
    fd.post(f"/vv/customers/{fx['two_flat']}/next", json={"date": (today + timedelta(days=3)).isoformat()})
    rows = {c["id"]: c for c in o.get("/vv/customers", params={"project": fx["project"]}).json()["customers"]}
    assert rows[fx["mehta"]]["due"] == "Due today" and rows[fx["marine"]]["due"] == "Overdue" and rows[fx["two_flat"]]["due"] is None
    assert fd.post(f"/vv/customers/{fx['mehta']}/next", json={"date": None}).json()["next"] is None
    assert fd.post(f"/vv/customers/{fx['mehta']}/next", json={"date": "31-12-2026"}).status_code == 400


def test_tower_counts_and_csv(fx, o, fd):  # REQ-2104/2106
    st = o.get(f"/vv/projects/{fx['project']}/tower-stats").json()["towers"]
    assert st[fx["towers"]["Marine"]] == {"customers": 1, "presented": 1, "confirmed": 0}
    assert st[fx["towers"]["Olive"]]["confirmed"] >= 1 and st[fx["towers"]["Pearl"]]["presented"] >= 1
    assert fd.get("/vv/customers.csv", params={"project": fx["project"]}).status_code == 403
    r = o.get("/vv/customers.csv", params={"project": fx["project"]})
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/csv")
    rows = list(csv.reader(io.StringIO(r.content.decode("utf-8-sig"))))
    assert rows[0][:4] == ["Family", "Ref", "Stage", "Flats"] and len(rows) == 1 + o.get("/vv/customers", params={"project": fx["project"]}).json()["total"]
    assert not any(w in r.text.lower() for w in ("₹", "price", "budget"))
    assert any(x[0] == f"{NAME} Two-flat family" and x[3] == "Olive 121; Pearl 205" for x in rows)


def test_visit_booking_moves_lead_to_visit_booked(fx, fd):  # REQ-2102
    c = db.projects.find_one({"project_scope": fx["project"], "kind": "family", "vv.stage": "Lead", "family.members.0": {"$exists": True}}, {"id": 1})
    days = fd.get("/visits/slots", params={"type": "showroom", "days": 14}).json()["days"]
    sl = next(s for d in days for s in d["slots"])
    v = fd.post("/visits", json={"type": "showroom", "start": sl["start"], "family_id": c["id"], "consultant_id": sl["consultant_id"], "room_id": sl["room_id"]})
    assert v.status_code == 200, v.text
    p = fd.get(f"/vv/customers/{c['id']}").json()
    assert p["stage"] == "Visit booked" and p["stage_log"][-1]["from"] == "Lead"
    assert [x["id"] for x in fd.get(f"/vv/customers/{c['id']}/visits").json()["visits"]] == [v.json()["id"]]
    assert fd.post(f"/visits/{v.json()['id']}/cancel", json={"reason": "tscheck"}).status_code == 200
    p = fd.get(f"/vv/customers/{c['id']}").json()  # the booking moved it automatically → cancelling the only visit undoes it, logged
    assert p["stage"] == "Lead" and p["stage_log"][-1] == {**p["stage_log"][-1], "stage": "Lead", "from": "Visit booked", "by": "Visit cancelled"}
    m = db.projects.find_one({"project_scope": fx["project"], "kind": "family", "vv.stage": "Lead", "id": {"$ne": c["id"]}}, {"id": 1})
    assert fd.post(f"/vv/customers/{m['id']}/stage", json={"stage": "Visit booked"}).status_code == 200  # staff set it by hand
    v2 = fd.post("/visits", json={"type": "showroom", "start": sl["start"], "family_id": m["id"], "consultant_id": sl["consultant_id"], "room_id": sl["room_id"]})
    assert v2.status_code == 200, v2.text
    assert fd.post(f"/visits/{v2.json()['id']}/cancel", json={"reason": "tscheck"}).status_code == 200
    assert fd.get(f"/vv/customers/{m['id']}").json()["stage"] == "Visit booked"  # manual stage is left alone


def test_malformed_walkthrough_refused(fx, o):  # REQ-2109
    m = fx["Olive"]["model"]
    for bad in ("htps://olive.example.com", "olive walkthrough", "https://", "https://olive example.com/"):
        r = o.put(f"/vv/models/{m}/walkthrough", json={"url": bad})
        assert r.status_code == 400 and r.json()["error"]["message"] == "This link doesn't look right — check it starts with https://", bad
    assert o.put(f"/vv/models/{m}/gallery", json={"url": "not a link"}).status_code == 400
    assert o.put(f"/vv/models/{m}/walkthrough", json={"url": fx["Olive"]["walk"]}).status_code == 200


def test_switching_flat_after_progress_starts_a_new_meeting_and_hearts_count(fx, fd):
    a = fd.post(f"/vv/customers/{fx['two_flat']}/present", json={"unit_id": fx["olive_121"]}).json()
    fd.patch(f"/present/{a['id']}", json={"chapter": "inspiration"})
    sp = fd.get(f"/card1/{a['id']}/hub").json()["spaces"]
    db.card1_selections.insert_one({"id": "tscheck-h1", "family_id": fx["two_flat"], "unit_id": fx["olive_121"], "room": "Study", "title": "Oak desk", "key": "tscheck:1",
                                    "session_id": a["id"], "kind": "picture", "at": "2026-12-19T10:00:00+00:00", "by": "tscheck"})
    b = fd.post(f"/vv/customers/{fx['two_flat']}/present", json={"unit_id": fx["pearl_205"]}).json()
    assert b["id"] != a["id"] and db.present_sessions.find_one({"id": a["id"]})["ended_at"] and sp
    ms = {m["id"]: m for m in fd.get(f"/vv/customers/{fx['two_flat']}/meetings").json()["meetings"]}
    assert ms[a["id"]]["flat"] == "Olive 121" and ms[b["id"]]["flat"] == "Pearl 205" and ms[a["id"]]["furthest"] == "Inspiration"
    h = {x["flat"]: x for x in fd.get(f"/vv/customers/{fx['two_flat']}/hearts").json()["flats"]}
    assert h["Olive 121"]["total"] >= 1 and {"room": "Study", "count": 1, "titles": ["Oak desk"]} in h["Olive 121"]["rooms"]
    db.card1_selections.delete_one({"id": "tscheck-h1"})
