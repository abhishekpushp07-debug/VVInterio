"""Cycle 8C storage tidy: editorial assets no longer referenced anywhere. Default is a dry run; --apply removes the asset records.
The object store has no delete endpoint (DELETE → 405), so the storage paths are logged as orphaned for a later purge."""
import json
import os
import sys
from datetime import datetime, timezone

from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv("/app/backend/.env")
db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
LOG = "/app/memory/storage_tidy_log.jsonl"


def orphans():
    live = {i.get("asset_id") for b in db.boards.find({"type": "editorial"}, {"_id": 0, "images": 1}) for i in b["images"]}
    cands = [a for a in db.assets.find({"source": "editorial"}, {"_id": 0}) if a["id"] not in live]
    if not cands:
        return []
    ids = {a["id"] for a in cands}
    for name in db.list_collection_names():
        if name in ("assets",):
            continue
        for doc in db[name].find({}, {"_id": 0}):
            s = json.dumps(doc, default=str)
            for i in [i for i in ids if i in s]:
                ids.discard(i)
            if not ids:
                break
    return [a for a in cands if a["id"] in ids]


if __name__ == "__main__":
    apply = "--apply" in sys.argv
    found = orphans()
    now = datetime.now(timezone.utc).isoformat()
    with open(LOG, "a") as f:
        for a in found:
            paths = [v["path"] for v in a.get("variants", {}).values()]
            f.write(json.dumps({"at": now, "mode": "apply" if apply else "dry-run", "asset_id": a["id"], "source_key": a.get("source_key"), "storage_paths": paths,
                                "storage_deleted": False, "reason": "replaced editorial image, unreferenced"}) + "\n")
            print(("REMOVE " if apply else "WOULD REMOVE ") + a["id"], a.get("source_key"), len(paths), "objects")
            if apply:
                db.assets.delete_one({"id": a["id"]})
    print(len(found), "orphaned editorial assets", "removed" if apply else "(dry run)")
