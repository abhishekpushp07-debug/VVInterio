"""LIB1 precedence: a staff-set row survives a full free re-run (pass 1 metadata + refresh) and the aisle / WoA rebuilds unchanged; rule rows
(automatic free decisions) and staff rows live in their own layers, so a refresh can never downgrade them. 0 paid calls.
ISOLATED (root, DRM1 milestone c): everything runs in a throwaway copy (DB vvtest_lib1prec, server-side $out of only the collections the passes read),
dropped afterwards — the real library and World of Aesthetics are never rebuilt. The test proves it with before / after counts + fingerprints of the real DB."""
import hashlib
import json
import os
import subprocess
import sys

from pymongo import MongoClient
SERIAL = "lib1"  # REL3: shares a live setting with other modules (see conftest.serial_shared_state)

_E = __import__("dotenv").dotenv_values("/app/backend/.env")
cli = MongoClient(_E["MONGO_URL"])
real = cli[_E["DB_NAME"]]
TMP = "vvtest_lib1prec"
db = cli[TMP]
F = {"_id": 0, "kind": 1, "category": 1, "method": 1, "filed": 1, "conf": 1, "staff": 1}
COPY = ["assets", "lib1_inventory", "lib1_aisles", "items", "area_types", "woa_lib1", "woa_lib1_waiting", "boards", "hj_items", "pictures", "spec_categories",
        "spec_items", "settings", "users"]


def fingerprint(d, since):
    """What a full re-run would leave behind — robust to other writers (a tester's uploads) on the real DB at the same time:
    rows whose pass-1 metadata was rebuilt since `since`, aisle docs (hash), and WoA cards built from LIB1 aisles (non-meeting, hash minus rank)."""
    aisles = hashlib.sha256(json.dumps(list(d.lib1_aisles.find({}, {"_id": 0}).sort("id", 1)), sort_keys=True, default=str).encode()).hexdigest()[:16]
    woa = hashlib.sha256()
    for r in d.woa_lib1.find({"source": {"$ne": "Meeting upload"}}, {"_id": 0, "rank": 0}).sort("key", 1):
        woa.update(json.dumps(r, sort_keys=True, default=str).encode())
    return {"rows_rebuilt_since_start": d.lib1_inventory.count_documents({"meta_at": {"$gte": since}}), "lib1_aisles_sha": aisles,
            "woa_cards": d.woa_lib1.count_documents({"source": {"$ne": "Meeting upload"}}), "woa_sha": woa.hexdigest()[:16],
            "lib1_inventory": d.lib1_inventory.count_documents({}), "woa_lib1": d.woa_lib1.count_documents({})}


def clone():
    cli.drop_database(TMP)
    for c in COPY:
        real[c].aggregate([{"$match": {}}, {"$out": {"db": TMP, "coll": c}}])
        for name, ix in real[c].index_information().items():  # REL3: $out copies no indexes; without them the rebuild ran past 280 s
            if name != "_id_":
                cli[TMP][c].create_index(ix["key"], name=name, **{k: ix[k] for k in ("unique", "sparse", "partialFilterExpression", "expireAfterSeconds") if k in ix})


def run(code):
    env = {**os.environ, **_E, "DB_NAME": TMP, "VV_FAKE_STORE": "1", "PYTHONPATH": "/app/backend", "LIB1_DIFF_DIR": "/tmp/lib1prec_diffs"}
    env.pop("EMERGENT_LLM_KEY", None)
    r = subprocess.run([sys.executable, "-c", code], cwd="/app/backend", env=env, capture_output=True, text=True, timeout=280)
    assert r.returncode == 0, r.stderr[-2000:]
    return r.stdout.strip().splitlines()[-1] if r.stdout.strip() else ""


USER = "{'id': 'test-designer', 'name': 'Precedence test', 'role': 'Designer'}"


def test_staff_row_survives_full_rerun_and_rebuild():
    from datetime import datetime, timezone
    t0 = datetime.now(timezone.utc).isoformat()
    before_real = fingerprint(real, t0)
    clone()
    rebuilt_tmp = None
    try:
        r = db.lib1_inventory.find_one({"kind": "product", "method": "metadata", "category": "sofa", "staff": {"$exists": False}, "ai": {"$exists": False},
                                        "sources": "Interior Library"}, {"_id": 0, "id": 1})
        batch = json.loads(run("import asyncio, json, lib1\nasync def go():\n    r = await lib1.set_tags(lib1.SetIn(ids=['%s'], category='bench'), %s)\n"
                               "    print(json.dumps({'batch': r['batch']}))\nasyncio.run(go())" % (r["id"], USER)))["batch"]
        before = db.lib1_inventory.find_one({"id": r["id"]}, F)
        assert before["method"] == "staff" and before["category"] == "bench"
        staff_rows = {x["id"]: x for x in db.lib1_inventory.find({"staff": {"$nin": [None, {}]}}, {"_id": 0, "id": 1, "kind": 1, "category": 1, "method": 1})}
        rules = {x["id"]: x for x in db.lib1_inventory.find({"rule": {"$exists": True}, "ai": {"$exists": False}, "staff": {"$exists": False}},
                                                           {"_id": 0, "id": 1, "kind": 1, "category": 1})}
        tests_before = db.lib1_inventory.distinct("id", {"meta.title": {"$regex": "^TEST_"}, "kind": "test"})
        run("import asyncio, lib1, woa_lib1\nasync def go():\n    await lib1.build(); await lib1.build_aisles(); await woa_lib1.build()\nasyncio.run(go())")
        rebuilt_tmp = db.lib1_inventory.count_documents({"meta_at": {"$gte": t0}})
        assert rebuilt_tmp > 10000  # the full re-run really ran — in the throwaway copy
        assert db.lib1_inventory.find_one({"id": r["id"]}, F) == before
        now = {x["id"]: x for x in db.lib1_inventory.find({"id": {"$in": list(staff_rows)}}, {"_id": 0, "id": 1, "kind": 1, "category": 1, "method": 1})}
        assert now == staff_rows and all(x["method"] == "staff" for x in now.values())
        assert {x["id"]: x for x in db.lib1_inventory.find({"id": {"$in": list(rules)}}, {"_id": 0, "id": 1, "kind": 1, "category": 1})} == rules
        # REL3: test uploads made since the last curation pass are new rows (kind unset) — what matters is that no marked test row is un-marked
        assert db.lib1_inventory.count_documents({"id": {"$in": tests_before}, "kind": {"$ne": "test"}}) == 0
        assert db.lib1_inventory.count_documents({"method_restored": False}) == 0
        run("import asyncio, lib1\nasync def go():\n    await lib1.undo(lib1.UndoIn(batch='%s'), %s)\nasyncio.run(go())" % (batch, USER))
        assert db.lib1_inventory.find_one({"id": r["id"]}, {"_id": 0, "method": 1})["method"] != "staff"
    finally:
        cli.drop_database(TMP)
    after_real = fingerprint(real, t0)
    print("rebuilt in the throwaway copy:", rebuilt_tmp, "| real DB before", before_real, "after", after_real)
    assert after_real["rows_rebuilt_since_start"] == 0  # no real row's metadata was rebuilt
    assert {k: after_real[k] for k in ("lib1_aisles_sha", "woa_cards", "woa_sha")} == {k: before_real[k] for k in ("lib1_aisles_sha", "woa_cards", "woa_sha")}
