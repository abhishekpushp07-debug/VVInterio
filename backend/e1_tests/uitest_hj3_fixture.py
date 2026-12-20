"""HJ3 fixture: uitest HJ3 — 14 tiny local approved Home Jewels (+ 1 ready, 1 rejected that must never show), so Phase 22 works without the live
collection. No AI. Families: the uitest BOOK2 VV families (rerun uitest_book2_fixture first if they are missing).
Usage: python e1_tests/uitest_hj3_fixture.py   → prints ids JSON. Reset hearts/moments only: --reset"""
import asyncio
import io
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
from PIL import Image, ImageDraw  # noqa: E402
from starlette.concurrency import run_in_threadpool  # noqa: E402

import hj2  # noqa: E402
import media  # noqa: E402
from core import db, now_iso  # noqa: E402

PFX = "uhj3-"
JEWELS = [  # (category, rooms, style, material, placement, size, colour rgb, title)
    ("vases", ["Living room", "Study"], "Minimal", ["Ceramic"], "table", "small", (200, 120, 90), "Terracotta bud vase"),
    ("vases", ["Living room"], "Modern", ["Glass"], "table", "medium", (90, 150, 170), "Teal glass vase"),
    ("lamps", ["Living room", "Master bedroom"], "Modern", ["Brass"], "table", "medium", (190, 150, 70), "Brass table lamp"),
    ("lamps", ["Study"], "Minimal", ["Metal"], "table", "small", (60, 60, 62), "Charcoal desk lamp"),
    ("wall_art", ["Living room", "Dining"], "Modern", ["Paper"], "wall", "statement", (214, 170, 50), "Mustard abstract print"),
    ("wall_art", ["Study"], "Minimal", ["Paper"], "wall", "medium", (156, 172, 136), "Sage botanical print"),
    ("rugs", ["Living room"], "Royal", ["Wool"], "floor", "statement", (160, 72, 40), "Rust dhurrie rug"),
    ("rugs", ["Master bedroom"], "Minimal", ["Jute & fibre"], "floor", "statement", (194, 170, 130), "Sand jute rug"),
    ("planters", ["Living room", "Balconies"], "Minimal", ["Terracotta"], "floor", "medium", (60, 130, 70), "Green planter"),
    ("brass_urli", ["Living room", "Puja room"], "Royal", ["Brass"], "table", "medium", (190, 150, 70), "Brass urli with petals"),
    ("diyas", ["Puja room", "Living room"], "Royal", ["Brass"], "table", "small", (230, 130, 40), "Brass diya stand"),
    ("mirrors", ["Dining", "Living room"], "Modern", ["Rattan & cane"], "wall", "statement", (214, 196, 168), "Cane round mirror"),
    ("clocks", ["Dining", "Kitchen"], "Minimal", ["Wood"], "wall", "medium", (110, 74, 48), "Walnut wall clock"),
    ("baskets", ["Study", "Master bedroom"], "Minimal", ["Rattan & cane"], "floor", "medium", (194, 170, 130), "Seagrass basket"),
]


def tiny(rgb, n):
    im = Image.new("RGB", (160, 120), (240, 234, 220))
    d = ImageDraw.Draw(im)
    d.ellipse((40 + n % 3 * 5, 20, 120, 100), fill=rgb)
    buf = io.BytesIO()
    im.save(buf, "PNG")
    return buf.getvalue(), im


async def make():
    out = []
    rows = JEWELS + [("vases", ["Living room"], "Minimal", ["Ceramic"], "table", "small", (230, 186, 180), "READY not approved"),
                     ("vases", ["Living room"], "Minimal", ["Ceramic"], "table", "small", (200, 40, 40), "REJECTED never shown")]
    for n, (cat, rooms, style, mat, plc, size, rgb, title) in enumerate(rows):
        data, im = tiny(rgb, n)
        a = await run_in_threadpool(media.make_asset, "hj", f"uitest-hj3:{n}", data, "image/png", {"title": title})
        if not await db.assets.find_one({"id": a["id"]}, {"_id": 1}):
            await db.assets.insert_one(a)
        st = "approved" if n < len(JEWELS) else ("ready" if n == len(JEWELS) else "rejected")
        doc = {"id": f"{PFX}{n:02d}", "category": cat, "status": st, "source": "pixabay", "source_id": f"uitest-hj3-{n}", "source_url": "https://pixabay.com/", "title": f"uitest HJ3 {title}",
               "author": "uitest HJ3", "credit": {"name": "uitest HJ3", "source": "Pixabay"}, "licence": {"label": "Pixabay Content Licence"}, "asset_id": a["id"], "sha256": a["sha256"],
               "phash": f"{0xA5A5A5A5A5A5A5A5 ^ (n * 0x1111111111):016x}", "score": 20 - n, "status_by": "uitest HJ3",
               "tags": {"category": cat, "room": rooms, "style": style, "material": mat, "placement": plc, "size": size, "palette": hj2.palette(im)},
               "tag_conf": {k: 0.95 for k in hj2.AI_TAGS}, "check_tags": False, "jewel_title": title, "description": f"A {title.lower()} for a calm home.",
               "approved_by": "uitest HJ3" if st == "approved" else None, "created_at": now_iso(), "uitest": "HJ3"}
        await db.hj_items.replace_one({"id": doc["id"]}, doc, upsert=True)
        out.append(doc["id"])
    return out


async def families():
    out = {}
    for k, name in (("vv_a", "uitest BOOK2 VV A family"), ("vv_b", "uitest BOOK2 VV B family"), ("vv_c", "uitest BOOK2 VV C family"), ("older", "uitest BOOK2 Older family")):
        f = await db.projects.find_one({"name": name}, {"_id": 0, "id": 1, "flats": 1}, sort=[("created_at", -1)])
        if not f:
            continue
        s = await db.present_sessions.find_one({"family_id": f["id"], "ended_at": None}, {"_id": 0, "id": 1, "unit_id": 1}, sort=[("started_at", -1)])
        out[k] = {"family": f["id"], "session": (s or {}).get("id"), "unit": (s or {}).get("unit_id") or ((f.get("flats") or [{}])[0]).get("unit_id")}
    return out


async def reset(fams):
    for v in fams.values():
        await db.card1_selections.delete_many({"family_id": v["family"], "unit_id": v["unit"], "$or": [{"kind": "jewel"}, {"key": {"$regex": "^uhj3:"}}]})
        if v.get("session"):
            await db.present_sessions.update_one({"id": v["session"]}, {"$unset": {"completed_rooms": "", "moment": ""}})
    await db.settings.update_one({"id": "hj3"}, {"$set": {"chapter": True, "moment": True}}, upsert=True)


async def main():
    ids = [] if "--reset" in sys.argv else await make()
    fams = await families()
    await reset(fams)
    print(json.dumps({"jewels": ids, "approved": [i for i in ids if int(i[-2:]) < len(JEWELS)], "ready": f"{PFX}{len(JEWELS):02d}", "rejected": f"{PFX}{len(JEWELS) + 1:02d}", **fams}))


if __name__ == "__main__":
    asyncio.run(main())
