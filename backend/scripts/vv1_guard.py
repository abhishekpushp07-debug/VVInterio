"""VV1 guard (Q-1602 / REQ-1617): hash every existing project, tower, floor, flat, family, meeting, selection, board, PDF, tour and tour link
(Veena Vatika's own vv1 records excluded) → before/after diff must be empty.
  python scripts/vv1_guard.py snap NAME   |   python scripts/vv1_guard.py diff A B"""
import hashlib
import json
import os
import sys

from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
OUT = "/app/memory/product/vv1"
COLLS = ("sites", "towers", "floors", "units", "projects", "families", "present_sessions", "meetings", "selections", "sel_shares", "boards", "selection_pdfs",
         "book1_books", "tours", "tour_links", "layouts", "quotations", "spec_items", "assets", "vv_items", "vv_categories", "models")


def snap(name):
    out = {}
    for c in COLLS:
        rows = {}
        for d in db[c].find({"vv1": {"$ne": True}}):
            d.pop("_id", None)
            rows[str(d.get("id") or d.get("code"))] = hashlib.sha1(json.dumps(d, sort_keys=True, default=str).encode()).hexdigest()
        out[c] = rows
    json.dump(out, open(f"{OUT}/guard_{name}.json", "w"))
    print(json.dumps({c: len(v) for c, v in out.items()}))


def diff(a, b):
    A, B = json.load(open(f"{OUT}/guard_{a}.json")), json.load(open(f"{OUT}/guard_{b}.json"))
    res = {}
    for c in COLLS:
        x, y = A.get(c, {}), B.get(c, {})
        ch = {"added": sorted(set(y) - set(x)), "removed": sorted(set(x) - set(y)), "changed": sorted(k for k in set(x) & set(y) if x[k] != y[k])}
        res[c] = {k: len(v) for k, v in ch.items()}
        if any(ch.values()):
            res[c]["ids"] = {k: v[:10] for k, v in ch.items() if v}
    json.dump(res, open(f"{OUT}/guard_diff_{a}_{b}.json", "w"), indent=1)
    print(json.dumps({"unchanged": all(not any(v[k] for k in ("added", "removed", "changed")) for v in res.values()), "diff": res}))


if __name__ == "__main__":
    snap(sys.argv[2]) if sys.argv[1] == "snap" else diff(sys.argv[2], sys.argv[3])
