"""M5.7b: measure the arch template's title against its first top swatch, for every approved arch board (no images needed, no screenshot, no AI).
python scripts/title1.py measure OUT_NAME → memory/product/mbr5/title_<OUT_NAME>.json: per board the fitted title's text box (range rect), the first swatch's left edge, overlap px, QA overflow.
python scripts/title1.py render|diff|apply [CODES] → FOOT1 method: "-t1" candidates held, pixel diff outside the title band, swap only identical-outside ones (chains from "-f1")."""
import asyncio
import json
import os
import sys
import io
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
import posters as P  # noqa: E402
import posters_render as R  # noqa: E402
import posters_templates as PT  # noqa: E402
from core import db, now_iso  # noqa: E402
from PIL import Image, ImageChops  # noqa: E402

MEASURE = """() => {
  const t = document.querySelector('.tx.serif.caps');
  const arches = [...document.querySelectorAll('.arch')].map(a => a.getBoundingClientRect()).filter(r => r.top < 200);
  if (!t || !arches.length) return null;
  const rg = document.createRange(); rg.selectNodeContents(t); const r = rg.getBoundingClientRect();
  const sw = Math.min(...arches.map(a => a.left));
  return {text_right: r.right, text_left: r.left, box_right: t.getBoundingClientRect().right, swatch_left: sw, font_px: parseFloat(getComputedStyle(t).fontSize), title: t.textContent};
}"""


async def main(name):
    from playwright.async_api import async_playwright
    rows = []
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(executable_path=P.chrome_path(), args=R.ARGS)
        page = await browser.new_page(viewport={"width": PT.W, "height": PT.HT})
        async for b in db.boards.find({"mb23": True, "mb23_status": "approved"}, {"_id": 0}).sort("code", 1):
            r = await db.poster_renders.find_one({"id": b.get("mb23_credit_render")}, {"_id": 0, "template": 1})
            if not r or r["template"] != "arch_grid":
                continue
            p = {**P.poster_of(b), "template": "arch_grid"}
            data = {**P.board_data(b, p), "credit_line": ""}
            with tempfile.TemporaryDirectory() as tmp:
                path = os.path.join(tmp, "t.html")
                open(path, "w", encoding="utf-8").write(PT.page("arch_grid", data, {}, f"file://{R.HERE}/fonts"))
                await page.goto(f"file://{path}", wait_until="load")
                await page.evaluate("document.fonts.ready")
                qa = await page.evaluate(PT.FIT_JS)
                m = await page.evaluate(MEASURE)
            if m:
                m.update({"code": b["code"], "qa_overlap": qa.get("overlap"), "overlap_px": round(m["text_right"] - m["swatch_left"], 1), "gap_px": round(m["swatch_left"] - m["text_right"], 1),
                          "title_overflow": bool(qa["overflow"]) and any(m["title"][:20] in o or o in m["title"] for o in qa["overflow"])})
                rows.append(m)
        await browser.close()
    bad = [x["code"] for x in rows if x["gap_px"] < 8]
    out = {"at": now_iso(), "arch_boards": len(rows), "overlap_or_touch_lt8px": bad, "overflow": [x["code"] for x in rows if x["title_overflow"]], "rows": rows}
    json.dump(out, open(f"/app/memory/product/mbr5/title_{name}.json", "w"), indent=1)
    print(json.dumps({k: v for k, v in out.items() if k != "rows"}))


OUT = "/app/memory/product/mbr5"
SUF = "-t1"
BAND = (32, 32, 576, 152)  # css px: title + subtitle band left of the swatch run; JPEG-block snapped below


async def todo(codes):
    out = []
    for code in codes:
        b = await db.boards.find_one({"code": code, "mb23_status": "approved"}, {"_id": 0, "mb23_credit_render": 1})
        r = b and await db.poster_renders.find_one({"id": b["mb23_credit_render"]}, {"_id": 0, "id": 1, "template": 1})
        if r and r["template"] == "arch_grid" and SUF not in r["id"]:
            out.append((code, r))
    return out


