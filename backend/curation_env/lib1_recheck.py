"""LIB1 re-check from the stored CLIP embeddings (preview curation venv; no image download, no paid AI): adds the technical-drawing and
off-topic kinds, re-scores the taxonomy category (with 'Chairs') and stores its margin so a strong disagreement with the metadata is not
auto-filed. Run: /root/vv-curation-venv/bin/python curation_env/lib1_recheck.py"""
import os
import sys

import numpy as np
from pymongo import MongoClient, UpdateOne

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
for ln in open(os.path.join(HERE, "..", ".env")):
    if "=" in ln and not ln.startswith("#"):
        k, v = ln.strip().split("=", 1)
        os.environ.setdefault(k, v.strip('"'))
import pictures_clip as C  # noqa: E402
import taxonomy as tx  # noqa: E402
from lib1_clip import KIND  # noqa: E402

K2 = {**KIND, "technical": ["a technical construction drawing with dimensions", "a CAD detail sheet", "a product specification sheet with text and line drawings"],
      "off_topic": ["an aircraft cabin interior", "a food or drink photo", "a shop, office, hotel lobby or restaurant", "a car interior", "a holiday greeting picture"],
      "ceiling": ["a photo looking up at an ornate decorated ceiling", "a false ceiling design with cove lighting", "a coffered or moulded ceiling"]}
CATS = [k for k in tx.T if k != "other"]


def main():
    db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    import lib1_snap
    _before = lib1_snap.take(db.lib1_inventory)
    C._model()
    kinds = list(K2)
    tk = C._group(list(K2.values()))
    tc = C._group([[f"a photo of a {p}" for p in tx.T[k][2][:3]] for k in CATS])
    ops = []
    for r in db.lib1_inventory.find({"clip.emb": {"$exists": True}}, {"_id": 0, "id": 1, "clip.emb": 1}):
        e = np.frombuffer(r["clip"]["emb"], dtype=np.float16).astype(np.float32)
        e /= np.linalg.norm(e) or 1
        pk, pc = C._soft(100 * tk @ e), C._soft(100 * tc @ e)
        o = np.argsort(-pc)
        ops.append(UpdateOne({"id": r["id"]}, {"$set": {"clip.kind2": kinds[int(np.argmax(pk))], "clip.kind2_p": round(float(pk.max()), 3), "clip.category": CATS[int(o[0])],
                                                        "clip.category_p": round(float(pc[o[0]]), 3), "clip.cat_p": {CATS[int(i)]: round(float(pc[i]), 3) for i in o[:8]}}}))
        if len(ops) >= 1000:
            db.lib1_inventory.bulk_write(ops, ordered=False)
            ops = []
    if ops:
        db.lib1_inventory.bulk_write(ops, ordered=False)
    print("rechecked", db.lib1_inventory.count_documents({"clip.kind2": {"$exists": True}}), flush=True)
    _after = lib1_snap.take(db.lib1_inventory)
    print("diff", lib1_snap.report("clip-recheck", _before, _after, lib1_snap.layers_of(db.lib1_inventory, [k for k in _before if _after.get(k) != _before[k]])), flush=True)



if __name__ == "__main__":
    main()
