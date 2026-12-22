"""MB1 poster engine API (/api/posters): board v2 poster sub-document on `boards`, slot assignment (focal crops, never upscale), Needs images, live template preview,
render queue (worker = posters_render.py, preview only), versions in `poster_renders`. Unsplash only in the live view (hotlink rule); stored posters never contain it."""
import asyncio
import time
import hashlib
import json
import os
import shutil
import subprocess
import sys
from typing import List, Optional

from fastapi import APIRouter, Depends, Request
from fastapi.responses import FileResponse, HTMLResponse, Response
from pydantic import BaseModel, Field

import posters_templates as PT
from core import AppError, db, now_iso
from routes_studio import roles_only

router = APIRouter(prefix="/api/posters", tags=["posters (MB1)"])
static_router = APIRouter(prefix="/api/public/posters/static", tags=["posters (MB1)"])
studio = roles_only(["Owner", "Designer"], "Only the Owner or a Designer can use the poster studio")
HERE = os.path.dirname(os.path.abspath(__file__))
DPR = 2
PAL_MAX = 0.11  # same palette-distance limit as the ID2 design catalogue (REQ-680)
STYLE_FAMILY = {"Japandi": ["japandi", "scandinavian", "minimal-2", "wabi-sabi"], "Wabi-Sabi": ["wabi-sabi", "minimal-2", "neutral-minimal", "japandi"],
                "Neutral Minimalism": ["neutral-minimal", "minimal-2", "minimal-1", "scandinavian"], "Warm Neutral": ["warm-neutral", "modern-2", "minimal-2", "neutral-minimal"],
                "Sage & Stone": ["sage-stone", "minimal-3", "scandinavian"], "Luxury New Deco": ["new-deco", "royal-1", "royal-4"], "Industrial": ["industrial", "modern-1", "minimal-5"],
                "Modern Monochrome": ["monochrome", "modern-5", "modern-1"], "Scandinavian": ["scandinavian", "minimal-1"]}
KIND_OF = {"room": "room", "product": "product", "tile": "tile", "flatlay": "flatlay"}
TEXTURES = {"tex_concrete": "concrete.jpg", "tex_paper": "paper.jpg", "tex_linen": "linen.jpg", "tex_grey": "greyplaster.jpg", "tex_plaster": "plaster.jpg"}
USES_TEX = {"concrete": "tex_concrete", "washi": "tex_paper", "flatlay": "tex_linen", "product": "tex_grey"}


def chrome_path():
    for p in (os.environ.get("CHROME_PATH"), "/usr/bin/google-chrome", "/root/bin/chromium"):
        if p and os.path.exists(p):
            return p
    return None


def renderer_available():
    try:
        import playwright  # noqa: F401
    except ImportError:
        return False
    return bool(chrome_path())


def _list(v):
    if isinstance(v, list):
        return v
    try:
        import ast
        return ast.literal_eval(v) if isinstance(v, str) and v.startswith("[") else []
    except (ValueError, SyntaxError):
        return []


def named(pal):
    import pictures_quality as Q
    out = []
    for x in pal:
        h = x.get("hex") or "#cccccc"
        name = x.get("name")
        if not name:
            rgb = [int(h[i:i + 2], 16) for i in (1, 3, 5)]
            name = min(Q.NAMED, key=lambda n: sum((int(n[1][i * 2 + 1:i * 2 + 3], 16) - rgb[i]) ** 2 for i in range(3)))[0]
        out.append({"name": name, "hex": h.upper(), "role": x.get("role")})
    return out


def poster_of(b):
    p = b.get("poster") or {}
    return {"template": p.get("template") or PT.DEFAULT_FOR.get(b["name"], "arch_grid"), "title": p.get("title") or b["name"],
            "subtitle": p.get("subtitle") or b.get("subtitle") or "Interior design", "palette": p.get("palette") or named(_list(b.get("roles"))),
            "mood_words": p.get("mood_words") or _list(b.get("mood_words")), "slots": p.get("slots") or {}, "version": p.get("version", 1),
            "level": b.get("level"), "style": b["name"], "room_focus": p.get("room_focus") or b.get("hero_room"), "updated_at": p.get("updated_at"), "updated_by": p.get("updated_by")}


