"""Cycle 8B: editorial boards (type="editorial" in `boards`), AI concept imagery job, designer approval, print board card."""
import asyncio
import io
import logging
import os
import re
import uuid
from typing import Optional

from fastapi import APIRouter, Depends, Header
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import Response
from PIL import Image
from pydantic import BaseModel

import paid_ai
from core import AppError, current_user, db, now_iso
from editorial_seed import B, STYLE_LINKS
from media import make_asset
from routes_studio import roles_only
from storage import APP_NAME, put_object

log = logging.getLogger("editorial")
router = APIRouter(prefix="/api/editorial", tags=["Editorial boards (cycle 8B)"])
designer = roles_only(["Owner", "Designer"], "Only the owner or a designer can approve editorial images")
LABEL = "AI concept — VV Interio"
MODEL = "gpt-image-2"
CONCURRENCY = 6
ROLE_NAMES = ["Base", "Secondary", "Joinery", "Textile", "Accent", "Highlight"]
NO_TEXT = "no people, no text, no letters, no logos, no watermark"


def code_of(i):
    return f"E{i + 1:02d}"


def slots(b):
    pal = ", ".join(n for n, _ in b["palette"])
    ctx = "in a modern Indian city apartment (Mumbai / Bengaluru high-rise), natural daylight through large windows, realistic proportions, standard 10-foot ceiling, editorial architectural photography"
    room = lambda r, extra: (f"Photorealistic interior photograph of a {b['name']} style {r.lower()} {ctx}. Colour palette: {pal}. "  # noqa: E731
                             f"{extra} Materials: {', '.join(b['materials'][:4])}. {NO_TEXT}.")
    out = [{"slot": "hero", "kind": "room", "caption": b["hero"], "prompt": room(b["hero"], f"Featuring {b['furniture'][0]}, {b['furniture'][1]}, {b['lighting'][0]} and {b['feature_wall']}.")}]
    for i, r in enumerate(b["rooms"][:2]):
        out.append({"slot": f"room{i + 2}", "kind": "room", "caption": r, "prompt": room(r, f"Featuring {b['furniture'][min(i + 2, len(b['furniture']) - 1)]} and {b['decor'][i]}.")})
    out.append({"slot": "flatlay", "kind": "flatlay", "caption": "Material flat-lay",
                "prompt": f"Overhead flat-lay photograph of interior design material samples for a {b['name']} home: {', '.join(b['materials'][:6])}, fabric swatches and a small sprig of greenery, "
                          f"neatly arranged with soft natural shadows, colours {pal}, soft daylight, photorealistic, {NO_TEXT}, no labels."})
    for i, m in enumerate(b["materials"][:3]):
        out.append({"slot": f"tile{i + 1}", "kind": "tile", "caption": m,
                    "prompt": f"Square close-up texture photograph of a single material sample: {m}, in tones from the palette {pal}, evenly lit, filling the whole frame edge to edge, photorealistic, {NO_TEXT}."})
    for i, f in enumerate(b["furniture"][:2]):
        out.append({"slot": f"furn{i + 1}", "kind": "product", "caption": f,
                    "prompt": f"Studio product photograph of a single {f} in {b['name']} interior style, colours from {pal}, on a seamless warm off-white background, soft shadow, three-quarter view, realistic proportions, {NO_TEXT}."})
    out.append({"slot": "light1", "kind": "product", "caption": b["lighting"][0],
                "prompt": f"Studio product photograph of a single {b['lighting'][0]} light fitting in {b['name']} interior style, on a seamless warm off-white background, soft shadow, realistic proportions, {NO_TEXT}."})
    for s in out:
        s.update({"status": "pending", "approved": None, "attempts": 0, "label": LABEL})
    return out


def as_dict(t):
    k = ("name", "subtitle", "level", "story", "mood_words", "palette", "materials", "furniture", "lighting", "feature_wall", "decor", "hero", "rooms")
    return dict(zip(k, t))


