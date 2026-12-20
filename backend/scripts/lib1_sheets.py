"""LIB1 review sheets (read only): 100 random filed images with their kind / category (seed 1) and 50 random vibe-board item pictures
(board item name | picture, how). Usage: python scripts/lib1_sheets.py → /app/memory/product/lib1/{filed_sheet,board_sheet}.png + .json"""
import io
import json
import random
import sys

sys.path.insert(0, "/app/backend")
from PIL import Image, ImageDraw, ImageFont  # noqa: E402
from pymongo import MongoClient  # noqa: E402

import taxonomy as tx  # noqa: E402
from storage import get_object  # noqa: E402

OUT = "/app/memory/product/lib1"
F = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 13)
FB = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 14)


def thumb(db, aid=None, path=None, side=170):
    if not path:
        a = db.assets.find_one({"id": aid}, {"_id": 0, "variants": 1}) or {}
        v = a.get("variants") or {}
        path = (v.get("card") or v.get("large") or v.get("original") or {}).get("path")
    try:
        im = Image.open(io.BytesIO(get_object(path)[0])).convert("RGB")
        im.thumbnail((side, side))
        return im
    except Exception:  # noqa: BLE001
        return None


def grid(cells, cols, w, h, name):
    sheet = Image.new("RGB", (cols * w, h * ((len(cells) + cols - 1) // cols)), "white")
    d = ImageDraw.Draw(sheet)
    for k, (im, lines) in enumerate(cells):
        x, y = (k % cols) * w, (k // cols) * h
        d.rectangle([x, y, x + w - 1, y + h - 1], outline=(220, 214, 204))
        if im:
            sheet.paste(im, (x + 8, y + 8))
        for i, (t, bold) in enumerate(lines):
            d.text((x + 8 if im is None or w < 400 else x + 190, (y + 186 + 17 * i) if w < 400 else (y + 14 + 22 * i)), t[:44], font=FB if bold else F, fill=(20, 20, 20) if bold else (110, 100, 90))
    sheet.save(f"{OUT}/{name}")


def main():
    import os
    db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    ids = [r["id"] for r in db.lib1_inventory.find({"owned": True, "filed": True}, {"_id": 0, "id": 1}).sort("id", 1)]
    pick = random.Random(1).sample(ids, 100)
    rows = {r["id"]: r for r in db.lib1_inventory.find({"id": {"$in": pick}}, {"_id": 0, "id": 1, "path": 1, "kind": 1, "category": 1, "method": 1, "conf": 1, "title": 1, "sources": 1})}
    cells, js = [], []
    for k, i in enumerate(pick):
        r = rows[i]
        what = tx.label(r["category"]) if r.get("kind") == "product" else (r.get("kind") or "").replace("_", " ")
        cells.append((thumb(db, path=r.get("path")), [(f"{k + 1:03d} {what}", True), (f"{r.get('method')} {r.get('conf')}", False), ((r.get("sources") or [""])[0], False)]))
        js.append({"n": k + 1, "id": i, "kind": r.get("kind"), "category": r.get("category"), "method": r.get("method"), "title": r.get("title")})
    grid(cells, 10, 190, 240, "filed_sheet.png")
    json.dump(js, open(f"{OUT}/filed_sheet.json", "w"), indent=1)
    bp = list(db.lib1_board_pictures.find({}, {"_id": 0}).sort([("board", 1), ("name", 1)]))
    pick = random.Random(1).sample(bp, min(50, len(bp)))
    grid([(thumb(db, aid=p["asset_id"]), [(p["name"], True), (f"board {p['board']} · {p['how']} {p['score']}", False), (tx.label(p.get("category")) if p.get("category") else "", False)]) for p in pick],
         2, 700, 190, "board_sheet.png")
    json.dump(pick, open(f"{OUT}/board_sheet.json", "w"), indent=1, default=str)
    print("sheets", len(cells), len(pick))


def crops():
    """50 random filed board crops (seed 1): crop | item name or category | board · how."""
    import os
    db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    cs = list(db.lib1_board_crops.find({"asset_id": {"$exists": True}, "how": {"$in": ["assigned", "clip category"]}}, {"_id": 0}).sort("id", 1))
    pick = random.Random(1).sample(cs, min(50, len(cs)))
    grid([(thumb(db, aid=c["asset_id"]), [(c.get("name") or tx.label(c["category"]), True), (f"{tx.label(c['category'])} · {c['how']} {c.get('score')}", False),
                                          (f"board {c['board']} · {c.get('board_name') or ''}", False)]) for c in pick], 2, 700, 190, "woa_crop_sheet.png")
    json.dump(pick, open(f"{OUT}/woa_crop_sheet.json", "w"), indent=1, default=str)
    print("crop sheet", len(pick), "of", len(cs))


def tags():
    """Seed 2: 100 random filed images (board crops have their own sheet) with kind, category, rooms, style, material, top-3 palette and tags."""
    import os
    db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    ids = [r["id"] for r in db.lib1_inventory.find({"owned": True, "filed": True, "sources": {"$ne": "Board crop"}}, {"_id": 0, "id": 1}).sort("id", 1)]
    pick = random.Random(2).sample(ids, 100)
    if "--same" in sys.argv:  # re-score the same 100 pictures after a fix
        pick = [r["id"] for r in json.load(open(f"{OUT}/tags_sheet.json"))]
    rows = {r["id"]: r for r in db.lib1_inventory.find({"id": {"$in": pick}}, {"_id": 0, "clip": 0, "meta": 0})}
    cells, js = [], []
    for k, i in enumerate(pick):
        r = rows[i]
        cat = tx.label(r["category"]) if r.get("category") else "-"
        pal = ", ".join(p["name"] for p in (r.get("palette") or [])[:3])
        state = "" if r.get("filed") else " · NEED A LOOK"
        lines = [(f"{k + 1:03d} {(r.get('kind') or '').replace('_', ' ')} · {cat}{state}", True), ("rooms " + (", ".join(r.get("rooms") or []) or "-"), False),
                 (f"style {r.get('style') or '-'}", False), ("material " + (", ".join(r.get("material") or []) or "-"), False), (f"palette {pal}", False),
                 ("tags " + (", ".join(r.get("tags") or [])[:60] or "-"), False), ((r.get("title") or "")[:44], False)]
        cells.append((thumb(db, path=r.get("path"), side=160), lines))
        js.append({"n": k + 1, "id": i, **{f: r.get(f) for f in ("kind", "category", "rooms", "style", "material", "tags", "title", "method", "conf", "filed", "disagree")}, "palette": pal})
    grid(cells, 4, 480, 176, "tags_sheet.png")
    json.dump(js, open(f"{OUT}/tags_sheet.json", "w"), indent=1)
    print("tags sheet", len(cells))


def boards3():
    bp = None
    import os
    db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    bp = list(db.lib1_board_pictures.find({}, {"_id": 0}).sort([("board", 1), ("name", 1)]))
    pick = random.Random(3).sample(bp, min(50, len(bp)))
    grid([(thumb(db, aid=p["asset_id"]), [(p["name"], True), (f"board {p['board']} · {p['how']} {p['score']}", False), (tx.label(p.get("category")) if p.get("category") else "", False)]) for p in pick],
         2, 700, 190, "board_sheet3.png")
    json.dump(pick, open(f"{OUT}/board_sheet3.json", "w"), indent=1, default=str)
    print("board sheet seed 3", len(pick))


def crop60():
    """Seed 4: 60 random stored crops: item name, category, source board, the room it would fill (taxonomy room-fit)."""
    import os
    db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    cs = list(db.lib1_board_crops.find({"asset_id": {"$exists": True}}, {"_id": 0}).sort("id", 1))
    pick = random.Random(4).sample(cs, min(60, len(cs)))
    cells = []
    for c in pick:
        cat = c.get("category")
        cells.append((thumb(db, aid=c["asset_id"]), [(c.get("name") or "(no item name)", True), (f"{tx.label(cat) if cat else 'Need a look'} · {c.get('how')} {c.get('score')}", False),
                                                     (f"board {c['board']} · {(c.get('board_name') or '')[:28]}", False), ("fills " + (", ".join(tx.rooms(cat)[:3]) if cat else "-"), False)]))
        c["fills"] = tx.rooms(cat) if cat else []
    grid(cells, 3, 640, 190, "crop_sheet.png")
    json.dump(pick, open(f"{OUT}/crop_sheet.json", "w"), indent=1, default=str)
    print("crop sheet", len(pick), "of", len(cs))


if __name__ == "__main__":
    {"--crops": crops, "--tags": tags, "--boards3": boards3, "--crop60": crop60}.get(next((a for a in sys.argv[1:]), ""), main)()
