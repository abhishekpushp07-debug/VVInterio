"""FM1 — Films & walkthroughs hub: one library of videos (PRES1 YouTube films, untouched) and walkthroughs / 360 tours pasted as links,
linked per level with the PRES1 most-specific-wins rule, played inside a VV frame, link health and opens / minutes. Free: no AI anywhere."""
import asyncio
import json
import re
from datetime import datetime, timedelta, timezone
from typing import List, Optional
from urllib.parse import urlparse

import httpx
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

import families as FAM
import meetings as M
from core import AppError, db, now_iso
from sites import uid

_bg = set()
router = APIRouter(prefix="/api/fm1", tags=["FM1 films & walkthroughs"])
UA = {"User-Agent": "Mozilla/5.0 (VV Interio link check)"}
PROVIDERS = [("YouTube", r"(^|\.)(youtube\.com|youtu\.be|youtube-nocookie\.com)$"), ("Vimeo", r"(^|\.)vimeo\.com$"), ("chatgpt.site", r"\.chatgpt\.site$"),
             ("Matterport", r"(^|\.)matterport\.com$"), ("Kuula", r"(^|\.)kuula\.co$"), ("Google Drive", r"^drive\.google\.com$")]
TYPES = ("Walkthrough", "360 tour", "Video")
BUSTING = re.compile(r"(window\.)?top\.location(\.href)?\s*=[^=]|parent\.location(\.href)?\s*=[^=]|top\.location\.replace\(", re.I)  # an actual escape, not a mere top/self comparison
PLAYS = "Plays inside VV"
BLOCKS = "This site blocks playing inside other apps — it will open full screen"


def provider(url):
    host = (urlparse(url).hostname or "").lower()
    return next((n for n, rx in PROVIDERS if re.search(rx, host)), "Other")


def embed_src(url, prov):
    """The address the VV frame plays — never carries family data (REQ-900)."""
    if prov == "Vimeo":
        m = re.search(r"vimeo\.com/(?:video/)?(\d+)", url)
        return f"https://player.vimeo.com/video/{m.group(1)}" if m else url
    if prov == "Google Drive":
        m = re.search(r"/d/([\w-]+)", url) or re.search(r"[?&]id=([\w-]+)", url)
        return f"https://drive.google.com/file/d/{m.group(1)}/preview" if m else url
    return url


def clean_url(url):
    url = (url or "").strip()
    p = urlparse(url)
    if p.scheme != "https" or not p.hostname:
        raise AppError(400, "Paste a full https:// link", fields=["url"])
    return url


TRUSTED = {"Matterport", "Vimeo", "Google Drive", "Kuula"}  # their player / share links are made to be embedded; bot walls (403) answer our checker


def verdict(prov, url, info):
    """embed + health from one inspect(): a bot wall (401/403/429) is not a broken link; trusted players embed unless the link is gone."""
    st = info["status"]
    walled = st in (401, 403, 429)
    emb = info["embed"]
    if prov in TRUSTED and (walled or 200 <= st < 400) and not (prov == "Kuula" and "/share/" not in url and "/tour/" not in url):
        emb = {"ok": True, "message": PLAYS, "reason": "" if not walled else f"player link (checker saw HTTP {st})"}
    elif walled:
        emb = {**emb, "reason": f"HTTP {st} to our checker"}
    return {**emb, "checked_at": now_iso()}, {"ok": walled or 0 < st < 400, "status": st, "checked_at": now_iso()}


async def public_host(host):
    """The checker only fetches public internet hosts (no studio-internal addresses)."""
    import ipaddress
    import socket
    try:
        infos = await asyncio.get_running_loop().getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    except OSError:
        return False
    return all(ipaddress.ip_address(i[4][0]).is_global for i in infos)


