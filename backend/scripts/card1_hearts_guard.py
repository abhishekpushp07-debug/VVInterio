"""CARD1 guard: snapshot every family's ORIGINAL hearts (sels.<unit>.insp_hearts keys + favourites ids) and compare later (Q-1838: 0 lost).
  python scripts/card1_hearts_guard.py snap <name>      → memory/product/card1/hearts_<name>.json
  python scripts/card1_hearts_guard.py diff <a> <b>     → per-family lost / added keys (test families excluded)"""
import hashlib
import json
import os
import sys

from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
DIR = "/app/memory/product/card1"


def snap():
    out = {}
    for f in db.projects.find({"kind": "family", "sels": {"$exists": True}}, {"_id": 0, "id": 1, "name": 1, "sels": 1, "family": 1}):
        name = f.get("name") or (f.get("family") or {}).get("name") or ""
        for uid, s in (f.get("sels") or {}).items():
            keys = sorted((s.get("insp_hearts") or {}).keys()) + sorted(f"fav:{x['id']}" for x in s.get("favourites") or [])
            if keys:
                blob = json.dumps({"h": s.get("insp_hearts") or {}, "f": s.get("favourites") or []}, sort_keys=True, default=str)
                out[f"{f['id']}:{uid}"] = {"name": name, "count": len(keys), "keys": keys, "sha": hashlib.sha256(blob.encode()).hexdigest()[:16]}
    return out


if __name__ == "__main__":
    if sys.argv[1] == "snap":
        d = snap()
        json.dump(d, open(f"{DIR}/hearts_{sys.argv[2]}.json", "w"), indent=1)
        print(json.dumps({"families_with_hearts": len(d), "hearts": sum(v["count"] for v in d.values())}))
    else:
        a, b = (json.load(open(f"{DIR}/hearts_{n}.json")) for n in sys.argv[2:4])
        test = ("tscheck", "uitest")
        rows = []
        for k, v in a.items():
            if v["name"].lower().startswith(test):
                continue
            w = b.get(k, {"keys": [], "sha": None})
            lost = sorted(set(v["keys"]) - set(w["keys"]))
            rows.append({"family_flat": k, "name": v["name"], "before": v["count"], "after": len(w["keys"]), "lost": lost, "unchanged": v["sha"] == w["sha"]})
        print(json.dumps({"families": len(rows), "lost_total": sum(len(r["lost"]) for r in rows), "changed": [r for r in rows if not r["unchanged"]]}, indent=1))
