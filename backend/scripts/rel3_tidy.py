"""REL3 P5: archive orphaned TEST pdf_jobs (fix1-*.pdf whose test site and model are gone) in ≤50-row gzip-JSON chunks to Supabase
(archive/rel3-pdf-jobs/…), then delete exactly those ids. Real (non-test) rows are never touched. Dry run by default; --apply to archive + remove.
Run: cd /app/backend && set -a && . ./.env && set +a && PYTHONPATH=. python scripts/rel3_tidy.py [--apply]"""
import gzip
import io
import json
import os
import sys
from datetime import datetime, timezone

from pymongo import MongoClient

import diskguard
import supa1

CHUNK = 50


def targets(db):
    models, sites = set(db.models.distinct("id")), set(db.sites.distinct("id"))
    return [j["id"] for j in db.pdf_jobs.find({"name": {"$regex": "^fix1-"}, "created_by": "owner@vvinterio.test"}, {"_id": 0, "id": 1, "place_id": 1, "site_id": 1})
            if j.get("place_id") not in models and j.get("site_id") not in sites]


def main(apply):
    db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    ids = targets(db)
    out = {"orphan_test_pdf_jobs": len(ids), "archived": 0, "chunks": []}
    if apply:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
        for i in range(0, len(ids), CHUNK):
            if diskguard.paused("rel3 tidy"):
                out["stopped"] = "disk guard"
                break
            part = ids[i:i + CHUNK]
            rows = list(db.pdf_jobs.find({"id": {"$in": part}}, {"_id": 0}))
            buf = io.BytesIO()
            with gzip.GzipFile(fileobj=buf, mode="wb") as gz:
                gz.write(json.dumps(rows, default=str).encode())
            key = f"archive/rel3-pdf-jobs/{stamp}-{i // CHUNK:03d}.json.gz"
            supa1.put_bytes(key, buf.getvalue(), "application/gzip", "archive")
            db.pdf_jobs.delete_many({"id": {"$in": [r["id"] for r in rows]}})
            out["archived"] += len(rows)
            out["chunks"].append(key)
    print(json.dumps(out))


if __name__ == "__main__":
    main("--apply" in sys.argv)