async def seed():
    for i, t in enumerate(B):
        b = as_dict(t)
        code = code_of(i)
        content = {"type": "editorial", "name": b["name"], "subtitle": b["subtitle"], "level": b["level"], "collection": "Editorial", "story": b["story"],
                   "mood_words": b["mood_words"], "roles": [{"role": ROLE_NAMES[j], "name": n, "hex": h} for j, (n, h) in enumerate(b["palette"])],
                   "materials": b["materials"], "furniture": b["furniture"], "lighting": b["lighting"], "feature_wall": b["feature_wall"], "decor": b["decor"],
                   "hero_room": b["hero"], "secondary_rooms": b["rooms"], "material_direction": ", ".join(b["materials"][:3]), "approved_levels": [b["level"]], "status": "concept"}
        cur = await db.boards.find_one({"code": code}, {"_id": 0, "images": 1, "hidden": 1})
        if cur:
            await db.boards.update_one({"code": code}, {"$set": content})
        else:
            await db.boards.insert_one({"id": str(uuid.uuid5(uuid.NAMESPACE_URL, f"vv-editorial-{code}")), "code": code, **content, "hidden": False, "images": slots(b), "created_at": now_iso()})
    await ensure_material_tiles()
    names = {t[0]: code_of(i) for i, t in enumerate(B)}
    for style, board in STYLE_LINKS.items():
        await db.indesign_styles.update_one({"name": style}, {"$set": {"editorial": names[board]}})


def tile_prompt(m):
    return (f"Square close-up texture photograph of a single interior material sample: {m}. Show the material exactly as its name describes, in its true natural colour, "
            f"evenly lit, filling the whole frame edge to edge, photorealistic, {NO_TEXT}.")


async def ensure_material_tiles():
    """Cycle 8C: one texture tile per named material (tile1..tileN)."""
    async for b in db.boards.find({"type": "editorial"}, {"_id": 0, "code": 1, "materials": 1, "images": 1}):
        have = {i["slot"] for i in b["images"]}
        add = [{"slot": f"tile{k + 1}", "kind": "tile", "caption": m, "prompt": tile_prompt(m), "status": "pending", "approved": None, "attempts": 0, "label": LABEL}
               for k, m in enumerate(b["materials"]) if f"tile{k + 1}" not in have]
        if add:
            await db.boards.update_one({"code": b["code"]}, {"$push": {"images": {"$each": add}}})


# ---------- generation ----------
async def generate_bytes(prompt, feature="image_generation"):
    await paid_ai.require(feature)
    from emergentintegrations.llm.openai.image_generation import OpenAIImageGeneration
    gen = OpenAIImageGeneration(api_key=os.environ["EMERGENT_LLM_KEY"])
    # the library call is blocking (sync HTTP), so run it on a worker thread with its own loop
    ims = await asyncio.wait_for(asyncio.to_thread(lambda: asyncio.run(gen.generate_images(prompt=prompt, model=MODEL, number_of_images=1, quality="medium"))), 300)
    if not ims:
        raise RuntimeError("No image returned")
    return ims[0]


def store(code, slot, data):
    im = Image.open(io.BytesIO(data)).convert("RGB")
    asset = make_asset("editorial", f"editorial/{code}/{slot}/{uuid.uuid4().hex[:8]}", data, "image/png", {"board": code, "slot": slot, "label": LABEL, "model": MODEL})
    p = im.copy()
    p.thumbnail((2400, 2400), Image.LANCZOS)
    buf = io.BytesIO()
    p.save(buf, "JPEG", quality=90)
    res = put_object(f"{APP_NAME}/catalogue/editorial/{asset['id']}/print.jpg", buf.getvalue(), "image/jpeg")
    asset["variants"]["print"] = {"path": res["path"], "w": p.size[0], "h": p.size[1], "bytes": len(buf.getvalue()), "mime": "image/jpeg"}
    asset["rights"] = "AI concept"
    return asset


