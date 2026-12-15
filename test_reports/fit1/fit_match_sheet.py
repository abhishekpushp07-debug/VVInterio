"""FIT1-A match check (Q-750 / JRN-545): 50 random database fills across 3 flat types → contact sheet for hand-checking.
Usage: python fit_match_sheet.py [seed]"""
import asyncio
import io
import os
import random
import sys

sys.path.insert(0, "/app/backend")
sys.path.insert(0, "/app/test_reports/eng0")
from dotenv import load_dotenv  # noqa: E402

load_dotenv("/app/backend/.env")
import fit  # noqa: E402
from core import db  # noqa: E402
from eng0_sheets import grid  # noqa: E402
from PIL import Image  # noqa: E402
from storage import get_object  # noqa: E402


async def img_of(pid):
    p = await db.pictures.find_one({"id": pid}, {"_id": 0, "asset_id": 1, "display": 1})
    a = await db.assets.find_one({"id": p.get("asset_id")}, {"_id": 0, "variants": 1}) if p.get("asset_id") else None
    path = (((a or {}).get("variants") or {}).get("card") or {}).get("path")
    if path:
        return Image.open(io.BytesIO(get_object(path)[0])).convert("RGB")
    import urllib.request
    return Image.open(io.BytesIO(urllib.request.urlopen((p.get("display") or {}).get("card") or p["display"]["src"], timeout=20).read())).convert("RGB")


async def main(seed=7):
    big = [d["layout_id"] async for d in db.fit_layouts.aggregate([{"$match": {"layout_id": {"$ne": "34cc6ad467dd"}}}, {"$project": {"layout_id": 1, "n": {"$size": "$rooms"}}}, {"$sort": {"n": -1, "layout_id": 1}}, {"$limit": 12}])]
    random.seed(seed)
    pick3 = random.sample(big, 3) if seed < 100 else big + ["34cc6ad467dd"]
    rows = []
    stats = {}
    for lid in pick3:
        d = await fit.fit_of(lid)
        rooms = await fit.fit_rooms_view(d)
        n = sum(len(c["options"]) for r in rooms for c in r["categories"])
        f = [(r, c, o) for r in rooms for c in r["categories"] for o in c["options"] if o["source"] == "database"]
        stats[lid] = {"slots": n, "db_filled": len(f)}
        rows += [(lid, *x) for x in f]
    sample = random.sample(rows, min(50, len(rows)))
    items = []
    for k, (lid, r, c, o) in enumerate(sample):
        try:
            im = await img_of(o["picture"]["id"])
        except Exception as e:
            im = Image.new("RGB", (400, 300), "white")
            print("img fail", o["picture"]["id"], e)
        items.append((im, f"#{k + 1} {r['name']} · {c['category']} · {o['type']} · {o['level_label']}"))
    out = f"/app/test_reports/fit1/match_check_50{'' if seed == 7 else f'_s{seed}'}.jpg"
    os.makedirs("/app/test_reports/fit1", exist_ok=True)
    print(grid(items, out, cols=5, w=380, h=290, cap=70))
    print(stats, "sample", len(sample))
    with open(out.replace(".jpg", ".txt"), "w") as fh:
        for k, (lid, r, c, o) in enumerate(sample):
            fh.write(f"#{k + 1}\t{lid}\t{r['name']}\t{c['category']}\t{o['type']}\t{o['level_label']}\t{o['picture']['id']}\t{o.get('reason')}\n")


asyncio.run(main(int(sys.argv[1]) if len(sys.argv) > 1 else 7))
