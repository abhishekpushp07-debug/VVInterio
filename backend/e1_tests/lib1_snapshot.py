"""LIB1 Kept snapshot: hearts (card1_selections), selections (projects.sels), aisle memberships (WoA category → item keys) and versions
(pre5_versions id → pdf sha). Usage: python e1_tests/lib1_snapshot.py out.json  ·  python e1_tests/lib1_snapshot.py --diff a.json b.json"""
import hashlib
import json
import os
import sys

from pymongo import MongoClient


def h(x):
    return hashlib.sha256(json.dumps(x, sort_keys=True, default=str).encode()).hexdigest()[:16]


def snap():
    db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    aisles = {}
    for i in db.items.find({"status": {"$ne": "draft"}}, {"_id": 0, "key": 1, "family_name": 1}):
        aisles.setdefault(i.get("family_name") or "", []).append(i["key"])
    for k in list(db.lib1_aisles.find({}, {"_id": 0, "key": 1, "members": 1})) if "lib1_aisles" in db.list_collection_names() else []:
        aisles["lib1:" + k["key"]] = k.get("members") or []
    return {"hearts": {r["id"]: h(r) for r in db.card1_selections.find({}, {"_id": 0})},
            "sels": {p["id"]: h(p.get("sels")) for p in db.projects.find({"sels": {"$exists": True}}, {"_id": 0, "id": 1, "sels": 1})},
            "aisles": {k: sorted(v) for k, v in aisles.items()},
            "versions": {v["id"]: v.get("pdf_sha256") for v in db.pre5_versions.find({}, {"_id": 0, "id": 1, "pdf_sha256": 1})}}


def diff(a, b):
    for k in ("hearts", "sels", "versions"):
        ch = [x for x in a[k] if x in b[k] and a[k][x] != b[k][x]]
        print(k, len(a[k]), "→", len(b[k]), "changed", len(ch), "gone", len([x for x in a[k] if x not in b[k]]))
    lost = {k: sorted(set(v) - set(b["aisles"].get(k, []))) for k, v in a["aisles"].items()}
    print("aisles", len(a["aisles"]), "→", len(b["aisles"]), "items lost", sum(len(v) for v in lost.values()), "new aisles", sorted(set(b["aisles"]) - set(a["aisles"])))


if __name__ == "__main__":
    if sys.argv[1] == "--diff":
        diff(json.load(open(sys.argv[2])), json.load(open(sys.argv[3])))
    else:
        json.dump(snap(), open(sys.argv[1], "w"))
        print("saved", sys.argv[1])