async def set_img(code, slot, **kv):
    await db.boards.update_one({"code": code, "images.slot": slot}, {"$set": {f"images.$.{k}": v for k, v in kv.items()}})


async def run_one(code, img, fail=False):
    await set_img(code, img["slot"], status="generating", attempts=img.get("attempts", 0) + 1)
    try:
        if fail:
            raise RuntimeError("forced generation failure (test hook)")
        data = await generate_bytes(img["prompt"])
        asset = await run_in_threadpool(store, code, img["slot"], data)
        asset.setdefault("review", {"provider": "VV Interio (AI)", "licence": "AI generated — VV Interio", "landingURL": "AI generated — VV Interio",
                                    "authorisationEvidence": "Generated in-app (editorial); model recorded in asset meta", "permittedUses": "studio concept review; families after designer approval"})
        await db.assets.replace_one({"id": asset["id"]}, asset, upsert=True)
        await set_img(code, img["slot"], status="ready", asset_id=asset["id"], w=asset["width"], h=asset["height"], approved=None, error=None, at=now_iso())
        return True
    except Exception as e:  # noqa: BLE001
        msg = str(e)
        budget = bool(re.search(r"budget|quota|insufficient|credit", msg, re.I))
        await set_img(code, img["slot"], status="failed", error=("Key budget exhausted" if budget else msg[:160]), at=now_iso())
        log.warning("editorial %s/%s failed: %s", code, img["slot"], msg[:200])
        return False


JOB = {"task": None}


async def job_loop(job_id):
    sem = asyncio.Semaphore(CONCURRENCY)

    async def one(code, img):
        async with sem:
            ok = await run_one(code, img)
            await db.editorial_jobs.update_one({"id": job_id}, {"$inc": {"done" if ok else "failed": 1}, "$set": {"updated_at": now_iso()}})
    todo = [(b["code"], i) async for b in db.boards.find({"type": "editorial"}, {"_id": 0, "code": 1, "images": 1}).sort("code", 1)
            for i in b["images"] if i["status"] in ("pending", "generating") or (i["status"] == "failed" and i.get("attempts", 0) < 3)]
    await db.editorial_jobs.update_one({"id": job_id}, {"$set": {"total": len(todo), "done": 0, "failed": 0}})
    await asyncio.gather(*[one(c, i) for c, i in todo])
    await db.editorial_jobs.update_one({"id": job_id}, {"$set": {"status": "done", "finished_at": now_iso()}})


def start_job(job_id):
    if JOB["task"] and not JOB["task"].done():
        return False
    JOB["task"] = asyncio.create_task(job_loop(job_id))
    return True


async def resume_on_startup():
    async for b in db.boards.find({"type": "editorial", "images.status": "generating"}, {"_id": 0, "code": 1, "images": 1}):
        for i in b["images"]:
            if i["status"] == "generating":
                await set_img(b["code"], i["slot"], status="pending")
    j = await db.editorial_jobs.find_one({"status": "running"}, {"_id": 0}, sort=[("started_at", -1)])
    if j and await paid_ai.is_on("image_generation"):
        start_job(j["id"])


async def counts():
    c = {"total": 0, "ready": 0, "approved": 0, "pending": 0, "failed": 0, "rejected": 0}
    async for b in db.boards.find({"type": "editorial"}, {"_id": 0, "images": 1}):
        for i in b["images"]:
            c["total"] += 1
            c["ready"] += i["status"] == "ready"
            c["approved"] += i["status"] == "ready" and i.get("approved") is True
            c["rejected"] += i.get("approved") is False
            c["pending"] += i["status"] in ("pending", "generating")
            c["failed"] += i["status"] == "failed"
    return c