def rooms_json(text):
    """chatgpt.site tours embed `rooms=[{"name": …, "short": …}, …]`; ?room=N is 1-based in that order."""
    m = re.search(r"rooms\s*=\s*\[", text)
    if not m:
        return []
    i, depth = m.end() - 1, 0
    for j in range(i, min(len(text), i + 200000)):
        depth += {"[": 1, "]": -1}.get(text[j], 0)
        if depth == 0:
            try:
                rows = json.loads(text[i:j + 1])
            except ValueError:
                return []
            return [str(r.get("short") or r.get("name") or "").strip()[:40] for r in rows if isinstance(r, dict)]
    return []


async def detect_rooms(url, prov):
    """Pre-fill room chips (REQ-889) from the tour's own room list — page first, then its same-site scripts."""
    if prov != "chatgpt.site" or not await public_host(urlparse(url).hostname):
        return []
    try:
        async with httpx.AsyncClient(timeout=10, follow_redirects=True, headers=UA) as c:
            page = await c.get(url)
            names = rooms_json(page.text)
            for src in re.findall(r'<script[^>]+src=["\']([^"\']+)', page.text)[:6]:
                if names:
                    break
                u = httpx.URL(str(page.url)).join(src)
                if u.host == page.url.host:
                    names = rooms_json((await c.get(u)).text)
    except httpx.HTTPError:
        return []
    base = url.split("?")[0]
    return [{"name": n, "url": f"{base}?room={i}"} for i, n in enumerate(names, 1) if n][:30]


FILE_EXT = (".pdf", ".jpg", ".jpeg", ".png")
FILE_MAX = 25 * 1024 * 1024


async def detect_files(url, skip=()):
    """FM1b REQ-904: files the tour links for download — <a href> PDF / JPG / PNG on the page, plus PDF names in its same-site scripts — copied to Object Storage."""
    if not await public_host(urlparse(url).hostname):
        return []
    from storage import APP_NAME, put_object
    from starlette.concurrency import run_in_threadpool
    found, out = [], []
    try:
        async with httpx.AsyncClient(timeout=20, follow_redirects=True, headers=UA) as c:
            page = await c.get(url)
            base = httpx.URL(str(page.url))
            found += [h for h in re.findall(r'<a\b[^>]*\bhref=["\']([^"\'#?]+)', page.text, re.I) if h.lower().endswith(FILE_EXT)]
            for src in re.findall(r'<script[^>]+src=["\']([^"\']+)', page.text)[:6]:
                u = base.join(src)
                if u.host == base.host:
                    found += re.findall(r'["\']([\w./-]+\.pdf)["\']', (await c.get(u)).text, re.I)
            seen = set()
            for h in found:
                u = base.join(h)
                if u.host != base.host or str(u) in seen or str(u) in skip or len(out) >= 8:
                    continue
                seen.add(str(u))
                r = await c.get(u)
                if not await public_host(r.url.host):  # a redirect must not lead the checker inside the studio network
                    continue
                data = r.content
                import meetings
                mime = meetings.sniff(data, h)
                if r.status_code != 200 or len(data) > FILE_MAX or mime not in ("application/pdf", "image/jpeg", "image/png"):
                    continue
                name = re.sub(r"[^\w.-]+", "_", u.path.rsplit("/", 1)[-1])[:120]
                fid = uid()
                path = (await run_in_threadpool(put_object, f"{APP_NAME}/tour-files/{fid}-{name}", data, mime))["path"]
                out.append({"id": fid, "name": name, "mime": mime, "bytes": len(data), "path": path, "src_url": str(u), "saved_at": now_iso()})
    except httpx.HTTPError:
        pass
    return out


async def inspect(url):
    """3 tries with backoff before a link counts as unreachable / broken (a site that blinks once is not broken)."""
    for wait in (1, 3, 0):
        out = await inspect_once(url)
        if out["status"] and out["status"] < 500:
            return out
        if wait:
            await asyncio.sleep(wait)
    return out


