"""Cycle 10a — Look films: manifest from the look's rooms / editorial board / palette, in-browser player data,
server-rendered silent MP4 (1080p H.264, cached per look revision), Studio film, Present → TV film sync."""
import os
import asyncio
import hashlib
import io
import logging
import re
import subprocess
import time
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, Response
from fastapi.concurrency import run_in_threadpool
from PIL import Image, ImageDraw, ImageFont
from pydantic import BaseModel, Field

from core import AppError, current_user, db, now_iso
from designs import AREA_SLOT, display_name
from routes_studio import roles_only

router = APIRouter(prefix="/api")
log = logging.getLogger("lookfilm")
curator = roles_only(["Owner", "Designer"], "Only the owner or a designer can attach a studio film")
front = roles_only(["Owner", "Consultant", "Front desk", "Designer"], "Only the owner, consultants, designers or front desk can present")
LEVEL = {"minimal": "Minimal", "modern": "Modern", "royal": "Luxe"}
DUR = {"title": 4.0, "room": 3.8, "detail": 3.4, "palette": 4.0, "end": 3.6}
XF = 0.8
MAX_ROOMS = 7
TASKS = {}
W, H, FPS = 1920, 1080, 24
IVORY, INK, MAROON, GOLD = (248, 243, 234), (42, 30, 26), (107, 31, 42), (176, 141, 87)
FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")


def flat_type_label(lay):
    """Canonical flat-type display label (films, PDF, public site, Present all show the layout name, e.g. '3 BHK Type C')."""
    return (lay or {}).get("name") or f"{(lay or {}).get('bhk', '')} Type {(lay or {}).get('code') or (lay or {}).get('key') or ''}".strip()


def ft(v):
    f = int(v)
    i = round((v - f) * 12)
    return f"{f}'" + (f" {i}\"" if i else "")


def words(s):
    return set(re.sub(r"[^a-z ]", " ", (s or "").lower().replace("_", " ")).split()) - {"room", "the", "and", "s"}


async def dims(aid):
    a = await db.assets.find_one({"id": aid}, {"_id": 0, "variants.large": 1, "width": 1, "height": 1})
    if not a:
        return None
    lg = (a.get("variants") or {}).get("large") or {}
    return {"asset_id": aid, "w": lg.get("w") or a.get("width"), "h": lg.get("h") or a.get("height")}


async def look(pid):
    p = await db.packages.find_one({"id": pid}, {"_id": 0})
    if not p or not p.get("active_rev"):
        raise AppError(404, "No active look with this id")
    return p, await db.package_revs.find_one({"package_id": pid, "rev": p["active_rev"]}, {"_id": 0})


