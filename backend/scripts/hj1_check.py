"""HJ1 checks: duplicate pairs (pHash ≤ 6), legal fields, per-category counts, and a 50-picture contact sheet.
Usage: python scripts/hj1_check.py [--sheet /app/memory/product/hj1/contact_sheet.png] [--seed N]"""
import asyncio
import io
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
from PIL import Image, ImageDraw  # noqa: E402

import media  # noqa: E402
from core import db  # noqa: E402
from pdf1_filters import dist  # noqa: E402


async def main():
    ready = await db.hj_items.find({"status": {"$in": ["ready", "approved"]}}, {"_id": 0}).to_list(5000)
    pairs = [(a["id"], b["id"]) for n, a in enumerate(ready) for b in ready[n + 1:] if dist(a["phash"], b["phash"]) <= 6]
    legal = [i["id"] for i in ready if not (i.get("licence") and i.get("credit") and i.get("source_url"))]
    bad_src = [i["id"] for i in ready if i["source"] not in ("unsplash", "pixabay", "openverse", "wikimedia", "pexels")]
    per = {}
    for i in ready:
        per[i["category"]] = per.get(i["category"], 0) + 1
    print({"ready": len(ready), "dupe_pairs": len(pairs), "missing_legal": len(legal), "bad_source": len(bad_src), "min_per_category": min(per.values()) if per else 0, "per_category": per})
    if "--sheet" in sys.argv:
        out = sys.argv[sys.argv.index("--sheet") + 1]
        seed = int(sys.argv[sys.argv.index("--seed") + 1]) if "--seed" in sys.argv else 1
        pick = random.Random(seed).sample(ready, min(50, len(ready)))
        W, H, C = 300, 225, 10
        sheet = Image.new("RGB", (W * C, (H + 22) * ((len(pick) + C - 1) // C)), "white")
        d = ImageDraw.Draw(sheet)
        for n, i in enumerate(pick):
            data, _ = await media._serve(i["asset_id"], "card")
            im = Image.open(io.BytesIO(data)).convert("RGB")
            im.thumbnail((W - 6, H - 6))
            x, y = (n % C) * W, (n // C) * (H + 22)
            sheet.paste(im, (x + (W - im.width) // 2, y + (H - im.height) // 2))
            d.text((x + 4, y + H + 4), f"{n + 1}. {i['category']} · {i['source']}", fill="black")
        sheet.save(out)
        print("sheet", out, [(n + 1, i["id"], i["category"]) for n, i in enumerate(pick)])


asyncio.run(main())
