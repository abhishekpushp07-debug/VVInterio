"""HJ2 Owner review sheets (evening release): every 'ready' + 'held' jewel (no fixtures), one sheet per category (≤30 tiles), each tile numbered,
large picture + title + status; the .json maps tile number → id / title / status. → /app/memory/product/hj2/review_<category>.png/.json"""
import asyncio
import io
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

import media  # noqa: E402
from core import db  # noqa: E402

OUT = "/app/memory/product/hj2"
W, H, C, LBL = 420, 340, 6, 46


def font(n, bold=True):
    try:
        return ImageFont.truetype(f"/usr/share/fonts/truetype/dejavu/DejaVuSans{'-Bold' if bold else ''}.ttf", n)
    except OSError:
        return ImageFont.load_default()


async def sheet(cat, rows, part):
    img = Image.new("RGB", (W * C, 60 + (H + LBL) * ((len(rows) + C - 1) // C)), "white")
    d = ImageDraw.Draw(img)
    d.text((16, 16), f"Home Jewels review · {cat} · {len(rows)} jewels{f' · part {part}' if part else ''} (ready + held)", fill="black", font=font(26))
    out = {}
    for n, i in enumerate(rows):
        x, y = (n % C) * W, 60 + (n // C) * (H + LBL)
        try:
            data, _ = await media._serve(i["asset_id"], "card")
            im = Image.open(io.BytesIO(data)).convert("RGB")
            im.thumbnail((W - 12, H - 12))
            img.paste(im, (x + (W - im.width) // 2, y + (H - im.height) // 2))
        except Exception:  # noqa: BLE001
            d.rectangle((x + 6, y + 6, x + W - 6, y + H - 6), outline="red", width=3)
            d.text((x + 20, y + H // 2), "picture missing", fill="red", font=font(18))
        d.rectangle((x + 4, y + 4, x + 54, y + 34), fill="black")
        d.text((x + 10, y + 8), str(n + 1), fill="white", font=font(20))
        if i["status"] != "ready":
            d.rectangle((x + W - 84, y + 4, x + W - 6, y + 34), fill="#B45309")
            d.text((x + W - 76, y + 8), i["status"].upper(), fill="white", font=font(16))
        d.text((x + 8, y + H + 2), f"{n + 1}. {(i.get('jewel_title') or i.get('title') or '')[:38]}", fill="black", font=font(15))
        d.text((x + 8, y + H + 22), i["id"], fill="#555555", font=font(13, False))
        out[n + 1] = {"id": i["id"], "title": i.get("jewel_title") or i.get("title"), "status": i["status"], "category": cat}
    name = f"review_{cat}{f'_{part}' if part else ''}"
    img.save(f"{OUT}/{name}.png", optimize=True)
    json.dump(out, open(f"{OUT}/{name}.json", "w"), indent=1)
    return name, len(rows)


async def main():
    q = {"status": {"$in": ["ready", "held"]}, "uitest": {"$exists": False}, "fixture": {"$exists": False}, "id": {"$not": {"$regex": "^(uitest|tscheck|hj-fx)"}}}
    rows = await db.hj_items.find(q, {"_id": 0, "id": 1, "asset_id": 1, "category": 1, "jewel_title": 1, "title": 1, "status": 1}).sort([("category", 1), ("status", -1), ("id", 1)]).to_list(5000)
    cats = {}
    for r in rows:
        cats.setdefault(r["category"], []).append(r)
    done = []
    for cat, rs in cats.items():
        parts = [rs[i:i + 30] for i in range(0, len(rs), 30)]
        for k, p in enumerate(parts):
            done.append(await sheet(cat, p, k + 1 if len(parts) > 1 else None))
    print(json.dumps({"sheets": done, "jewels": len(rows)}))


asyncio.run(main())
