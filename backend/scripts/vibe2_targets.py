"""VIBE2 V2.1 gap targets (REQ-1530): rank (level, room, palette family, material family) by boards unlocked. Read-only dry compose.
  python scripts/vibe2_targets.py   → /app/memory/product/vibe2/targets.json + targets.csv
A board is unlockable when its own source room passed and it needs 1–2 more rooms; a target scores 1 per board that needs one room and
0.5 per board that needs two. Luxe (royal) first, then score."""
import csv
import json
import math
import os
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
import vibe1_compose as V  # noqa: E402

OUT = "/app/memory/product/vibe2"
NAME = sys.argv[1] if len(sys.argv) > 1 else "targets"  # "targets_now" after the free harvest
MAT_ORDER = ["marble", "brass", "velvet", "fluted", "lacquer", "walnut", "teak", "oak", "rattan", "terrazzo", "stone", "concrete", "plaster", "leather", "linen", "jute",
             "tiles", "terracotta", "wallpaper", "mirror", "glass", "metal"]
ROOM_CLASS = {"Living": "living", "Master bedroom": "master_bedroom", "Kids room": "kids", "Kitchen": "kitchen_l", "Dining": "dining", "Study": "study", "Balcony": "balcony"}


def colour(h):
    L, a, b = V.lab(h)
    c, hue = math.hypot(a, b), math.degrees(math.atan2(b, a)) % 360
    if c < 12:
        return "white" if L > 85 else ("grey" if L > 35 else "charcoal")
    if L < 35:
        return "deep " + ("plum" if 280 <= hue or hue < 20 else "brown" if hue < 100 else "green" if hue < 200 else "navy")
    return "pink" if hue >= 330 or hue < 15 else "terracotta" if hue < 55 else "beige" if hue < 95 and c < 35 else "mustard" if hue < 95 \
        else "sage" if hue < 170 else "teal" if hue < 230 else "blue" if hue < 290 else "plum"


def pal_family(hexes):
    names = Counter(colour(h) for h in hexes if h)
    accent = [n for n, _ in names.most_common() if n not in ("white", "grey", "beige")]
    base = "light" if sum(V.lab(h)[0] for h in hexes) / max(len(hexes), 1) > 60 else "dark"
    return f"{base} {accent[0]}" if accent else f"{base} neutral"


def mat_family(b):
    f = V.board_fams(b)
    return next((m for m in MAT_ORDER if m in f), "plain")


def run():
    d = V.db()
    boards = {b["code"]: b for b in d.boards.find({"collection": "Board library", "mb23_status": "approved", "hidden": {"$ne": True}}, {"_id": 0})}
    blocked = {(x["vibe_id"], x["picture_id"]) for x in d.vibe_rejects.find({}, {"_id": 0, "vibe_id": 1, "picture_id": 1})}
    out = V.compose_all(d, blocked=blocked, frozen=V.frozen_approved(d, blocked))
    T, per_board = defaultdict(lambda: {"score": 0.0, "boards": [], "need1": 0, "need2": 0, "styles": Counter()}), []
    for v in out:
        if v["status"] == "composed":
            continue
        src_ok = any(r.get("source") for r in v["rows"])
        need = max(0, V.MIN_ROOMS - len(v["rows"]))
        b = boards[v["source_code"]]
        lvl, pf, mf = v["level"], pal_family([x["hex"] for x in v["palette"]]), mat_family(b)
        per_board.append({"board": v["source_code"], "level": lvl, "rows": len(v["rows"]), "need": need, "source_ok": src_ok, "missing": v["missing_rooms"]})
        if not src_ok or not 1 <= need <= 3:  # BC1c: AI-only rows — boards 3 rooms short count too (⅓ each)
            continue
        for room in v["missing_rooms"]:
            if room not in ROOM_CLASS:
                continue
            t = T[(lvl, room, pf, mf)]
            t["score"] += round(1 / need, 2)
            t["need1" if need == 1 else "need2"] += 1
            t["boards"].append(v["source_code"])
            t["styles"].update(v["styles"])
    rows = [{"level": k[0], "room": k[1], "palette_family": k[2], "material_family": k[3], "score": t["score"], "boards_need_1": t["need1"], "boards_need_2": t["need2"],
             "styles": [s for s, _ in t["styles"].most_common(3)], "boards": t["boards"]} for k, t in T.items()]
    rows.sort(key=lambda r: (r["level"] != "royal", -r["score"], r["room"]))
    for i, r in enumerate(rows, 1):
        r["rank"] = i
    os.makedirs(OUT, exist_ok=True)
    json.dump({"targets": rows, "boards": per_board}, open(f"{OUT}/{NAME}.json", "w"), indent=1)
    with open(f"{OUT}/{NAME}.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["rank", "level", "room", "palette_family", "material_family", "score", "boards_need_1", "boards_need_2", "styles", "boards"])
        w.writeheader()
        for r in rows:
            w.writerow({**r, "styles": " ".join(r["styles"]), "boards": " ".join(r["boards"])})
    nb = Counter((b["level"], b["need"] if b["source_ok"] else "no source") for b in per_board)
    print(json.dumps({"targets": len(rows), "needs_more_rooms": len(per_board), "by_level_need": {f"{k[0]} · {k[1]}": n for k, n in sorted(nb.items(), key=str)},
                      "top": [{k: r[k] for k in ("rank", "level", "room", "palette_family", "material_family", "score")} for r in rows[:15]]}, indent=0))


if __name__ == "__main__":
    run()
