"""VVC1 Q-1912: before/after JSON of non-VV families — list rows + counts, 5 profiles, a Present read and a book.
  python e1_tests/vvc1_regress.py snap /tmp/vvc1_before.json   → write a snapshot
  python e1_tests/vvc1_regress.py diff /tmp/vvc1_before.json /tmp/vvc1_after.json → print differences (0 = unchanged)"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import client_for  # noqa: E402
from uitest_card1_fixture import db  # noqa: E402

TEST = {"$not": {"$regex": "^(uitest|tscheck|TEST)", "$options": "i"}}


def snap():
    o = client_for("owner@vvinterio.test")
    lst = o.get("/families").json()
    fams = [f["id"] for f in db.projects.find({"kind": "family", "name": TEST, "project_scope": {"$exists": False}}, {"id": 1}).sort("id", 1).limit(5)]
    out = {"list_rows": [r for r in lst["families"] if not r["name"].lower().startswith(("uitest", "tscheck", "test"))], "counts": lst["counts"], "statuses": lst["statuses"],
           "profiles": {fid: o.get(f"/families/{fid}").json() for fid in fams}}
    s = db.present_sessions.find_one({"family_id": {"$in": [f["id"] for f in db.projects.find({"kind": "family", "name": TEST, "project_scope": {"$exists": False}}, {"id": 1})]}},
                                     {"_id": 0, "id": 1}, sort=[("id", 1)])
    out["present"] = s and o.get(f"/present/{s['id']}").json()
    for f in db.projects.find({"kind": "family", "name": TEST, "project_scope": {"$exists": False}, "flats.0": {"$exists": True}}, {"id": 1, "flats": 1}).sort("id", 1):
        b = o.get(f"/book/families/{f['id']}", params={"unit_id": f["flats"][0]["unit_id"]})
        if b.status_code == 200:
            out["book"] = {"family": f["id"], "body": b.json()}
            out["shares"] = o.get(f"/families/{f['id']}/shares").json()
            break
    return out


def diff(a, b, path=""):
    if type(a) is not type(b):
        return [f"{path}: {type(a).__name__} → {type(b).__name__}"]
    if isinstance(a, dict):
        return [d for k in sorted(set(a) | set(b)) for d in (diff(a.get(k), b.get(k), f"{path}.{k}") if k in a and k in b else [f"{path}.{k}: {'added' if k in b else 'removed'}"])]
    if isinstance(a, list):
        return [f"{path}: length {len(a)} → {len(b)}"] if len(a) != len(b) else [d for i, (x, y) in enumerate(zip(a, b)) for d in diff(x, y, f"{path}[{i}]")]
    return [] if a == b else [f"{path}: {str(a)[:60]} → {str(b)[:60]}"]


if __name__ == "__main__":
    if sys.argv[1] == "snap":
        json.dump(snap(), open(sys.argv[2], "w"), default=str)
        print("saved", sys.argv[2])
    else:
        d = diff(json.load(open(sys.argv[2])), json.load(open(sys.argv[3])))
        print(json.dumps({"differences": len(d), "first": d[:20]}, indent=1))
