"""VB1 look-alikes — preview curation venv only (local CLIP, zero paid AI). For every named-tile board item (from /tmp/vb1_la_items.json) the top-3
library candidates in the SAME taxonomy category: filed, customer-eligible products (LIB1 aisle members: not hidden / technical / test, not a duplicate), short side ≥ 200 px, not blurry,
material rule applied (a material word in the item name must be in the candidate's title, or in its material tag when its title has none).
→ /tmp/vb1_la_cands.json, read by scripts/vb1_lookalikes.py (the verify step). Run: /root/vv-curation-venv/bin/python curation_env/vb1_la_cands.py"""
import json
import os
import sys

import numpy as np
from pymongo import MongoClient

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
for ln in open(os.path.join(HERE, "..", ".env")):
    if "=" in ln and not ln.startswith("#"):
        k, v = ln.strip().split("=", 1)
        os.environ.setdefault(k, v.strip('"'))
import pictures_clip as C  # noqa: E402
import taxonomy as tx  # noqa: E402

HIDE = {"off_topic", "technical", "test", "sketch"}


def emb(b):
    e = np.frombuffer(b, dtype=np.float16).astype(np.float32)
    return e / (np.linalg.norm(e) or 1)


def mat_ok(need, r):
    mt = " ".join(r.get("material") or []).lower().replace("bouclé", "boucle").replace("wicker", "rattan")
    tm = tx.materials_in(r.get("title"))
    return need <= tm or (not tm and all(m in mt for m in need))


def main():
    db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    items = json.load(open("/tmp/vb1_la_items.json"))
    by_cat = {}
    aisle = {m for a in db.lib1_aisles.find({}, {"_id": 0, "members": 1}) for m in a.get("members") or []}  # the customer-eligible LIB1 products
    q = {"id": {"$in": list(aisle)}, "clip.emb": {"$exists": True}, "kind": "product", "filed": True, "dup_of": {"$in": [None, ""]}, "low_res": {"$ne": True}}
    for r in db.lib1_inventory.find(q, {"_id": 0, "id": 1, "clip.emb": 1, "clip.blur": 1, "category": 1, "assets": 1, "w": 1, "h": 1, "material": 1, "title": 1, "kind": 1}):
        if r.get("kind") in HIDE or not r.get("assets") or min(r.get("w") or 0, r.get("h") or 0) < 200 or (r["clip"].get("blur") or 0) < 40:
            continue
        by_cat.setdefault(r["category"], []).append(r)
    mats = {k: (np.stack([emb(r["clip"]["emb"]) for r in v]), v) for k, v in by_cat.items()}
    C._model()
    out = []
    for i in range(0, len(items), 64):
        chunk = items[i:i + 64]
        T = C._text([f"a photo of a {it['name'].lower()}" for it in chunk])
        for it, t in zip(chunk, T):
            if it["category"] not in mats:
                continue
            M, rs = mats[it["category"]]
            s = M @ t
            need, got = tx.materials_in(it["name"]), []
            for k in np.argsort(-s)[:80]:
                if mat_ok(need, rs[k]):
                    got.append({"lib_id": rs[k]["id"], "asset_id": rs[k]["assets"][0], "title": rs[k].get("title"), "score": round(float(s[k]), 3)})
                if len(got) == 3:
                    break
            if got:
                out.append({**it, "cands": got})
    json.dump(out, open("/tmp/vb1_la_cands.json", "w"))
    print(json.dumps({"items": len(items), "with_candidates": len(out), "categories": len(mats)}))


if __name__ == "__main__":
    main()
