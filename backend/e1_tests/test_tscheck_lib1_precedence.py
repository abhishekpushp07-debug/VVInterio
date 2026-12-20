"""LIB1 precedence: a staff-set row survives a full free re-run (pass 1 metadata + refresh) and the aisle / WoA rebuilds unchanged; rule rows
(automatic free decisions) and staff rows live in their own layers, so a refresh can never downgrade them. 0 paid calls."""
import asyncio

from pymongo import MongoClient
from conftest import client_for

_E = __import__("dotenv").dotenv_values("/app/backend/.env")
db = MongoClient(_E["MONGO_URL"])[_E["DB_NAME"]]
F = {"_id": 0, "kind": 1, "category": 1, "method": 1, "filed": 1, "conf": 1, "staff": 1}


def full_free_rerun():
    import os
    import sys
    for k, v in _E.items():
        os.environ.setdefault(k, v)
    sys.path.insert(0, "/app/backend")
    import lib1
    import woa_lib1

    async def go():
        await lib1.build()  # pass 1 metadata + refresh_tags (free)
        await lib1.build_aisles()
        await woa_lib1.build()
    loop = asyncio.new_event_loop()
    try:
        loop.run_until_complete(go())
    finally:
        loop.close()


def test_staff_row_survives_full_rerun_and_rebuild():
    o = client_for("designer@vvinterio.test")
    r = db.lib1_inventory.find_one({"kind": "product", "method": "metadata", "category": "sofa", "staff": {"$exists": False}, "ai": {"$exists": False},
                                   "sources": "Interior Library"}, {"_id": 0, "id": 1})
    res = o.post("/lib1/set", json={"ids": [r["id"]], "category": "bench"})
    assert res.status_code == 200, res.text
    batch = res.json()["batch"]
    try:
        before = db.lib1_inventory.find_one({"id": r["id"]}, F)
        assert before["method"] == "staff" and before["category"] == "bench"
        staff_rows = {x["id"]: x for x in db.lib1_inventory.find({"staff": {"$nin": [None, {}]}}, {"_id": 0, "id": 1, "kind": 1, "category": 1, "method": 1})}
        rules = {x["id"]: x for x in db.lib1_inventory.find({"rule": {"$exists": True}, "ai": {"$exists": False}, "staff": {"$exists": False}},
                                                           {"_id": 0, "id": 1, "kind": 1, "category": 1})}
        full_free_rerun()
        assert db.lib1_inventory.find_one({"id": r["id"]}, F) == before
        now = {x["id"]: x for x in db.lib1_inventory.find({"id": {"$in": list(staff_rows)}}, {"_id": 0, "id": 1, "kind": 1, "category": 1, "method": 1})}
        assert now == staff_rows  # every staff decision (incl. TEST_ rows hidden as test, coat-rack Need a look, mandir → Puja unit) is intact
        assert all(x["method"] == "staff" for x in now.values())
        nr = {x["id"]: x for x in db.lib1_inventory.find({"id": {"$in": list(rules)}}, {"_id": 0, "id": 1, "kind": 1, "category": 1})}
        assert nr == rules
        assert db.lib1_inventory.count_documents({"meta.title": {"$regex": "^TEST_"}, "kind": {"$ne": "test"}}) == 0
        assert db.lib1_inventory.count_documents({"method_restored": False}) == 0
    finally:
        o.post("/lib1/undo", json={"batch": batch})
    assert db.lib1_inventory.find_one({"id": r["id"]}, {"_id": 0, "method": 1})["method"] != "staff"
