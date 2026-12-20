"""LIB1: propagate hidden kinds (technical, off_topic, test) to near-duplicates (pHash ≤8 or CLIP ≥0.95) and to rows with the identical title from
the same source. Staff-filed rows are never changed. Free (curation venv). Report → lib1/hide_propagation.json"""
import json
import os
import sys

import numpy as np
from pymongo import MongoClient, UpdateOne

HERE = os.path.dirname(os.path.abspath(__file__))
for ln in open(os.path.join(HERE, "..", ".env")):
    if "=" in ln and not ln.startswith("#"):
        k, v = ln.strip().split("=", 1)
        os.environ.setdefault(k, v.strip('"'))
HIDE = ("technical", "off_topic", "test")


def ham(a, b):
    return bin(int(a, 16) ^ int(b, 16)).count("1")


def main():
    db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    import lib1_snap
    _before = lib1_snap.take(db.lib1_inventory)
    P = {"_id": 0, "id": 1, "kind": 1, "title": 1, "sources": 1, "clip.emb": 1, "clip.phash": 1, "meta.method": 1}
    hid = list(db.lib1_inventory.find({"kind": {"$in": list(HIDE)}}, P))
    cand = list(db.lib1_inventory.find({"kind": "product", "staff": {"$in": [None, {}]}, "ai": {"$in": [None, {}]}, "rule": {"$exists": False}}, P | {"category": 1}))  # only what can reach WoA
    E = lambda r: np.frombuffer(r["clip"]["emb"], dtype=np.float16).astype(np.float32) if (r.get("clip") or {}).get("emb") else None  # noqa: E731
    he = [(r, E(r)) for r in hid]
    he = [(r, e) for r, e in he if e is not None and r["kind"] != "test"]
    hm = np.stack([e / np.linalg.norm(e) for r, e in he]) if he else None
    hr = [r for r, e in he]
    HE = {r["id"]: e / np.linalg.norm(e) for r, e in he}
    titles = {((r.get("title") or "").strip().lower(), tuple(sorted(r.get("sources") or []))): r for r in hid if (r.get("title") or "").strip()}
    hp = [(r, r["clip"]["phash"]) for r in hid if (r.get("clip") or {}).get("phash") and r["kind"] != "test"]  # test swatches are near-blank: title only
    ops, why = [], {"title": 0, "phash": 0, "clip": 0}
    ex = []
    for r in cand:
        src = None
        t = ((r.get("title") or "").strip().lower(), tuple(sorted(r.get("sources") or [])))
        e = E(r)
        if t[0] and t in titles:  # same title, same source — and the picture looks alike (one item can have a photo AND a drawing)
            h = titles[t]
            if h["kind"] == "test" or (e is not None and h["id"] in HE and float(HE[h["id"]] @ (e / np.linalg.norm(e))) >= 0.85):
                src, w = h, "title"
        if not src and (r.get("clip") or {}).get("phash"):
            src = next((h for h, p in hp if ham(p, r["clip"]["phash"]) <= 8), None)
            w = "phash"
        if not src and hm is not None and e is not None:
            s = hm @ (e / np.linalg.norm(e))
            i = int(np.argmax(s))
            if s[i] >= 0.95:
                src, w = hr[i], "clip"
        if src:
            why[w] += 1
            # the rule layer (below AI and staff; refresh_tags applies it) — the metadata layer is never edited
            ops.append(UpdateOne({"id": r["id"]}, {"$set": {"rule": {"kind": src["kind"], "category": None, "why": f"hidden like {src['id'][:12]} ({w})"},
                                                           "kind": src["kind"], "category": None, "filed": True, "method": "rule"}}))
            if len(ex) < 20:
                ex.append({"id": r["id"], "title": r.get("title"), "like": src["id"], "like_title": src.get("title"), "kind": src["kind"], "why": w})
    if ops:
        db.lib1_inventory.bulk_write(ops)
    rep = {"hidden_more": len(ops), "by": why, "examples": ex}
    json.dump(rep, open("/app/memory/product/lib1/hide_propagation.json", "w"), indent=1)
    print({k: v for k, v in rep.items() if k != "examples"}, flush=True)
    _after = lib1_snap.take(db.lib1_inventory)
    print("diff", lib1_snap.report("hide-propagate", _before, _after, lib1_snap.layers_of(db.lib1_inventory, [k for k in _before if _after.get(k) != _before[k]])), flush=True)



if __name__ == "__main__":
    sys.exit(main())
