"""A1.12: fill empty picture-card tags from LOCAL models only (no paid AI). Unconfirmed values stay blank and are listed in needs_review.
Never touches the tags that decide placements, nor carded_at. Run in the curation venv:  $VV_CURATION_VENV/bin/python a112_fill.py [--dry]"""
import io
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import httpx
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
from PIL import Image  # noqa: E402
from pymongo import MongoClient  # noqa: E402

import pictures_clip as C  # noqa: E402
import pictures_quality as Q  # noqa: E402
from storage import get_object  # noqa: E402

FIELDS = ["quality", "materials", "colours", "level", "style", "camera_angle", "india_fit"]
STYLE_MIN, ANGLE_MIN = 0.25, 0.5  # below these the model is not sure enough: leave blank, flag for review
db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


def empty(v):
    return v in (None, "", [], {})


def path_of(c):
    if c["kind"] == "vv":
        return (db.eng0_pictures.find_one({"id": c["id"]}, {"path": 1}) or {}).get("path")
    p = db.pictures.find_one({"id": c["id"]}, {"asset_id": 1, "display": 1}) or {}
    a = db.assets.find_one({"id": p.get("asset_id")}, {"variants": 1}) or {}
    return ((a.get("variants") or {}).get("card") or {}).get("path") or (p.get("display") or {}).get("card")


def load(c):
    try:
        src = path_of(c)
        data = httpx.get(src, timeout=60, follow_redirects=True).content if src.startswith("https://") else get_object(src)[0]  # hotlinked free pictures (Unsplash) are read from their card URL
        return Image.open(io.BytesIO(data)).convert("RGB")
    except Exception:
        return None


def quality(im):
    """Technical picture quality 0–1: sharpness, resolution, free of overlay text (equal weights)."""
    b, t = Q.blur_score(im), Q.text_score(im)
    parts = {"sharp": round(min(b / 300, 1), 3), "resolution": round(min(min(im.size) / 1000, 1), 3), "no_text": round(max(0.0, 1 - t * 20), 3)}
    return round(sum(parts.values()) / 3, 3), {**parts, "blur": round(b, 1), "text": t}


def level_from_meta(c):
    p = db.pictures.find_one({"id": c["id"]}, {"design_only": 1}) or {}
    lv = {(d or "").split("-")[0] for d in p.get("design_only") or []}
    return lv.pop() if len(lv) == 1 and lv <= {"minimal", "modern", "royal"} else None


def fill(c, im):
    s, review = {}, []
    want = [f for f in FIELDS if empty(c.get(f))]
    if im is None:
        return {"needs_review": sorted(set(want) | set(c.get("needs_review") or [])), "a112_note": "picture file could not be read"}
    q, parts = quality(im)
    if "quality" in want:
        s["quality"], s["quality_parts"] = q, parts
    k = C.classify([im])[0]
    if "materials" in want:
        if k["materials"]:
            s["materials"] = k["materials"]
        else:
            review.append("materials")
    if "colours" in want:
        s["colours"] = [x["name"] for x in Q.palette(im)[:3]]
    if "level" in want:
        lv = level_from_meta(c)
        s["level"] = lv if lv else None
        if not lv:
            review.append("level")
    if "style" in want:
        st = k["styles"][0]
        if st["p"] >= STYLE_MIN:
            s["style"], s["style_p"] = st["id"], st["p"]
        else:
            review.append("style")
    if "camera_angle" in want:
        if k["angle_p"] >= ANGLE_MIN:
            s["camera_angle"], s["camera_angle_p"] = k["angle"], k["angle_p"]
        else:
            review.append("camera_angle")
    if "india_fit" in want:
        s["india_fit"] = k["indian_fit"]
    s["needs_review"] = sorted(set(review) | set(c.get("needs_review") or []))
    s["a112"] = {"by": "local models (OpenCLIP) + pixel metrics", "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "filled": sorted(k for k in s if k in FIELDS)}
    return s


def main(dry):
    cards = [c for c in db.fit_cards.find({}, {"_id": 0}) if any(empty(c.get(f)) for f in FIELDS)]
    t0, n, out = time.time(), {"cards": len(cards), "filled": 0, "flagged": 0, "unreadable": 0}, []
    with ThreadPoolExecutor(12) as ex:
        ims = ex.map(load, cards)
        for c, im in zip(cards, ims):
            s = fill(c, im)
            n["unreadable"] += im is None
            n["flagged"] += bool(s.get("needs_review"))
            n["filled"] += bool(s.get("a112"))
            out.append({"id": c["id"], **{k: v for k, v in s.items() if k != "quality_parts"}})
            if not dry:
                db.fit_cards.update_one({"id": c["id"]}, {"$set": s})
    json.dump(out, open("/app/memory/product/asset1/a112_fill_log.json", "w"), indent=0, default=str)
    print(json.dumps({**n, "seconds": round(time.time() - t0, 1), "dry": dry}))


if __name__ == "__main__":
    main("--dry" in sys.argv)