async def inspect_once(url):
    """Title + cover from the page, link health, and whether the site lets other apps frame it (headers + frame-busting code)."""
    out = {"status": 0, "title": "", "cover": "", "embed": {"ok": False, "message": BLOCKS, "reason": "not reachable"}}
    if not await public_host(urlparse(url).hostname):
        return out
    try:
        async with httpx.AsyncClient(timeout=10, follow_redirects=True, headers=UA) as c:
            r = await c.get(url)
    except httpx.HTTPError as e:
        out["reason"] = type(e).__name__
        return out
    if not await public_host(r.url.host):
        return out
    out["status"] = r.status_code
    body = r.text[:400000] if "html" in r.headers.get("content-type", "") else ""
    meta = lambda k: (re.search(rf'<meta[^>]+(?:property|name)=["\']{k}["\'][^>]+content=["\']([^"\']+)', body, re.I) or  # noqa: E731
                      re.search(rf'<meta[^>]+content=["\']([^"\']+)["\'][^>]+(?:property|name)=["\']{k}["\']', body, re.I))
    t = meta("og:title") or re.search(r"<title[^>]*>([^<]{1,200})</title>", body, re.I)
    out["title"] = (t.group(1).strip() if t else "")[:140]
    img = meta("og:image")
    out["cover"] = httpx.URL(str(r.url)).join(img.group(1)).__str__() if img else ""
    xfo = r.headers.get("x-frame-options", "").lower()
    csp = r.headers.get("content-security-policy", "").lower()
    fa = re.search(r"frame-ancestors([^;]*)", csp)
    why = ("X-Frame-Options: " + xfo) if xfo in ("deny", "sameorigin") or xfo.startswith("allow-from") else \
          ("frame-ancestors" + fa.group(1)) if fa and "*" not in fa.group(1) else ("frame-busting script" if BUSTING.search(body) else "")
    if r.status_code >= 400:
        why = f"HTTP {r.status_code}"
    out["embed"] = {"ok": not why, "message": PLAYS if not why else BLOCKS, "reason": why}
    return out


class TourIn(BaseModel):
    url: str
    type: Optional[str] = None
    title: Optional[str] = None


class Room(BaseModel):
    name: str = Field(max_length=40)
    url: str


class TourPatch(BaseModel):
    title: Optional[str] = Field(default=None, max_length=140)
    type: Optional[str] = None
    rooms: Optional[List[Room]] = None
    archived: Optional[bool] = None


def tour_out(t):
    return {"media": "tour", **t, "src": embed_src(t["url"], t["provider"]), "rooms": [{**r, "src": embed_src(r["url"], t["provider"])} for r in t.get("rooms") or []],
            "files": [{k: f[k] for k in ("id", "name", "mime", "bytes")} for f in t.get("files") or []]}


def film_item(f):
    return {"media": "film", "id": f["id"], "type": "Video", "provider": "YouTube", "title": f.get("title") or "", "cover": f.get("thumbnail") or "",
            "url": f"https://www.youtube.com/watch?v={f['video_id']}", "embed": {"ok": True, "message": PLAYS}, "health": {"ok": True},
            "opens": f.get("plays", 0), "seconds": f.get("watch_seconds", 0)}


async def create_tour(url, typ=None, title=None, by="Staff"):
    url = clean_url(url)
    old = await db.tours.find_one({"url": url, "archived": False}, {"_id": 0})
    if old:
        return old
    prov = provider(url)
    info = await inspect(embed_src(url, prov))
    emb, health = verdict(prov, url, info)
    t = {"id": uid(), "url": url, "provider": prov, "type": typ if typ in TYPES else ("360 tour" if prov == "Kuula" else "Video" if prov in ("Vimeo", "Google Drive") else "Walkthrough"),
         "title": (title or (info["title"] if info["status"] < 400 else "") or urlparse(url).hostname)[:140], "cover": info["cover"], "rooms": await detect_rooms(url, prov),
         "embed": emb, "health": health, "opens": 0, "seconds": 0, "archived": False,
         "added_by": by, "created_at": now_iso()}
    t["files"] = await detect_files(url) if 0 < info["status"] < 400 else []
    await db.tours.insert_one(dict(t))
    if not t["cover"] and emb["ok"]:
        asyncio.create_task(auto_cover(t["id"], embed_src(url, prov)))
    return t