async def render(codes):
    from playwright.async_api import async_playwright
    done, failed = 0, []
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(executable_path=P.chrome_path(), args=R.ARGS)
        try:
            for code, r in await todo(codes):
                if await db.poster_renders.find_one({"id": r["id"] + SUF}, {"_id": 1}):
                    continue
                with tempfile.TemporaryDirectory() as tmp:
                    res = await R.render_one(browser, {"board_code": code, "template": "arch_grid", "rid_suffix": r["id"].split("-arch_grid", 1)[1] + SUF, "hold": "title1"}, tmp)
                if res.get("state") != "done" or res["render_id"] != r["id"] + SUF:
                    failed.append({"code": code, "res": {k: str(v)[:200] for k, v in res.items()}})
                else:
                    done += 1
        finally:
            await browser.close()
    json.dump({"rendered": done, "failed": failed, "at": now_iso()}, open(f"{OUT}/title_render.json", "w"), indent=1)
    print(json.dumps({"rendered": done, "failed": len(failed)}))


def img(asset_id):
    return Image.open(io.BytesIO(R.fetch_original(asset_id))).convert("RGB")


async def diff():
    m = tuple(v * P.DPR // 16 * 16 if i < 2 else -(-v * P.DPR // 16) * 16 for i, v in enumerate(BAND))
    res = []
    async for new in db.poster_renders.find({"held_for": "title1"}, {"_id": 0}).sort("board_code", 1):
        old = await db.poster_renders.find_one({"id": new["id"][:-len(SUF)]}, {"_id": 0})
        row = {"code": new["board_code"], "old": old and old["id"], "new": new["id"], "mask": m, "ok": False}
        if old:
            a, b = await asyncio.to_thread(img, old["asset_id"]), await asyncio.to_thread(img, new["asset_id"])
            if a.size == b.size:
                d = ImageChops.difference(a, b)
                row["title_changed"] = d.crop(m).getbbox() is not None
                d.paste(Image.new("RGB", (m[2] - m[0], m[3] - m[1])), m[:2])
                row["outside_bbox"] = d.getbbox()
                row["ok"] = row["outside_bbox"] is None and row["title_changed"]
        res.append(row)
    json.dump({"rows": res, "ok": sum(r["ok"] for r in res), "keep_old": [r["code"] for r in res if not r["ok"]], "at": now_iso()}, open(f"{OUT}/title_diff.json", "w"), indent=1)
    print(json.dumps({"checked": len(res), "ok": sum(r["ok"] for r in res), "keep_old": [r["code"] for r in res if not r["ok"]]}))


async def apply():
    ok = kept = 0
    for r in json.load(open(f"{OUT}/title_diff.json"))["rows"]:
        new = await db.poster_renders.find_one({"id": r["new"], "held_for": "title1"}, {"_id": 0, "content_hash": 1})
        if not new:
            continue
        if r["ok"]:
            await db.poster_renders.update_one({"id": r["new"]}, {"$set": {"content_hash": new["content_hash"][len("hold:"):], "outdated": False, "title1_of": r["old"]}, "$unset": {"held_for": 1}})
            await db.poster_renders.update_one({"id": r["old"]}, {"$set": {"outdated": True, "outdated_at": now_iso(), "title1_replaced_by": r["new"]}})
            await db.boards.update_one({"code": r["code"], "mb23_credit_render": r["old"]}, {"$set": {"mb23_credit_render": r["new"], "title1_at": now_iso()}})
            ok += 1
        else:
            await db.poster_renders.update_one({"id": r["new"]}, {"$set": {"held_for": "title1-rejected"}})
            kept += 1
    print(json.dumps({"swapped": ok, "kept_old": kept}))


if __name__ == "__main__":
    a = sys.argv[1]
    if a == "measure":
        asyncio.run(main(sys.argv[2]))
    else:
        codes = sys.argv[2].split(",") if len(sys.argv) > 2 else json.load(open(f"{OUT}/title_before.json"))["overlap_or_touch_lt8px"]
        asyncio.run({"render": lambda: render(codes), "diff": diff, "apply": apply}[a]())
