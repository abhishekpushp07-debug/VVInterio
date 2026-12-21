"""Read-only: classify every record the fake-store sweep cleared (file_swept: True) as test/fixture or real."""
import json
import os
import re
import sys

from pymongo import MongoClient

db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
TEST = re.compile(r"tscheck|uitest|^test|fixture", re.I)
REG = set(db.test_registry.distinct("id"))
COLLS = ["plan_files", "gal1_pages", "pre5_versions", "payments", "family_docs", "gal1_files", "agreements", "tours"]


def name_of(coll, i):
    if not i:
        return None
    d = db[coll].find_one({"id": i}, {"_id": 0, "name": 1, "title": 1, "test_only": 1, "kind": 1})
    return d


def why_test(c, d):
    ids = [d.get(k) for k in ("id", "family_id", "project_id", "site_id", "tower_id", "unit_id", "flat_id", "layout_id", "model_id", "file_id", "job_id")]
    if any(i in REG for i in ids if i):
        return "test_registry"
    for k in ("name", "title", "url", "by", "created_by"):
        if isinstance(d.get(k), str) and TEST.search(d[k]) and k not in ("created_by",):
            return f"{k}={d[k][:40]}"
    for k, coll in (("family_id", "projects"), ("project_id", "projects"), ("site_id", "sites"), ("tower_id", "towers"), ("unit_id", "units"), ("flat_id", "units"),
                    ("model_id", "gal1_models"), ("file_id", "gal1_files"), ("layout_id", "layouts"), ("job_id", "gal1_jobs")):
        o = name_of(coll, d.get(k))
        if o and (o.get("test_only") or TEST.search(str(o.get("name") or o.get("title") or ""))):
            return f"{coll}:{d[k]} '{(o.get('name') or o.get('title') or 'test_only')[:40]}'"
    return None


out = {}
for c in COLLS:
    rows = []
    for d in db[c].find({"file_swept": True}):
        rid = d.get("id") or d.get("sha256") or str(d["_id"])
        w = why_test(c, d)
        rows.append({"id": rid, "test": bool(w), "why": w, "keys": {k: d.get(k) for k in ("family_id", "site_id", "file_id", "model_id", "job_id", "name") if d.get(k)}})
    out[c] = rows
json.dump(out, open(sys.argv[1], "w"), indent=1, default=str)
for c, rows in out.items():
    real = [r for r in rows if not r["test"]]
    print(c, len(rows), "test", len(rows) - len(real), "unclassified", len(real), [(r["id"], r["keys"]) for r in real[:4]])
