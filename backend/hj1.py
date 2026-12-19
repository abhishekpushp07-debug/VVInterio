"""HJ1 — collect 500 Home Jewels (decor pictures): sources → staging → size → sha/pHash dedupe → free pre-filter → AI check (switch `hj`, ₹1,000 cap shared with HJ2) → fit → quota → variants."""
import asyncio
import hashlib
import io
import json
import re
import time
import uuid
from typing import List, Literal, Optional

from fastapi import APIRouter, Depends
from PIL import Image, ImageStat
from pydantic import BaseModel
from starlette.concurrency import run_in_threadpool

import paid_ai
from core import AppError, db, now_iso
from routes_studio import roles_only

router = APIRouter(prefix="/api/hj", tags=["Home Jewels (HJ1)"])
owner = roles_only(["Owner"], "Only the Owner can run Home Jewels")
reviewer = roles_only(["Owner", "Designer"], "Only the Owner or a Designer can review Home Jewels")

CAP_INR = 1000.0  # shared HJ1 + HJ2
AIM_INR = 600.0
MODEL = "gemini-2.5-flash"
PRICE_USD = (0.30, 2.50)  # per 1M tokens in / out (estimate)
USD_INR = 88.0
TARGET, MIN_READY, KEEP = 25, 20, 30
MIN_LONG, MIN_SHORT = 1200, 800

CATS = [  # (key, name, search terms) — decor only; nothing from PROD1 furniture categories or WoA boards
    ("jhoomar", "Jhoomar / Chandelier", ["crystal chandelier interior", "brass chandelier living room", "jhoomar chandelier"]),
    ("pendant", "Pendant lights", ["pendant light dining", "rattan pendant lamp interior", "brass pendant lamp"]),
    ("lamps", "Table & floor lamps", ["table lamp interior", "floor lamp living room", "ceramic table lamp"]),
    ("sconces", "Wall sconces", ["wall sconce light", "brass wall lamp", "wall light interior"]),
    ("vases", "Vases", ["ceramic vase flowers interior", "brass vase decor", "vase on shelf"]),
    ("mirrors", "Mirrors", ["decorative wall mirror", "round mirror interior", "arch mirror console"]),
    ("clocks", "Wall clocks", ["wall clock interior", "wooden wall clock", "vintage wall clock"]),
    ("wall_art", "Wall art", ["framed wall art living room", "canvas painting wall interior", "gallery wall frames"]),
    ("wall_plates", "Wall plates", ["decorative wall plates", "plates on wall decor", "ceramic plates wall"]),
    ("wall_shelves", "Wall shelves & niches", ["floating wall shelf decor", "wall niche decor", "wall shelf books plants"]),
    ("brass_urli", "Brass & urli decor", ["brass urli flowers", "brass decor home", "brass bowl flowers floating"]),
    ("diyas", "Diyas & candle stands", ["diya lamp", "candle holder decor", "brass candle stand"]),
    ("planters", "Planters & indoor plants", ["indoor plant pot interior", "monstera pot living room", "ceramic planter indoor"]),
    ("trays", "Trays & bowls", ["decorative tray coffee table", "decorative bowl table", "wooden tray decor"]),
    ("frames", "Photo frames", ["photo frames on shelf", "picture frame table", "photo frame wall"]),
    ("bookends", "Bookends & objects", ["bookends shelf", "decorative objects shelf", "sculpture object shelf decor"]),
    ("boxes", "Decorative boxes", ["decorative box wooden", "jewellery box decor", "trinket box table"]),
    ("entryway", "Key holders & hooks", ["key holder wall", "wall hooks hallway", "coat hooks wall"]),
    ("baskets", "Baskets", ["woven basket interior", "rattan basket storage home", "seagrass basket decor"]),
    ("wall_hangings", "Wall hangings & macramé", ["macrame wall hanging", "woven wall hanging", "textile wall hanging interior"]),
]
EXCLUDED = [  # proposed, but they clash with PROD1 categories (Specific) — shown as "Excluded", never collected
    ("cushions_throws", "Cushions & throws", "PROD1: Pillows & Cushions, Blankets & Throws"),
    ("shoe_racks", "Shoe racks", "PROD1: Shoe Cabinets"),
    ("mandir", "Pooja mandir", "PROD1: Pooja & Mandir Designs"),
    ("console", "Console tables", "PROD1: Console Tables"),
]
BAD_WORDS = re.compile(r"\b(people|person|woman|man|girl|boy|child|baby|bride|wedding|model|portrait|selfie|hotel|restaurant|cafe|bar|office|shop|store|showroom|mall|villa|resort|pool|"
                       r"garden|street|outdoor|beach|mountain|church|temple|mosque|god|goddess|buddha|ganesh|statue|idol|logo|text|sign|sale|christmas|halloween|render|3d)\b", re.I)
