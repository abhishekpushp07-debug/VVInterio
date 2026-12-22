"""Cycle 10.3 Step 0: instant leads, residue archive, footer branches from Studio → Branches."""
import random
import sys
import uuid

sys.path[:0] = ["/app/backend", "/app/backend/tests"]
import pytest
import requests
from smoke_api import call, login
from p7_fixture import db
SERIAL = "c10_3"  # REL3: shares the C10.3 family / pitch settings with other modules (conftest.serial_shared_state)

LOCAL = "http://localhost:8001/api"


def phone():
    return "95" + "".join(random.SystemRandom().choice("0123456789") for _ in range(8))


@pytest.fixture(scope="module")
def tok():
    t = {r: login(f"{r}@vvinterio.test") for r in ("owner", "consultant")}
    yield t
    ids = [x["id"] for x in db.enquiries.find({"name": {"$regex": "^TEST C103"}}, {"id": 1})]
    db.enquiries.delete_many({"id": {"$in": ids}})
    db.lead_audit.delete_many({"lead_id": {"$in": ids}})
    db.outbox.delete_many({"subject": {"$regex": "TEST C103"}})
    db.branches.delete_many({"name": {"$regex": "^TEST C103"}})


def test_public_enquiry_is_a_lead_immediately(tok):
    runs = db.lead_migrations.count_documents({})
    r = requests.post(f"{LOCAL}/public/enquiry", json={"name": "TEST C103 Web", "phone": phone(), "society": "Green Meadows", "flat": "C-1102", "visit_type": "site"},
                      headers={"X-Forwarded-For": f"10.31.{random.randint(1, 250)}.3"}, timeout=30)
    assert r.status_code == 200
    lid = r.json()["id"]
    assert db.enquiries.find_one({"id": lid})["lead_v"] == 1
    s, d = call("GET", f"/leads/{lid}", token=tok["owner"])
    assert s == 200 and d["source"] == "website" and d["stage"] == "New" and d["flat"] == "C-1102" and d["history"][0]["kind"] == "created"
    c = requests.post(f"{LOCAL}/public/enquiries", json={"name": "TEST C103 Calc", "phone": phone(), "city": "Pune"}, headers={"X-Forwarded-For": f"10.32.{random.randint(1, 250)}.3"}, timeout=30)
    assert c.status_code == 200, c.text
    cid = c.json().get("id") or db.enquiries.find_one({"name": "TEST C103 Calc"})["id"]
    assert call("GET", f"/leads/{cid}", token=tok["consultant"])[1]["source"] == "calculator"
    call("GET", "/leads", token=tok["owner"])
    assert db.lead_migrations.count_documents({}) == runs
    assert db.enquiries.count_documents({"id": {"$in": [lid, cid]}, "lead_v": 1}) == 2 and len(db.enquiries.find_one({"id": lid})["history"]) == 1
    assert requests.post(f"{LOCAL}/public/enquiry", json={"name": "TEST C103 Bad", "phone": "12"}, headers={"X-Forwarded-For": "10.33.1.1"}, timeout=30).status_code == 400


def test_residue_archived_not_deleted(tok):
    import archive_residue
    from datetime import datetime, timedelta, timezone
    # QA1 (isolation): archive only residue older than 10 min, so the other xdist worker's in-flight tscheck data is left alone
    cut = (datetime.now(timezone.utc) - timedelta(minutes=10)).isoformat()
    keep = archive_residue.in_use(db)  # TST1: book1 fixtures with a live share link are never archived
    archive_residue.run(db, before=cut, keep_fixtures=True)
    again = archive_residue.run(db, before=cut, keep_fixtures=True)
    assert {k: again[k] for k in ("leads", "families", "visits", "societies", "flat_types")} == {"leads": 0, "families": 0, "visits": 0, "societies": 0, "flat_types": 0}, again
    assert not db.projects.count_documents({"id": {"$in": keep}, "archived": True}), "a fixture in use was archived"
    assert db.enquiries.count_documents({"name": {"$regex": "tscheck", "$options": "i"}, "archived": True}) > 0
    old = {x["id"] for x in db.enquiries.find({"name": {"$regex": "tscheck", "$options": "i"}, "created_at": {"$lt": cut}}, {"id": 1})}
    assert not any(x["id"] in old for x in call("GET", "/leads", token=tok["owner"])[1]["leads"])  # archived residue is hidden from Leads
    oldv = {x["id"] for x in db.visits.find({"name": {"$regex": "tscheck", "$options": "i"}, "created_at": {"$lt": cut}}, {"id": 1})}
    assert not any(v.get("id") in oldv for v in call("GET", "/visits-calendar?view=week", token=tok["owner"])[1]["visits"])


def test_footer_reads_real_branches_else_content(tok):
    site = requests.get(f"{LOCAL}/public/site", timeout=30).json()
    assert site["content"]["branches"][0]["name"] == "VV Interio Studio"
    hours = [{"open": "10:00", "close": "19:00"}] * 6 + [None]
    body = {"name": "TEST C103 Studio " + uuid.uuid4().hex[:4], "address": "Shop 4, Example Road", "city": "Pune", "map_url": "http://maps.example", "hours": hours, "holidays": [], "rooms": []}
    assert call("POST", "/branches", body, tok["owner"])[0] == 400
    body["map_url"] = "https://maps.google.com/?q=Example"
    assert call("POST", "/branches", body, tok["consultant"])[0] == 403
    assert call("POST", "/branches", body, tok["owner"])[0] == 200
    b = requests.get(f"{LOCAL}/public/site", timeout=30).json()["content"]["branches"]
    assert b == [{"name": body["name"], "address": "Shop 4, Example Road, Pune", "hours": "Mon–Sat · 10:00–19:00", "map_url": body["map_url"]}]
    assert "TEST —" not in str(b)
    db.branches.delete_many({"name": body["name"]})
    assert requests.get(f"{LOCAL}/public/site", timeout=30).json()["content"]["branches"][0]["name"] == "VV Interio Studio"
