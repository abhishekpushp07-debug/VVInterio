"""HOME H4: the paired TV follows the presenter's Home design (REQ-3069/3094/3095; the TV shows the site only — no ♥, notes or staff controls)."""
import base64
import time

import httpx
from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, Field
from typing import Optional

import home1
from core import AppError, db, now_iso
from routes_studio import roles_only

router = APIRouter(prefix="/api", tags=["HOME4 Home on the TV"])
insight = roles_only(["Owner", "Designer"], "Only the Owner or a Designer can see this")


class TvStateIn(BaseModel):
    link: str = Field(min_length=8, max_length=2000)
    space: Optional[str] = Field(default=None, max_length=120)
    title: Optional[str] = Field(default=None, max_length=160)


async def _home(sid):
    s = await db.present_sessions.find_one({"id": sid}, {"_id": 0, "unit_id": 1, "ended_at": 1})
    if not s:
        raise AppError(404, "Meeting not found")
    return s, await home1.resolve(await home1.session_model(sid))


def same_site(link, h):
    try:
        url, origin = home1.clean_link(link)
    except AppError:
        return None
    return url if h and origin == h["origin"] else None


@router.put("/home4/{sid}/tv-state", summary="HOME4: the design the presenter's Home site is on (from its VV Connect `state`); the paired TV opens the same link")
async def tv_state(sid: str, b: TvStateIn, user=Depends(home1.viewer)):
    s, h = await _home(sid)
    if s.get("ended_at"):
        raise AppError(409, "This meeting has ended")
    link = same_site(b.link, h)
    if not link:
        raise AppError(400, "That design isn't on this meeting's Home site")
    await db.present_sessions.update_one({"id": sid}, {"$set": {"home_tv": {"link": link, "space": b.space, "title": b.title, "at": now_iso()}}, "$inc": {"seq": 1}})
    return {"ok": True}


async def tv_home(s):
    """What the TV shows on Home: the site address + the presenter's latest design link (same origin only). None = no Home here."""
    if not s.get("unit_id"):
        return None
    h = await home1.resolve(await home1.session_model(s["id"]))
    if not h or h["blocked"]:  # REQ-3102: a site that refuses frames never reaches the TV
        return None
    hs = s.get("home_tv") or {}
    link = same_site(hs.get("link") or "", h)
    z = zoom_of(s["id"])
    return {"url": h["url"], "origin": h["origin"], "connected": h["connected"], "link": link, "at": link and hs.get("at"), "zoom": z and {"at": z["at"]}}


async def framable(url):
    """REQ-3102: False when the site refuses frames (X-Frame-Options, or CSP frame-ancestors 'none' / 'self'); None when it couldn't be read."""
    import home6
    from urllib.parse import urljoin, urlsplit
    from fastapi.concurrency import run_in_threadpool
    try:
        async with httpx.AsyncClient(timeout=8, follow_redirects=False) as c:
            for _ in range(4):  # H6 REQ-3148: every hop is checked — the server never fetches a private / local address
                u = urlsplit(url)
                if u.scheme != "https" or not u.hostname or await run_in_threadpool(home6.private_host, u.hostname):
                    return None
                async with c.stream("GET", url) as r:
                    if r.is_redirect and r.headers.get("location"):
                        url = urljoin(url, r.headers["location"])
                        continue
                    xfo, csp = r.headers.get("x-frame-options", "").strip().lower(), r.headers.get("content-security-policy", "").lower()
                    break
            else:
                return None
    except Exception:  # noqa: BLE001 — unreachable now: don't guess
        return None
    fa = next((d.split(None, 1)[1:] for d in (x.strip() for x in csp.split(";")) if d.startswith("frame-ancestors")), None)
    if xfo in ("deny", "sameorigin") or (fa is not None and (not fa or fa[0].strip() in ("'none'", "'self'"))):
        return False
    return True


@router.get("/home4/{kind}/{oid}/top-looks", summary="HOME4 (Owner / Designer): 'Most hearted looks' — the top 10 Home looks families hearted on this model / tower's flats; counts only")
async def top_looks(kind: home1.Kind, oid: str, user=Depends(insight)):
    x = await home1._get(kind, oid)
    mids = [oid] if kind == "models" else [m["id"] async for m in db.models.find({"tower_id": oid, "deleted_at": None}, {"_id": 0, "id": 1})]
    designs = {d["id"]: d async for d in db.home_designs.find({"model_id": {"$in": mids}}, {"_id": 0, "id": 1, "title": 1})}
    n, names = {}, {}
    async for r in db.card1_selections.find({"kind": "home", "key": {"$in": [f"hdesign:{i}" for i in designs]}}, {"_id": 0, "key": 1}):
        t = (designs[r["key"].split(":", 1)[1]].get("title") or "").strip() or "My colours"
        k = " ".join(t.lower().split())
        n[k] = n.get(k, 0) + 1
        names.setdefault(k, t)
    site = await db.sites.find_one({"id": x.get("site_id")}, {"_id": 0, "test_only": 1})
    top = sorted(n.items(), key=lambda kv: (-kv[1], kv[0]))[:10]
    return {"looks": [{"title": names[k], "hearts": c} for k, c in top], "total": sum(n.values()), "test_only": bool((site or {}).get("test_only"))}