async def auto_cover(tid, src):
    """REQ-887: no og:image → a Chromium screenshot of the tour's first frame (preview studio only; skipped where no browser is installed)."""
    import posters
    if not posters.renderer_available():
        return
    try:
        from playwright.async_api import async_playwright
        from media import make_asset
        from starlette.concurrency import run_in_threadpool
        async with async_playwright() as pw:
            b = await pw.chromium.launch(executable_path=posters.chrome_path(), args=["--no-sandbox", "--disable-dev-shm-usage"])
            p = await b.new_page(viewport={"width": 1280, "height": 720})
            await p.goto(src, wait_until="load", timeout=20000)
            await p.wait_for_timeout(5000)
            png = await p.screenshot(type="jpeg", quality=82)
            await b.close()
        a = await run_in_threadpool(make_asset, "fm1", f"cover-{tid}", png, "image/jpeg", {"title": "Walkthrough cover"})
        await db.assets.update_one({"id": a["id"]}, {"$setOnInsert": a}, upsert=True)
        await db.tours.update_one({"id": tid}, {"$set": {"cover_asset": a["id"]}})
    except Exception:  # a cover is a nicety; the tour plays without it
        return


@router.get("/library", summary="All videos (PRES1 films) and walkthroughs / 360 tours with provider, cover, embed result, health and 'Plays for N flats'")
async def library(user=Depends(FAM.film_admin)):
    stale_check()
    films = [{**film_item(f), "plays_for": await M.plays_for(f["id"])} async for f in db.films.find({"archived": False}, {"_id": 0}).sort("created_at", -1)]
    tours = [{**tour_out(t), "plays_for": await tour_plays_for(t["id"]), "flat_types": await linked_types(t["id"])}
             async for t in db.tours.find({"archived": False}, {"_id": 0}).sort("created_at", -1)]
    return {"items": tours + films}


async def linked_types(tid):
    ids = await db.tour_links.distinct("target_id", {"tour_id": tid, "kind": "flat_type"})
    return [{"id": x["id"], "code": x.get("code"), "name": x.get("name")} async for x in db.layouts.find({"id": {"$in": ids}}, {"_id": 0, "id": 1, "code": 1, "name": 1})]


async def tour_file(tid, fid):
    t = await db.tours.find_one({"id": tid}, {"_id": 0, "files": 1})
    f = next((x for x in (t or {}).get("files") or [] if x["id"] == fid), None)
    if not f:
        raise AppError(404, "File not found")
    from storage import get_object
    from starlette.concurrency import run_in_threadpool
    return f, (await run_in_threadpool(get_object, f["path"]))[0]


@router.get("/tours/{tid}/files/{fid}", summary="Download a tour file (our stored copy) as an attachment — the meeting stays where it is")
async def get_tour_file(tid: str, fid: str, user=Depends(FAM.front)):
    from fastapi import Response
    f, data = await tour_file(tid, fid)
    return Response(data, media_type=f["mime"], headers={"Content-Disposition": f'attachment; filename="{f["name"]}"', "Cache-Control": "private, max-age=3600"})


class UsePlan(BaseModel):
    layout_id: str


