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


HOME_KEEP_DAYS = 30


def home_expired(days=HOME_KEEP_DAYS):
    """HOME H6 REQ-3153: un-hearted Home designs past their 30 days of Undo / History (a hearted one — or a re-hearted one — is never expired)."""
    from datetime import timedelta
    cut = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
    hearted = {r["key"].split(":", 1)[1] for r in db.card1_selections.find({"kind": "home"}, {"_id": 0, "key": 1})}
    return [d for d in db.home_designs.find({"removed_at": {"$lt": cut}}, {"_id": 0, "id": 1, "picture_asset": 1}) if d["id"] not in hearted]


def orphans():
    live = {i.get("asset_id") for b in db.boards.find({"type": "editorial"}, {"_id": 0, "images": 1}) for i in b["images"]}
    cands = [a for a in db.assets.find({"source": {"$in": ["editorial", "home2"]}}, {"_id": 0}) if a["id"] not in live]  # H6: + Home pictures no design / version / heart still holds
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
    old = home_expired()
    print(len(old), "un-hearted Home designs past 30 days", "removed" if apply else "(dry run)")
    if apply and old:
        db.home_designs.delete_many({"id": {"$in": [d["id"] for d in old]}})
    found = orphans()
    now = datetime.now(timezone.utc).isoformat()
    with open(LOG, "a") as f:
        for a in found:
            paths = [v["path"] for v in a.get("variants", {}).values()]
            f.write(json.dumps({"at": now, "mode": "apply" if apply else "dry-run", "asset_id": a["id"], "source_key": a.get("source_key"), "storage_paths": paths,
                                "storage_deleted": False, "reason": "unreferenced " + (a.get("source") or "editorial") + " picture"}) + "\n")
            print(("REMOVE " if apply else "WOULD REMOVE ") + a["id"], a.get("source_key"), len(paths), "objects")
            if apply:
                db.assets.delete_one({"id": a["id"]})
    print(len(found), "orphaned editorial assets", "removed" if apply else "(dry run)")