def board_data(b, p):
    return {"title": p["title"], "subtitle": p["subtitle"], "palette": p["palette"], "mood_words": p["mood_words"], "story": b.get("story"),
            "furniture": _list(b.get("furniture")), "lighting": _list(b.get("lighting")), "decor": _list(b.get("decor")), "materials": _list(b.get("materials")),
            "feature_wall": b.get("feature_wall"), "number": board_number(b["code"])}


async def candidates(b, live):
    """Board's own VV imagery first, then ID1 approved pictures of the style family (stored copies; Unsplash only in the live view)."""
    out = {"room": [], "product": [], "tile": [], "flatlay": []}
    imgs = [i for i in (b.get("images") or []) if i.get("asset_id") and i.get("status") == "ready"]
    assets = {a["id"]: a async for a in db.assets.find({"id": {"$in": [i["asset_id"] for i in imgs]}}, {"_id": 0, "id": 1, "width": 1, "height": 1, "meta": 1, "rights": 1})}
    for i in imgs:
        a = assets.get(i["asset_id"])
        if a and i.get("kind") in out:
            out[i["kind"]].append({"ref": f"asset:{a['id']}", "asset_id": a["id"], "w": a["width"], "h": a["height"], "caption": i.get("caption") or "", "fx": None, "fy": None,
                                   "credit": i.get("credit") or "Concept imagery: VV Interio (AI)", "source": i.get("source") or "vv"})
    q = {"status": {"$in": ["Approved", "Pre-approved"]}, "style": {"$in": STYLE_FAMILY.get(b["name"], [])}, "test_only": {"$ne": True}, "reported": {"$ne": True}}
    if b.get("poster_pool") is not None:  # ID2: style-matched pool precomputed in the studio workspace (designs_assign.py pools)
        q = {"id": {"$in": b["poster_pool"]}, "status": {"$in": ["Approved", "Pre-approved"]}, "reported": {"$ne": True}}
    if b.get("type") == "design":  # ID2 design poster: the design's own assigned room pictures, in design order
        d = await db.indesign_styles.find_one({"id": b["design_id"]}, {"_id": 0, "rooms": 1})
        ids = [x for v in ((d or {}).get("rooms") or {}).values() for x in v]
        if not live and b.get("poster_stored"):  # poster gap fix: a baked poster takes stored copies only — own first, then the matched stored pool (Unsplash stays live)
            ids = b["poster_stored"]
        q = {"id": {"$in": ids}, "status": {"$in": ["Approved", "Pre-approved"]}, "reported": {"$ne": True}}
    if not live:
        q["asset_id"] = {"$exists": True}
    if b.get("type") not in ("design", "library"):  # MB23 library boards have a room focus (Pooja, Bath, Balcony… included)
        q["room_class"] = {"$nin": ["bath", "utility", "ceiling", "balcony", "pooja"]}
    import pictures_quality as Q
    hexes = [r["hex"] for r in _list(b.get("roles")) if isinstance(r, dict) and r.get("hex")]
    rows = [x async for x in db.pictures.find(q, {"_id": 0, "emb": 0, "phash": 0}).sort([("rank", 1), ("room_conf", -1)])]
    if hexes:  # ID2: off-palette pictures never fill a poster slot; closest palette first
        dist = {x["id"]: Q.palette_distance(x["palette"], hexes) if x.get("palette") else 1 for x in rows}
        rows = sorted([x for x in rows if dist[x["id"]] <= PAL_MAX or (x.get("kind") == "ai" and x.get("vibe2_board") == b.get("code"))], key=lambda x: dist[x["id"]])  # MBR6: an AI photo made from this board's palette fits it
    for x in rows:
        w, h = (x["stored"]["w"], x["stored"]["h"]) if x.get("stored") else (min(2000, x["width"]), round(x["height"] * min(1, 2000 / x["width"])))
        f = x.get("focal") or {}
        out["room"].append({"ref": f"picture:{x['id']}", "picture_id": x["id"], "asset_id": x.get("asset_id"), "w": w, "h": h, "caption": "", "fx": f.get("x"), "fy": f.get("y"),
                            "credit": (x.get("credit") or {}).get("text") or "", "source": x["source"], "display": x.get("display")})
    blocked = {x["ref"] for x in b.get("mbr6_block") or []}  # MBR6/BC2c: a picture or product card wrong for this board (another room's item) never fills its slots
    return {k: [c for c in v if c["ref"] not in blocked] for k, v in out.items()} if blocked else out


