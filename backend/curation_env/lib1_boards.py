"""LIB1 board pictures — preview curation venv only (local CLIP, zero paid AI). For every board, its own product pictures are assigned one-to-one
to the board's item names (Hungarian on CLIP image↔text similarity), accepted only when the softmax margin ≥ 0.25 and the picture's own
category agrees with the item's. Items still without a picture get the best CLIP text→image match among filed product images of the same
taxonomy category (cosine ≥ 0.3). Results → lib1_board_pictures (read by SEL1 / VB1). Boards and their pictures are never altered, and
board pictures are never filed as separate library products or shown in aisles (Owner, 20 Dec).
Run after lib1_clip.py: /root/vv-curation-venv/bin/python curation_env/lib1_boards.py"""
import os
import sys
import time

import numpy as np
from pymongo import MongoClient, UpdateOne
from scipy.optimize import linear_sum_assignment

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
for ln in open(os.path.join(HERE, "..", ".env")):
    if "=" in ln and not ln.startswith("#"):
        k, v = ln.strip().split("=", 1)
        os.environ.setdefault(k, v.strip('"'))
import pictures_clip as C  # noqa: E402
import taxonomy as tx  # noqa: E402

MARGIN, TEXT_MIN = 0.5, 0.31  # tightened after the first 50-sample review (44/50): see lib1/board_sheet_review.md


def emb(b):
    e = np.frombuffer(b, dtype=np.float16).astype(np.float32)
    return e / (np.linalg.norm(e) or 1)


def main():
    db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    C._model()
    sha = {a["id"]: a["sha256"] for a in db.assets.find({"sha256": {"$nin": [None, ""]}}, {"_id": 0, "id": 1, "sha256": 1})}
    inv = {r["id"]: r for r in db.lib1_inventory.find({"clip.emb": {"$exists": True}}, {"_id": 0, "id": 1, "clip.emb": 1, "category": 1, "kind": 1, "filed": 1,
                                                                                         "assets": 1, "w": 1, "h": 1, "clip.blur": 1, "material": 1, "title": 1})}
    by_cat = {}
    for r in inv.values():  # the CLIP text→image pool: filed products, ≥ 160 px, not blurry
        if r.get("kind") == "product" and r.get("filed") and r.get("category") and min(r.get("w") or 0, r.get("h") or 0) >= 160 and (r["clip"].get("blur") or 0) >= 40:
            by_cat.setdefault(r["category"], []).append(r)
    mats = {k: (np.stack([emb(r["clip"]["emb"]) for r in v]), v) for k, v in by_cat.items()}
    out, filed_ops, n_items, t0 = [], [], 0, time.time()
    for b in db.boards.find({"test_only": {"$ne": True}}, {"_id": 0, "code": 1, "furniture": 1, "lighting": 1, "images": 1, "name": 1}):
        names = (b.get("furniture") or []) + (b.get("lighting") or [])
        if not names:
            continue
        n_items += len(names)
        T = C._text([f"a photo of a {n.lower()}" for n in names])
        pics = [(im, inv.get(sha.get(im.get("asset_id")))) for im in b.get("images") or [] if im.get("kind") == "product" and im.get("asset_id")]
        pics = [(im, r) for im, r in pics if r]
        got = {}
        if pics:
            E = np.stack([emb(r["clip"]["emb"]) for _, r in pics])
            S = E @ T.T
            P = np.exp(100 * S)
            P = P / P.sum(1, keepdims=True)
            rows, cols = linear_sum_assignment(-S)
            for i, j in zip(rows, cols):
                second = np.sort(P[i])[-2] if P.shape[1] > 1 else 0
                ci, cj = tx.of(pics[i][0].get("label")), tx.of(names[j])
                if P[i, j] - second >= MARGIN and P[i, j] == P[i].max() and ci and ci == cj:
                    got[names[j]] = {"asset_id": pics[i][0]["asset_id"], "how": "board picture", "score": round(float(P[i, j] - second), 3), "title": pics[i][0].get("label")}
        for j, n in enumerate(names):
            if n in got:
                continue
            c = tx.of(n)
            if c in mats:
                M, rs = mats[c]
                s = M @ T[j]
                need = tx.materials_in(n)  # a material/finish word in the name → the library picture must carry that material tag
                for k in np.argsort(-s)[:50]:
                    if s[k] < TEXT_MIN:
                        break
                    mt = " ".join(rs[k].get("material") or []).lower().replace("bouclé", "boucle").replace("wicker", "rattan")
                    tm = tx.materials_in(rs[k].get("title"))  # the candidate's own name wins over its (noisier) material tag
                    if need <= tm or (not tm and all(m in mt for m in need)):
                        got[n] = {"asset_id": rs[k]["assets"][0], "how": "clip", "score": round(float(s[k]), 3), "title": None}
                        break
        for n, g in got.items():
            out.append(UpdateOne({"board": b["code"], "name": n, "how": g["how"]}, {"$set": {**g, "board": b["code"], "name": n, "category": tx.of(n)}}, upsert=True))
    db.lib1_board_pictures.delete_many({"how": {"$ne": "board crop"}})
    if out:
        db.lib1_board_pictures.bulk_write(out, ordered=False)
    crop = db.lib1_board_pictures.count_documents({"how": "board picture"})
    print(f"board items {n_items} · board picture {crop} · clip {len(out) - crop} · {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
