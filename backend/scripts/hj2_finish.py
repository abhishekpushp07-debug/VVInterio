"""HJ2: keep collection going until a deadline, then stop it, switch `hj` OFF, tag new items and render the 3 contact sheets (seeds 1/2/3).
Usage: nohup python scripts/hj2_finish.py 2026-12-21T01:30:00+00:00 > /tmp/hj2_finish.log 2>&1 &
Writes /app/memory/product/hj2/finish.json when done."""
import json
import os
import signal
import subprocess
import sys
import time
from datetime import datetime, timezone

from dotenv import load_dotenv
from pymongo import MongoClient

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(HERE, ".env"))
db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
DEADLINE = datetime.fromisoformat(sys.argv[1])
OUT = "/app/memory/product/hj2"


def spent():
    return next(db.ai_calls.aggregate([{"$match": {"kind": {"$regex": "^hj"}}}, {"$group": {"_id": None, "inr": {"$sum": "$cost_inr"}}}]), {"inr": 0})["inr"]


def collecting():
    r = db.hj_runs.find_one({"state": "running", "kind": {"$ne": "tags"}}, {"_id": 0, "pid": 1})
    if r and r.get("pid"):
        try:
            if b"hj1_run" not in open(f"/proc/{r['pid']}/cmdline", "rb").read():  # after a pod restart the pid may belong to another process
                raise OSError
            return r["pid"]
        except OSError:
            db.hj_runs.update_one({"pid": r["pid"], "state": "running"}, {"$set": {"state": "interrupted"}})
    return None


def run(*args, wait=True):
    p = subprocess.Popen([sys.executable, *args], cwd=HERE, stdout=open(f"{OUT}/logs/{os.path.basename(args[0])}.log", "a"), stderr=subprocess.STDOUT)
    return p.wait() if wait else p


def per_category():
    return {r["_id"]: r["n"] for r in db.hj_items.aggregate([{"$match": {"status": {"$in": ["ready", "approved"]}, "uitest": {"$exists": False}}}, {"$group": {"_id": "$category", "n": {"$sum": 1}}}])}


def goal_met():  # root: every category >= 20 and >= 500 in total, whichever comes first with the deadline
    import hj1
    per = per_category()
    return all(per.get(c[0], 0) >= 20 for c in hj1.CATS) and sum(per.values()) >= 500


try:  # REL2: runs under supervisor (survives pod restarts) — once this deadline's finish is written, a restart does nothing
    if json.load(open(f"{OUT}/finish.json")).get("deadline") == DEADLINE.isoformat():
        sys.exit(0)
except (OSError, ValueError):
    pass
if not collecting():  # a run killed by a pod restart leaves the switch ON — OFF until the next run turns it on
    db.paid_ai_switch.update_one({"id": "owner"}, {"$set": {"hj": False}})
while datetime.now(timezone.utc) < DEADLINE and spent() < 849 and not goal_met():
    if not collecting():  # a run that finished its pages early starts again (fresh queries continue from the saved counters)
        db.hj_items.update_many({"status": "ready", "food_checked": {"$exists": False}}, {"$set": {"food_checked": "collect"}})
        run("scripts/hj1_run.py", "--no-bulk", wait=False)
        time.sleep(30)
    time.sleep(120)
pid = collecting()
if pid:
    os.kill(pid, signal.SIGTERM)
    for _ in range(60):
        if not collecting():
            break
        time.sleep(2)
db.paid_ai_switch.update_one({"id": "owner"}, {"$set": {"hj": False}})
db.hj_items.update_many({"status": "ready", "food_checked": {"$exists": False}}, {"$set": {"food_checked": "collect"}})
run("scripts/hj2_tag.py")
db.paid_ai_switch.update_one({"id": "owner"}, {"$set": {"hj": False}})
sheets = []
for seed in (1, 2, 3):
    path = f"{OUT}/contact_seed{seed}.png"
    run("scripts/hj2_sheet.py", "--seed", str(seed), "--n", "50", "--out", path)
    sheets.append(path)
per = per_category()
json.dump({"at": datetime.now(timezone.utc).isoformat(), "total": sum(per.values()), "per_category": per, "spent_inr": round(spent(), 2), "hj_on": db.paid_ai_switch.find_one({"id": "owner"})["hj"],
           "deadline": DEADLINE.isoformat(), "untagged": db.hj_items.count_documents({"status": "ready", "tag_conf": {"$exists": False}}), "check_tags": db.hj_items.count_documents({"status": "ready", "check_tags": True}), "sheets": sheets},
          open(f"{OUT}/finish.json", "w"), indent=1)
print("done")