def fits(c, slot, tol=1.0):
    """tol < 1 lets a picture be upscaled a little (design posters: ID1 stored copies are 1280 px, upscale ≤ 25 %)."""
    a = slot["w"] / slot["h"]
    cw = min(c["w"], c["h"] * a)
    return cw >= slot["w"] * DPR * tol - 0.5 and cw / a >= slot["h"] * DPR * tol - 0.5


async def assign(b, p, live=False):
    slots = PT.spec(p["template"])
    if b.get("poster_pool") is not None:  # a designer's own slot choice is always a candidate
        b = {**b, "poster_pool": list(b["poster_pool"]) + [v.split(":", 1)[1] for v in (p.get("slots") or {}).values() if isinstance(v, str) and v.startswith("picture:")]}
    cands = await candidates(b, live)
    by_ref = {c["ref"]: c for k in cands.values() for c in k}
    used, got, missing = set(), {}, []
    tol = 0.8 if b.get("type") in ("design", "library") else 1.0
    lib = b.get("type") == "library"  # MB23: the chosen hero is placed first so no larger slot takes the same picture
    for s in sorted(slots, key=lambda s: (not (lib and s["id"] in p["slots"]), -(s["w"] * s["h"]))):
        pick = None
        o = p["slots"].get(s["id"])
        if o:
            c = by_ref.get(o)
            if c and fits(c, s, tol) and (live or c["source"] != "unsplash"):
                pick = c
        if not pick:
            pool = cands[KIND_OF[s["kind"]]] + {"flatlay": cands["room"], "tile": cands["flatlay"]}.get(s["kind"], [])
            if s["id"] == "hero" and b.get("type") not in ("design", "library"):  # MB23: hero comes from the board's own QA'd pool
                pool = [c for c in pool if c["source"] in ("vv", "vv_upload")]  # the hero is always our own imagery
            pick = next((c for c in pool if c["ref"] not in used and fits(c, s, tol)), None)
            if not pick and s["id"] == "hero":  # our own hero may be upscaled ≤25 % rather than leave the poster unrendered (same rule as design posters)
                pick = next((c for c in pool if c["ref"] not in used and fits(c, s, 0.8)), None)
        if pick:
            used.add(pick["ref"])
            got[s["id"]] = {**pick, "slot": s}
        else:
            missing.append({"slot": s["id"], "kind": s["kind"], "need": f"{s['w'] * DPR}×{s['h'] * DPR} px"})
    return slots, got, missing


def credit_line(got, template):
    """Compact credits so they fit one line: Pixabay names grouped; other credits trimmed (ID2: six-picture design posters)."""
    import re
    seen, pix = [], []
    for g in got.values():
        c = re.sub(r"\s*Category:[^·]*", "", g["credit"] or "").strip(" ·")
        m = re.fullmatch(r"Image by (.+) from Pixabay", c)
        if m:
            pix.append(m.group(1)) if m.group(1) not in pix else None
        elif c and c not in seen:
            seen.append(c if len(c) <= 60 else c[:57] + "…")
    if pix:
        seen.append(f"Pixabay: {', '.join(pix)}")
    if template in USES_TEX:
        seen.append("Textures: ambientCG (CC0)")
    return " · ".join(seen)


def content_hash(p, got):
    blob = json.dumps({"t": p["template"], "ti": p["title"], "s": p["subtitle"], "p": p["palette"], "m": p["mood_words"], "a": {k: v["ref"] for k, v in sorted(got.items())}}, sort_keys=True)
    return hashlib.sha256(blob.encode()).hexdigest()[:16]