REASONS = {"small": "Too small", "duplicate": "Duplicate (same file or look)", "prefilter": "Free pre-filter", "people": "People", "deity": "Deity / statue",
           "text": "Text, logo or watermark", "commercial": "Hotel / showroom / office / villa", "outdoor": "Outdoor", "cgi": "Warped / CGI", "no_item": "No clear decor item",
           "wrong_category": "Not this category", "fit": "Low Indian-home fit", "beauty": "Not beautiful or sharp enough", "look": "Dark or cluttered", "licence": "Licence not commercial", "fetch": "Could not download"}

PROMPT = """You check a photo for an Indian apartment decor catalogue, category "{cat}".
Answer ONLY JSON: {{"decor_item": bool, "category_match": bool, "people": bool, "deity_or_statue": bool, "text_logo_watermark": bool,
"commercial_space": bool, "outdoor": bool, "cgi_or_warped": bool, "sharp": bool, "dark_or_cluttered": bool, "fit": 0-10, "beauty": 0-10, "reason": "≤12 words"}}
decor_item: one clear {cat} item is the hero of the photo. commercial_space: hotel, showroom, office, villa, restaurant, shop.
dark_or_cluttered: mostly dark / black background, night shot, harsh colour cast, or a busy cluttered frame.
fit: how well it suits a modern 2-3 BHK Indian apartment: home-scale, warm, practical. Score low for palace / ballroom / church / museum pieces, antique-shop clutter, western-holiday scenes.
beauty: magazine quality, sharp, bright natural light, clean background."""


async def spent():
    r = await db.ai_calls.aggregate([{"$match": {"kind": {"$regex": "^hj"}}}, {"$group": {"_id": None, "inr": {"$sum": "$cost_inr"}}}]).to_list(1)
    return round(r[0]["inr"], 2) if r else 0.0


async def ensure():
    if (await db.hj_runs.update_many({"state": "running", "pid": {"$exists": False}}, {"$set": {"state": "interrupted"}})).modified_count:  # in-process run died with a restart
        await db.paid_ai_switch.update_one({"id": "owner", "hj": True}, {"$set": {"hj": False}})
    await db.hj_items.create_index("id", unique=True)
    for k in (["category", "status"], ["sha256"], ["phash"], ["source", "source_id"]):
        await db.hj_items.create_index([(x, 1) for x in k])
    for i, (k, n, terms) in enumerate(CATS):
        await db.hj_categories.update_one({"key": k}, {"$set": {"name": n, "terms": terms, "order": i, "excluded": None}, "$setOnInsert": {"created_at": now_iso()}}, upsert=True)
    for i, (k, n, why) in enumerate(EXCLUDED):
        await db.hj_categories.update_one({"key": k}, {"$set": {"name": n, "terms": [], "order": 100 + i, "excluded": why}, "$setOnInsert": {"created_at": now_iso()}}, upsert=True)


# ---------- pipeline steps (pure functions are tested with tiny local images) ----------
def prefilter(img: Image.Image, title: str = "") -> Optional[str]:
    w, h = img.size
    if max(w, h) < MIN_LONG or min(w, h) < MIN_SHORT:
        return "small"
    if not 0.5 <= w / h <= 2.0 or BAD_WORDS.search(title or ""):
        return "prefilter"
    st = ImageStat.Stat(img.convert("L").resize((64, 64)))
    return "prefilter" if st.mean[0] < 35 or st.mean[0] > 235 or st.stddev[0] < 18 else None


def verdict(j: dict) -> Optional[str]:
    for k, why in (("people", "people"), ("deity_or_statue", "deity"), ("text_logo_watermark", "text"), ("commercial_space", "commercial"), ("outdoor", "outdoor"), ("cgi_or_warped", "cgi"), ("dark_or_cluttered", "look")):
        if j.get(k):
            return why
    if not j.get("decor_item"):
        return "no_item"
    if not j.get("category_match"):
        return "wrong_category"
    if (j.get("fit") or 0) < 7:
        return "fit"
    return "beauty" if (j.get("beauty") or 0) < 7 or not j.get("sharp") else None


