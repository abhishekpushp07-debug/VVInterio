# Cycle 10.2 retest (iteration 28): walk-in on closed day, prefill masking, merge guard, tick -> waitlist notice, visit detail after cancel
import uuid
from datetime import datetime, timedelta, timezone
import pytest
import requests
from pymongo import MongoClient
from dotenv import dotenv_values

LOCAL = "http://localhost:8001/api"
_c = dotenv_values("/app/backend/.env")
db = MongoClient(_c["MONGO_URL"])[_c["DB_NAME"]]
PW = __import__("dotenv").dotenv_values("/app/backend/.env")["SEED_STAFF_PASSWORD"]


def ip():
    return f"10.{uuid.uuid4().int % 250}.{uuid.uuid4().int % 250}.{uuid.uuid4().int % 250}"


def phone():
    return "9" + str(uuid.uuid4().int)[:9]


def login(e):
    r = requests.post(f"{LOCAL}/auth/login", json={"email": e, "password": PW}, timeout=30)
    return {"Authorization": f"Bearer {r.json()['token']}"}


@pytest.fixture(scope="module")
def tok():
    return {k: login(f"{k}@vvinterio.test") for k in ("owner", "frontdesk", "consultant", "designer")}


@pytest.fixture(scope="module")
def created():
    ids = {"visits": [], "leads": [], "wait": [], "fams": []}
    yield ids
    db.slot_claims.delete_many({"visit_id": {"$in": ids["visits"]}})
    db.visits.delete_many({"id": {"$in": ids["visits"]}})
    db.outbox.delete_many({"$or": [{"visit_id": {"$in": ids["visits"]}}, {"lead_id": {"$in": ids["leads"]}}, {"waitlist_id": {"$in": ids["wait"]}}]})
    db.lead_audit.delete_many({"lead_id": {"$in": ids["leads"]}})
    db.enquiries.delete_many({"id": {"$in": ids["leads"]}})
    db.visit_waitlist.delete_many({"id": {"$in": ids["wait"]}})
    db.projects.delete_many({"id": {"$in": ids["fams"]}})


def new_lead(t, created, ph=None, name="TEST Iter28 Lead"):
    r = requests.post(f"{LOCAL}/leads", json={"name": name, "phone": ph or phone(), "source": "phone"}, headers=t, timeout=30)
    assert r.status_code == 200, r.text
    d = r.json()
    lid = d.get("id") or d.get("lead", {}).get("id")
    created["leads"].append(lid)
    return lid


# FIX 1: walk-in today (Sunday, branch closed) -> Waiting, no consultant/room, no claims
def test_walkin_on_closed_day_is_waiting(tok, created):
    today = datetime.now(timezone.utc).astimezone(timezone(timedelta(hours=5, minutes=30)))
    r = requests.post(f"{LOCAL}/visits/walk-in", json={"name": "TEST Walkin Sunday", "phone": phone()}, headers=tok["frontdesk"], timeout=30)
    assert r.status_code == 200, r.text
    v = r.json()
    created["visits"].append(v["id"])
    if v.get("lead_id"):
        created["leads"].append(v["lead_id"])
    if today.weekday() == 6:
        assert v["status"] == "Waiting", v
        assert not v.get("consultant_id") and not v.get("room_id")
        assert db.slot_claims.count_documents({"visit_id": v["id"]}) == 0
    # appears on today agenda as Waiting
    t = requests.get(f"{LOCAL}/visits-today", headers=tok["frontdesk"], timeout=30).json()
    assert any(x["id"] == v["id"] for x in t["visits"])


# FIX 6: prefill full mobile for owner, masked for front desk / unassigned consultant
def test_prefill_masking(tok, created):
    ph = phone()
    lid = new_lead(tok["owner"], created, ph)
    o = requests.get(f"{LOCAL}/visits/prefill?lead_id={lid}", headers=tok["owner"], timeout=30).json()
    assert o["phone"] == ph
    f = requests.get(f"{LOCAL}/visits/prefill?lead_id={lid}", headers=tok["frontdesk"], timeout=30).json()
    assert f["phone"] != ph and "••••" in f["phone"] and f["phone"].endswith(ph[-4:])
    c = requests.get(f"{LOCAL}/visits/prefill?lead_id={lid}", headers=tok["consultant"], timeout=30)
    if c.status_code == 200:
        assert c.json()["phone"] != ph


