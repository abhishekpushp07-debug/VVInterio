"""IND2 Q-1928: snapshot of every family's earlier InDesign reactions (Love / Maybe / No, picture reactions, insp hearts) — before/after diff must be 0.
  python e1_tests/ind2_reactions.py snap <file>     python e1_tests/ind2_reactions.py diff <a> <b>"""
import json
import os
import sys

from pymongo import MongoClient

db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


def snap():
    out = {}
    for f in db.projects.find({"kind": "family", "sels": {"$exists": True}}, {"_id": 0, "id": 1, "sels": 1}):
        for uid, s in (f.get("sels") or {}).items():
            r = {k: (s or {}).get(k) for k in ("reactions", "pic_reactions", "insp_hearts") if (s or {}).get(k)}
            if r:
                out[f"{f['id']}:{uid}"] = r
    return out


if __name__ == "__main__":
    if sys.argv[1] == "snap":
        d = snap()
        json.dump(d, open(sys.argv[2], "w"), indent=1, sort_keys=True, default=str)
        print(json.dumps({"saved": sys.argv[2], "flats": len(d), "love": sum(list((v.get("reactions") or {}).values()).count("love") for v in d.values()),
                          "maybe": sum(list((v.get("reactions") or {}).values()).count("maybe") for v in d.values())}))
    else:
        a, b = json.load(open(sys.argv[2])), json.load(open(sys.argv[3]))
        diff = [k for k in set(a) | set(b) if a.get(k) != b.get(k)]
        print(json.dumps({"differences": len(diff), "first": sorted(diff)[:20]}, indent=1))
