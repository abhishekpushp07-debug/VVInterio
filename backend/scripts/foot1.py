"""FOOT1 (P17): re-render the reviewed library posters whose footer still reads "MB-MB-xxx". Local Chromium render, no AI, no ledger line.
python scripts/foot1.py render [N]   → suffixed "-f1" candidates, held (outdated, hold: hash) so nothing a family sees changes yet
python scripts/foot1.py diff         → pixel diff old vs new outside the footer mask → memory/product/foot1/diff.json + eye-check sheets
python scripts/foot1.py apply        → identical-outside-the-footer candidates become the credited render; any other difference keeps the old render"""
import asyncio
import io
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
from PIL import Image, ImageChops, ImageDraw  # noqa: E402

import posters as P  # noqa: E402
import posters_render as R  # noqa: E402
from core import db, now_iso  # noqa: E402

OUT = "/app/memory/product/foot1"
SUF = "-f1"
PAD_CSS_LEFT, PAD = 48, 16  # the doubled "MB-" is ~24 css px wider (right-aligned); JPEG blocks are 16 px


async def todo():
    out = []
    async for b in db.boards.find({"mb23": True, "mb23_status": "approved", "mbr4": {"$exists": False}}, {"_id": 0, "code": 1, "mb23_credit_render": 1}).sort("code", 1):
        r = await db.poster_renders.find_one({"id": b["mb23_credit_render"]}, {"_id": 0, "id": 1, "template": 1, "mark_box": 1})
        if r and not r.get("mark_box") and not r["id"].endswith(SUF):
            out.append((b["code"], r))
    return out


async def render(n=None):
    from playwright.async_api import async_playwright
    rows = (await todo())[:n]
    done, failed = 0, []
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(executable_path=P.chrome_path(), args=R.ARGS)
        try:
            for code, r in rows:
                if await db.poster_renders.find_one({"id": r["id"] + SUF}, {"_id": 1}):
                    continue
                with tempfile.TemporaryDirectory() as tmp:
                    res = await R.render_one(browser, {"board_code": code, "template": r["template"], "rid_suffix": SUF, "hold": "foot1"}, tmp)
                if res.get("state") != "done" or res["render_id"] != r["id"] + SUF:
                    failed.append({"code": code, "res": {k: str(v)[:200] for k, v in res.items()}})
                else:
                    done += 1
                if done % 25 == 0:
                    print(json.dumps({"done": done, "failed": len(failed)}), flush=True)
        finally:
            await browser.close()
    json.dump({"rendered": done, "failed": failed, "at": now_iso()}, open(f"{OUT}/render.json", "w"), indent=1)
    print(json.dumps({"rendered": done, "failed": len(failed), "todo": len(rows)}))


def img(asset_id):
    return Image.open(io.BytesIO(R.fetch_original(asset_id))).convert("RGB")


def mask_of(box, size):
    x0, y0, x1, y1 = box
    x0, y0, x1, y1 = x0 - PAD_CSS_LEFT * P.DPR - PAD, y0 - PAD, x1 + PAD, y1 + PAD
    x0, y0 = max(0, x0 // 16 * 16), max(0, y0 // 16 * 16)
    x1, y1 = min(size[0], -(-x1 // 16) * 16), min(size[1], -(-y1 // 16) * 16)
    return x0, y0, x1, y1


async def diff():
    res, crops, thumbs = [], [], []
    async for new in db.poster_renders.find({"held_for": "foot1"}, {"_id": 0}).sort("board_code", 1):
        old = await db.poster_renders.find_one({"id": new["id"][:-len(SUF)]}, {"_id": 0})
        if not old:
            res.append({"code": new["board_code"], "new": new["id"], "old": None, "ok": False, "why": "poster version moved on since review"})
            continue
        a, b = await asyncio.to_thread(img, old["asset_id"]), await asyncio.to_thread(img, new["asset_id"])
        row = {"code": new["board_code"], "old": old["id"], "new": new["id"], "same_size": a.size == b.size, "mask": None}
        if a.size == b.size and new.get("mark_box"):
            m = mask_of(new["mark_box"], a.size)
            row["mask"] = m
            d = ImageChops.difference(a, b)
            inside = d.crop(m).getbbox()
            blank = Image.new("RGB", (m[2] - m[0], m[3] - m[1]))
            d.paste(blank, m[:2])
            row["outside_bbox"] = d.getbbox()
            row["outside_max"] = max(c[1] for c in d.getextrema())
            row["footer_changed"] = inside is not None
            row["ok"] = row["outside_bbox"] is None and row["footer_changed"]
            crops.append((row["code"], b.crop(m), a.crop(m)))
        else:
            row["ok"] = False
        thumbs.append((row["code"], b.resize((160, 200))))
        res.append(row)
    json.dump({"rows": res, "ok": sum(r["ok"] for r in res), "keep_old": [r["code"] for r in res if not r["ok"]], "at": now_iso()}, open(f"{OUT}/diff.json", "w"), indent=1)
    sheets(crops, thumbs)
    print(json.dumps({"checked": len(res), "ok": sum(r["ok"] for r in res), "keep_old": [r["code"] for r in res if not r["ok"]]}))


def sheets(crops, thumbs):
    for k in range(0, len(crops), 100):
        part = crops[k:k + 100]
        cw, ch = 300, 56
        sh = Image.new("RGB", (5 * cw, 20 * ch), "white")
        dr = ImageDraw.Draw(sh)
        for i, (code, new, _old) in enumerate(part):
            t = new.copy()
            t.thumbnail((cw - 6, ch - 14))
            x, y = (i % 5) * cw, (i // 5) * ch
            sh.paste(t, (x + 3, y + 12))
            dr.text((x + 3, y), code, fill="red")
        sh.save(f"{OUT}/footers_{k // 100 + 1}.jpg", quality=85)
    for k in range(0, len(thumbs), 100):
        part = thumbs[k:k + 100]
        sh = Image.new("RGB", (10 * 160, 10 * 214), "white")
        dr = ImageDraw.Draw(sh)
        for i, (code, t) in enumerate(part):
            x, y = (i % 10) * 160, (i // 10) * 214
            sh.paste(t, (x, y + 14))
            dr.text((x + 2, y + 1), code, fill="black")
        sh.save(f"{OUT}/renders_{k // 100 + 1}.jpg", quality=80)


async def apply():
    d = json.load(open(f"{OUT}/diff.json"))
    ok = kept = 0
    for r in d["rows"]:
        if r["ok"]:
            new = await db.poster_renders.find_one({"id": r["new"]}, {"_id": 0, "content_hash": 1})
            await db.poster_renders.update_one({"id": r["new"]}, {"$set": {"content_hash": new["content_hash"][len("hold:"):], "outdated": False, "foot1_of": r["old"]},
                                                                  "$unset": {"held_for": 1}})
            await db.poster_renders.update_one({"id": r["old"]}, {"$set": {"outdated": True, "outdated_at": now_iso(), "foot1_replaced_by": r["new"]}})
            await db.boards.update_one({"code": r["code"], "mb23_credit_render": r["old"]}, {"$set": {"mb23_credit_render": r["new"], "foot1_at": now_iso()}})
            ok += 1
        else:
            await db.poster_renders.update_one({"id": r["new"]}, {"$set": {"held_for": "foot1-rejected"}})
            kept += 1
    print(json.dumps({"swapped": ok, "kept_old": kept}))


if __name__ == "__main__":
    a = sys.argv[1]
    asyncio.run({"render": lambda: render(int(sys.argv[2]) if len(sys.argv) > 2 else None), "diff": diff, "apply": apply}[a]())
