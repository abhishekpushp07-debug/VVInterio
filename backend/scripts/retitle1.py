"""M5.7h: retitle the "Goan Coastal Porch" boards that are not porch / balcony rooms. No AI.
python scripts/retitle1.py render → rename (name_was kept) + "-n1" re-render held; diff → pixel diff outside the title box; apply → swap only identical-outside ones."""
import asyncio
import io
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
from PIL import Image, ImageChops  # noqa: E402

import posters as P  # noqa: E402
import posters_render as R  # noqa: E402
import posters_templates as PT  # noqa: E402
from core import db, now_iso  # noqa: E402

OUT = "/app/memory/product/mbr5/retitle_m57h.json"
OLD = "Goan Coastal Porch"
ROOM = {"Living room": "Living", "Master bedroom": "Bedroom", "Dining": "Dining", "Kitchen": "Kitchen", "Study": "Study", "Foyer": "Foyer"}
SUF = "-n1"


async def targets():
    out = []
    async for b in db.boards.find({"mb23": True, "mb23_status": "approved", "$or": [{"name": OLD}, {"name_was": OLD, "retitle_m57h": {"$exists": True}}]}, {"_id": 0}).sort("code", 1):
        if b.get("hero_room") in ROOM:
            out.append(b)
    return out


def title_box(b, template, title):
    c = PT.Ctx("spec", {**P.board_data(b, P.poster_of(b)), "title": title}, {})
    PT.FN[template](c)
    t = [x for x in c.texts if " ".join(x["text"].replace("<br>", " ").split()).lower() == c.e(title).lower()]
    x0, y0 = min(x["x"] for x in t), min(x["y"] for x in t)
    x1, y1 = max(x["x"] + x["w"] for x in t), max(x["y"] + x["h"] for x in t)
    pad = 16
    return [max(0, (x0 * P.DPR - pad) // 16 * 16), max(0, (y0 * P.DPR - pad) // 16 * 16), -(-(x1 * P.DPR + pad) // 16) * 16, -(-(y1 * P.DPR + pad) // 16) * 16]


async def render():
    from playwright.async_api import async_playwright
    rows = []
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(executable_path=P.chrome_path(), args=R.ARGS)
        for b in await targets():
            old = b["mb23_credit_render"]
            new_name = f"Goan Coastal {ROOM[b['hero_room']]}"
            if b["name"] == OLD:
                await db.boards.update_one({"code": b["code"], "name": OLD}, {"$set": {"name": new_name, "name_was": OLD, "retitle_m57h": now_iso()}})
            r = await db.poster_renders.find_one({"id": old}, {"_id": 0, "template": 1})
            if not await db.poster_renders.find_one({"id": old + SUF}, {"_id": 1}):
                with tempfile.TemporaryDirectory() as tmp:
                    res = await R.render_one(browser, {"board_code": b["code"], "template": r["template"], "rid_suffix": old.split(f"-{r['template']}", 1)[1] + SUF, "hold": "retitle1"}, tmp)
                assert res.get("render_id") == old + SUF, (b["code"], res)
            rows.append({"code": b["code"], "room": b["hero_room"], "name": new_name, "name_was": OLD, "old": old, "new": old + SUF, "template": r["template"]})
        await browser.close()
    json.dump({"rows": rows, "at": now_iso()}, open(OUT, "w"), indent=1)
    print(json.dumps([(r["code"], r["name"], r["new"]) for r in rows]))


def img(asset_id):
    return Image.open(io.BytesIO(R.fetch_original(asset_id))).convert("RGB")


async def diff():
    d = json.load(open(OUT))
    for row in d["rows"]:
        b = await db.boards.find_one({"code": row["code"]}, {"_id": 0})
        old, new = await db.poster_renders.find_one({"id": row["old"]}), await db.poster_renders.find_one({"id": row["new"]})
        a, n = img(old["asset_id"]), img(new["asset_id"])
        m = title_box(b, row["template"], row["name"])
        m2 = title_box(b, row["template"], OLD)
        m = [min(m[0], m2[0]), min(m[1], m2[1]), max(m[2], m2[2]), max(m[3], m2[3])]
        x = ImageChops.difference(a, n)
        row["title_changed"] = x.crop(m).getbbox() is not None
        x.paste(Image.new("RGB", (m[2] - m[0], m[3] - m[1])), m[:2])
        row.update({"mask": m, "outside_bbox": x.getbbox(), "ok": a.size == n.size and x.getbbox() is None and row["title_changed"]})
        n.crop((max(0, m[0] - 40), max(0, m[1] - 40), min(n.size[0], m[2] + 40), min(n.size[1], m[3] + 40))).save(f"/app/.vv_local/rv5/title_{row['code']}.jpg", quality=88)
    d["ok"] = sum(r["ok"] for r in d["rows"])
    json.dump(d, open(OUT, "w"), indent=1)
    print(json.dumps([(r["code"], r["ok"], r["mask"], r["outside_bbox"]) for r in d["rows"]]))


async def apply():
    n = 0
    for r in json.load(open(OUT))["rows"]:
        new = await db.poster_renders.find_one({"id": r["new"], "held_for": "retitle1"}, {"_id": 0, "content_hash": 1})
        if not (new and r["ok"]):
            continue
        await db.poster_renders.update_one({"id": r["new"]}, {"$set": {"content_hash": new["content_hash"][len("hold:"):], "outdated": False, "retitle1_of": r["old"]}, "$unset": {"held_for": 1}})
        await db.poster_renders.update_one({"id": r["old"]}, {"$set": {"outdated": True, "outdated_at": now_iso(), "retitle1_replaced_by": r["new"]}})
        await db.boards.update_one({"code": r["code"], "mb23_credit_render": r["old"]}, {"$set": {"mb23_credit_render": r["new"], "retitle1_at": now_iso()}})
        n += 1
    print(json.dumps({"swapped": n}))


if __name__ == "__main__":
    asyncio.run({"render": render, "diff": diff, "apply": apply}[sys.argv[1]]())