@router.post("/tours/{tid}/files/{fid}/use-as-plan", summary="Use a tour file as a flat type's 2D plan (replaces today's; the old one stays in the plan history)")
async def use_as_plan(tid: str, fid: str, b: UsePlan, user=Depends(FAM.film_admin)):
    if not await db.layouts.find_one({"id": b.layout_id}, {"_id": 1}):
        raise AppError(404, "Flat type not found")
    f, data = await tour_file(tid, fid)
    prev = await db.plan_files.find_one({"scope": "layout", "layout_id": b.layout_id, "kind": "2d", "deleted_at": None}, {"_id": 0, "id": 1})
    out = await M.save_plan({"scope": "layout", "layout_id": b.layout_id}, "2d", data, f["name"], f["mime"], user, source=f"walkthrough:{tid}")
    return {**out, "previous_id": prev and prev["id"]}  # the toast's Undo restores it


@router.post("/tours", summary="Add a walkthrough / 360 tour / video by any https link: provider detected, title + cover filled, embed check run")
async def add_tour(b: TourIn, user=Depends(FAM.film_admin)):
    if provider(clean_url(b.url)) == "YouTube":
        raise AppError(400, "YouTube links go in as films — paste it in a Films & walkthroughs panel or the Films page", fields=["url"])
    return tour_out(await create_tour(b.url, b.type, b.title, user["name"]))


@router.patch("/tours/{tid}", summary="Title, type, per-room links (e.g. Living → ?room=1) or archive")
async def patch_tour(tid: str, b: TourPatch, user=Depends(FAM.film_admin)):
    t = await db.tours.find_one({"id": tid}, {"_id": 0})
    if not t:
        raise AppError(404, "Walkthrough not found")
    upd = b.model_dump(exclude_none=True)
    if "type" in upd and upd["type"] not in TYPES:
        raise AppError(400, "Choose Walkthrough, 360 tour or Video", fields=["type"])
    if "rooms" in upd:
        upd["rooms"] = [{"name": r["name"].strip(), "url": clean_url(r["url"] if r["url"].startswith("https://") else t["url"].split("?")[0] + (r["url"] if r["url"].startswith("?") else "?" + r["url"]))}
                        for r in upd["rooms"] if r["name"].strip()]
    await db.tours.update_one({"id": tid}, {"$set": upd})
    return tour_out(await db.tours.find_one({"id": tid}, {"_id": 0}))


@router.post("/tours/{tid}/check", summary="Re-check one link now (plays inside VV? still reachable?)")
async def check_one(tid: str, user=Depends(FAM.film_admin)):
    t = await db.tours.find_one({"id": tid}, {"_id": 0})
    if not t:
        raise AppError(404, "Walkthrough not found")
    await check_tour(t)
    return tour_out(await db.tours.find_one({"id": tid}, {"_id": 0}))


async def video_check(url):
    """TOUR1: a direct film file — one tiny Range request, never the whole film."""
    try:
        async with httpx.AsyncClient(timeout=15, follow_redirects=True, headers={**UA, "Range": "bytes=0-0"}) as c:
            st = (await c.get(url)).status_code
    except httpx.HTTPError:
        st = 0
    at = now_iso()
    return {"ok": True, "message": PLAYS, "reason": "", "checked_at": at}, {"ok": st in (200, 206), "status": st, "checked_at": at}


async def check_tour(t):
    if t.get("direct_video"):
        emb, health = await video_check(t["url"])
    else:
        emb, health = verdict(t["provider"], t["url"], await inspect(embed_src(t["url"], t["provider"])))
    rooms = {} if t.get("rooms") or t.get("direct_video") else {"rooms": await detect_rooms(t["url"], t["provider"])}
    old = {x["src_url"] for x in t.get("files") or []}
    new = await detect_files(t["url"], old) if health["ok"] and not t.get("no_copies") else []  # TOUR1: the hosted tour's files stay on its own site
    await db.tours.update_one({"id": t["id"]}, {"$set": {"embed": emb, "health": health, **rooms}, "$push": {"files": {"$each": new}}})


