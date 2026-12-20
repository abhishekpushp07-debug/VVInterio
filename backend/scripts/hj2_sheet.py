"""HJ2 contact sheets. Usage:
  python scripts/hj2_sheet.py --seed 1 [--n 50] [--out path]      random sheet of ready (+approved with --live) items
  python scripts/hj2_sheet.py --category vases [--out path]       every ready item of one category
Prints the tile → item id map (also saved next to the PNG as .json)."""
import asyncio
import io
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

import media  # noqa: E402
from core import db  # noqa: E402

OUT = "/app/memory/product/hj2"


def arg(k, d=None):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d


async def main():
    st = ["ready", "approved"] if "--live" in sys.argv else ["ready"]
    q = {"status": {"$in": st}, "uitest": {"$exists": False}}
    if arg("--category"):
        q["category"] = arg("--category")
    rows = await db.hj_items.find(q, {"_id": 0, "id": 1, "asset_id": 1, "category": 1, "jewel_title": 1}).sort("id", 1).to_list(5000)
    if arg("--seed"):
        rows = random.Random(int(arg("--seed"))).sample(rows, min(int(arg("--n", 50)), len(rows)))
    out = arg("--out", f"{OUT}/sheet_{arg('--category') or 'seed' + arg('--seed', '0')}.png")
    W, H, C = 320, 240, 10 if len(rows) > 30 else 6
    sheet = Image.new("RGB", (W * C, (H + 26) * ((len(rows) + C - 1) // C)), "white")
    d = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 15)
    except OSError:
        font = ImageFont.load_default()
    for n, i in enumerate(rows):
        data, _ = await media._serve(i["asset_id"], "card")
        im = Image.open(io.BytesIO(data)).convert("RGB")
        im.thumbnail((W - 6, H - 6))
        x, y = (n % C) * W, (n // C) * (H + 26)
        sheet.paste(im, (x + (W - im.width) // 2, y + (H - im.height) // 2))
        d.text((x + 4, y + H + 4), f"{n + 1}. {i['category']} {(i.get('jewel_title') or '')[:24]}", fill="black", font=font)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    sheet.save(out)
    m = {n + 1: i["id"] for n, i in enumerate(rows)}
    json.dump(m, open(out.replace(".png", ".json"), "w"))
    print(out, len(rows))


asyncio.run(main())
