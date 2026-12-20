"""TEST WRITE GUARD: a local test request may only write families / selections / versions it registered as its own fixture."""
import random
from pymongo import MongoClient
from conftest import client_for

_E = __import__("dotenv").dotenv_values("/app/backend/.env")
db = MongoClient(_E["MONGO_URL"])[_E["DB_NAME"]]


def test_guard_blocks_writes_on_records_outside_the_fixture_registry():
    o = client_for("owner@vvinterio.test")
    unit = db.units.find_one({"test_only": True, "id": {"$nin": db.projects.distinct("flats.unit_id", {"kind": "family"})}}, {"_id": 0, "id": 1})
    r = o.post("/families", json={"name": "TSCHECK TWG1 family", "mobile": f"64{random.SystemRandom().randint(10000000, 99999999)}", "unit_id": unit["id"], "consent": True})
    assert r.status_code == 200, r.text
    fid = r.json()["id"]
    try:
        assert db.test_registry.find_one({"id": fid}), "a family created in a test request registers itself"
        assert o.patch(f"/families/{fid}", json={"brief": "own fixture — allowed"}).status_code == 200
        db.test_registry.delete_one({"id": fid})  # now it looks like a record this test does not own
        before = db.projects.find_one({"id": fid}, {"_id": 0, "brief": 1})
        r = o.patch(f"/families/{fid}", json={"brief": "must be blocked"})
        assert r.status_code == 409, r.text  # TEST WRITE GUARD (message is sanitised for clients)
        assert db.projects.find_one({"id": fid}, {"_id": 0, "brief": 1}) == before
    finally:
        db.test_registry.update_one({"id": fid}, {"$set": {"id": fid}}, upsert=True)
        db.projects.delete_one({"id": fid})
        db.test_registry.delete_one({"id": fid})
