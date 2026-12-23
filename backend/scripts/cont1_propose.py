"""CONT1: AI first pass with the CEO's rules on Beds sheets 7–14 and the free Home Jewels sheets 1–8 → ONE sheet per set of PROPOSED hides only (not applied)."""
import asyncio
import json
import os
import sys

sys.path.insert(0, "/app/backend")
from dotenv import load_dotenv  # noqa: E402

load_dotenv("/app/backend/.env")
import cont1_ai  # noqa: E402
import hj5  # noqa: E402
from core import db  # noqa: E402
from starlette.concurrency import run_in_threadpool  # noqa: E402
from storage import get_object  # noqa: E402

OUT = "/app/memory/product/cont1"
RULES = {"beds": "HIDE if any: a bare headboard-only corner render; an empty slab or platform with no styling; a cheap metal, farmhouse or kids-cartoon bed; a hotel or stock photo; "
                 "a messy close-up; a black-border crop; text or watermark; blurry. KEEP premium, styled beds for an upper-middle-class Indian home.",
         "home_jewels_free": "HIDE if any: cheap plastic or craft-fair look; cluttered shot; tiny subject; text or watermark; blurry; a black-border crop; a hotel or stock look. "
                             "KEEP premium decor pieces that are the clear hero of the picture."}
SEM = asyncio.Semaphore(6)
BAD = ["bare_headboard_corner", "empty_slab", "cheap_metal_farmhouse_or_kids", "cheap_plastic_or_craft", "hotel_or_stock_photo", "messy_closeup", "cluttered", "tiny_subject",
       "black_border", "text_or_watermark", "blurry"]
FLAGS = {"beds": 'Judge this bed picture for a premium Indian home presentation. JSON only: {"bare_headboard_corner": bool (only a headboard in an empty corner render), '
                 '"empty_slab": bool (bare platform/slab, no bedding styling), "cheap_metal_farmhouse_or_kids": bool, "hotel_or_stock_photo": bool, "messy_closeup": bool, '
                 '"black_border": bool, "text_or_watermark": bool, "blurry": bool, "premium": 1-10 (10 = magazine-quality premium bed)}. Be fair: a clean styled bed is fine.',
         "home_jewels_free": 'Judge this home-decor picture for a premium Indian home presentation. JSON only: {"cheap_plastic_or_craft": bool, "cluttered": bool, '
                             '"tiny_subject": bool (the decor piece fills under 15% of the frame), "text_or_watermark": bool, "blurry": bool, "black_border": bool, '
                             '"premium": 1-10 (10 = magazine-quality decor piece)}. Be fair: a clean, nice decor photo is fine.'}


def rule_key(rule):
    return next(k for k, v in RULES.items() if v == rule)


async def one(t, rule):
    async with SEM:
        a = await db.assets.find_one({"id": t["asset_id"]}, {"_id": 0, "variants": 1})
        v = (a or {}).get("variants") or {}
        data, _ = await run_in_threadpool(get_object, (v.get("card") or v.get("w480") or v.get("large"))["path"])
        try:
            j = await cont1_ai.look(data, FLAGS[rule_key(rule)])
            bad = [k for k in BAD if j.get(k) is True and not (k == "hotel_or_stock_photo" and (j.get("premium") or 0) >= 7)]  # renders often read as "stock": only weak ones count
            j = {**j, "hide": bool(bad) or (j.get("premium") or 10) <= 4, "why": (bad[0].replace("_", " ") if bad else f"premium {j.get('premium')}")}
        except Exception as e:
            j = {"hide": False, "why": f"error {str(e)[:40]}"}
        return t, data, j


async def run(name, sheets):
    tiles = [{**t, "from": s} for s in sheets for t in json.load(open(f"{OUT}/{s}.json"))]
    res = await asyncio.gather(*[one(t, RULES[name]) for t in tiles])
    prop = [(t, d, j) for t, d, j in res if j.get("hide")]
    import glob
    for f in glob.glob(f"{OUT}/proposed_hides_{name}_*"):
        os.remove(f)
    for k in range(0, max(len(prop), 1), 48):
        part = prop[k:k + 48]
        nm = f"proposed_hides_{name}_{k // 48 + 1}"
        hj5.sheet([(n, d, f"{t['from'][6:].replace(name + '_', '#')}-{t['tile']} {j.get('why', '')[:16]}") for n, (t, d, j) in enumerate(part, 1)], f"{OUT}/{nm}.png")
        json.dump([{"tile": n, "sheet": t["from"], "sheet_tile": t["tile"], "key": t["key"], "title": t["title"], "q": t["q"], "why": j.get("why"), "flags": {k: v for k, v in j.items() if k not in ("hide", "why")}} for n, (t, d, j) in enumerate(part, 1)],
                  open(f"{OUT}/{nm}.json", "w"), indent=1)
    print(name, "screened", len(tiles), "proposed", len(prop), "spent", await cont1_ai.spent(), flush=True)


async def main():
    for n in sys.argv[1:] or ["beds", "home_jewels_free"]:
        await run(n, [f"sheet_beds_{i}" for i in range(7, 15)] if n == "beds" else [f"sheet_home_jewels_free_{i}" for i in range(1, 9)])


asyncio.run(main())
