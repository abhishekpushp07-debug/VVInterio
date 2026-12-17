"""M5.7h: native-resolution quadrant crops of a board's newest render (no downscale) → /app/.vv_local/rv5/CODE_qN.jpg"""
import asyncio
import io
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
from PIL import Image  # noqa: E402

import posters_render as R  # noqa: E402
from core import db  # noqa: E402


async def main(codes):
    for c in codes:
        b = await db.boards.find_one({"code": c}, {"_id": 0, "poster": 1})
        r = await db.poster_renders.find_one({"board_code": c, "id": {"$regex": f"-v{b['poster']['version']}-"}}, {"_id": 0, "asset_id": 1, "id": 1, "used": 1}, sort=[("rendered_at", -1)])
        im = Image.open(io.BytesIO(R.fetch_original(r["asset_id"]))).convert("RGB")
        w, h = im.size
        for i, (x, y) in enumerate([(0, 0), (w // 2, 0), (0, h // 2), (w // 2, h // 2)]):
            im.crop((x, y, x + w // 2, y + h // 2)).save(f"/app/.vv_local/rv5/{c}_q{i + 1}.jpg", quality=88)
        print(c, r["id"], r["used"])


asyncio.run(main(sys.argv[1].split(",")))