async def manifest(pid):
    p, rev = await look(pid)
    st = await db.indesign_styles.find_one({"id": p["style_id"]}, {"_id": 0}) or {}
    lay = await db.layouts.find_one({"id": p["layout_id"]}, {"_id": 0}) or {}
    lr = await db.layout_revs.find_one({"layout_id": p["layout_id"], "rev": lay.get("current_rev")}, {"_id": 0, "rooms": 1}) or {}
    sizes = {r.get("id"): r.get("size") or {} for r in lr.get("rooms", [])}
    areas = {r.get("id"): r.get("area_type") for r in lr.get("rooms", [])}
    real = await design_shots(st)
    board = st.get("editorial") and await db.boards.find_one({"code": st["editorial"]}, {"_id": 0})
    bimgs = [i for i in (board or {}).get("images", []) if i.get("approved") and i.get("status") == "ready" and i.get("asset_id")]
    used = set()

    def take(pred):
        for i in bimgs:
            if i["asset_id"] not in used and pred(i):
                used.add(i["asset_id"])
                return i["asset_id"]
        return None

    level = LEVEL.get(p.get("theme"), (p.get("theme") or "").title())
    flat_type = flat_type_label(lay)
    if lay.get("sim_sig"):  # SIM2 REQ-990: plain words on new films — "Minimal · 2 BHK · <society>"
        site = await db.sites.find_one({"id": lay.get("site_id")}, {"_id": 0, "name": 1}) or {}
        flat_type = " · ".join(x for x in (lay.get("bhk"), site.get("name")) if x)
    want = {AREA_SLOT.get(a) for a in areas.values()}
    t_shot = None
    for sl in ("foyer", "dining", "tv_wall", "balcony", "study", "living"):  # title card: a picture of the design no room slide will need
        if sl in real and (sl not in want or sl == "living"):
            t_shot = await real_shot(real, sl, used)
            if t_shot:
                break
    slides = [{"kind": "title", "image": (t_shot or {}).get("image") or (await dims(take(lambda i: i["slot"] == "hero") or "") if bimgs else None),
               "title": display_name(st), "sub": f"{level} · {flat_type}", "eyebrow": f"VV Interio · {level} look", **{k: v for k, v in (t_shot or {}).items() if k != "image"}}]
    for r in rev["rooms"][:MAX_ROOMS]:
        shot = await real_shot(real, AREA_SLOT.get(areas.get(r.get("room_id")) or r.get("area_type") or ""), used)  # ID3.13: the design's real picture of this room
        if shot and shot.get("image"):
            name = r.get("name") or (r.get("area_type") or "Room").replace("_", " ").title()
            sz = sizes.get(r.get("room_id")) or {}
            slides.append({"kind": "room", "room_id": r.get("room_id"), "title": name, "caption": f"{name} · {ft(sz['L'])} × {ft(sz['W'])}" if sz.get("L") and sz.get("W") else name,
                           "sub": f"{st.get('name')} · {level}", **shot})
            continue
        aid = take(lambda i: i["kind"] == "room" and (words(i.get("caption")) & words(r.get("area_type")) or words(i.get("caption")) & words(r.get("name"))))
        if not aid and (r.get("style") or {}).get("id"):
            rs = await db.room_styles.find_one({"id": r["style"]["id"]}, {"_id": 0, "slots": 1}) or {}
            keys = [(s.get("included") or {}).get("item_key") for s in rs.get("slots", [])]
            async for it in db.items.find({"key": {"$in": [k for k in keys if k]}, "status": "approved"}, {"_id": 0, "hero_asset": 1}):
                d = await dims(it.get("hero_asset"))
                if d and (d["w"] or 0) >= 1200 and it["hero_asset"] not in used:
                    aid = it["hero_asset"]
                    used.add(aid)
                    break
        aid = aid or r.get("scene_asset")
        name = r.get("name") or (r.get("area_type") or "Room").replace("_", " ").title()
        sz = sizes.get(r.get("room_id")) or {}
        cap = f"{name} · {ft(sz['L'])} × {ft(sz['W'])}" if sz.get("L") and sz.get("W") else name
        slides.append({"kind": "room", "room_id": r.get("room_id"), "image": aid and await dims(aid), "title": name,
                       "caption": cap, "sub": f"{st.get('name')} · {level}", **{k: v for k, v in (shot or {}).items() if k == "live"}})
    while sum(DUR[s["kind"]] for s in slides) + DUR["palette"] + DUR["end"] - XF * (len(slides) + 1) < 20:
        aid = take(lambda i: i["kind"] in ("product", "room", "flatlay"))
        if not aid:
            break
        slides.append({"kind": "detail", "image": await dims(aid), "title": display_name(st), "sub": level})
    flat = take(lambda i: i["kind"] == "flatlay") or take(lambda i: True)
    slides.append({"kind": "palette", "image": flat and await dims(flat), "title": "Palette", "colors": st.get("palette") or [], "sub": board and board.get("name")})
    slides.append({"kind": "end", "title": "VV Interio", "sub": f"{st.get('name')} · {level} · {flat_type} · Look rev {p['active_rev']}"})
    for s in slides:
        s["dur"] = DUR[s["kind"]]
    short = 20 - (sum(s["dur"] for s in slides) - XF * (len(slides) - 1))
    if short > 0:  # QA1: designs with few pictures (ID2) ran 13–19 s; hold every slide a little longer so a film is never under 20 s
        for s in slides:
            s["dur"] = round(s["dur"] + short / len(slides), 2)
    total = round(sum(s["dur"] for s in slides) - XF * (len(slides) - 1), 1)
    sf = p.get("studio_film_id") and await db.films.find_one({"id": p["studio_film_id"], "archived": {"$ne": True}}, {"_id": 0, "id": 1, "video_id": 1, "title": 1})
    return {"package_id": pid, "rev": p["active_rev"], "style_id": p["style_id"], "style": st.get("name"), "level": level, "flat_type": flat_type,
            "palette": st.get("palette") or [], "board": board and board.get("code"), "slides": slides, "crossfade": XF, "total_s": total,
            "studio_film": sf or None}