async def editorial_board(code):
    b = await db.boards.find_one({"code": code, "type": {"$in": ["editorial", "design", "library"]}}, {"_id": 0})
    if not b:
        raise AppError(404, "No such board")
    return b


@static_router.get("/{kind}/{name}", summary="Bundled OFL fonts and CC0 textures used by poster templates")
async def static(kind: str, name: str):
    base = {"fonts": os.path.join(HERE, "fonts"), "textures": os.path.join(HERE, "poster_assets", "textures")}.get(kind)
    path = os.path.join(base or "", os.path.basename(name))
    if not base or not os.path.isfile(path) or not name.endswith((".ttf", ".jpg")):
        raise AppError(404, "Not found")
    return FileResponse(path, headers={"Cache-Control": "public, max-age=604800"})


@router.get("/templates", summary="The 8 poster templates with their slots")
async def templates(user=Depends(studio)):
    return {"templates": [{"id": t, "label": lab, "about": about, "slots": PT.spec(t)} for t, lab, about in PT.TEMPLATES], "renderer": renderer_available()}


async def current_render(b, p=None, got=None, missing=None):
    """A poster is shown only while it matches the board's current pictures: the latest render whose content hash equals the current assignment.
    Older renders that no longer match are marked outdated and hidden until re-rendered."""
    p = p or poster_of(b)
    if got is None:
        _, got, missing = await assign(b, p)
    h = content_hash(p, got)
    cur = None if missing else await db.poster_renders.find_one({"board_code": b["code"], "content_hash": h}, {"_id": 0}, sort=[("rendered_at", -1)])
    q = {"board_code": b["code"], "outdated": {"$ne": True}, **({"id": {"$ne": cur["id"]}} if cur else {})}
    await db.poster_renders.update_many(q if cur is None else {**q, "rendered_at": {"$lte": cur["rendered_at"]}}, {"$set": {"outdated": True, "outdated_at": now_iso()}})
    if cur and cur.get("outdated"):
        await db.poster_renders.update_one({"id": cur["id"]}, {"$set": {"outdated": False}})
    return cur


def board_number(code):
    return code if code.startswith("MB-") else f"MB-{code}"


async def summary(b):
    p = poster_of(b)
    _, got, missing = await assign(b, p)
    last = await current_render(b, p, got, missing)
    stale = not last and await db.poster_renders.find_one({"board_code": b["code"]}, {"_id": 1})
    job = await db.poster_jobs.find_one({"board_code": b["code"]}, {"_id": 0}, sort=[("created_at", -1)])
    return {"code": b["code"], "number": board_number(b["code"]), "name": b["name"], "level": b.get("level"), "template": p["template"], "version": p["version"], "missing": missing,
            "latest": last, "job": job, "status": "Needs images" if missing else (job or {}).get("state") if job and job.get("state") in ("queued", "running", "failed", "blocked")
            else ("Ready" if last else "Outdated" if stale else "Not rendered")}


@router.get("/boards", summary="Editorial boards with poster status, latest render and Needs images")
async def boards(user=Depends(studio)):
    sig = (await db.boards.estimated_document_count(), (await db.boards.find_one({}, {"_id": 0, "updated_at": 1}, sort=[("updated_at", -1)]) or {}).get("updated_at"),
           (await db.poster_renders.find_one({}, {"_id": 0, "rendered_at": 1}, sort=[("rendered_at", -1)]) or {}).get("rendered_at"))
    if _LIST.get("sig") == sig and time.time() - _LIST["at"] < 120:  # REL3: the poster list is cached until a board / render changes (≤ 2 min)
        return _LIST["out"]
    if _LIST.get("sig") == sig:  # REL3: nothing changed, only the 2 min passed → answer now, refresh behind (a cold list took ~2–5 s under load)
        if not (_LIST.get("task") and not _LIST["task"].done()):
            async def refresh():
                _LIST.update(out=await _boards(), at=time.time())
            _LIST["task"] = asyncio.create_task(refresh())
        return _LIST["out"]
    out = await _boards()
    _LIST.update(sig=sig, at=time.time(), out=out)
    return out


_LIST = {"at": 0.0}