async def check_all():
    await db.fm1_meta.update_one({"id": "health"}, {"$set": {"last": now_iso()}}, upsert=True)
    sem = asyncio.Semaphore(8)  # REL3: tours are checked 8 at a time, so "Check all" stays well inside the gateway timeout

    async def one(t):
        async with sem:
            await check_tour(t)
    await asyncio.gather(*[one(t) async for t in db.tours.find({"archived": False}, {"_id": 0})])
    async for f in db.films.find({"archived": False}, {"_id": 0, "id": 1, "video_id": 1}):
        try:
            async with httpx.AsyncClient(timeout=8, headers=UA) as c:
                r = await c.get("https://www.youtube.com/oembed", params={"url": f"https://www.youtube.com/watch?v={f['video_id']}", "format": "json"})
            await db.films.update_one({"id": f["id"]}, {"$set": {"health": {"ok": r.status_code == 200, "status": r.status_code, "checked_at": now_iso()}}})
        except httpx.HTTPError:
            pass


_task = {}


def stale_check():
    """Daily link check, started lazily by the first staff visit of the day (no boot step, no scheduler)."""
    async def go():
        m = await db.fm1_meta.find_one({"id": "health"}, {"_id": 0}) or {}
        if not m.get("last") or datetime.fromisoformat(m["last"]) < datetime.now(timezone.utc) - timedelta(hours=24):
            await check_all()
    if not (_task.get("t") and not _task["t"].done()):
        _task["t"] = asyncio.create_task(go())


@router.get("/broken", summary="Broken links: walkthroughs and films that failed the daily check")
async def broken(user=Depends(FAM.film_admin)):
    stale_check()
    m = await db.fm1_meta.find_one({"id": "health"}, {"_id": 0}) or {}
    rows = [{**tour_out(t), "plays_for": await tour_plays_for(t["id"])} async for t in db.tours.find({"archived": False, "health.ok": False}, {"_id": 0})]
    rows += [{**film_item(f), "health": f["health"], "plays_for": await M.plays_for(f["id"])} async for f in db.films.find({"archived": False, "health.ok": False}, {"_id": 0})]
    return {"broken": rows, "last_check": m.get("last")}


@router.post("/broken/check", summary="Run the link check now")
async def check_now(user=Depends(FAM.film_admin)):
    await check_all()
    return await broken(user)


# ---------- linking (REQ-890..893): same targets and levels as PRES1 films ----------
async def tour_plays_for(tid):
    q = M.unit_query([x async for x in db.tour_links.find({"tour_id": tid}, {"_id": 0, "kind": 1, "target_id": 1})])
    return await db.units.count_documents({**q, "test_only": {"$ne": True}}) if q else 0


async def panel_out(kind, tid):
    lib = await library_rows()
    fl = {(x["film_id"], x["level"]): x["id"] async for x in db.film_links.find({"kind": kind, "target_id": tid}, {"_id": 0})}
    tl = {(x["tour_id"], x["level"]): x["id"] async for x in db.tour_links.find({"kind": kind, "target_id": tid}, {"_id": 0})}
    for it in lib:
        src = tl if it["media"] == "tour" else fl
        it["ticks"] = {lv: src.get((it["id"], lv)) for lv in M.LEVELS}
    return {"target": {"kind": kind, "id": tid, "label": await M.target_label(kind, tid)}, "levels": [{"value": k, "label": v} for k, v in M.LEVELS.items()], "items": lib}


async def library_rows():
    films = [{**film_item(f), "plays_for": await M.plays_for(f["id"])} async for f in db.films.find({"archived": False}, {"_id": 0}).sort("created_at", -1)]
    tours = [{**tour_out(t), "plays_for": await tour_plays_for(t["id"])} async for t in db.tours.find({"archived": False}, {"_id": 0}).sort("created_at", -1)]
    return tours + films


async def target_ok(kind, tid):
    if kind not in M.KINDS:
        raise AppError(400, "Link to a project, tower, flat type or flat", fields=["kind"])
    if not await M.target_label(kind, tid):
        raise AppError(404, "That project / tower / flat type / flat was not found")


