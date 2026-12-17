"""MB1 render worker (preview studio workspace only; needs playwright + a Chromium binary). One poster at a time, memory-checked:
assign slots → focal crop + exact downscale (never upscale) → HTML → Chromium 2160×2700 JPEG → one-page A4 PDF → QA → object storage → poster_renders.
Run: python posters_render.py work   (spawned by the API; resumable — jobs live in db.poster_jobs)."""
import asyncio
import io
import os
import sys
import tempfile
import time
import uuid

from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))
from PIL import Image, ImageOps  # noqa: E402

import posters as P  # noqa: E402
import posters_templates as PT  # noqa: E402
from core import db, now_iso  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ARGS = ["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu", "--js-flags=--max-old-space-size=384", "--renderer-process-limit=1", "--disable-extensions"]


def mem_ok(need=900_000_000):
    try:
        cap = int(open("/sys/fs/cgroup/memory.max").read().strip())
        anon = next(int(x.split()[1]) for x in open("/sys/fs/cgroup/memory.stat") if x.startswith("anon "))
        return anon + need < cap
    except (OSError, ValueError, StopIteration):
        return True


def crop_to(data, slot, fx, fy, tol=1.0):
    """Largest box of the slot's aspect around the focal point, then an exact resize to slot × DPR. Refuses to upscale (design posters: ≤ 25 %, tol 0.8)."""
    import pictures_quality as Q
    im = ImageOps.exif_transpose(Image.open(io.BytesIO(data)))
    tw, th = slot["w"] * P.DPR, slot["h"] * P.DPR
    a = tw / th
    if im.mode in ("RGBA", "LA", "P") and im.convert("RGBA").getextrema()[3][0] < 255:  # MB23 cut-out: whole product on warm paper, never cropped or on black
        im = im.convert("RGBA")
        cw, ch = (max(im.width, round(im.height * a)), max(im.height, round(im.width / a)))
        cw, ch = round(cw * 1.12), round(ch * 1.12)
        bg = Image.new("RGBA", (cw, ch), (246, 242, 234, 255))
        bg.alpha_composite(im, ((cw - im.width) // 2, (ch - im.height) // 2))
        im = bg
        fx = fy = 0.5
    im = im.convert("RGB")
    W, H = im.size
    cw = min(W, H * a)
    ch = cw / a
    if cw < tw * tol - 0.5 or ch < th * tol - 0.5:
        raise ValueError(f"low resolution for {slot['id']}: {W}×{H} < {tw}×{th}")
    if fx is None:
        f = Q.focal_point(im)
        fx, fy = f["x"], f["y"]
    x0 = min(max(0, fx * W - cw / 2), W - cw)
    y0 = min(max(0, fy * H - ch / 2), H - ch)
    out = im.crop((round(x0), round(y0), round(x0 + cw), round(y0 + ch))).resize((tw, th), Image.LANCZOS)
    b = io.BytesIO()
    out.save(b, "JPEG", quality=92)
    return b.getvalue()


def fetch_original(asset_id):
    from storage import get_object
    import pymongo
    a = pymongo.MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]].assets.find_one({"id": asset_id}, {"variants": 1})
    v = a["variants"].get("original") or a["variants"]["large"]
    return get_object(v["path"])[0]


PRINT = """<!doctype html><html><head><meta charset="utf-8"><style>@page{size:A4;margin:0}html,body{margin:0;width:210mm;height:297mm;background:#fff}
@font-face{font-family:Man;src:url(%(f)s/Manrope-VF.ttf)}@font-face{font-family:Corm;src:url(%(f)s/CormorantGaramond-VF.ttf)}
.w{width:210mm;height:297mm;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:5mm;overflow:hidden}
img{width:188mm;height:235mm;display:block;box-shadow:0 0 0 .2mm #e5e0d8}.c{width:188mm;display:flex;justify-content:space-between;font:9pt Man;color:#3b3833}
.c b{font:600 12pt Corm;letter-spacing:.2em}</style></head><body><div class="w"><img src="%(img)s"><div class="c"><span><b>%(title)s</b> · %(number)s</span><span>VV INTERIO</span></div></div></body></html>"""


