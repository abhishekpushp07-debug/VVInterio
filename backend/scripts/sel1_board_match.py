"""SEL1: board items (furniture + lighting, what the room plan uses) → pictures. Read only. Prints the match rate and renders a contact
sheet of 50 matches (seed 1): board item name | matched picture + title + where from. Usage: python scripts/sel1_board_match.py [out.png]"""
import asyncio
import collections
import io
import json
import random
import sys

sys.path.insert(0, "/app/backend")
import roomplan  # noqa: E402
from core import db  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else "/app/memory/product/sel1/match_sheet.png"


async def thumb(aid):
    from storage import get_object
    a = await db.assets.find_one({"id": aid}, {"_id": 0, "variants": 1})
    v = (a or {}).get("variants") or {}
    p = (v.get("card") or v.get("large") or v.get("original") or {}).get("path")
    if not p:
        return None
    im = Image.open(io.BytesIO(get_object(p)[0])).convert("RGB")
    im.thumbnail((150, 150))
    return im


async def main():
    lib = await roomplan.library()
    n, got, how, src, rows = 0, [], collections.Counter(), collections.Counter(), []
    async for b in db.boards.find({"test_only": {"$ne": True}}, {"_id": 0, "code": 1, "furniture": 1, "lighting": 1}):
        for t in (b.get("furniture") or []) + (b.get("lighting") or []):
            n += 1
            m = roomplan.match(t, lib)
            if m:
                got.append((b["code"], t, m))
                how[m["how"].split()[0]] += 1
                src[m["from"]] += 1
    print(json.dumps({"board_items": n, "matched": len(got), "rate": round(len(got) / max(n, 1), 3), "by_rule": how, "by_source": src}, indent=1))
    sample = random.Random(1).sample(got, min(50, len(got)))
    f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 15)
    fb = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 16)
    W, H, cols = 900, 170, 2
    sheet = Image.new("RGB", (W * cols, H * ((len(sample) + cols - 1) // cols)), "white")
    d = ImageDraw.Draw(sheet)
    for k, (code, t, m) in enumerate(sample):
        x, y = (k % cols) * W, (k // cols) * H
        d.rectangle([x, y, x + W - 1, y + H - 1], outline=(220, 214, 204))
        d.text((x + 12, y + 14), f"{k + 1:02d}  board {code}", font=f, fill=(120, 110, 100))
        d.text((x + 12, y + 44), t[:38], font=fb, fill=(20, 20, 20))
        im = await thumb(m["asset_id"])
        if im:
            sheet.paste(im, (x + 380, y + 10))
        d.text((x + 545, y + 40), m["title"][:30], font=fb, fill=(20, 20, 20))
        d.text((x + 545, y + 70), m["title"][30:60], font=f, fill=(20, 20, 20))
        d.text((x + 545, y + 100), f"{m['from']} · {m['how']}", font=f, fill=(120, 110, 100))
        rows.append({"n": k + 1, "board": code, "item": t, "match": m["title"], "from": m["from"], "how": m["how"], "key": m["key"]})
    sheet.save(OUT)
    json.dump(rows, open(OUT.replace(".png", ".json"), "w"), indent=1)
    print("sheet", OUT, len(sample))


asyncio.run(main())