@router.get("/panel/{kind}/{tid}", summary="Films & walkthroughs panel: every library item with a tick per level (Minimal / Modern / Luxe / General) at this target")
async def panel(kind: str, tid: str, user=Depends(FAM.film_admin)):
    await target_ok(kind, tid)
    return await panel_out(kind, tid)


class Toggle(BaseModel):
    media: str
    id: str
    level: str
    on: bool


async def link(media, mid, kind, tid, level, by):
    if level not in M.LEVELS:
        raise AppError(400, "Choose Minimal, Modern, Luxe or General", fields=["level"])
    coll, key = (db.tour_links, "tour_id") if media == "tour" else (db.film_links, "film_id")
    if not await (db.tours if media == "tour" else db.films).find_one({"id": mid, "archived": False}, {"_id": 1}):
        raise AppError(404, "Not in the library")
    if not await coll.find_one({key: mid, "kind": kind, "target_id": tid, "level": level}, {"_id": 1}):
        await coll.insert_one({"id": uid(), key: mid, "kind": kind, "target_id": tid, "level": level, "by": by, "created_at": now_iso()})


@router.post("/panel/{kind}/{tid}/toggle", summary="Tick / untick one item at one level here (flats get it or lose it at once)")
async def toggle(kind: str, tid: str, b: Toggle, user=Depends(FAM.film_admin)):
    await target_ok(kind, tid)
    if b.on:
        await link(b.media, b.id, kind, tid, b.level, user["name"])
    else:
        coll, key = (db.tour_links, "tour_id") if b.media == "tour" else (db.film_links, "film_id")
        await coll.delete_many({key: b.id, "kind": kind, "target_id": tid, "level": b.level})
    return await panel_out(kind, tid)


class Paste(BaseModel):
    url: str
    level: str = "general"


@router.post("/panel/{kind}/{tid}/paste", summary="Paste a new link here: adds it to the library (film for YouTube, walkthrough otherwise) and links it in one step")
async def paste(kind: str, tid: str, b: Paste, user=Depends(FAM.film_admin)):
    await target_ok(kind, tid)
    url = clean_url(b.url)
    if provider(url) == "YouTube":
        vid = FAM.video_id(url)
        f = await db.films.find_one({"video_id": vid, "archived": False}, {"_id": 0, "id": 1}) or await FAM.add_film(FAM.FilmIn(url=url), user)
        media, mid, item = "film", f["id"], None
    else:
        t = await create_tour(url, by=user["name"])
        media, mid, item = "tour", t["id"], t
    await link(media, mid, kind, tid, b.level, user["name"])
    out = await panel_out(kind, tid)
    out["added"] = {"media": media, "id": mid, "embed": (item or {}).get("embed") or {"ok": True, "message": PLAYS}}
    return out