# ---------- REQ-3112–3118: Zoom — the captured picture lives in memory only (never a record, file or heart) so the paired TV can show it too ----------
ZOOM, ZOOM_TTL, ZOOM_MAX = {}, 15 * 60, 8 * 1024 * 1024


def zoom_of(sid):
    z = ZOOM.get(sid)
    if z and time.time() - z["t"] > ZOOM_TTL:
        ZOOM.pop(sid, None)
        z = None
    return z


class ZoomIn(BaseModel):
    picture: str = Field(min_length=30, max_length=12_000_000, description="data:image/jpeg|png|webp;base64,…")


@router.put("/home4/{sid}/zoom", summary="HOME4: the presenter opened Zoom — hold this picture in memory for the paired TV (nothing stored); DELETE closes it")
async def zoom_open(sid: str, b: ZoomIn, user=Depends(home1.viewer)):
    await _home(sid)
    head, _, data = b.picture.partition(",")
    mime = head[5:].split(";")[0] if head.startswith("data:") and head.endswith(";base64") else ""
    if mime not in ("image/jpeg", "image/png", "image/webp"):
        raise AppError(400, "Zoom needs a JPEG, PNG or WebP picture")
    try:
        raw = base64.b64decode(data, validate=True)
    except Exception:  # noqa: BLE001
        raise AppError(400, "That picture can't be read")
    if len(raw) > ZOOM_MAX:
        raise AppError(413, "That picture is too large to zoom")
    ZOOM[sid] = {"bytes": raw, "mime": mime, "t": time.time(), "at": now_iso()}
    await db.present_sessions.update_one({"id": sid}, {"$inc": {"seq": 1}})
    return {"ok": True}


@router.delete("/home4/{sid}/zoom", summary="HOME4: the presenter closed Zoom — the TV goes back to the site")
async def zoom_close(sid: str, user=Depends(home1.viewer)):
    ZOOM.pop(sid, None)
    await db.present_sessions.update_one({"id": sid}, {"$inc": {"seq": 1}})
    return {"ok": True}


@router.get("/public/tv/home-zoom", summary="HOME4 (TV token): the Zoom picture the presenter has open, from memory")
async def tv_zoom(token: str):
    link = await db.tv_links.find_one({"token": token}, {"_id": 0, "session_id": 1, "revoked": 1})
    if not link or link.get("revoked"):
        raise AppError(410, "This TV session has ended")
    z = zoom_of(link["session_id"])
    if not z:
        raise AppError(404, "No zoom open")
    return Response(z["bytes"], media_type=z["mime"], headers={"Cache-Control": "no-store"})


# ---------- REQ-3107: Home problems the browser sees (frame timeout, capture / zoom with no reply) get a Ref in the Studio Error log ----------
PROBLEMS = {"frame_timeout": "Home took longer than 15 s to open", "capture_failed": "The site didn't answer the ♥ capture in 6 s", "zoom_failed": "The site didn't answer Zoom in 6 s"}


class ProblemIn(BaseModel):
    kind: str = Field(pattern="^(frame_timeout|capture_failed|zoom_failed)$")
    url: Optional[str] = Field(default=None, max_length=2000)


@router.post("/home4/{sid}/problem", summary="HOME4: log a Home problem seen in the meeting (frame timeout, capture / zoom failure) → a Ref for the Studio Error log")
async def problem(sid: str, b: ProblemIn, user=Depends(home1.viewer)):
    import logging

    import home2
    await _home(sid)
    r = home2.ref()
    logging.getLogger("vv.home4").error("HOME4 %s · meeting %s · %s · Ref %s", PROBLEMS[b.kind], sid, (b.url or "")[:200], r)
    return {"ref": r}


FONTS_CSS = """/* VV Interio presentation fonts for VV Connect sites (Owner feedback #3, REQ-3125) */
@import url('https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,400;0,500;0,600;1,400&family=Manrope:wght@400;500;600;700&display=swap');
"""


@router.get("/home4/fonts.css", summary="HOME4: our presentation fonts as a stylesheet any Home site may load (CORS *)", include_in_schema=False)
async def fonts_css():
    return Response(FONTS_CSS, media_type="text/css", headers={"Access-Control-Allow-Origin": "*", "Cache-Control": "public, max-age=86400"})
