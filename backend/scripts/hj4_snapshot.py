"""HJ4 snapshot: every existing Home Jewel (id, title, status + a fingerprint of the whole row) and the records around it.
  python scripts/hj4_snapshot.py          → hj4/snap_before.json
  python scripts/hj4_snapshot.py --diff   → hj4/snap_diff.json: per collection before/now/changed/gone/new (rows added by HJ4 uploads are listed as new)."""
import hashlib
import json
import os
import sys

from pymongo import MongoClient

OUT = "/app/memory/product/hj4"
db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
COLS = {"hj_items": {}, "hj_audit": {}, "hj_undo": {}, "hj_categories": {}, "hj3_palettes": {}, "hj_dupe_keep": {},
        "card1_selections": {"kind": "jewel"}, "settings": {"id": {"$regex": "^hj"}}}


def fp(d):
    return hashlib.sha1(json.dumps(d, sort_keys=True, default=str).encode()).hexdigest()[:16]


def take():
    snap = {}
    for c, q in COLS.items():
        rows = {}
        for d in db[c].find(q, batch_size=500):
            k = str(d.get("id") or d.get("key") or d["_id"])
            d.pop("_id", None)
            rows[k] = {"title": d.get("jewel_title") or d.get("title") or d.get("name"), "status": d.get("status"), "h": fp(d)}
        snap[c] = rows
    return snap


if __name__ == "__main__":
    if "--diff" not in sys.argv:
        s = take()
        json.dump(s, open(f"{OUT}/snap_before.json", "w"))
        print({c: len(v) for c, v in s.items()})
    else:
        b, n = json.load(open(f"{OUT}/snap_before.json")), take()
        rep = {}
        for c in COLS:
            ch = [k for k in b[c] if k in n[c] and n[c][k]["h"] != b[c][k]["h"]]
            gone = [k for k in b[c] if k not in n[c]]
            new = [k for k in n[c] if k not in b[c]]
            rep[c] = {"before": len(b[c]), "now": len(n[c]), "changed": ch[:50], "n_changed": len(ch), "gone": gone[:50], "n_gone": len(gone), "new": new[:50], "n_new": len(new)}
        json.dump(rep, open(f"{OUT}/snap_diff.json", "w"), indent=1)
        print({c: [r["before"], r["now"], r["n_changed"], r["n_gone"], r["n_new"]] for c, r in rep.items()})