async def judge(data: bytes, cat: str) -> dict:
    from emergentintegrations.llm.chat import ImageContent, LlmChat, UserMessage
    import base64
    import os
    if not await paid_ai.is_on("hj"):
        raise AppError(423, paid_ai.paused_message("hj"))
    if await spent() >= CAP_INR - 1:
        raise AppError(423, "Home Jewels AI cap reached (₹1,000)")
    small, im = io.BytesIO(), Image.open(io.BytesIO(data)).convert("RGB")
    im.thumbnail((640, 640), Image.LANCZOS)  # small image = cheap call
    im.save(small, "JPEG", quality=80)
    t = time.time()
    chat = LlmChat(api_key=os.environ["EMERGENT_LLM_KEY"], session_id=uuid.uuid4().hex, system_message="You are a strict photo editor. JSON only.").with_model("gemini", MODEL).with_params(max_tokens=400)
    out = await chat.send_message(UserMessage(text=PROMPT.format(cat=cat), file_contents=[ImageContent(base64.b64encode(small.getvalue()).decode())]))
    inr = (700 * PRICE_USD[0] + 120 * PRICE_USD[1]) / 1e6 * USD_INR
    await db.ai_calls.insert_one({"id": uuid.uuid4().hex, "kind": "hj1_judge", "model": MODEL, "ok": bool(out), "cost_inr": round(inr, 4), "ms": int(1000 * (time.time() - t)), "detail": cat, "at": now_iso()})
    m = re.search(r"\{.*\}", out or "", re.S)
    return json.loads(m.group(0)) if m else {}


def _download(row) -> Optional[bytes]:
    import pictures_sources as ps
    try:
        if row["source"] == "unsplash" and row.get("download_location"):
            ps.unsplash_ping(row["download_location"])  # Unsplash API guideline: count the download
        return ps.fetch_bytes(row.get("store_url") or (row.get("display") or {}).get("src"))[0]
    except Exception:  # noqa: BLE001 — a dead link is a 'fetch' reject
        return None


def _hash(data):
    from pdf1_filters import phash
    img = Image.open(io.BytesIO(data))
    img.load()
    return hashlib.sha256(data).hexdigest(), phash(img), img


def _search(cat_terms, page=1):
    """Unsplash allows 50 calls an hour, so it gets page 1 of one term; Pixabay gets every term; Openverse/Wikimedia are gentle extras."""
    import pictures_sources as ps
    rows = []
    q0 = cat_terms[(page - 1) % len(cat_terms)]
    calls = [(ps.pixabay, q, {"per_page": 60, "page": page}) for q in cat_terms] + [(ps.unsplash, q0, {"per_page": 30})] * (page == 1) + [(ps.openverse, q0, {"per_page": 20, "page": page, "licence": "cc0,pdm,by"}), (ps.wikimedia, q0, {"per_page": 20, "page": page})]
    for fn, q, kw in calls:
        try:
            rows += fn(q, **kw)[0]
        except Exception:  # noqa: BLE001 — one source down never stops the run
            pass
        time.sleep(0.6)
    return rows


async def run_category(key, name, terms, known_sha, known_ph, rep):
    ready = await db.hj_items.count_documents({"category": key, "status": {"$in": ["ready", "approved"]}})
    for page in range(1, 5):
        if ready < KEEP and await spent() < AIM_INR:
            ready = await _page(key, name, terms, page, ready, known_sha, known_ph, rep)
    rep["ready"][key] = ready