# Code review: merge refused when the target lead itself is merged
def test_merge_refuses_merged_target(tok, created):
    ph = phone()
    a = new_lead(tok["owner"], created, ph, "TEST Merge A")
    b = new_lead(tok["owner"], created, ph, "TEST Merge B")
    c = new_lead(tok["owner"], created, ph, "TEST Merge C")
    r = requests.post(f"{LOCAL}/leads/{a}/merge", json={"other_id": b}, headers=tok["owner"], timeout=30)
    assert r.status_code == 200, r.text
    # b is now merged into a -> merging c into b must fail
    r2 = requests.post(f"{LOCAL}/leads/{b}/merge", json={"other_id": c}, headers=tok["owner"], timeout=30)
    assert r2.status_code == 400, r2.text
    # merging already-merged b into a again must fail
    r3 = requests.post(f"{LOCAL}/leads/{a}/merge", json={"other_id": b}, headers=tok["owner"], timeout=30)
    assert r3.status_code == 400


# FIX 4: tick() expiring a hold notifies the waitlist for that day
def test_tick_expired_hold_notifies_waitlist(tok, created):
    d = requests.get(f"{LOCAL}/public/visits/slots?type=showroom", headers={"X-Forwarded-For": ip()}, timeout=30).json()
    day = [x for x in d["days"] if x["slots"]][-1]
    start = day["slots"][0]["start"]
    h = requests.post(f"{LOCAL}/public/visits/hold", json={"type": "showroom", "start": start}, headers={"X-Forwarded-For": ip()}, timeout=30)
    assert h.status_code == 200, h.text
    vid = h.json()["hold_id"]
    created["visits"].append(vid)
    v = db.visits.find_one({"id": vid}, {"_id": 0, "branch_id": 1})
    wid = uuid.uuid4().hex
    created["wait"].append(wid)
    db.visit_waitlist.insert_one({"id": wid, "name": "TEST Waitlist Iter28", "phone": phone(), "date": day["date"], "branch_id": v["branch_id"], "type": "showroom",
                                  "status": "Waiting", "created_at": datetime.now(timezone.utc).isoformat()})
    past = (datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat()
    db.visits.update_one({"id": vid}, {"$set": {"hold_until": past}})
    db.slot_claims.update_many({"visit_id": vid}, {"$set": {"hold_until": past}})
    r = requests.post(f"{LOCAL}/visits-tick", headers=tok["owner"], timeout=60)
    assert r.status_code == 200 and r.json()["expired_holds"] >= 1
    assert db.visits.find_one({"id": vid})["status"] == "Expired"
    assert db.visit_waitlist.find_one({"id": wid})["status"] == "Notified"
    assert db.outbox.count_documents({"waitlist_id": wid, "channel": "whatsapp", "status": "Not sent (outbox only)"}) == 1
    assert requests.post(f"{LOCAL}/visits-tick", headers=tok["frontdesk"], timeout=30).status_code == 403


# FIX 2 (API side): GET /visits/{id} reflects reschedule and cancel
def test_visit_detail_after_reschedule_and_cancel(tok, created):
    d = requests.get(f"{LOCAL}/visits/slots?type=video", headers=tok["owner"], timeout=30).json()
    days = [x for x in d["days"] if len(x["slots"]) >= 2]
    s1, s2 = days[-1]["slots"][0]["start"], days[-1]["slots"][1]["start"]
    r = requests.post(f"{LOCAL}/visits", json={"type": "video", "start": s1, "name": "TEST Resched Iter28", "phone": phone()}, headers=tok["owner"], timeout=30)
    assert r.status_code == 200, r.text
    v = r.json()
    created["visits"].append(v["id"])
    created["leads"].append(db.visits.find_one({"id": v["id"]})["lead_id"])
    r = requests.post(f"{LOCAL}/visits/{v['id']}/reschedule", json={"reason": "TEST move", "start": s2}, headers=tok["owner"], timeout=30)
    assert r.status_code == 200, r.text
    g = requests.get(f"{LOCAL}/visits/{v['id']}", headers=tok["owner"], timeout=30).json()
    assert g["start"] == s2 or datetime.fromisoformat(g["start"]) == datetime.fromisoformat(s2)
    r = requests.post(f"{LOCAL}/visits/{v['id']}/cancel", json={"reason": "TEST cancel"}, headers=tok["owner"], timeout=30)
    assert r.status_code == 200
    g = requests.get(f"{LOCAL}/visits/{v['id']}", headers=tok["owner"], timeout=30).json()
    assert g["status"] == "Cancelled"
    assert db.slot_claims.count_documents({"visit_id": v["id"]}) == 0


# FIX 7: utilisation forbidden for consultant (UI shows error box)
def test_utilisation_consultant_forbidden(tok):
    assert requests.get(f"{LOCAL}/visits-utilisation", headers=tok["consultant"], timeout=30).status_code == 403
    assert requests.get(f"{LOCAL}/visits-utilisation", headers=tok["owner"], timeout=30).status_code == 200
