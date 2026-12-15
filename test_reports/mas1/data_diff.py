"""MAS1 Q-779: before/after diff of existing data. `python data_diff.py before` stores hashes of every existing doc; `python data_diff.py after` compares
(new docs are listed separately; existing docs must be byte-identical)."""
import hashlib
import json
import sys

from dotenv import dotenv_values
from pymongo import MongoClient

E = dotenv_values("/app/backend/.env")
db = MongoClient(E["MONGO_URL"])[E["DB_NAME"]]
OUT = "/app/test_reports/mas1/data_before.json"
COLLS = {"sites": "id", "towers": "id", "floors": "id", "units": "id", "layouts": "id", "layout_revs": "id", "package_revs": "id", "packages": "id", "films": "id", "film_links": "id",
         "plan_files": "id", "items": "key", "boards": "code", "indesign_styles": "id"}
VOLATILE = {"projects": ("updated_at",)}


def h(d):
    return hashlib.sha256(json.dumps(d, sort_keys=True, default=str).encode()).hexdigest()[:16]


def snap():
    out = {c: {str(d.get(k)): h(d) for d in db[c].find({}, {"_id": 0})} for c, k in COLLS.items()}
    fam = {}
    for p in db.projects.find({"kind": {"$in": ["family", "family_deleted"]}}, {"_id": 0}):
        sels = {u: {"chosen": (s or {}).get("chosen"), "versions": [(v.get("ref"), v.get("pdf_hash")) for v in (s or {}).get("versions") or []]} for u, s in (p.get("sels") or {}).items()}
        fam[p["id"]] = {"flats": h(p.get("flats")), "family": h(p.get("family")), "sels": h(sels)}
    out["families"] = fam
    return out


if __name__ == "__main__":
    if sys.argv[1] == "before":
        json.dump(snap(), open(OUT, "w"))
        print("saved", {k: len(v) for k, v in json.load(open(OUT)).items()})
    else:
        b, a = json.load(open(OUT)), snap()
        changed = {c: [k for k, v in b[c].items() if k in a[c] and a[c][k] != v] for c in b}
        gone = {c: [k for k in b[c] if k not in a[c]] for c in b}
        new = {c: len([k for k in a[c] if k not in b[c]]) for c in a}
        print(json.dumps({"changed": {c: v for c, v in changed.items() if v}, "missing": {c: v for c, v in gone.items() if v}, "new_docs": {c: n for c, n in new.items() if n}}, indent=1))