@router.post("/generate", summary="Start or resume the AI image job for every pending/failed editorial image (resumable)")
async def generate(user=Depends(designer)):
    await paid_ai.require("image_generation")
    j = await db.editorial_jobs.find_one({"status": "running"}, {"_id": 0})
    c = await counts()
    if not j and not (c["pending"] + c["failed"]):
        return {"job_id": None, "started": False, "counts": c, "message": "Every image is already generated"}
    if not j:
        j = {"id": uuid.uuid4().hex, "status": "running", "started_at": now_iso(), "by": user["name"], "model": MODEL}
        await db.editorial_jobs.insert_one(dict(j))
    started = start_job(j["id"])
    return {"job_id": j["id"], "started": started, "counts": await counts()}


@router.get("/job", summary="Progress of the latest editorial image job + image counts")
async def job(user=Depends(current_user)):
    j = await db.editorial_jobs.find_one({}, {"_id": 0}, sort=[("started_at", -1)])
    return {"job": j, "running": bool(JOB["task"] and not JOB["task"].done()), "counts": await counts(), "model": MODEL}


async def board_img(code, slot):
    b = await db.boards.find_one({"code": code, "type": "editorial"}, {"_id": 0})
    img = b and next((i for i in b["images"] if i["slot"] == slot), None)
    if not img:
        raise AppError(404, "Image not found")
    return b, img


@router.post("/{code}/images/{slot}/retry", summary="Retry one image (Pending generation → regenerate). Test hook: X-VV-Force-Gen-Failure header forces a failure")
async def retry(code: str, slot: str, user=Depends(designer), x_vv_force_gen_failure: Optional[str] = Header(default=None)):
    b, img = await board_img(code, slot)
    if img["status"] == "generating":
        raise AppError(409, "This image is being generated")
    if x_vv_force_gen_failure:
        ok = await run_one(code, img, fail=True)
        return {"ok": ok, "image": (await board_img(code, slot))[1]}
    await paid_ai.require("image_generation")
    await set_img(code, slot, status="generating", attempts=0)
    JOB.setdefault("retries", set()).add(asyncio.create_task(run_one(code, {**img, "attempts": 0})))
    JOB["retries"] = {t for t in JOB["retries"] if not t.done()}
    return {"ok": None, "queued": True, "image": (await board_img(code, slot))[1]}


class ReviewIn(BaseModel):
    approved: bool
    note: Optional[str] = None


@router.patch("/{code}/images/{slot}", summary="Designer approves or rejects one AI concept image (approved images become visible to families/TV)")
async def review(code: str, slot: str, r: ReviewIn, user=Depends(designer)):
    _, img = await board_img(code, slot)
    if img["status"] != "ready":
        raise AppError(400, "Only a generated image can be approved")
    await set_img(code, slot, approved=r.approved, reviewed_by=user["name"], reviewed_at=now_iso(), review_note=(r.note or "")[:200])
    return (await board_img(code, slot))[1]


@router.post("/{code}/approve", summary="Designer approves every generated, not-rejected image on a board")
async def approve_board(code: str, user=Depends(designer)):
    b = await db.boards.find_one({"code": code, "type": "editorial"}, {"_id": 0, "images": 1})
    if not b:
        raise AppError(404, "Board not found")
    n = 0
    for i in b["images"]:
        if i["status"] == "ready" and i.get("approved") is None:
            await set_img(code, i["slot"], approved=True, reviewed_by=user["name"], reviewed_at=now_iso())
            n += 1
    return {"approved": n}


@router.get("/{code}/card.pdf", summary="Print board card: one A4 page in the premium maroon/gold template")
async def card(code: str, user=Depends(current_user)):
    from editorial_card import render_card
    b = await db.boards.find_one({"code": code, "type": "editorial"}, {"_id": 0})
    if not b:
        raise AppError(404, "Board not found")
    data = await render_card(b)
    return Response(content=data, media_type="application/pdf", headers={"Content-Disposition": f'inline; filename="{b["name"]} board card.pdf"'})
