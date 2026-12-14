# Cycle 10.2 edge cases (iteration 27): concurrent holds (no double booking), walk-in availability, calendar after cancel
import os
import concurrent.futures as cf
import uuid
import pytest
import requests
from pymongo import MongoClient
from dotenv import dotenv_values

LOCAL = "http://localhost:8001/api"
_c = dotenv_values("/app/backend/.env")
db = MongoClient(_c["MONGO_URL"])[_c["DB_NAME"]]
RID = "035167d8-95ad-410b-b1fd-5f6244397fdb"  # Rohan Mehta (seeded consultant)


def ip():
    return f"10.{uuid.uuid4().int % 250}.{uuid.uuid4().int % 250}.{uuid.uuid4().int % 250}"


@pytest.fixture(scope="module")
def owner():
    r = requests.post(f"{LOCAL}/auth/login", json={"email": "owner@vvinterio.test", "password": __import__("dotenv").dotenv_values("/app/backend/.env")["SEED_STAFF_PASSWORD"]})
    return {"Authorization": f"Bearer {r.json()['token']}"}


@pytest.fixture(scope="module")
def created():
    ids = {"visits": [], "leads": []}
    yield ids
    db.slot_claims.delete_many({"visit_id": {"$in": ids["visits"]}})
    db.visits.delete_many({"id": {"$in": ids["visits"]}})
    db.outbox.delete_many({"$or": [{"visit_id": {"$in": ids["visits"]}}, {"lead_id": {"$in": ids["leads"]}}]})
    db.lead_audit.delete_many({"lead_id": {"$in": ids["leads"]}})
    db.enquiries.delete_many({"id": {"$in": ids["leads"]}})


def free_slot():
    d = requests.get(f"{LOCAL}/public/visits/slots?type=showroom", headers={"X-Forwarded-For": ip()}).json()
    day = [x for x in d["days"] if x["slots"]][-1]
    return day["slots"][-1]["start"]


def test_concurrent_holds_only_capacity_succeeds(created):
    # 1 consultant on the TEST branch -> exactly one of 8 parallel holds may win
    start = free_slot()
    def hold(_):
        return requests.post(f"{LOCAL}/public/visits/hold", json={"type": "showroom", "start": start}, headers={"X-Forwarded-For": ip()})
    with cf.ThreadPoolExecutor(8) as ex:
        rs = list(ex.map(hold, range(8)))
    ok = [r.json()["hold_id"] for r in rs if r.status_code == 200]
    created["visits"].extend(ok)
    assert len(ok) == 1, [r.status_code for r in rs]
    assert all(r.status_code == 409 for r in rs if r.status_code != 200)


@pytest.mark.skip(reason="Cannot control 'now'; bug reproduced manually: walk-in on Sunday 13 Dec 10:15 IST assigned to Rohan (weekly Sunday=None, branch closed) - visits.walk_in ignores weekly availability/leave/branch hours")
def test_walkin_respects_consultant_availability():
    pass


def test_cancelled_visit_absent_from_calendar(owner, created):
    start = free_slot()
    r = requests.post(f"{LOCAL}/visits", json={"type": "showroom", "start": start, "name": "TEST Edge Cal", "phone": "9876508888", "branch_id": "branch-test"}, headers=owner)
    assert r.status_code == 200, r.text
    v = r.json()
    created["visits"].append(v["id"])
    created["leads"].append(v["lead_id"])
    c = requests.post(f"{LOCAL}/visits/{v['id']}/cancel", json={"reason": "TEST edge"}, headers=owner)
    assert c.status_code == 200 and c.json()["status"] == "Cancelled"
    cal = requests.get(f"{LOCAL}/visits-calendar", params={"view": "day", "start": v["date"]}, headers=owner).json()
    assert v["id"] not in [x["id"] for x in cal["visits"]]
    # slot freed -> staff can book same start again
    assert db.slot_claims.count_documents({"visit_id": v["id"]}) == 0
