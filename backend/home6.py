"""HOME H6: live readiness. Home-link guard (REQ-3148), test pages off in production (REQ-3149), per-meeting rate limit (REQ-3151)."""
import os
import time
from urllib.parse import urlsplit

from fastapi.concurrency import run_in_threadpool

from fastapi import APIRouter, Depends, Request

import gal1
from core import AppError

TSITE_PATH = "/api/home1/tsite"
OWN_REFUSED = "That link points to this app itself — use the published site's own address"
PRIVATE_REFUSED = "That link points to a private or local address — use the published site's https address"
PREVIEW_REFUSED = "That link is a preview address — on the live app use the published site's address"


def production(request):
    """The app's existing production rule (IND2 REQ-2152, gal1.production): APP_URL without 'preview', or a request host that is not a preview / local host."""
    return gal1.production(request)


def own_hosts(request):
    hs = {(request.headers.get("x-forwarded-host") or request.headers.get("host") or "").split(":")[0].lower()} if request else set()
    for k in ("origin", "referer"):  # the page that is asking (the app's own frontend)
        h = urlsplit((request.headers.get(k) if request else "") or "").hostname
        if h:
            hs.add(h.lower())
    for k in ("APP_URL", "REACT_APP_BACKEND_URL", "PUBLIC_URL"):
        h = urlsplit(os.environ.get(k) or "").hostname
        if h:
            hs.add(h.lower())
    return {h for h in hs if h}


async def guard_link(url, request):
    """REQ-3148: never frame this app itself (same-origin frames could reach it) or a private / local address. Preview allows only our TEST-ONLY T-site."""
    p = urlsplit(url)
    host = (p.hostname or "").lower()
    prod = production(request)
    if host in own_hosts(request):
        if prod or not (p.path or "").startswith(TSITE_PATH):
            raise AppError(400, OWN_REFUSED, fields=["url"])
        return
    sfx = (os.environ.get("EXPERIENCE_PREVIEW_HOST_SUFFIX") or ".preview.emergentagent.com").lower()
    if host.endswith(sfx) and (prod or not (p.path or "").startswith(TSITE_PATH)):  # preview hosts: never on the live app; in preview only the T-site
        raise AppError(400, PREVIEW_REFUSED if prod else OWN_REFUSED, fields=["url"])
    if await run_in_threadpool(private_host, host):  # resolves DNS server-side: loopback / private / link-local / reserved are refused
        raise AppError(400, PRIVATE_REFUSED, fields=["url"])


def private_host(host):
    """True when the name resolves to any loopback / private / link-local / reserved / multicast address (an unknown name is not 'private')."""
    import ipaddress
    import socket
    try:
        addrs = {a[4][0] for a in socket.getaddrinfo(host, None)}
    except OSError:
        return False
    for a in addrs:
        ip = ipaddress.ip_address(a.split("%")[0])
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast or ip.is_unspecified:
            return True
    return False


def test_pages_on(request):
    """REQ-3149: the TEST-ONLY T-site, deny and hang pages exist only in preview."""
    if production(request):
        raise AppError(404, "Not found")


# ---------- REQ-3151: at most 30 Home saves / uploads per meeting a minute (in memory; one backend process) ----------
RATE, WINDOW = 30, 60.0
HITS = {}


def rate_ok(sid):
    now = time.time()
    q = [t for t in HITS.get(sid, []) if now - t < WINDOW]
    if len(q) >= RATE:
        HITS[sid] = q
        return False
    q.append(now)
    HITS[sid] = q
    return True


router = APIRouter(prefix="/api/home6", tags=["HOME6 live readiness"])


def _editor():
    import home1
    return home1.editor


@router.get("/frame-check", summary="HOME6 'Test my site': may this link be saved here, and will it open inside a frame? (nothing is saved)")
async def frame_check(url: str, request: Request, user=Depends(_editor())):
    import home1
    import home4
    try:
        clean, _ = home1.clean_link(url)
        await guard_link(clean, request)
    except AppError as e:
        return {"allowed": False, "why": e.message, "framable": None}
    return {"allowed": True, "why": None, "framable": await home4.framable(clean)}