async def design_shots(st):
    """ID3.13: the design's own room pictures, per room slot (stored copies go into the MP4; Unsplash is only shown live in the player)."""
    from designs import pic_map
    rooms = st.get("rooms") or {}
    pics = await pic_map([x for v in rooms.values() for x in v])
    return {slot: [pics[x] for x in ids if x in pics] for slot, ids in rooms.items()}


def _credit(p):
    c = p.get("credit") or {}
    if p["source"] == "unsplash":
        return f"Photo by {c.get('name')} on Unsplash"
    return c.get("text") or " · ".join(x for x in (c.get("name"), (p.get("licence") or {}).get("label")) if x)


async def real_shot(real, slot, used):
    from designs import BEDROOMS
    cands = real.get(slot) or ([p for b in BEDROOMS for p in real.get(b, [])] if slot in BEDROOMS else [])
    for p in cands:
        if p["source"] != "unsplash" and p.get("asset_id") and p["asset_id"] not in used:
            d = await dims(p["asset_id"])
            if d and (d["w"] or 0) >= 800:
                used.add(p["asset_id"])
                return {"image": {**d, "picture_id": p["id"]}, "credit": _credit(p), **({"label": p["ai_label"]} if p.get("ai_label") else {})}
    for p in cands:
        if p["source"] == "unsplash" and (p.get("display") or {}).get("src") and p["id"] not in used:
            used.add(p["id"])
            w = min(2000, p.get("width") or 2000)
            return {"live": {"src": p["display"]["src"], "w": w, "h": round((p.get("height") or 1333) * w / max(1, p.get("width") or 2000)), "picture_id": p["id"], "credit": _credit(p)}}
    return None


# ---------- MP4 rendering ----------
def _font(name, size):
    return ImageFont.truetype(f"{FONTS}/{name}", size)


def _wrap(d, text, font, width):
    lines, cur = [], ""
    for w in (text or "").split():
        t = f"{cur} {w}".strip()
        if d.textlength(t, font=font) <= width or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    return lines + ([cur] if cur else [])


