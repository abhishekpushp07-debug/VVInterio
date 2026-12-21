"""Disk tidy (NOTE1 start): the restore bin (db.trash) holds soft-deleted TEST hierarchy — sites whose label is a test label (tscheck / uitest / TEST_
/ sdet / borrow / gal2) and the units / floors / towers / layouts under them, deleted by test cleanups. Archive them gzip-JSON to object storage
(put_object, Supabase), then remove them from db.trash. Real (non-test) trash is never touched. Dry run by default; --apply to archive + remove.
Run: cd /app/backend && PYTHONPATH=. python scripts/trash_tidy.py [--apply]"""
import gzip
import json
import re
import sys
from datetime import datetime, timezone

from pymongo import MongoClient

import os
import storage

MAX = int(next((a.split("=")[1] for a in sys.argv if a.startswith("--max=")), 10 ** 9))  # rows per run (big docs: keep a run short)
MAX = int(next((a.split("=")[1] for a in sys.argv if a.startswith("--max=")), 10 ** 9))  # rows per run (big docs: keep a run short)
MAX = int(next((a.split("=")[1] for a in sys.argv if a.startswith("--max=")), 10 ** 9))  # rows per run (big docs: keep a run short)
MAX = int(next((a.split("=")[1] for a in sys.argv if a.startswith("--max=")), 10 ** 9))  # rows per run (big docs: keep a run short)
MAX = int(next((a.split("=")[1] for a in sys.argv if a.startswith("--max=")), 10 ** 9))  # rows per run (big docs: keep a run short)
MAX = int(next((a.split("=")[1] for a in sys.argv if a.startswith("--max=")), 10 ** 9))  # rows per run (big docs: keep a run short)
MAX = int(next((a.split("=")[1] for a in sys.argv if a.startswith("--max=")), 10 ** 9))  # rows per run (big docs: keep a run short)
MAX = int(next((a.split("=")[1] for a in sys.argv if a.startswith("--max=")), 10 ** 9))  # rows per run (big docs: keep a run short)
MAX = int(next((a.split("=")[1] for a in sys.argv if a.startswith("--max=")), 10 ** 9))  # rows per run (big docs: keep a run short)
TEST = re.compile(r"tscheck|uitest|^TEST_|sdet|borrow|gal2", re.I)
SITE_RX = re.compile(r"'site_id': '([0-9a-f]{12})'")


def main(apply):
    db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    sites = {t["record_id"] for t in db.trash.find({"collection": "sites"}, {"_id": 0, "record_id": 1, "label": 1}) if TEST.search(t.get("label") or "")}
    live_test = {s["id"] for s in db.sites.find({"name": TEST}, {"_id": 0, "id": 1})}
    test_sites = sites | live_test
    ids, n_bytes = [], 0
    for t in db.trash.find({"restored_at": None}, {"_id": 0, "id": 1, "collection": 1, "record_id": 1, "label": 1, "doc": 1}):
        m = SITE_RX.search(str(t.get("doc") or ""))
        if (t["collection"] == "sites" and t["record_id"] in sites) or (m and m.group(1) in test_sites):
            ids.append(t["id"])
            n_bytes += len(str(t.get("doc") or ""))
    rep = {"trash_total": db.trash.count_documents({}), "test_rows": len(ids), "test_sites": len(sites), "approx_mb": round(n_bytes / 1e6, 1)}
    if apply and ids:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
        for i in range(0, min(len(ids), MAX), 2000):
            chunk = list(db.trash.find({"id": {"$in": ids[i:i + 2000]}}, {"_id": 0}))
            path = f"vv-interio/archive/trash-tests/{stamp}-{i // 2000:03d}.json.gz"
            storage.put_object(path, gzip.compress(json.dumps(chunk, default=str).encode()), "application/gzip")
            rep.setdefault("archived", []).append({"path": path, "rows": len(chunk)})
            db.trash.delete_many({"id": {"$in": [c["id"] for c in chunk]}})
        rep["trash_after"] = db.trash.count_documents({})
        with open("/app/memory/storage_tidy_log.jsonl", "a") as f:
            f.write(json.dumps({"at": stamp, "mode": "apply", "what": "trash-tests", **rep}) + "\n")
    print(json.dumps(rep))


if __name__ == "__main__":
    main("--apply" in sys.argv)
