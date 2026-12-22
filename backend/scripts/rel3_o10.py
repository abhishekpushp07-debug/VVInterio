"""REL3 O10 (CTO-approved): delete the stored page images of TEST PDF jobs under preview/spec1/pdf/<job>/…
A key qualifies only if (a) its job is not a live pdf_jobs row, or is one on a test site / with a test name, and (b) no real record mentions the job
anywhere (assets, vv_items, pdf2_pages, spec_items, lib1_inventory, pictures, models, pdf_jobs of real sites). Manifest (keys + sha) goes to
Supabase archive/rel3_o10_manifest.json first; then DELETE in chunks of 200 under the disk guard; store_files rows get deleted_at.
Run: cd /app/backend && set -a && . ./.env && set +a && PYTHONPATH=. python scripts/rel3_o10.py [--apply]"""
import asyncio
import json
import os
import re
import sys
from datetime import datetime, timezone

from pymongo import MongoClient

import diskguard
import supa1

JOB = re.compile(r"spec1/pdf/(pdf-[0-9a-f]+)/")
TESTNAME = re.compile(r"^(fix1-|tscheck|uitest|fake|test)", re.I)
SCAN = ("assets", "vv_items", "pdf2_pages", "spec_items", "lib1_inventory", "pictures", "models", "boards", "hj_items", "lib1_items", "library", "card1_selections", "pre5_versions", "projects")
KEY = re.compile(r"preview/spec1/pdf/pdf-[0-9a-f]+/[^\"\\s]+")


def plan(db):
    rows = list(db.store_files.find({"key": {"$regex": "^preview/spec1/pdf/"}, "deleted_at": None}, {"_id": 0, "id": 1, "key": 1, "sha256": 1, "bytes": 1}))
    jobs = {JOB.search(r["key"]).group(1) for r in rows if JOB.search(r["key"])}
    test_sites = set(db.sites.distinct("id", {"test_only": True}))
    live = {j["id"]: j for j in db.pdf_jobs.find({"id": {"$in": list(jobs)}}, {"_id": 0, "id": 1, "name": 1, "site_id": 1})}
    testy = {j for j in jobs if j not in live or live[j].get("site_id") in test_sites or TESTNAME.match(live[j].get("name") or "")}
    real_refs, real_keys = set(), set()
    for c in SCAN:  # any mention of a job id in a real (non-test) record keeps all its files
        for doc in db[c].find({"test_only": {"$ne": True}, "uitest": {"$exists": False}, "site_id": {"$nin": list(test_sites)}}, {"_id": 0}):
            t = json.dumps(doc, default=str)
            for m in JOB.finditer(t):
                real_refs.add(m.group(1))
            real_keys.update(KEY.findall(t))
    gone = testy - real_refs
    pick = [r for r in rows if JOB.search(r["key"]) and JOB.search(r["key"]).group(1) in gone]
    assert not ({r["key"] for r in pick} & real_keys), "a key is referenced by a real record"  # per-key check on top of the per-job one
    return {"rows": len(rows), "jobs": len(jobs), "test_jobs": len(testy), "kept_referenced": len(testy & real_refs), "delete_jobs": len(gone),
            "delete_rows": len(pick), "delete_keys": len({r["key"] for r in pick}), "delete_bytes": sum(r.get("bytes") or 0 for r in {r["key"]: r for r in pick}.values())}, pick


async def apply(db, pick, out):
    keys = sorted({r["key"] for r in pick})
    sha = {r["key"]: r.get("sha256") for r in pick}
    man = {"at": datetime.now(timezone.utc).isoformat(), "n": len(keys), "keys": [{"key": k, "sha256": sha[k]} for k in keys]}
    name = os.environ.get("O10_MANIFEST", "archive/rel3_o10_manifest.json")  # a later pass gets its own name: the first manifest is never overwritten
    rec = supa1.put_bytes(name, json.dumps(man).encode(), "application/json", "archive")
    back = json.loads(supa1.read(rec["path"], fallback=False)[0])
    assert back["n"] == len(keys) == len(back["keys"]), "manifest read-back mismatch"
    out["manifest_keys"] = back["n"]
    by_job = {}
    for k in keys:
        by_job.setdefault(JOB.search(k).group(1), []).append(k)
    async with supa1._client(60) as c:
        for job, ks in sorted(by_job.items()):  # one job at a time, chunks of 200
            for i in range(0, len(ks), 200):
                if diskguard.paused("rel3 o10"):
                    out["stopped"] = "disk guard"
                    return
                part = ks[i:i + 200]
                r = await c.request("DELETE", f"/object/{supa1.BUCKET}", json={"prefixes": part})
                if r.status_code != 200:
                    out["stopped"] = f"supabase {r.status_code} on {job}"
                    return
                db.store_files.update_many({"key": {"$in": part}}, {"$set": {"deleted_at": datetime.now(timezone.utc).isoformat(), "deleted_by": "REL3 O10"}})
                out["deleted_keys"] = out.get("deleted_keys", 0) + len(part)
            out["jobs_done"] = out.get("jobs_done", 0) + 1


def main(go):
    db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    out, pick = plan(db)
    out["before_rows_live"] = out["rows"]
    if go:
        asyncio.run(apply(db, pick, out))
        out["after_rows_live"] = db.store_files.count_documents({"key": {"$regex": "^preview/spec1/pdf/"}, "deleted_at": None})
    print(json.dumps(out))


if __name__ == "__main__":
    main("--apply" in sys.argv)
