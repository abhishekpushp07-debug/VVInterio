"""LIB1 AI pilot sheets (read only, no AI calls): photos (FREE answer | AI answer per field, with the reviewer's marks) and boards (board, the
products the AI read with category / room fit / crop box, and those crops). → /app/memory/product/lib1/ai_pilot_sheet.png, ai_pilot_boards.png, .json"""
import io
import json
import os
import sys

sys.path.insert(0, "/app/backend")
from PIL import Image, ImageDraw  # noqa: E402
from pymongo import MongoClient  # noqa: E402

import taxonomy as tx  # noqa: E402
from scripts.lib1_sheets import F, FB, OUT, thumb  # noqa: E402
from storage import get_object  # noqa: E402

FIELDS = ("kind", "category", "rooms", "style", "material", "tags")


def show(v):
    return ", ".join(v) if isinstance(v, list) else (tx.label(v) if v in tx.T else str(v or "-").replace("_", " "))


def main():
    db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    pick = json.load(open(f"{OUT}/ai_pilot_pick.json"))
    marks = json.load(open(f"{OUT}/ai_pilot_marks.json")) if os.path.exists(f"{OUT}/ai_pilot_marks.json") else {}
    W, H = 640, 200
    sheet = Image.new("RGB", (3 * W, H * 34), "white")
    d = ImageDraw.Draw(sheet)
    js = {"photos": [], "boards": []}
    for k, i in enumerate(pick["photos"]):
        r = db.lib1_inventory.find_one({"id": i}, {"_id": 0, "clip": 0, "meta": 0}) or {}
        a = (db.lib1_ai_photos.find_one({"id": i}, {"_id": 0}) or {}).get("ai") or {}
        x, y = (k % 3) * W, (k // 3) * H
        d.rectangle([x, y, x + W - 1, y + H - 1], outline=(220, 214, 204))
        im = thumb(db, path=r.get("path"), side=150)
        if im:
            sheet.paste(im, (x + 6, y + 6))
        d.text((x + 6, y + 162), f"{k + 1:03d} {(r.get('title') or '')[:22]}", font=FB, fill=(20, 20, 20))
        mk = marks.get(str(k + 1), {})
        row = {"n": k + 1, "id": i, "title": r.get("title"), "free": {f: r.get(f) for f in FIELDS}, "ai": {f: a.get(f) for f in FIELDS}, "ai_conf": a.get("conf"), "right": mk}
        for j, f in enumerate(FIELDS):
            fv, av = show(r.get(f)), show(a.get(f))
            same = fv.lower() == av.lower()
            m = mk.get(f) or ("=" if same else "")
            d.text((x + 165, y + 8 + 31 * j), f"{f[:4]} FREE {fv}"[:58], font=F, fill=(110, 100, 90))
            d.text((x + 165, y + 23 + 31 * j), f"     AI   {av}"[:52], font=F, fill=(20, 60, 140))
            d.text((x + W - 52, y + 15 + 31 * j), {"=": "same", "ai": "AI ✓", "free": "FREE ✓", "both": "both ok", "none": "both ✗"}.get(m, m), font=FB,
                   fill=(30, 130, 60) if m in ("=", "ai", "both") else (190, 120, 20) if m == "free" else (180, 40, 40))
        js["photos"].append(row)
    sheet.save(f"{OUT}/ai_pilot_sheet.png")
    W, H = 1920, 330
    bs = Image.new("RGB", (W, H * len(pick["boards"])), "white")
    d = ImageDraw.Draw(bs)
    for k, aid in enumerate(pick["boards"]):
        b = db.lib1_board_ai.find_one({"asset_id": aid}, {"_id": 0}) or {}
        y = k * H
        d.rectangle([0, y, W - 1, y + H - 1], outline=(220, 214, 204))
        a = db.assets.find_one({"id": aid}, {"_id": 0, "variants": 1}) or {}
        path = ((a.get("variants") or {}).get("large") or (a.get("variants") or {}).get("original") or {}).get("path")
        try:
            full = Image.open(io.BytesIO(get_object(path)[0])).convert("RGB")
        except Exception:  # noqa: BLE001
            full = None
        if full:
            t = full.copy()
            t.thumbnail((300, 300))
            bs.paste(t, (6, y + 6))
        prods = b.get("products") or []
        d.text((320, y + 6), f"B{k + 1:02d} board {b.get('board')} · {b.get('source')} · {len(prods)} products read · board list: {', '.join(b.get('board_items') or [])[:120]}", font=FB, fill=(20, 20, 20))
        for j, p in enumerate(prods[:14]):
            cx, cy = 320 + (j // 7) * 560, y + 30 + 20 * (j % 7)
            d.text((cx, cy), f"{j + 1}. {p['name'][:26]} · {tx.label(p['category']) if p.get('category') else '-'} · {', '.join(p['rooms'][:2])} · box {p['box']}"[:88], font=F, fill=(60, 55, 50))
        for j, p in enumerate(prods[:12]):
            if not full:
                break
            c = full.crop(tuple(int(v * full.width / (b.get("w") or full.width)) if n % 2 == 0 else int(v * full.height / (b.get("h") or full.height)) for n, v in enumerate(p["box"])))
            c.thumbnail((128, 128))
            bs.paste(c, (320 + j * 134, y + 180))
            d.text((320 + j * 134, y + 312), f"{j + 1}", font=F, fill=(110, 100, 90))
        js["boards"].append({"n": k + 1, "asset_id": aid, "board": b.get("board"), "source": b.get("source"), "board_items": b.get("board_items"), "products": prods})
    bs.save(f"{OUT}/ai_pilot_boards.png")
    json.dump(js, open(f"{OUT}/ai_pilot_sheet.json", "w"), indent=1, default=str)
    print("pilot sheets", len(js["photos"]), len(js["boards"]))


if __name__ == "__main__":
    main()
