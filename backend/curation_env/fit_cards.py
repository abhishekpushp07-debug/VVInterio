"""FIT1 picture cards (REQ-798): about 20 tags for every Approved / Pre-approved picture and every VV original, from LOCAL models + metadata only (no paid AI).
Each tag keeps its top-2 labels so matching can require a clear margin (REQ-799). Runs in the curation venv:  $VV_CURATION_VENV/bin/python fit_cards.py all"""
import io
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
import pictures_clip as C  # noqa: E402
from eng0_cards import KIT, PUBLIC_OK, ROOM, SETS  # noqa: E402

# distractor labels soak up look-alikes the ENG0 review caught (bunk bed as storage bed, slat wall as coffered ceiling)
EXTRA = {
    "bed_type": {"bunk bed": ["a bunk bed with a ladder", "a double decker kids bed"], "kids bed": ["a colourful children's bedroom bed"], "daybed": ["a daybed or sofa bed"],
                 "storage bed": ["a bed with large pull-out storage drawers under the mattress", "a hydraulic storage bed with a box base"]},
    "ceiling_type": {"wall panelling": ["a wall covered with vertical wooden slat panels", "a fluted wooden accent wall"], "plain ceiling": ["a plain flat white ceiling with no design"],
                     "not visible": ["a photo where the ceiling is cropped out of the frame"],
                     "coffered grid": ["a ceiling divided into a grid of deep square coffers", "a waffle coffered ceiling with recessed squares"]},
    "storage_type": {"bookshelf": ["an open bookshelf full of books"], "kitchen cabinets": ["modular kitchen cabinets above a counter"], "bed only": ["a bedroom showing only a bed and side tables"],
                     "wardrobe + loft": ["a full height wardrobe with a row of loft cabinets touching the ceiling"]},
    "sofa_type": {"armchair only": ["a single armchair on its own"], "bed": ["a bedroom with a bed"], "dining table": ["a dining table with chairs"]},
}


LEVEL_SET = {"level_clip": {"minimal": ["a minimal interior with plain surfaces, light wood and very few objects", "a calm Scandinavian or Japandi room"],
                           "modern": ["a modern contemporary interior with bold accents and sleek finishes", "a stylish contemporary apartment"],
                           "royal": ["a luxurious opulent interior with marble, gold, velvet and ornate detail", "a grand classic luxury room with a chandelier"]}}


def feats():
    out = {}
    for k, d in LEVEL_SET.items():
        out[k] = (list(d), C._group([d[x] for x in d]))
    for k, v in SETS.items():
        d = {**v, **{x: ys for x, ys in EXTRA.get(k, {}).items()}}
        out[k] = (list(d), C._group([d[x] for x in d]))
    return out


def tags(e, F):
    out = {}
    for k, (labels, T) in F.items():
        pr = C._soft(100 * T @ e)
        o = np.argsort(-pr)
        out[k] = {"v": labels[o[0]], "p": round(float(pr[o[0]]), 3), "v2": labels[o[1]], "p2": round(float(pr[o[1]]), 3)}
    return out


def card(p, e, F, kind="db"):
    t = tags(e, F)
    rc = p.get("room_class")
    sc = (p.get("size_class") or "").upper()
    band = t["size_band"]["v"]
    if sc in ("S", "M", "L") and band != sc:
        band = max(band, sc, key="SML".index)  # the larger of model + metadata: never claims a picture is smaller than it looks
    lic = p.get("licence") or {}
    pres = {k[4:]: (t[k]["p"] if t[k]["v"] == "yes" else round(1 - t[k]["p"], 3)) for k in t if k.startswith("has_")}
    return {
        "id": p["id"], "kind": kind, "room": ROOM.get(rc, rc), "room_class": rc, "size_band": band, "shape": t["shape"]["v"],
        "level": (p.get("level_fit") or [None])[0], "levels": p.get("level_fit") or [], "style": p.get("style"),
        "colours": [c.get("name") for c in (p.get("palette") or [])[:3]], "materials": p.get("materials") or [], "lighting": t["lighting"]["v"],
        "bed_type": t["bed_type"], "storage_type": t["storage_type"], "sofa_type": t["sofa_type"], "ceiling_type": t["ceiling_type"],
        "kitchen_shape": {"v": KIT[rc], "p": 1.0, "v2": None, "p2": 0.0} if rc in KIT else t["kitchen_shape"], "kitchen_clip": t["kitchen_shape"], "level_clip": t["level_clip"],
        "aspect": round(p["width"] / p["height"], 3) if p.get("width") and p.get("height") else None,
        "presence": pres, "camera_angle": p.get("angle"), "window_position": t["window_position"]["v"], "dated": float(p.get("dated_clip") or 0),
        "india_fit": p.get("indian_fit"), "source": p.get("source"), "licence": lic.get("label") or lic.get("code"),
        "public_allowed": (lic.get("code") or p.get("source")) in PUBLIC_OK, "status": p.get("status"), "slot_id": p.get("slot_id"),
        "by": "local models (OpenCLIP) + metadata", "carded_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }


def unit(e):
    e = np.frombuffer(e, dtype=np.float16).astype(np.float32) if isinstance(e, (bytes, bytearray)) else e.astype(np.float32)
    return e / np.linalg.norm(e)


def run_all():
    from PIL import Image
    from pymongo import MongoClient
    from storage import get_object
    db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    F = feats()
    n = {"db": 0, "vv": 0, "skipped": 0}
    t0 = time.time()
    for p in db.pictures.find({"status": {"$in": ["Approved", "Pre-approved"]}}, {"_id": 0}):
        if not p.get("emb"):
            a = db.assets.find_one({"id": p.get("asset_id")}, {"_id": 0, "variants": 1}) or {}
            path = ((a.get("variants") or {}).get("card") or {}).get("path")
            if not path:
                n["skipped"] += 1
                continue
            p["emb"] = C.embed([Image.open(io.BytesIO(get_object(path)[0])).convert("RGB")])[0]
        db.fit_cards.replace_one({"id": p["id"]}, card(p, unit(p["emb"]), F), upsert=True)
        n["db"] += 1
    for v in db.eng0_pictures.find({"archived": {"$exists": False}, "path": {"$exists": True}}, {"_id": 0}):
        im = Image.open(io.BytesIO(get_object(v["path"])[0])).convert("RGB")
        c = C.classify([im])[0]
        p = {"width": im.width, "height": im.height, "id": v["id"], "room_class": c["room"][0]["id"], "level_fit": [v.get("level")], "style": c["styles"][0]["id"], "materials": c["materials"], "angle": c["angle"],
             "indian_fit": c["indian_fit"], "source": "vv", "licence": {"code": "vv", "label": v.get("licence") or "VV original"}, "status": "VV original", "slot_id": v.get("slot_id")}
        db.fit_cards.replace_one({"id": v["id"]}, card(p, unit(c["emb"]), F, "vv"), upsert=True)
        n["vv"] += 1
    db.fit_cards.create_index("id", unique=True)
    print(json.dumps({**n, "seconds": round(time.time() - t0, 1)}))


if __name__ == "__main__":
    run_all()