async def _boards():
    rows = await db.boards.find({"type": {"$in": ["editorial", "design", "library"]}}, {"_id": 0}).sort("code", 1).to_list(5000)
    gate = asyncio.Semaphore(16)  # REL3: summaries side by side (was one after another: ~3.7 s for the poster list)

    async def one(b):
        async with gate:
            return await summary(b)
    return {"boards": await asyncio.gather(*(one(b) for b in rows)), "renderer": renderer_available()}


@router.get("/needs-images", summary="Boards whose current template has slots with no suitable picture (REQ-669)")
async def needs_images(user=Depends(studio)):
    out = []
    async for b in db.boards.find({"type": {"$in": ["editorial", "design", "library"]}}, {"_id": 0}).sort("code", 1):
        _, _, missing = await assign(b, poster_of(b))
        if missing:
            out.append({"code": b["code"], "name": b["name"], "template": poster_of(b)["template"], "missing": missing})
    return {"boards": out}


@router.get("/boards/{code}", summary="One board's poster (v2 data, slot assignment, versions)")
async def board(code: str, template: Optional[str] = None, user=Depends(studio)):
    b = await editorial_board(code)
    p = poster_of(b)
    saved_template = p["template"]
    if template:
        if template not in PT.TEMPLATE_IDS:
            raise AppError(400, "Unknown template")
        p["template"] = template
    slots, got, missing = await assign(b, p)
    renders = await db.poster_renders.find({"board_code": code}, {"_id": 0}).sort("rendered_at", -1).to_list(50)
    jobs = await db.poster_jobs.find({"board_code": code}, {"_id": 0}).sort("created_at", -1).limit(10).to_list(10)
    return {"code": code, "poster": p, "saved_template": saved_template, "data": board_data(b, p), "slots": slots, "missing": missing, "credit_line": credit_line(got, p["template"]),
            "assigned": {k: {x: v[x] for x in ("ref", "caption", "credit", "source", "w", "h")} for k, v in got.items()}, "renders": renders, "jobs": jobs, "renderer": renderer_available()}


@router.get("/boards/{code}/preview", response_class=HTMLResponse, summary="Live template preview (HTML; Unsplash hotlinked with credit, VV and stored pictures via /api/media)")
async def preview(code: str, request: Request, template: Optional[str] = None, user=Depends(studio)):
    b = await editorial_board(code)
    p = poster_of(b)
    if template:
        if template not in PT.TEMPLATE_IDS:
            raise AppError(400, "Unknown template")
        p["template"] = template
    _, got, _ = await assign(b, p, live=True)
    base = ""  # root-relative: the iframe is served from the studio's own origin, so session cookie + fonts just work
    assets = {}
    for k, g in got.items():
        src = (g.get("display") or {}).get("src") if g["source"] == "unsplash" else f"{base}/api/media/{g['asset_id']}/large"
        assets[k] = {"src": src, "fx": g["fx"], "fy": g["fy"], "caption": g["caption"]}
    data = {**board_data(b, p), "credit_line": credit_line(got, p["template"])}
    data.update({k: f"{base}/api/public/posters/static/textures/{v}" for k, v in TEXTURES.items()})
    return HTMLResponse(PT.page(p["template"], data, assets, f"{base}/api/public/posters/static/fonts", mode="live"))


class Swatch(BaseModel):
    name: str = Field(min_length=1, max_length=40)
    hex: str = Field(pattern=r"^#[0-9A-Fa-f]{6}$")


class PosterIn(BaseModel):
    template: Optional[str] = None
    title: Optional[str] = Field(default=None, min_length=1, max_length=60)
    subtitle: Optional[str] = Field(default=None, max_length=90)
    palette: Optional[List[Swatch]] = Field(default=None, min_length=3, max_length=6)
    mood_words: Optional[List[str]] = Field(default=None, max_length=6)
    slots: Optional[dict] = None


def spawn_worker():
    subprocess.Popen([sys.executable, os.path.join(HERE, "posters_render.py"), "work"], cwd=HERE, stdout=open("/tmp/poster_worker.log", "a"),
                     stderr=subprocess.STDOUT, start_new_session=True)


