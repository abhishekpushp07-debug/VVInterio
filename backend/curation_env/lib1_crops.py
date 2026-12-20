"""LIB1 board crops — preview curation venv only (local CLIP, zero paid AI). Reads every board picture (the Board library posters the
Inspirational 'Boards' aisle shows, and the composed Home vibe boards) — never altering it — with the FIX1 splitter, then assigns boxes to the
board's item names (CLIP + Hungarian; softmax margin ≥ 0.5, the crop's CLIP category must equal the item's). Unassigned boxes keep a CLIP
category when ≥ 0.75, else they go to Need a look. Only boxes are written here (lib1_board_crops); the backend stores the crops once and files
them (scripts/lib1_file_crops.py). Re-runs pick up new boards: done pictures are skipped."""
import io
import os
import sys

import numpy as np
from PIL import Image
from pymongo import MongoClient
from scipy.optimize import linear_sum_assignment

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
for ln in open(os.path.join(HERE, "..", ".env")):
    if "=" in ln and not ln.startswith("#"):
        k, v = ln.strip().split("=", 1)
        os.environ.setdefault(k, v.strip('"'))
import pdf1_worker as W  # noqa: E402
import pictures_clip as C  # noqa: E402
import taxonomy as tx  # noqa: E402
from storage import get_object  # noqa: E402

MARGIN, CAT_ALONE, MIN_SIDE = 0.5, 0.75, 120
CATS = [k for k in tx.T if k != "other"]


def pictures(db):
    """(board code, asset id) for every board picture: the latest poster render per board, and each composed Home vibe board."""
    seen = {}
    for a in db.assets.find({"source": "poster"}, {"_id": 0, "id": 1, "meta.poster": 1, "created_at": 1}).sort("created_at", 1):
        code = ((a.get("meta") or {}).get("poster") or {}).get("board")
        if code:
            seen[code] = a["id"]
    out = list(seen.items())
    for v in db.vibe_boards.find({}, {"_id": 0, "id": 1, "render.asset_id": 1}):
        if (v.get("render") or {}).get("asset_id"):
            out.append((v["id"].removeprefix("VB-"), v["render"]["asset_id"]))
    return out


def main():
    db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    C._model()
    tc = C._group([[f"a photo of a {p}" for p in tx.T[k][2][:3]] for k in CATS])
    done = {x["source_asset"] for x in db.lib1_board_crops.find({}, {"_id": 0, "source_asset": 1})}
    n_pic = n_box = n_ok = 0
    for code, aid in pictures(db):
        if aid in done:
            continue
        b = db.boards.find_one({"code": code}, {"_id": 0, "name": 1, "style": 1, "furniture": 1, "lighting": 1, "decor": 1}) or {}
        names = (b.get("furniture") or []) + (b.get("lighting") or []) + (b.get("decor") or [])
        a = db.assets.find_one({"id": aid}, {"_id": 0, "variants": 1}) or {}
        v = a.get("variants") or {}
        p = (v.get("large") or v.get("original") or {}).get("path")
        if not p:
            continue
        img = Image.open(io.BytesIO(get_object(p)[0])).convert("RGB")
        boxes = [bx for bx in W.boxes_of(img) if bx[2] - bx[0] >= MIN_SIDE and bx[3] - bx[1] >= MIN_SIDE and (bx[2] - bx[0]) * (bx[3] - bx[1]) < 0.9 * img.width * img.height]
        n_pic += 1
        rows = [{"id": f"{aid}:{i}", "board": code, "board_name": b.get("name"), "style": b.get("style"), "source_asset": aid, "box": list(bx), "size": [img.width, img.height]}
                for i, bx in enumerate(boxes)]
        if not rows:
            db.lib1_board_crops.insert_one({"id": f"{aid}:none", "board": code, "source_asset": aid, "box": None, "how": "no boxes"})
            continue
        E = C.embed([img.crop(tuple(r["box"])) for r in rows])
        pc = np.stack([C._soft(100 * tc @ e) for e in E])
        if names:
            T = C._text([f"a photo of a {n.lower()}" for n in names])
            S = E @ T.T
            P = np.exp(100 * S)
            P = P / P.sum(1, keepdims=True)
            for i, j in zip(*linear_sum_assignment(-S)):
                second = np.sort(P[i])[-2] if P.shape[1] > 1 else 0
                ccat = CATS[int(np.argmax(pc[i]))]
                if P[i, j] - second >= MARGIN and P[i, j] == P[i].max() and tx.of(names[j]) == ccat:
                    rows[i].update(name=names[j], category=ccat, how="assigned", score=round(float(P[i, j] - second), 3))
        for i, r in enumerate(rows):
            if "how" not in r:
                k = int(np.argmax(pc[i]))
                r.update(name=None, category=CATS[k] if pc[i][k] >= CAT_ALONE else None, how="clip category" if pc[i][k] >= CAT_ALONE else "need a look", score=round(float(pc[i][k]), 3))
        db.lib1_board_crops.insert_many(rows)
        n_box += len(rows)
        n_ok += sum(1 for r in rows if r["how"] == "assigned")
        if n_pic % 50 == 0:
            print(f"{n_pic} pictures · {n_box} boxes · {n_ok} assigned", flush=True)
    print(f"done: {n_pic} pictures · {n_box} boxes · {n_ok} assigned", flush=True)


if __name__ == "__main__":
    main()