def _panel(s):
    """Text overlay (RGBA, transparent) for the right panel — composited separately so captions can be staggered."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    serif, sans, sans6 = "Cormorant_Garamond_wght_500.ttf", "Manrope_wght_400.ttf", "Manrope_wght_600.ttf"
    if s["kind"] == "end":
        return im
    x, y = 1400, 300
    d.line([(x, y - 40), (x + 80, y - 40)], fill=GOLD, width=3)
    if s.get("eyebrow"):
        d.text((x, y - 20), s["eyebrow"].upper(), font=_font(sans6, 24), fill=GOLD)
        y += 40
    big = _font(serif, 92 if s["kind"] == "title" else 80)
    for ln in _wrap(d, s.get("title"), big, 470)[:3]:
        d.text((x, y), ln, font=big, fill=MAROON)
        y += 98
    if s["kind"] == "room" and "·" in s.get("caption", ""):
        d.text((x, y + 6), s["caption"].split("·", 1)[1].strip(), font=_font(sans6, 40), fill=INK)
        y += 70
    if s["kind"] == "palette":
        for k, c in enumerate(s.get("colors", [])[:6]):
            cx, cy = x + 45 + (k % 3) * 150, y + 70 + (k // 3) * 150
            d.ellipse([cx - 55, cy - 55, cx + 55, cy + 55], fill=c, outline=(230, 222, 210), width=3)
        y += 330
    if s.get("sub"):
        for ln in _wrap(d, s["sub"], _font(sans, 30), 470)[:2]:
            d.text((x, y + 10), ln, font=_font(sans, 30), fill=(110, 96, 88))
            y += 42
    if s.get("credit") and s.get("image"):  # licence credit of the stored picture (CC BY / Pixabay / VV)
        for k, ln in enumerate(_wrap(d, s["credit"][:160], _font(sans, 20), 470)[:3]):
            d.text((x, 960 + k * 26), ln, font=_font(sans, 20), fill=(130, 118, 108))
    if s.get("label") and s.get("image"):
        d.text((x, 920), s["label"].upper(), font=_font(sans6, 18), fill=(28, 110, 158))
    return im


def _end_layer(s, logo):
    im = Image.new("RGB", (W, H), IVORY)
    if logo:
        lg = Image.open(io.BytesIO(logo)).convert("RGBA")
        lg.thumbnail((760, 420))
        im.paste(lg, ((W - lg.width) // 2, 330 - lg.height // 2 + 60), lg)
    d = ImageDraw.Draw(im)
    f = _font("Manrope_wght_400.ttf", 32)
    t = s.get("sub") or ""
    d.text(((W - d.textlength(t, font=f)) / 2, 700), t, font=f, fill=(110, 96, 88))
    d.line([(W / 2 - 50, 670), (W / 2 + 50, 670)], fill=GOLD, width=3)
    return im


def _frame(layer, img, u, k):
    if img is None:
        return layer
    w, h = img.size
    s1 = min(1.0, 1260 / w, 1000 / h)
    s0 = s1 / 1.06
    e = u * u * (3 - 2 * u)
    sc = s0 + (s1 - s0) * (e if k % 2 == 0 else 1 - e)
    rw, rh = max(1, round(w * sc)), max(1, round(h * sc))
    r = img.resize((rw, rh), Image.BILINEAR)
    dx = round((-14 + 28 * e) * (1 if k % 2 else -1))
    out = layer.copy()
    out.paste(r, (40 + (1260 - rw) // 2 + dx, 40 + (1000 - rh) // 2))
    return out


def _text(fr, overlay, alpha):
    """Old caption fades out in the first half of the cross-fade, the new one fades in during the second half (never overlapping)."""
    if alpha <= 0:
        return fr
    ov = overlay
    if alpha < 1:
        r, g, b, al = overlay.split()
        ov = Image.merge("RGBA", (r, g, b, al.point(lambda v: int(v * alpha))))
    out = fr.convert("RGBA")
    out.alpha_composite(ov)
    return out.convert("RGB")


RENDERER = 4  # ID3.13: films rebuilt from the design's real stored pictures (older MP4s become outdated)


def render_sync(m, images, logo, progress):
    import imageio_ffmpeg
    layers, imgs, texts = [], [], []
    for s in m["slides"]:
        layers.append(_end_layer(s, logo) if s["kind"] == "end" else Image.new("RGB", (W, H), IVORY))
        texts.append(None if s["kind"] == "end" else _panel(s))
        b = s.get("image") and images.get(s["image"]["asset_id"])
        imgs.append(Image.open(io.BytesIO(b)).convert("RGB") if b else None)
    starts, t = [], 0.0
    for s in m["slides"]:
        starts.append(t)
        t += s["dur"] - XF
    total = t + XF
    n = int(total * FPS)
    import tempfile
    tmp = tempfile.NamedTemporaryFile(suffix=".mp4", delete=False).name
    proc = subprocess.Popen([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                             "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "24", "-tune", "film", "-pix_fmt", "yuv420p", "-movflags", "+faststart", tmp],
                            stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    for f in range(n):
        tt = f / FPS
        i = max(k for k, st in enumerate(starts) if st <= tt)
        dur = m["slides"][i]["dur"]
        fr = _frame(layers[i], imgs[i], min(1, (tt - starts[i]) / dur), i)
        a = (tt - starts[i]) / XF
        if i > 0 and a < 1:
            prev = _frame(layers[i - 1], imgs[i - 1], min(1, (tt - starts[i - 1]) / m["slides"][i - 1]["dur"]), i - 1)
            fr = Image.blend(prev, fr, a)
            if texts[i - 1] is not None and a < 0.5:
                fr = _text(fr, texts[i - 1], 1 - 2 * a)
        if texts[i] is not None and (i == 0 or a >= 0.5):
            fr = _text(fr, texts[i], 1 if i == 0 else min(1, 2 * a - 1))
        proc.stdin.write(fr.tobytes())
        if f % 48 == 0:
            progress(round(100 * f / n))
    proc.stdin.close()
    err = proc.stderr.read().decode()[-300:]
    proc.wait()
    if proc.returncode:
        raise RuntimeError(f"ffmpeg failed: {err}")
    import os
    data = open(tmp, "rb").read()
    os.unlink(tmp)
    return data, round(total, 1)


def _progress_cb(fid):
    from brand import _sync_db
    return lambda pct: _sync_db().look_films.update_one({"id": fid}, {"$set": {"progress": pct}})


async def render_job(fid):
    from media import _serve
    from storage import put_object
    from brand import logo_png_sync
    job = await db.look_films.find_one({"id": fid}, {"_id": 0})
    t0 = time.time()
    try:
        await db.look_films.update_one({"id": fid}, {"$set": {"status": "rendering", "progress": 0, "started_at": now_iso()}})
        m = await manifest(job["package_id"])
        images = {}
        for s in m["slides"]:
            if s.get("image"):
                images[s["image"]["asset_id"]] = (await _serve(s["image"]["asset_id"], "large"))[0]
        logo = await run_in_threadpool(logo_png_sync, "light", 760)
        data, secs = await run_in_threadpool(render_sync, m, images, logo, _progress_cb(fid))
        path = f"vv-interio/films/{job['package_id']}/r{job['rev']}-{hashlib.sha256(data).hexdigest()[:10]}.mp4"
        await run_in_threadpool(put_object, path, data, "video/mp4")
        await db.look_films.update_one({"id": fid}, {"$set": {"status": "ready", "progress": 100, "path": path, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
                                                             "duration_s": secs, "render_s": round(time.time() - t0, 1), "finished_at": now_iso(), "renderer": RENDERER}})
    except Exception as e:  # noqa: BLE001
        log.exception("film render failed")
        await db.look_films.update_one({"id": fid}, {"$set": {"status": "failed", "error": str(e)[:200]}})


def start(fid):
    if TASKS.get(fid) and not TASKS[fid].done():
        return
    TASKS[fid] = asyncio.create_task(render_job(fid))


async def resume_on_startup():
    async for j in db.look_films.find({"status": {"$in": ["queued", "rendering"]}}, {"_id": 0, "id": 1}):
        start(j["id"])


async def film_status(pid, rev):
    await db.look_films.update_many({"package_id": pid, "status": "ready", "$or": [{"rev": {"$ne": rev}}, {"renderer": {"$ne": RENDERER}}]},
                                    {"$set": {"status": "outdated", "outdated_at": now_iso()}})
    j = await db.look_films.find_one({"id": f"{pid}:{rev}"}, {"_id": 0, "path": 0})
    j = j or {"id": f"{pid}:{rev}", "status": "not rendered", "progress": 0}
    if j["status"] != "ready":  # ID3.13: the previous MP4 stays downloadable until the new one is ready
        prev = await previous_film(pid)
        if prev:
            j["previous"] = {"renderer": prev.get("renderer"), "rev": prev.get("rev"), "finished_at": prev.get("finished_at")}
    return j


async def previous_film(pid):
    return await db.look_films.find_one({"package_id": pid, "path": {"$exists": True, "$ne": None}}, {"_id": 0}, sort=[("finished_at", -1)])


# ---------- routes ----------
@router.get("/looks/{pid}/film", summary="Look film manifest (no prices): title card, one shot per room with size caption, palette card, end card + MP4 status")
async def get_film(pid: str, user=Depends(current_user)):
    m = await manifest(pid)
    return {**m, "mp4": await film_status(pid, m["rev"])}


@router.post("/looks/{pid}/film/render", summary="Render the MP4 for the current revision (background job; reused once ready)")
async def render(pid: str, user=Depends(current_user)):
    p, _ = await look(pid)
    j = await film_status(pid, p["active_rev"])
    if j["status"] in ("ready", "queued", "rendering"):
        return j
    fid = f"{pid}:{p['active_rev']}"
    await db.look_films.update_one({"id": fid}, {"$set": {"id": fid, "package_id": pid, "rev": p["active_rev"], "status": "queued", "progress": 0, "requested_by": user["name"],
                                                         "requested_at": now_iso(), "error": None}}, upsert=True)
    start(fid)
    return await film_status(pid, p["active_rev"])


@router.get("/looks/{pid}/film/mp4", summary="Download the cached MP4 for the current revision (409 while it is being prepared)")
async def mp4(pid: str, user=Depends(current_user)):
    from storage import get_object
    p, _ = await look(pid)
    j = await db.look_films.find_one({"id": f"{pid}:{p['active_rev']}", "status": "ready"}, {"_id": 0}) or await previous_film(pid)
    if not j:
        raise AppError(409, "The film is being prepared — tap Download film again in a moment")
    data, _ = await run_in_threadpool(get_object, j["path"])
    st = await db.indesign_styles.find_one({"id": p["style_id"]}, {"_id": 0, "name": 1}) or {}
    name = re.sub(r"[^A-Za-z0-9]+", "-", f"VV-Interio-{st.get('name', 'look')}-{p['theme']}-r{p['active_rev']}").strip("-")
    return Response(content=data, media_type="video/mp4", headers={"Content-Disposition": f'attachment; filename="{name}.mp4"', "X-Film-Sha256": j["sha256"],
                                                                     "X-Film-Current": "1" if j.get("status") == "ready" and j.get("renderer") == RENDERER else "0"})


class StudioFilmIn(BaseModel):
    film_id: Optional[str] = None


@router.patch("/looks/{pid}/studio-film", summary="Owner / Designer: attach (or detach with null) a Films-library YouTube film as this look's Studio film")
async def studio_film(pid: str, b: StudioFilmIn, user=Depends(curator)):
    await look(pid)
    if b.film_id and not await db.films.find_one({"id": b.film_id, "archived": {"$ne": True}}):
        raise AppError(404, "Film not found in the Films library")
    await db.packages.update_one({"id": pid}, {"$set": {"studio_film_id": b.film_id, "studio_film_by": user["name"], "studio_film_at": now_iso()}})
    return (await manifest(pid))["studio_film"] or {"detached": True}


class FilmSyncIn(BaseModel):
    package_id: Optional[str] = None
    playing: bool = False
    pos: float = Field(default=0, ge=0, le=60)


@router.post("/present/{sid}/film", summary="Tablet → TV: film play / pause / position (TV mirrors within 1.5 s); package_id null closes the film")
async def present_film(sid: str, b: FilmSyncIn, user=Depends(front)):
    s = await db.present_sessions.find_one({"id": sid}, {"_id": 0, "ended_at": 1})
    if not s:
        raise AppError(404, "Meeting not found")
    if s.get("ended_at"):
        raise AppError(409, "This meeting has ended")
    if b.package_id:
        await look(b.package_id)
    await db.present_sessions.update_one({"id": sid}, {"$set": {"film": b.package_id and {"package_id": b.package_id, "playing": b.playing, "pos": b.pos, "at": now_iso()}}})
    return {"ok": True}


async def tv_film(s):
    """Public-safe film block for the TV state (manifest has no prices; assets are added to the TV allow-list by the caller)."""
    f = s.get("film")
    if not f:
        return None
    try:
        m = await manifest(f["package_id"])
    except AppError:
        return None
    pos = f["pos"] + ((datetime.now(timezone.utc) - datetime.fromisoformat(f["at"])).total_seconds() if f["playing"] else 0)
    m.pop("studio_film", None)
    return {"manifest": m, "playing": f["playing"] and pos < m["total_s"], "pos": round(min(pos, m["total_s"]), 2)}
