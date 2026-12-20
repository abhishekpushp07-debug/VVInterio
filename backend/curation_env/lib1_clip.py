"""LIB1 passes 2–3 — preview curation venv only (local CLIP ViT-B/32 on CPU, zero paid AI; never in production or tests).
For each lib1_inventory row without `clip`: the free k-means palette, blur, pHash, then CLIP zero-shot kind / taxonomy category / room / style.
Small batches; each row is written as soon as it is done, so a restart resumes where it stopped. Pauses while /tmp/lib1_pause exists or the
HJ2 finisher is running. Run: /root/vv-curation-venv/bin/python curation_env/lib1_clip.py"""
import io
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from PIL import Image
from pymongo import MongoClient

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
for ln in open(os.path.join(HERE, "..", ".env")):
    if "=" in ln and not ln.startswith("#"):
        k, v = ln.strip().split("=", 1)
        os.environ.setdefault(k, v.strip('"'))
import pictures_clip as C  # noqa: E402
import pictures_quality as Q  # noqa: E402
import pictures_taxonomy as PT  # noqa: E402
import taxonomy as tx  # noqa: E402
from storage import get_object  # noqa: E402

BATCH, THREADS = 48, int(os.environ.get("LIB1_THREADS", "6"))
KIND = {"product": ["a product photo of a single piece of furniture on a plain background", "a catalogue photo of a lamp, rug or decor object",
                    "a cut-out product image on white"],
        "room_scene": ["a photo of a furnished room interior", "an interior design photo of a living room or bedroom"],
        "board": ["a mood board collage of several pictures and colour swatches", "a poster grid of interior photos"],
        "swatch": ["a close-up texture swatch of a material like wood, stone or fabric", "a flat material sample"],
        "plan": ["an architectural floor plan drawing", "a black and white technical drawing"],
        "other": ["a photo of a building exterior", "a document or text page", "a portrait of a person"]}
CATS = [k for k in tx.T if k != "other"]
def busy():
    """Paused by hand (/tmp/lib1_pause) or around the HJ2 finisher's deadline (15 min before → 90 min after), when it tags and renders."""
    if os.path.exists("/tmp/lib1_pause"):
        return True
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    import diskguard
    if diskguard.paused("LIB1 CLIP"):
        return True
    from datetime import datetime, timedelta, timezone
    out = subprocess.run(["pgrep", "-af", "hj2_finish.py"], capture_output=True, text=True).stdout.split()
    for w in out:
        try:
            d = datetime.fromisoformat(w)
        except ValueError:
            continue
        now = datetime.now(timezone.utc)
        if d - timedelta(minutes=15) <= now <= d + timedelta(minutes=90):
            return True
    return False


def fetch(r):
    try:
        im = Image.open(io.BytesIO(get_object(r["path"])[0]))
        im.thumbnail((448, 448))
        return r, im.convert("RGB")
    except Exception as e:  # noqa: BLE001
        return r, e


def main():
    import torch
    db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    C._model()
    torch.set_num_threads(THREADS)
    tk = C._group([v for v in KIND.values()])
    tc = C._group([[f"a photo of a {p}" for p in tx.T[k][2][:3]] or [f"a photo of a {tx.label(k).lower()}"] for k in CATS])
    tr = C._group([r[4] for r in PT.ROOM_CLASSES])
    ts = C._group([[s[4]] for s in PT.STYLES])
    tm = C._group([[f"made of {m}"] for m in PT.MATERIALS] + [["a photo"]])
    kinds, done, t0 = list(KIND), 0, time.time()
    pool = ThreadPoolExecutor(8)
    while True:
        while busy():
            time.sleep(60)
        rows = list(db.lib1_inventory.find({"clip": {"$exists": False}, "path": {"$nin": [None, ""]}, "clip_failed": {"$exists": False}},
                                           {"_id": 0, "id": 1, "path": 1}).sort("id", 1).limit(BATCH))
        if not rows:
            break
        got = list(pool.map(fetch, rows))
        ok = [(r, im) for r, im in got if isinstance(im, Image.Image)]
        for r, e in got:
            if not isinstance(e, Image.Image):
                db.lib1_inventory.update_one({"id": r["id"]}, {"$set": {"clip_failed": str(e)[:200]}})
        if not ok:
            continue
        E = C.embed([im for _, im in ok])
        for (r, im), e in zip(ok, E):
            try:
                pal = Q.palette(im) if im.width * im.height >= 64 else []
                blur, ph = round(float(Q.blur_score(im)), 1), Q.phash(im)
            except Exception as x:  # noqa: BLE001 — a degenerate picture: CLIP tags only
                pal, blur, ph = [], 0.0, None
                print("palette skipped", r["id"][:12], str(x)[:60], flush=True)
            pk = C._soft(100 * tk @ e)
            pc = C._soft(100 * tc @ e)
            pr = C._soft(100 * tr @ e)
            ps = C._soft(100 * ts @ e)
            pm = C._soft(100 * tm @ e)[:-1]
            top = [int(i) for i in np.argsort(-pr)[:2]]
            clip = {"kind": kinds[int(np.argmax(pk))], "kind_p": round(float(pk.max()), 3), "category": CATS[int(np.argmax(pc))], "category_p": round(float(pc.max()), 3),
                    "rooms": [PT.ROOM_CLASSES[i][1] for i in top if pr[i] > 0.2],
                    "style": PT.STYLE_IDS[int(np.argmax(ps))], "material": [PT.MATERIALS[i] for i in np.argsort(-pm)[:2] if pm[i] > 0.12],
                    "palette": pal, "blur": blur, "phash": ph, "emb": e.astype(np.float16).tobytes(),
                    "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
            db.lib1_inventory.update_one({"id": r["id"]}, {"$set": {"clip": clip}})
        done += len(ok)
        if done % (BATCH * 10) < BATCH:
            print(f"{done} done · {done / (time.time() - t0):.1f}/s", flush=True)
    print("lib1 clip pass complete", done, flush=True)


if __name__ == "__main__":
    main()
