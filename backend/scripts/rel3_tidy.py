"""REL3 P5: archive TEST leftovers in ≤50-row gzip-JSON chunks to Supabase (archive/rel3-<kind>/…), then delete exactly those ids:
- pdf_jobs: fix1-*.pdf whose test site and model are gone;
- assets: test fixture pictures (file audit-/tscheck-/uitest-*) no vv_item uses any more (their files were already removed with the test site);
- lib1_inventory: library rows made only from those assets (they showed as "Picture missing" in the Image library). Real (non-test) rows are never touched. Dry run by default; --apply to archive + remove.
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


def test_assets(db):
    ids = [a["id"] for a in db.assets.find({"meta.file": {"$regex": "^(audit|tscheck|uitest)-"}, "source": {"$in": ["pat1", "prod1"]}}, {"id": 1})]
    used = set(db.vv_items.distinct("asset_id", {"asset_id": {"$in": ids}}))
    return [i for i in ids if i not in used]


def test_inventory(db, assets):
    a = set(assets)
    return [r["id"] for r in db.lib1_inventory.find({"assets": {"$in": list(a)}}, {"_id": 0, "id": 1, "assets": 1}) if set(r.get("assets") or []) <= a]


def test_spec_items(db):
    """SPEC1 test pictures (caption / site 'tscheck…') whose test society is gone — they leaked into families' pools as 'From another VV home'."""
    sites = set(db.sites.distinct("id"))
    return [x["id"] for x in db.spec_items.find({"caption": {"$regex": "^tscheck"}}, {"_id": 0, "id": 1, "site_id": 1}) if x["site_id"] not in sites]


def targets(db):
    models, sites = set(db.models.distinct("id")), set(db.sites.distinct("id"))
    return [j["id"] for j in db.pdf_jobs.find({"name": {"$regex": "^fix1-"}, "created_by": "owner@vvinterio.test"}, {"_id": 0, "id": 1, "place_id": 1, "site_id": 1})
            if j.get("place_id") not in models and j.get("site_id") not in sites]


def archive(db, coll, ids, kind, out, stamp):
    for i in range(0, len(ids), CHUNK):
        if diskguard.paused("rel3 tidy"):
            out["stopped"] = "disk guard"
            return
        rows = list(db[coll].find({"id": {"$in": ids[i:i + CHUNK]}}, {"_id": 0}))
        buf = io.BytesIO()
        with gzip.GzipFile(fileobj=buf, mode="wb") as gz:
            gz.write(json.dumps(rows, default=str).encode())
        key = f"archive/rel3-{kind}/{stamp}-{i // CHUNK:03d}.json.gz"
        supa1.put_bytes(key, buf.getvalue(), "application/gzip", "archive")
        db[coll].delete_many({"id": {"$in": [r["id"] for r in rows]}})
        out["archived"][kind] = out["archived"].get(kind, 0) + len(rows)
        out["chunks"] += 1


def main(apply):
    db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    assets = test_assets(db)
    todo = {"pdf-jobs": ("pdf_jobs", targets(db)), "inventory": ("lib1_inventory", test_inventory(db, assets)), "assets": ("assets", assets), "spec-items": ("spec_items", test_spec_items(db))}
    out = {"found": {k: len(v[1]) for k, v in todo.items()}, "archived": {}, "chunks": 0}
    if apply:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
        for kind, (coll, ids) in todo.items():
            archive(db, coll, ids, kind, out, stamp)
    print(json.dumps(out))


if __name__ == "__main__":
    main("--apply" in sys.argv)