async def render_one(browser, j, tmp):
    from media import make_asset
    from storage import put_object
    from starlette.concurrency import run_in_threadpool
    t0 = time.time()
    b = await db.boards.find_one({"code": j["board_code"], "type": {"$in": ["editorial", "design", "library"]}}, {"_id": 0})
    p = P.poster_of(b)
    p["template"] = j["template"]
    _, got, missing = await P.assign(b, p)
    if missing:
        return {"state": "blocked", "reason": "Needs images", "missing": missing}
    assets = {}
    for k, g in got.items():
        data = await run_in_threadpool(fetch_original, g["asset_id"])
        path = os.path.join(tmp, f"{k}.jpg")
        open(path, "wb").write(await run_in_threadpool(crop_to, data, g["slot"], g["fx"], g["fy"], 0.8 if b.get("type") in ("design", "library") or k == "hero" else 1.0))
        assets[k] = {"src": f"file://{path}", "fx": None, "caption": g["caption"]}
    t1 = time.time()
    data = {**P.board_data(b, p), "credit_line": P.credit_line(got, p["template"])}
    data.update({k: f"file://{HERE}/poster_assets/textures/{v}" for k, v in P.TEXTURES.items()})
    html_path = os.path.join(tmp, "poster.html")
    open(html_path, "w", encoding="utf-8").write(PT.page(p["template"], data, assets, f"file://{HERE}/fonts"))
    page = await browser.new_page(viewport={"width": PT.W, "height": PT.HT}, device_scale_factor=P.DPR)
    try:
        await page.goto(f"file://{html_path}", wait_until="load")
        await page.evaluate("document.fonts.ready")
        qa = await page.evaluate(PT.FIT_JS)
        if qa["overflow"] or qa["empty"] or qa["broken"] or qa["overlap"]:
            return {"state": "failed", "reason": "Render QA", "qa": qa}
        mark = await page.evaluate("(()=>{const r=document.querySelector('.mark')?.getBoundingClientRect();return r?[r.left,r.top,r.right,r.bottom]:null})()")
        jpg = await page.screenshot(type="jpeg", quality=92, full_page=False)
        t2 = time.time()
        img_path = os.path.join(tmp, "poster.jpg")
        open(img_path, "wb").write(jpg)
        await page.set_viewport_size({"width": 794, "height": 1123})
        open(os.path.join(tmp, "print.html"), "w").write(PRINT % {"f": f"file://{HERE}/fonts", "img": f"file://{img_path}", "title": PT.H.escape(p["title"]), "number": data["number"]})
        await page.goto(f"file://{tmp}/print.html", wait_until="load")
        await page.evaluate("document.fonts.ready")
        pdf = await page.pdf(format="A4", print_background=True, margin={"top": "0", "bottom": "0", "left": "0", "right": "0"})
    finally:
        await page.close()
    t3 = time.time()
    w, h = Image.open(io.BytesIO(jpg)).size
    rid = f"{b['code']}-v{p['version']}-{p['template']}{j.get('rid_suffix', '')}"  # FOOT1: a suffixed re-render never overwrites the reviewed one
    meta = {"poster": {"board": b["code"], "version": p["version"], "template": p["template"]}}
    asset = await run_in_threadpool(make_asset, "poster", f"posters/{b['code']}/v{p['version']}/{p['template']}/{uuid.uuid4().hex[:6]}", jpg, "image/jpeg", meta)
    asset.update({"audience": "Private", "rights": "VV Interio poster", "classification": "poster"})
    await db.assets.replace_one({"id": asset["id"]}, asset, upsert=True)
    pdf_path = f"vv-interio/posters/{b['code']}/{rid}-{uuid.uuid4().hex[:6]}.pdf"
    await run_in_threadpool(put_object, pdf_path, pdf, "application/pdf")
    t4 = time.time()
    doc = {"id": rid, "board_code": b["code"], "board_id": b["id"], "version": p["version"], "template": p["template"], "title": p["title"], "asset_id": asset["id"],
           "pdf_path": pdf_path, "pdf_bytes": len(pdf), "width": w, "height": h, "credits": data["credit_line"], "qa": qa, "content_hash": P.content_hash(p, got),
           "used": {k: g["ref"] for k, g in got.items()}, "unsplash_in_file": any(g["source"] == "unsplash" for g in got.values()),
           "timings": {"prepare_s": round(t1 - t0, 2), "render_s": round(t2 - t1, 2), "pdf_s": round(t3 - t2, 2), "store_s": round(t4 - t3, 2), "total_s": round(t4 - t0, 2)},
           "rendered_at": now_iso(), "mark_box": [round(v * P.DPR) for v in mark] if mark else None}
    if j.get("hold"):  # FOOT1 candidate: invisible to current_render and meetings until reviewed
        doc.update({"content_hash": f"hold:{doc['content_hash']}", "outdated": True, "held_for": j["hold"]})
    await db.poster_renders.replace_one({"id": rid}, doc, upsert=True)
    return {"state": "done", "render_id": rid, "timings": doc["timings"]}


async def work():
    from playwright.async_api import async_playwright
    await db.poster_worker.update_one({"id": "worker"}, {"$set": {"id": "worker", "pid": os.getpid(), "state": "running", "started_at": now_iso()}}, upsert=True)
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(executable_path=P.chrome_path(), args=ARGS)
        try:
            while True:
                if not mem_ok():
                    await asyncio.sleep(10)
                    continue
                j = await db.poster_jobs.find_one_and_update({"state": "queued"}, {"$set": {"state": "running", "started_at": now_iso(), "pid": os.getpid()}}, sort=[("created_at", 1)])
                if not j:
                    break
                with tempfile.TemporaryDirectory() as tmp:
                    try:
                        res = await render_one(browser, j, tmp)
                    except Exception as e:  # noqa: BLE001
                        res = {"state": "failed", "reason": f"{type(e).__name__}: {str(e)[:300]}"}
                await db.poster_jobs.update_one({"id": j["id"]}, {"$set": {**res, "finished_at": now_iso()}})
        finally:
            await browser.close()
    await db.poster_worker.update_one({"id": "worker"}, {"$set": {"state": "stopped", "stopped_at": now_iso()}})


if __name__ == "__main__":
    if sys.argv[1:] == ["work"]:
        asyncio.run(work())
