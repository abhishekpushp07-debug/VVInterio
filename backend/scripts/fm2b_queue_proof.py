"""FM2b JRN-625 / Q-813: boot 2 servers on one scratch database with 40 queued picture jobs; every job must be claimed exactly once (no paid call: the options are unknown, each job fails at once)."""
import json
import os
import subprocess
import sys
import time
import urllib.request
import uuid

from dotenv import dotenv_values
from pymongo import MongoClient

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
E = dotenv_values(os.path.join(HERE, ".env"))
NAME = "vv_fm2b_queue_scratch"
c = MongoClient(E["MONGO_URL"])
c.drop_database(NAME)
db = c[NAME]
jobs = [{"id": uuid.uuid4().hex[:12], "oid": f"fr-queueproof-{i}-beds-1", "layout_id": None, "reason": "proof", "by": "proof", "prio": i, "status": "queued", "active": True,
         "created_at": f"2026-12-15T00:00:{i:02d}+00:00"} for i in range(40)]
db.fm2b_jobs.insert_many(jobs)
env = {k: v for k, v in os.environ.items() if not k.startswith("EMERGENT_")} | {"DB_NAME": NAME}  # no keys: nothing paid can run
ps = [subprocess.Popen([sys.executable, "-m", "uvicorn", "server:app", "--host", "127.0.0.1", "--port", str(p)], cwd=HERE, env=env, stdout=open(f"/tmp/qproof_{p}.log", "w"),
                       stderr=subprocess.STDOUT) for p in (8041, 8042)]
t0 = time.time()
while time.time() - t0 < 240 and db.fm2b_jobs.count_documents({"status": {"$in": ["queued", "running"]}}):
    time.sleep(2)
for p in (8041, 8042):
    try:
        urllib.request.urlopen(f"http://127.0.0.1:{p}/api/health", timeout=3)
    except Exception:  # noqa: BLE001
        pass
for x in ps:
    x.terminate()
for x in ps:
    x.wait(20)
rows = list(db.fm2b_jobs.find({}, {"_id": 0, "claims": 1, "worker": 1, "status": 1}))
out = {"jobs": len(rows), "claimed_once": sum(1 for r in rows if r.get("claims") == 1), "claimed_twice_or_more": sum(1 for r in rows if (r.get("claims") or 0) > 1),
       "unclaimed": sum(1 for r in rows if not r.get("claims")), "workers": sorted({r.get("worker") for r in rows if r.get("worker")}),
       "per_worker": {w: sum(1 for r in rows if r.get("worker") == w) for w in {r.get("worker") for r in rows}}, "statuses": sorted({r["status"] for r in rows}),
       "paid_calls": db.ai_calls.count_documents({}), "seconds": round(time.time() - t0)}
c.drop_database(NAME)
print(json.dumps(out, indent=1))