async def _page(key, name, terms, page, ready, known_sha, known_ph, rep):
    from pdf1_filters import dist
    import media
    import supa1
    import pictures_sources as ps
    rows = await run_in_threadpool(_search, terms, page)
    rep["candidates"] += len(rows)
    for row in rows:
        rep["by_source"][row["source"]] = rep["by_source"].get(row["source"], 0) + 1
        if ready >= KEEP or await spent() >= AIM_INR:
            break
        if await db.hj_items.find_one({"source": row["source"], "source_id": str(row["source_id"])}, {"_id": 1}):
            continue
        base = {"id": uuid.uuid4().hex, "category": key, "source": row["source"], "source_id": str(row["source_id"]), "source_url": row.get("landing_url"), "title": row.get("title", ""),
                "author": (row.get("credit") or {}).get("name"), "credit": row.get("credit"), "licence": row.get("licence"), "created_at": now_iso()}

        async def reject(why, **extra):
            rep["rejects"][why] = rep["rejects"].get(why, 0) + 1
            await db.hj_items.insert_one({**base, **extra, "status": "rejected", "reason": why, "reason_label": REASONS[why]})

        if not ps.licence_ok(row):
            await reject("licence")
            continue
        if max(row.get("width") or 0, row.get("height") or 0) < MIN_LONG:
            await reject("small")
            continue
        data = await run_in_threadpool(_download, row)
        if not data:
            await reject("fetch")
            continue
        sha, ph, img = await run_in_threadpool(_hash, data)
        if sha in known_sha or any(dist(ph, x) <= 6 for x in known_ph):
            await reject("duplicate", sha256=sha, phash=ph)
            continue
        known_sha.add(sha)
        known_ph.append(ph)
        why = prefilter(img, f"{row.get('title', '')} {' '.join(row.get('tags') or [])}")
        if why:
            await reject(why, sha256=sha, phash=ph, width=img.size[0], height=img.size[1])
            continue
        try:
            j = await judge(data, name)
        except AppError:
            rep["stopped"] = "AI switch off or cap reached"
            break
        why = verdict(j)
        if why:
            await reject(why, sha256=sha, phash=ph, ai=j)
            continue
        mime = "image/jpeg" if data[:3] == b"\xff\xd8\xff" else "image/png"
        asset = await run_in_threadpool(media.make_asset, "hj", f"hj:{row['source']}:{row['source_id']}", data, mime, {"title": base["title"], "credit": row.get("credit")}, supa1.asset_put("hj"))
        if not await db.assets.find_one({"id": asset["id"]}, {"_id": 1}):
            await db.assets.insert_one(asset)
        await db.hj_items.insert_one({**base, "status": "ready", "sha256": sha, "phash": ph, "asset_id": asset["id"], "width": img.size[0], "height": img.size[1], "ai": j,
                                      "fit": j.get("fit"), "fit_score": round((j.get("fit") or 0) / 10, 2), "beauty": j.get("beauty"), "score": (j.get("fit") or 0) + (j.get("beauty") or 0)})
        ready += 1
    return ready


async def recheck(rep):
    """Ready items judged by an older prompt are judged again from their stored large variant."""
    import media
    for i in await db.hj_items.find({"status": "ready", "ai.dark_or_cluttered": {"$exists": False}}, {"_id": 0, "id": 1, "asset_id": 1, "category": 1}).to_list(2000):
        name = (await db.hj_categories.find_one({"key": i["category"]}, {"name": 1}))["name"]
        data, _ = await media._serve(i["asset_id"], "large")
        try:
            j = await judge(data, name)
        except AppError:
            rep["stopped"] = "AI switch off or cap reached"
            return
        why = verdict(j)
        rep["rechecked"] = rep.get("rechecked", 0) + 1
        if why:
            rep["rejects"][why] = rep["rejects"].get(why, 0) + 1
        await db.hj_items.update_one({"id": i["id"]}, {"$set": {"ai": j, "fit": j.get("fit"), "fit_score": round((j.get("fit") or 0) / 10, 2), "beauty": j.get("beauty"), "score": (j.get("fit") or 0) + (j.get("beauty") or 0),
                                                                 **({"status": "rejected", "reason": why, "reason_label": REASONS[why]} if why else {})}})


async def run_all(run_id):
    rep = {"candidates": 0, "by_source": {}, "rejects": {}, "ready": {}, "stopped": None}
    await db.paid_ai_switch.update_one({"id": "owner"}, {"$set": {"hj": True}}, upsert=True)
    try:
        await recheck(rep)
        known_sha = set(await db.hj_items.distinct("sha256")) | set(await db.assets.distinct("sha256"))
        known_ph = [p for p in await db.hj_items.distinct("phash") if p] + [p for p in await db.pictures.distinct("phash") if p and p.strip("0")]
        cats = [(c["key"], c["name"], c["terms"]) for c in await db.hj_categories.find({"excluded": None}, {"_id": 0}).sort("order", 1).to_list(50)]
        for i in range(0, len(cats), 4):  # four categories at a time
            await asyncio.gather(*(run_category(k, n, t, known_sha, known_ph, rep) for k, n, t in cats[i:i + 4]))
            await db.hj_runs.update_one({"id": run_id}, {"$set": {"report": {**rep, "spent_inr": await spent()}}})
    finally:
        await db.paid_ai_switch.update_one({"id": "owner"}, {"$set": {"hj": False}})  # switch OFF after every run
        await db.hj_runs.update_one({"id": run_id}, {"$set": {"state": "done", "ended_at": now_iso(), "report": {**rep, "spent_inr": await spent()}}})


