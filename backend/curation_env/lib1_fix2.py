"""LIB1 fix-2 (free, curation venv): crop embeddings, within-board crop near-dupes (cos ≥0.93), Swings & jhoolas, Stools & poufs, and a
CLIP-checked Panelling aisle. Staff-filed rows are never touched. Run: /root/vv-curation-venv/bin/python curation_env/lib1_fix2.py"""
import io
import json
import os
import sys

import numpy as np
from PIL import Image
from pymongo import MongoClient, UpdateOne

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
for ln in open(os.path.join(HERE, "..", ".env")):
    if "=" in ln and not ln.startswith("#"):
        k, v = ln.strip().split("=", 1)
        os.environ.setdefault(k, v.strip('"'))
import pictures_clip as C  # noqa: E402
import taxonomy as tx  # noqa: E402
from storage import get_object  # noqa: E402

OUT = "/app/memory/product/lib1"
NOT_STAFF = {"meta.method": {"$ne": "staff"}}


def emb(r):
    return np.frombuffer(r["clip"]["emb"], dtype=np.float16).astype(np.float32)


def move(r, cat=None, kind=None, why=""):
    s = {"meta.prev_category": r.get("category"), "meta.method": f"fix2 {why}".strip()}
    if cat:
        s.update({"meta.category": cat, "category": cat, "meta.rooms": tx.rooms(cat)[:2], "rooms": tx.rooms(cat)[:2]})
    if kind:
        s.update({"meta.kind": kind, "kind": kind})
        if kind != "product":
            s.update({"meta.category": None, "category": None})
    return UpdateOne({"id": r["id"]}, {"$set": s})


def crop_embeddings(db):
    todo = list(db.lib1_inventory.find({"sources": "Board crop v2", "clip.emb": {"$exists": False}}, {"_id": 0, "id": 1, "path": 1}))
    for i in range(0, len(todo), 32):
        part, ims = todo[i:i + 32], []
        for r in part:
            ims.append(Image.open(io.BytesIO(get_object(r["path"])[0])).convert("RGB"))
        es = C.embed(ims)
        db.lib1_inventory.bulk_write([UpdateOne({"id": r["id"]}, {"$set": {"clip.emb": e.astype(np.float16).tobytes()}}) for r, e in zip(part, es)])
    return len(todo)


def near_dupes(db):
    crops = {c["asset_id"]: c for c in db.lib1_crops2.find({}, {"_id": 0})}
    rows = list(db.lib1_inventory.find({"sources": "Board crop v2", "low_res": False, "clip.emb": {"$exists": True}, "dup_of": {"$exists": False}},
                                       {"_id": 0, "id": 1, "assets": 1, "w": 1, "h": 1, "clip": 1, "category": 1}))
    by = {}
    for r in rows:
        c = crops.get(r["assets"][0])
        if c:
            by.setdefault(r.get("category"), []).append((r, c))  # same board: cos ≥0.93; across boards (same category): cos ≥0.95
    n, pairs = 0, []
    for grp in by.values():
        grp.sort(key=lambda rc: -(rc[0]["w"] * rc[0]["h"] * max(1.0, rc[0]["clip"].get("blur") or 1)))  # larger and sharper first
        kept = []
        for r, c in grp:
            e = emb(r)
            same = lambda k: k[1]["sources"][0]["board_asset"] == c["sources"][0]["board_asset"]  # noqa: E731
            hit = next((k for k in kept if float(e @ emb(k[0])) / (np.linalg.norm(e) * np.linalg.norm(emb(k[0]))) >= (0.93 if same(k) else 0.95)), None)
            if hit:
                db.lib1_inventory.update_one({"id": r["id"]}, {"$set": {"dup_of": hit[0]["id"]}})
                db.lib1_crops2.update_one({"asset_id": hit[1]["asset_id"]}, {"$addToSet": {"sources": {"$each": c["sources"]}}})
                pairs.append([hit[0]["id"], r["id"]])
                n += 1
            else:
                kept.append((r, c))
    return n, pairs


def zs(e, groups):
    return C._soft(100 * C._group(groups) @ (e / np.linalg.norm(e)))


def recategorise(db):
    ops, swings, stools, pan = [], [], [], {"before": 0, "after": 0, "room_scene": 0, "off_topic": 0, "not_panelling_product": 0}
    SW = ["a wooden swing bench suspended by chains or ropes", "a jhoola hanging from the ceiling", "a hanging swing seat with cushions", "a porch swing"]
    for r in db.lib1_inventory.find({**NOT_STAFF, "kind": "product", "category": {"$in": ["lounge_chair", "bench", "chair", "sofa"]}},
                                    {"_id": 0, "id": 1, "category": 1, "meta.title": 1, "clip.emb": 1, "sources": 1}):
        t = tx.of((r.get("meta") or {}).get("title") or "")
        if t in ("swing", "ottoman"):
            ops.append(move(r, t, why="title"))
            (swings if t == "swing" else stools).append(r["id"])
            continue
        if not (r.get("clip") or {}).get("emb"):
            continue
        e = emb(r)
        own = [f"a {p} standing on the floor on legs" for p in tx.T[r["category"]][2][:3]]
        if "Board crop v2" in (r.get("sources") or []) and zs(e, [SW, own])[0] >= 0.8:  # library rows move only when their title says swing
            ops.append(move(r, "swing", why="clip"))
            swings.append(r["id"])
        elif r["category"] == "chair" and zs(e, [["a stool without a backrest", "a pouf", "a bar-height stool"], ["a chair with a backrest", "an office chair", "an armchair"]])[0] >= 0.8:
            ops.append(move(r, "ottoman", why="clip"))
            stools.append(r["id"])
    G = [["wall panelling", "fluted wood wall panels", "a wall with wood or stone cladding"],
         ["a building exterior or a monument", "a stone archway of a historic building"],
         ["a mosque, cathedral, church or synagogue interior", "a religious building with domes and arches"],
         ["a long corridor, gallery or arched hallway in a palace or museum"],
         ["a home living room or bedroom interior", "a modern apartment interior"]]
    for r in db.lib1_inventory.find({**NOT_STAFF, "category": "panelling"}, {"_id": 0, "id": 1, "category": 1, "kind": 1, "clip.emb": 1}):
        pan["before"] += 1
        if not (r.get("clip") or {}).get("emb"):
            pan["after"] += 1
            continue
        p = zs(emb(r), G)
        top = int(np.argmax(p))
        if top == 0 and r.get("kind") in ("product", "material"):
            pan["after"] += 1
        elif top == 4:
            ops.append(move(r, kind="room_scene", why="panelling→home interior"))
            pan["room_scene"] += 1
        elif top == 0:
            ops.append(move(r, kind="off_topic", why="panelling but not a product"))
            pan["not_panelling_product"] += 1
        else:
            ops.append(move(r, kind="off_topic", why="architecture/religious/monument"))
            pan["off_topic"] += 1
    if ops:
        db.lib1_inventory.bulk_write(ops)
    return swings, stools, pan


def main():
    db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    C._model()
    n_emb = crop_embeddings(db)
    n_dup, pairs = near_dupes(db)
    swings, stools, pan = recategorise(db)
    rep = {"crop_embeddings": n_emb, "near_dupes_collapsed": n_dup, "swings": len(swings), "stools": len(stools), "panelling": pan, "dup_pairs": pairs[:50]}
    json.dump(rep, open(f"{OUT}/fix2_report.json", "w"), indent=1)
    print({k: v for k, v in rep.items() if k != "dup_pairs"}, flush=True)


if __name__ == "__main__":
    main()
