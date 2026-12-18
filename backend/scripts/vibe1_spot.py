"""VB2 poster spot check at full resolution (1400 px wide posters, never scaled down).
  python scripts/vibe1_spot.py auto              → measured checks on every approved poster (render, gates, room tags, credits, near-duplicates, balcony rows)
  python scripts/vibe1_spot.py heads ID ...      → title bands stacked to 1100 px per sheet (/tmp/vb2spot/heads_*.jpg)
  python scripts/vibe1_spot.py feet ID ...       → credit footers stacked to 1100 px per sheet
  python scripts/vibe1_spot.py singles [ID ...]  → every distinct full-width single-picture row (16:9) cut from the posters
  python scripts/vibe1_spot.py pages ID          → the whole poster in 1400×800 full-width crops
  python scripts/vibe1_spot.py pass ID ...       → V2.9: mark the whole current render checked (board becomes visible)
  python scripts/vibe1_spot.py reject '{"pid": "reason"}'  → spot-check reject (never picked again anywhere); then vibe1_review.py settle
  python scripts/vibe1_spot.py rows ROOM [ID ...] (V2.5: only these posters)
  python scripts/vibe1_spot.py rows ROOM         → every approved poster's ROOM row at poster size (e.g. Balcony)"""
import json
import os
import random
import sys
from itertools import combinations

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vibe1_review import D, R, V, fetch, now  # noqa: E402

TMP = "/tmp/vb2spot"
os.makedirs(TMP, exist_ok=True)
ROOM_CLASS = {"Living": "living", "Master bedroom": "bedroom", "Kids room": "kids", "Kitchen": "kitchen", "Dining": "dining",
              "Study": "study", "Pooja": "pooja", "Balcony": "balcony", "Bath": "bath", "Foyer": "foyer"}


def room_ok(room, rc):
    want = ROOM_CLASS.get(room)
    return not want or not rc or rc == want or rc.startswith(want + "_") or (want == "bedroom" and rc == "master_bedroom")


def approved():
    return list(D.vibe_boards.find({"status": "approved"}, {"_id": 0}).sort("id", 1))


def poster(vb):
    return fetch(vb["render"]["asset_id"])


def dhash(img):
    a = np.asarray(img.convert("L").resize((17, 16)), dtype=np.int16)
    return (a[:, 1:] > a[:, :-1]).flatten()


def sample():
    b = approved()
    random.Random(28).shuffle(b)
    royal = [x for x in b if x["level"] == "royal"]
    rest = [x for x in b if x["level"] != "royal"]
    return sorted([x["id"] for x in (royal + rest)[:60]])


def auto():
    out = []
    for vb in approved():
        pics = [(r["room"], p) for r in vb["rows"] for p in r["pictures"]]
        f = []
        if not (vb.get("render") or {}).get("asset_id"):
            f.append("no render")
        f += [f"gate {k}" for k, v in (vb.get("gates") or {}).items() if not v]
        f += [f"no credit {p['picture_id']}" for _, p in pics if not R.credit_line(p).strip()]
        f += [f"{room} row holds a {p.get('room_class')} picture {p['picture_id']}" for room, p in pics
              if not room_ok(room, p.get("room_class"))]
        hs = {p["picture_id"]: dhash(fetch(p["asset_id"])) for _, p in pics}
        f += [f"near-duplicate {a}/{b} ({int((hs[a] != hs[b]).sum())})" for a, b in combinations(hs, 2) if (hs[a] != hs[b]).sum() <= 10]
        out.append({"id": vb["id"], "level": vb["level"], "title": vb["title"], "rooms": [r["room"] for r in vb["rows"]],
                    "balcony": [p["picture_id"] for r in vb["rows"] if r["room"] == "Balcony" for p in r["pictures"]], "flags": f})
    json.dump(out, open(f"{TMP}/auto.json", "w"), indent=1)
    print(json.dumps({"approved": len(out), "flagged": [o for o in out if o["flags"]], "with_balcony": [o["id"] for o in out if o["balcony"]],
                      "sample60": sample()}))


def stack(parts, name):
    h = sum(p.height for p in parts) + 12 * (len(parts) - 1)
    s = Image.new("RGB", (max(p.width for p in parts), h), (40, 40, 40))
    y = 0
    for p in parts:
        s.paste(p, (0, y))
        y += p.height + 12
    s.save(f"{TMP}/{name}.jpg", quality=88)


def marks(vb):
    """(end of the title block, start of the credits rule) measured from the renderer's own layout."""
    _, ops, _, _ = R.plan(vb, R.ImageDraw.Draw(Image.new("RGB", (10, 10))))
    labels = [r["room"].upper() for r in vb["rows"]]
    first = next(op[1][1] for op in ops if op[0] == "text" and op[2] in labels)
    rule = [op[1][1] for op in ops if op[0] == "line" and op[1][1] == op[1][3]][-1]
    return first - 8, rule - 12


def bands(ids, top, limit, name):
    parts, k = [], 0
    for i in ids:
        vb = D.vibe_boards.find_one({"id": i})
        im, (t, c) = poster(vb), marks(vb)
        part = im.crop((0, 0, im.width, t)) if top else im.crop((0, c, im.width, im.height))
        if parts and sum(p.height + 12 for p in parts) + part.height > limit:
            stack(parts, f"{name}_{k:02d}")
            parts, k = [], k + 1
        parts.append(part)
    stack(parts, f"{name}_{k:02d}")
    print(sorted(f for f in os.listdir(TMP) if f.startswith(name)))