# ---------- API ----------
class Review(BaseModel):
    ids: List[str]
    action: Literal["approve", "hold", "reject"]
    reason: Optional[str] = None


def out(i):
    a = i.get("asset_id")
    return {k: i.get(k) for k in ("id", "category", "status", "reason_label", "title", "source", "source_url", "author", "licence", "width", "height", "fit", "fit_score", "beauty", "credit", "ai")} | {
        "thumb": a and f"/api/media/{a}/thumb", "card": a and f"/api/media/{a}/card", "large": a and f"/api/media/{a}/large"}


@router.get("/categories", summary="HJ1: the Home Jewels categories with counts by status")
async def categories(user=Depends(reviewer)):
    rows = await db.hj_categories.find({}, {"_id": 0}).sort("order", 1).to_list(50)
    agg = {(r["_id"]["c"], r["_id"]["s"]): r["n"] for r in await db.hj_items.aggregate([{"$group": {"_id": {"c": "$category", "s": "$status"}, "n": {"$sum": 1}}}]).to_list(500)}
    return {"categories": [{"key": c["key"], "name": c["name"], "excluded": c.get("excluded"), **{s: agg.get((c["key"], s), 0) for s in ("ready", "approved", "held", "rejected")}} for c in rows]}


@router.get("/items", summary="HJ1: review queue (ready / approved / held / rejected) by category")
async def items(category: Optional[str] = None, status: str = "ready", page: int = 1, user=Depends(reviewer)):
    q = {"status": status, **({"category": category} if category else {})}
    rows = await db.hj_items.find(q, {"_id": 0}).sort([("score", -1), ("id", 1)]).skip((page - 1) * 60).limit(60).to_list(60)
    return {"total": await db.hj_items.count_documents(q), "items": [out(i) for i in rows]}


@router.post("/items/review", summary="HJ1: Owner approves; Owner or Designer holds or rejects (bulk, with Undo)")
async def review(body: Review, user=Depends(reviewer)):
    if body.action == "approve" and user["role"] != "Owner":
        raise AppError(403, "Only the Owner can approve Home Jewels")
    before = await db.hj_items.find({"id": {"$in": body.ids}}, {"_id": 0, "id": 1, "status": 1}).to_list(len(body.ids))
    status = {"approve": "approved", "hold": "held", "reject": "rejected"}[body.action]
    await db.hj_items.update_many({"id": {"$in": [b["id"] for b in before]}}, {"$set": {"status": status, "reviewed_by": user["name"], "reviewed_at": now_iso(), **({"reason_label": body.reason} if body.reason else {})}})
    uid = uuid.uuid4().hex
    await db.hj_undo.insert_one({"id": uid, "before": before, "by": user["id"], "at": now_iso()})
    return {"updated": len(before), "undo": uid, "message": f"{len(before)} {'picture' if len(before) == 1 else 'pictures'} {status} · Undo"}


@router.post("/undo/{uid}", summary="HJ1: undo one review action")
async def undo(uid: str, user=Depends(reviewer)):
    u = await db.hj_undo.find_one_and_delete({"id": uid})
    if not u:
        raise AppError(404, "Nothing to undo")
    for b in u["before"]:
        await db.hj_items.update_one({"id": b["id"]}, {"$set": {"status": b["status"]}})
    return {"restored": len(u["before"])}


@router.post("/run", summary="HJ1 (Owner): collect Home Jewels — turns the `hj` AI switch on for the run and OFF after")
async def start(user=Depends(owner)):
    if await db.hj_runs.find_one({"state": "running"}):
        raise AppError(409, "A Home Jewels run is already going")
    rid = uuid.uuid4().hex
    await db.hj_runs.insert_one({"id": rid, "state": "running", "by": user["name"], "started_at": now_iso()})
    asyncio.create_task(run_all(rid))
    return {"id": rid}


@router.get("/run", summary="HJ1: the latest run report (candidates, rejects by reason, ready per category, spend)")
async def report(user=Depends(reviewer)):
    r = await db.hj_runs.find_one({}, {"_id": 0}, sort=[("started_at", -1)])
    return {"run": r, "spent_inr": await spent(), "cap_inr": CAP_INR, "reasons": REASONS}
