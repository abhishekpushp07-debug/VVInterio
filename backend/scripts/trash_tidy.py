"""Disk tidy (NOTE1 start): the restore bin (db.trash) holds soft-deleted TEST hierarchy — sites whose label is a test label (tscheck / uitest / TEST_
/ sdet / borrow / gal2) and the units / floors / towers / layouts under them, deleted by test cleanups. Archive them gzip-JSON to object storage
(put_object, Supabase), then remove them from db.trash. Real (non-test) trash is never touched. Dry run by default; --apply to archive + remove.
Run: cd /app/backend && PYTHONPATH=. python scripts/trash_tidy.py [--apply]"""
import gzip
import io
import json
import re
import sys
from datetime import datetime, timezone

from pymongo import MongoClient

import os
import storage

import diskguard  # noqa: E402

if diskguard.paused("trash tidy"):
    sys.exit("disk guard: paused")
MAX = int(next((a.split("=")[1] for a in sys.argv if a.startswith("--max=")), 10 ** 9))  # rows per run (big docs: keep a run short)
TEST = re.compile(r"tscheck|uitest|^TEST_|sdet|borrow|gal2", re.I)
SITE_RX = re.compile(r"'site_id': '([0-9a-f]{12})'")


CHUNK = 200  # LIVE1 P38: small chunks, streamed — never the whole bin in memory


def main(apply):
    """Streams db.trash (projection-light cursor, batch 50), picks TEST rows, then archives ≤200 rows per chunk (Supabase-first) and deletes them.
    Stops cleanly when the disk guard pauses, when jobs_pause.trash is set, or after --max rows; memory stays at one chunk."""
    import resource
    import time
    import supa1
    db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    if db.settings.find_one({"id": "jobs_pause", "trash": True}):
        sys.exit("jobs_pause: trash archiving paused")
    sites = {t["record_id"] for t in db.trash.find({"collection": "sites"}, {"_id": 0, "record_id": 1, "label": 1}) if TEST.search(t.get("label") or "")}
    test_sites = sites | {s["id"] for s in db.sites.find({"name": TEST}, {"_id": 0, "id": 1})}
    ids, n_bytes = [], 0
    for t in db.trash.find({"restored_at": None}, {"_id": 0, "id": 1, "collection": 1, "record_id": 1, "doc.site_id": 1, "doc.id": 1}).batch_size(50):
        sid = ((t.get("doc") or {}).get("site_id")) or ""
        if (t["collection"] == "sites" and t["record_id"] in sites) or sid in test_sites:
            ids.append(t["id"])
    if len(ids) < 50:  # rows whose site id sits deeper in the doc: the old text match, one row at a time
        for t in db.trash.find({"restored_at": None, "id": {"$nin": ids}}, {"_id": 0, "id": 1, "doc": 1}).batch_size(20):
            m = SITE_RX.search(str(t.get("doc") or ""))
            if m and m.group(1) in test_sites:
                ids.append(t["id"])
    rep = {"trash_total": db.trash.count_documents({}), "test_rows": len(ids), "test_sites": len(sites)}
    if apply and ids:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
        done = 0
        for i in range(0, min(len(ids), MAX), CHUNK):
            if diskguard.paused("trash tidy") or db.settings.find_one({"id": "jobs_pause", "trash": True}):
                rep["stopped"] = "disk guard / jobs_pause"
                break
            buf, done_ids = io.BytesIO(), []
            with gzip.GzipFile(fileobj=buf, mode="wb") as gz:  # streamed: one doc in memory at a time
                gz.write(b"[")
                for n, d in enumerate(db.trash.find({"id": {"$in": ids[i:i + CHUNK]}}, {"_id": 0}).batch_size(5)):
                    gz.write((b"," if n else b"") + json.dumps(d, default=str).encode())
                    done_ids.append(d["id"])
                gz.write(b"]")
            put = supa1.put_bytes(f"archive/trash-tests/{stamp}-{i // CHUNK:04d}.json.gz", buf.getvalue(), "application/gzip", "archive")
            db.trash.delete_many({"id": {"$in": done_ids}})
            done += len(done_ids)
            n_bytes += buf.getbuffer().nbytes
            rep.setdefault("archived", []).append({"path": put["path"], "rows": len(done_ids)})
            del buf
            time.sleep(0.2)
        rep.update({"archived_rows": done, "archived_mb_gz": round(n_bytes / 1e6, 2), "trash_after": db.trash.count_documents({}),
                    "max_rss_mb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024)})
        rep["archived"] = rep.get("archived", [])[-3:]
        with open("/app/memory/storage_tidy_log.jsonl", "a") as f:
            f.write(json.dumps({"at": stamp, "mode": "apply", "what": "trash-tests", **rep}) + "\n")
    print(json.dumps(rep))


if __name__ == "__main__":
    main("--apply" in sys.argv)