# ---------- meeting (REQ-894..900) ----------
async def tours_for_unit(unit_id):
    """Per level the most specific link wins: single flat → flat type → tower → project (PRES1 REQ-750 applied to walkthroughs)."""
    u = unit_id and await db.units.find_one({"id": unit_id}, {"_id": 0, "id": 1, "layout_id": 1, "tower_id": 1, "site_id": 1, "sim_hidden": 1, "sim": 1, "model_id": 1})
    if not u:
        return []
    ors = [{"kind": "flat", "target_id": u["id"]}, {"kind": "project", "target_id": u["site_id"]}]
    ors += [{"kind": "flat_type", "target_id": u["layout_id"]}] if u.get("layout_id") else []
    ors += [{"kind": "tower", "target_id": u["tower_id"]}] if u.get("tower_id") else []
    ors += [{"kind": "model", "target_id": u["model_id"]}] if u.get("model_id") else []  # MOD1: a model flat's walkthrough, after the flat's own (flats without a model: unchanged)
    order = {**M.KINDS, "model": 0.5}
    hide = set(u.get("sim_hidden") or [])  # SIM1 per-flat hide of an inherited walkthrough
    links = [x async for x in db.tour_links.find({"$or": ors}, {"_id": 0}) if f"tour:{x['id']}" not in hide]
    tours = {t["id"]: t async for t in db.tours.find({"id": {"$in": [x["tour_id"] for x in links]}, "archived": False}, {"_id": 0})}
    best = {}
    ordered = sorted(sorted((x for x in links if x["tour_id"] in tours), key=lambda x: x["created_at"], reverse=True), key=lambda x: order[x["kind"]])
    for t in tours.values():  # re-check on every open; a stored result never hides a walkthrough (it only feeds the staff Broken links list)
        last = (t.get("health") or {}).get("checked_at") or (t.get("embed") or {}).get("checked_at") or ""
        if (not (t.get("embed") or {}).get("ok") or not (t.get("health") or {}).get("ok", True)) and last < (datetime.now(timezone.utc) - timedelta(minutes=10)).isoformat():
            task = asyncio.create_task(check_tour(t))
            _bg.add(task)
            task.add_done_callback(_bg.discard)
    if u.get("sim"):  # SIM1: inheritance adds — the flat's own, then the tower's, then the society's
        return await M.stacked(u, ordered, lambda x: {"tour": {k: v for k, v in tour_out(tours[x["tour_id"]]).items() if k in ("id", "title", "type", "provider", "src", "rooms", "embed", "cover", "cover_asset", "files")}})
    for x in sorted(ordered, key=lambda x: order[x["kind"]]):
        t = tours[x["tour_id"]]
        best.setdefault(x["level"], {"level": x["level"], "label": M.LEVELS[x["level"]], "via": x["kind"].replace("_", " "),
                                     "tour": {k: v for k, v in tour_out(t).items() if k in ("id", "title", "type", "provider", "src", "rooms", "embed", "cover", "cover_asset", "files")}})
    return [best[k] for k in M.LEVELS if k in best]


class Watch(BaseModel):
    seconds: int = Field(ge=0, le=120)


async def media_ok(media, mid):
    if media not in ("tour", "film"):
        raise AppError(400, "Unknown media")
    if not await (db.tours if media == "tour" else db.films).find_one({"id": mid}, {"_id": 1}):
        raise AppError(404, "Not in the library")


@router.post("/media/{media}/{mid}/open", summary="Count an open (player shown)")
async def opened(media: str, mid: str, user=Depends(FAM.front)):
    await media_ok(media, mid)
    if media == "tour":
        await db.tours.update_one({"id": mid}, {"$inc": {"opens": 1}})
    else:
        await db.films.update_one({"id": mid}, {"$inc": {"plays": 1}})
    return {"ok": True}


@router.post("/media/{media}/{mid}/watch", summary="Add watched seconds (the player reports every 30 s while visible)")
async def watched(media: str, mid: str, b: Watch, user=Depends(FAM.front)):
    await media_ok(media, mid)
    await (db.tours if media == "tour" else db.films).update_one({"id": mid}, {"$inc": {"seconds" if media == "tour" else "watch_seconds": b.seconds}})
    return {"ok": True}


@router.get("/analytics", summary="Opens and minutes watched per walkthrough and video")
async def analytics(user=Depends(FAM.film_admin)):
    rows = [{"media": "tour", "id": t["id"], "title": t["title"], "type": t["type"], "opens": t.get("opens", 0), "minutes": round(t.get("seconds", 0) / 60, 1)}
            async for t in db.tours.find({"archived": False}, {"_id": 0})]
    rows += [{"media": "film", "id": f["id"], "title": f.get("title"), "type": "Video", "opens": f.get("plays", 0), "minutes": round(f.get("watch_seconds", 0) / 60, 1)}
             async for f in db.films.find({"archived": False}, {"_id": 0})]
    return {"rows": sorted(rows, key=lambda r: (-r["opens"], r["title"] or ""))}

