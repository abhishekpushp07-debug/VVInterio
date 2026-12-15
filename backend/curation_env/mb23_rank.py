"""MB23 hero ranking — preview curation venv only (local CLIP, zero paid AI). Scores each board's on-palette pool against the board's style,
room focus and a few "never a hero" looks; writes /tmp/mb23_scores.json for scripts/mb23_boards.py rehero."""
import json
import os
import sys

import numpy as np
from pymongo import MongoClient

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
for ln in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".env")):
    if "=" in ln and not ln.startswith("#"):
        k, v = ln.strip().split("=", 1)
        os.environ.setdefault(k, v.strip('"'))
import pictures_clip as C  # noqa: E402

NEG = ["a garish brightly coloured room with clashing colours", "a dark dim gloomy underexposed photo", "a cluttered messy room",
       "a photo of a different room type", "a cartoon or illustration", "a photo of a building exterior at night"]


def main():
    db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    boards = list(db.boards.find({"mb23": True}, {"_id": 0, "code": 1, "style": 1, "hero_room": 1, "mood_words": 1, "materials": 1, "poster_pool": 1}))
    cands = json.load(open("/tmp/mb23_cands.json")) if os.path.exists("/tmp/mb23_cands.json") else {}
    for b in boards:
        b["poster_pool"] = cands.get(b["code"], b["poster_pool"])
    ids = list({p for b in boards for p in b["poster_pool"]})
    E = {p["id"]: np.frombuffer(p["emb"], dtype=np.float16).astype(np.float32) for p in db.pictures.find({"id": {"$in": ids}, "emb": {"$exists": True}}, {"id": 1, "emb": 1})}
    neg = C._text(NEG)
    out = {}
    for b in boards:
        t = C._text([f"a photo of a {b['hero_room'].lower()} interior in {b['style']} style, {', '.join(b['mood_words'][:3])}, {(b.get('materials') or [''])[0]}",
                     f"a photo of a {b['hero_room'].lower()}"])
        sc = {}
        for pid in b["poster_pool"]:
            if pid in E:
                e = E[pid] / np.linalg.norm(E[pid])
                s, r = float(e @ t[0]), float(e @ t[1])
                sc[pid] = round(s + 0.5 * r - 0.5 * float(max(e @ n for n in neg)), 4)
        out[b["code"]] = sc
    json.dump(out, open("/tmp/mb23_scores.json", "w"))
    print("scored", len(out), "pictures", len(E))


if __name__ == "__main__":
    main()