def singles(ids, skip=()):
    """Each distinct full-width picture (16:9 single rows and 3:2 source heroes, larger than the review tiles), cut from the poster itself."""
    seen, skip = {}, set(skip)
    for i in ids:
        vb = D.vibe_boards.find_one({"id": i})
        _, ops, _, _ = R.plan(vb, R.ImageDraw.Draw(Image.new("RGB", (10, 10))))
        im = poster(vb)
        for op in ops:
            if op[0] == "pic" and op[1][2] > 700 and op[2]["picture_id"] not in seen and (op[2]["picture_id"], op[1][3]) not in skip:
                x, y, w, h = op[1]
                seen[op[2]["picture_id"]] = (i, h)
                im.crop((0, y - 44, im.width, y + h + 4)).save(f"{TMP}/one_{len(seen):02d}_{i}_{op[2]['picture_id']}.jpg", quality=90)
    old = json.load(open(f"{TMP}/seen.json")) if os.path.exists(f"{TMP}/seen.json") else []
    json.dump(old + [[k, v[1]] for k, v in seen.items()], open(f"{TMP}/seen.json", "w"))
    print(len(seen))


def pages(i):
    im = poster(D.vibe_boards.find_one({"id": i}))
    for k, y in enumerate(range(0, im.height, 800)):
        im.crop((0, y, im.width, min(y + 800, im.height))).save(f"{TMP}/{i}_{k}.jpg", quality=90)
    print(im.size, (im.height + 799) // 800)


def rows(room, only=None):
    for vb in approved():
        if only and vb["id"] not in only:
            continue
        if not any(r["room"] == room for r in vb["rows"]):
            continue
        H, ops, _, _ = R.plan(vb, R.ImageDraw.Draw(Image.new("RGB", (10, 10))))
        y0 = y1 = None
        cur = None
        for op in ops:
            if op[0] == "text" and op[2] in [r["room"].upper() for r in vb["rows"]]:
                cur = op[2]
            if op[0] == "pic" and cur == room.upper():
                y0 = op[1][1] - 44 if y0 is None else y0
                y1 = op[1][1] + op[1][3]
        im = poster(vb)
        im.crop((0, y0, im.width, y1)).save(f"{TMP}/row_{room}_{vb['id']}.jpg", quality=90)
    print(sorted(f for f in os.listdir(TMP) if f.startswith(f"row_{room}")))


def tall(i):
    """BC1: fewer, taller native-resolution crops — side margins trimmed (88 px), each ≤ 1.15 MP so nothing is downscaled."""
    im = poster(D.vibe_boards.find_one({"id": i}))
    im = im.crop((80, 0, im.width - 80, im.height))
    step = int(1_150_000 / im.width)
    n = 0
    for y in range(0, im.height, step):
        im.crop((0, y, im.width, min(im.height, y + step))).convert("RGB").save(f"/tmp/vb2spot/T_{i}_{n}.jpg", quality=90)
        n += 1
    print(im.size, n)


def passed(ids):
    """V2.9: the whole current render was viewed at full resolution and passed — the board becomes visible."""
    for i in ids:
        vb = D.vibe_boards.find_one({"id": i, "status": "approved"}, {"_id": 0, "render": 1})
        aid = ((vb or {}).get("render") or {}).get("asset_id")
        if aid:
            D.vibe_boards.update_one({"id": i, "render.asset_id": aid}, {"$set": {"poster_checked_at": now(), "poster_checked_render": aid,
                                                                                  "poster_checked_by": "builder whole-poster check (full resolution)"}})
        print(i, "checked" if aid else "not approved/rendered")


def reject(why):
    for pid, reason in why.items():
        D.vibe_picture_reviews.update_one({"picture_id": pid}, {"$set": {"picture_id": pid, "decision": "rejected", "reason": reason, "round": "spot",
                                                                          "by": "builder poster spot check (full resolution)", "at": now()}}, upsert=True)
        D.vibe_rejects.update_one({"vibe_id": "*", "picture_id": pid}, {"$set": {"reason": reason, "round": "spot", "at": now()}}, upsert=True)
        V.note_row_reject(D, pid, now(), reason)  # BC1 two-strikes rule; BC1c source-flawed record
    print({"rejected": len(why)})


if __name__ == "__main__":
    c = sys.argv[1]
    if c == "tall":
        tall(sys.argv[2])
    elif c == "pass":
        passed(sys.argv[2:])
    elif c == "reject":
        reject(json.loads(sys.argv[2]))
    elif c == "auto":
        auto()
    elif c in ("heads", "feet"):
        bands(sys.argv[2:] or sample(), c == "heads", 1100, c)
    elif c == "singles":
        skip = {tuple(x) for x in json.load(open(f"{TMP}/seen.json"))} if os.path.exists(f"{TMP}/seen.json") else set()
        singles(sys.argv[2:] or sample(), skip)
    elif c == "pages":
        pages(sys.argv[2])
    elif c == "rows":
        rows(sys.argv[2], sys.argv[3:] or None)