async def enqueue(b, p, by):
    if not renderer_available():
        raise AppError(409, "Rendering runs in the studio workspace")
    jid = f"pj_{b['code']}_v{p['version']}_{p['template']}"
    await db.poster_jobs.update_one({"id": jid}, {"$setOnInsert": {"id": jid, "board_code": b["code"], "version": p["version"], "template": p["template"], "by": by, "created_at": now_iso(), "attempts": 0},
                                                  "$set": {"state": "queued"}}, upsert=True)
    w = await db.poster_worker.find_one({"id": "worker"}) or {}
    alive = False
    if w.get("pid"):
        try:
            os.kill(w["pid"], 0)
            alive = w.get("state") == "running"
        except OSError:
            alive = False
    if not alive:
        spawn_worker()
    return jid


@router.put("/boards/{code}", summary="Change a board's poster (template, title, palette, mood words, slot overrides) → new version, re-render; previous versions kept")
async def update(code: str, body: PosterIn, user=Depends(studio)):
    b = await editorial_board(code)
    p = poster_of(b)
    ch = body.model_dump(exclude_none=True)
    if "template" in ch and ch["template"] not in PT.TEMPLATE_IDS:
        raise AppError(400, "Unknown template")
    if "slots" in ch:
        ids = {s["id"] for s in PT.spec(ch.get("template", p["template"]))}
        if any(k not in ids or not isinstance(v, str) or not v.startswith(("asset:", "picture:")) for k, v in ch["slots"].items()):
            raise AppError(400, "Slots map slot ids to asset:<id> or picture:<id>")
    new = {**p, **ch, "version": p["version"] + 1, "updated_at": now_iso(), "updated_by": user["name"]}
    await db.boards.update_one({"code": code, "type": {"$in": ["editorial", "design", "library"]}}, {"$set": {"poster": {k: new[k] for k in ("template", "title", "subtitle", "palette", "mood_words", "slots", "version", "updated_at", "updated_by", "room_focus")}}})
    _, _, missing = await assign(b, new)
    job = None if missing or not renderer_available() else await enqueue(b, new, user["name"])
    return {"version": new["version"], "missing": missing, "job": job, "renderer": renderer_available()}


@router.post("/boards/{code}/render", summary="Queue a render of the current poster version (preview studio workspace only)")
async def render(code: str, user=Depends(studio)):
    b = await editorial_board(code)
    p = poster_of(b)
    _, _, missing = await assign(b, p)
    if missing:
        raise AppError(409, f"Needs images: {', '.join(m['slot'] for m in missing)}")
    return {"job": await enqueue(b, p, user["name"])}


@router.get("/jobs/{jid}", summary="Render job state, QA and timings")
async def job(jid: str, user=Depends(studio)):
    j = await db.poster_jobs.find_one({"id": jid}, {"_id": 0})
    if not j:
        raise AppError(404, "No such job")
    return j


@router.get("/renders/{rid}/pdf", summary="One-page A4 print PDF of a rendered poster")
async def pdf(rid: str, user=Depends(studio)):
    from starlette.concurrency import run_in_threadpool

    from storage import get_object
    r = await db.poster_renders.find_one({"id": rid}, {"_id": 0})
    if not r:
        raise AppError(404, "No such render")
    data, _ = await run_in_threadpool(get_object, r["pdf_path"])
    return Response(data, media_type="application/pdf", headers={"Content-Disposition": f'inline; filename="{rid}.pdf"'})


async def requeue_after_restart():
    """Boot step: render jobs interrupted by a restart go back to the queue (resumable); the worker starts only where a renderer exists."""
    n = (await db.poster_jobs.update_many({"state": "running"}, {"$set": {"state": "queued"}, "$inc": {"attempts": 1}})).modified_count
    await db.poster_worker.update_one({"id": "worker"}, {"$set": {"state": "stopped"}}, upsert=True)
    q = await db.poster_jobs.count_documents({"state": "queued"})
    if q and renderer_available() and shutil.which(sys.executable):
        spawn_worker()
    return f"{n} poster jobs requeued, {q} queued, renderer {'ready' if renderer_available() else 'not on this server'}"
