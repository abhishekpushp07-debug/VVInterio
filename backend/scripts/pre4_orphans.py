"""PRE4 housekeeping: Supabase files that env 'local' fixtures uploaded and whose fixture is already dropped (no VV item / model left).
Never touches preview/live rows (the owner's real trial).  python scripts/pre4_orphans.py [--apply]"""
import json
import os
import re
import sys

from dotenv import load_dotenv
from pymongo import MongoClient

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
import supa1  # noqa: E402

AID = re.compile(r"catalogue/[^/]+/([0-9a-f-]{36})/")
db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


def orphans():
    recs = list(db.store_files.find({"env": "local", "key": {"$regex": "^local/"}}, {"_id": 0, "id": 1, "key": 1, "store": 1, "area": 1}))
    aids = {m.group(1) for r in recs if (m := AID.search(r["key"]))}
    live = set(db.vv_items.distinct("asset_id", {"asset_id": {"$in": list(aids)}}))
    mids = set(db.models.distinct("id"))
    out = []
    for r in recs:
        m = AID.search(r["key"])
        if m and m.group(1) in live:
            continue
        if r["area"].startswith("mod1:") and r["area"].split(":", 1)[1].split("/")[0] in mids:
            continue
        if not m and not r["area"].startswith("mod1:"):
            continue  # unknown owner: leave it
        out.append(r)
    return recs, out


if __name__ == "__main__":
    recs, out = orphans()
    keys = [r["key"] for r in out if r["store"] == "supabase"]
    rep = {"local_rows": len(recs), "orphaned": len(out), "supabase_files": len(keys), "trial_rows_untouched": db.store_files.count_documents({"env": {"$in": ["preview", "live"]}})}
    if "--apply" in sys.argv and out:
        for i in range(0, len(keys), 500):
            r = supa1._s.delete(f"{supa1._base()}/object/{supa1.BUCKET}", json={"prefixes": keys[i:i + 500]}, headers=supa1._h(), timeout=120)
            r.raise_for_status()
        rep["deleted_records"] = db.store_files.delete_many({"id": {"$in": [r["id"] for r in out]}}).deleted_count
    print(json.dumps(rep))
