"""REL2 tidy: package revisions of layouts that no longer exist, removed ONLY when nothing references them. A revision is kept when ANY other
document anywhere in the database (families, selections, versions, books, shares, meetings, audit, undo, trash, its own package's active /
draft / current rev, …) contains its revision id, or its package id together with its rev number. Revisions of live layouts are never touched.
  scan   → /app/memory/product/rel2/package_revs_cleanup.json (dry-run counts + the removable ids)       (--part=main | --part=trash, then --part=decide)
  apply  → archive gzip JSON to vv-interio/archive/package_revs/ (put_object), then delete exactly those ids
  restore <archive path…> → re-insert archived revisions (skips ids already present)
Run: cd /app/backend && PYTHONPATH=. python scripts/package_revs_tidy.py scan --part=main|trash|decide | apply | restore <path>"""
import gzip
import json
import os
import re
import sys
from datetime import datetime, timezone

from pymongo import MongoClient

import storage

OUT = "/app/memory/product/rel2/package_revs_cleanup.json"
TMP = "/app/memory/product/rel2/.package_revs_refs_{}.json"
HEX = re.compile(r"[0-9a-f]{12}")


def db():
    return MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


def candidates(d):
    lay = set(d.layouts.distinct("id"))
    return {r["id"]: (r["package_id"], str(r.get("rev"))) for r in d.package_revs.find({}, {"_id": 0, "id": 1, "package_id": 1, "rev": 1, "layout_id": 1})
            if r.get("id") and r.get("layout_id") not in lay}


def scan(part):
    d = db()
    cand = candidates(d)
    ids, pkgs = set(cand), {p for p, _ in cand.values()}
    hit_ids, hit_pkg_docs = set(), {}
    colls = ["trash"] if part == "trash" else [c for c in d.list_collection_names() if c not in ("package_revs", "trash")]
    for c in colls:
        for doc in d[c].find({}, {"_id": 0}):
            s = json.dumps(doc, default=str)
            toks = set(HEX.findall(s))
            hit_ids |= toks & ids
            for p in toks & pkgs:
                hit_pkg_docs.setdefault(p, []).append(s)
    pkg_refs = set()
    for rid, (p, rev) in cand.items():  # (package, rev) referenced: a doc that names the package and that rev number
        for s in hit_pkg_docs.get(p, []):
            if re.search(r'"(?:rev|active_rev|draft_rev|current_rev|package_rev)": ?"?%s"?[,}]' % re.escape(rev), s):
                pkg_refs.add(rid)
                break
    json.dump({"ids": sorted(hit_ids | pkg_refs)}, open(TMP.format(part), "w"))
    print(json.dumps({"part": part, "candidates": len(cand), "referenced": len(hit_ids | pkg_refs)}))


def decide():
    d = db()
    cand = candidates(d)
    ref = set()
    for part in ("main", "trash"):
        ref |= set(json.load(open(TMP.format(part)))["ids"])
    keep = [i for i in cand if i in ref]
    rm = [i for i in cand if i not in ref]
    rep = {"at": datetime.now(timezone.utc).isoformat(), "revisions_total": d.package_revs.count_documents({}), "layout_gone": len(cand),
           "kept_referenced": len(keep), "removable": len(rm), "live_layout_revisions_touched": 0, "removable_ids": rm}
    json.dump(rep, open(OUT, "w"), indent=1)
    print(json.dumps({k: v for k, v in rep.items() if k != "removable_ids"}))


def apply():
    d = db()
    rep = json.load(open(OUT))
    lay = set(d.layouts.distinct("id"))
    ids = rep["removable_ids"]
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
    done = []
    for i in range(0, len(ids), 3000):
        chunk = [r for r in d.package_revs.find({"id": {"$in": ids[i:i + 3000]}}, {"_id": 0}) if r.get("layout_id") not in lay]  # re-check: never a live layout
        if not chunk:
            continue
        path = f"vv-interio/archive/package_revs/{stamp}-{i // 3000:03d}.json.gz"
        storage.put_object(path, gzip.compress(json.dumps(chunk, default=str).encode()), "application/gzip")
        d.package_revs.delete_many({"id": {"$in": [r["id"] for r in chunk]}})
        done.append({"path": path, "rows": len(chunk)})
    rep.update(applied_at=stamp, archives=done, removed=sum(x["rows"] for x in done))
    json.dump(rep, open(OUT, "w"), indent=1)
    print(json.dumps({"removed": rep["removed"], "archives": len(done)}))


def restore(paths):
    d = db()
    n = 0
    for p in paths:
        data, _ = storage.get_object(p)
        for r in json.loads(gzip.decompress(data)):
            if not d.package_revs.find_one({"id": r["id"]}, {"_id": 1}):
                d.package_revs.insert_one(r)
                n += 1
    print(json.dumps({"restored": n}))


if __name__ == "__main__":
    a = sys.argv[1:]
    part = next((x.split("=")[1] for x in a if x.startswith("--part=")), "main")
    {"scan": lambda: decide() if part == "decide" else scan(part), "apply": apply, "restore": lambda: restore(a[1:])}[a[0]]()
