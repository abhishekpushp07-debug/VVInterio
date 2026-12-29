"""HOME H6: live readiness. Home-link guard (REQ-3148), test pages off in production (REQ-3149), per-meeting rate limit (REQ-3151)."""
import os
import re
from datetime import datetime, timezone
import time
from urllib.parse import urlsplit

from fastapi.concurrency import run_in_threadpool

from fastapi import APIRouter, Depends, Request

import gal1
from core import AppError, db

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


def status_of(h):
    """One plain word for the rollout board."""
    if not h:
        return "no-link"
    c = h.get("check") or {}
    if c.get("framable") is False:
        return "blocked"
    if not c.get("connected"):
        return "not-connected"
    if not all(f in (c.get("features") or []) for f in ("open-space", "theme", "no-chrome")):
        return "update"
    return "ready"


@router.get("/rollout", summary="HOME6 (Owner / Designer): every tower and model with its Home status — no link / not connected / can't open / update available / ready")
async def rollout(tests: bool = False, user=Depends(_editor())):
    from core import db
    import home1
    sites = {x["id"]: x async for x in db.sites.find({"vv1": True, "deleted_at": None}, {"_id": 0, "id": 1, "name": 1, "test_only": 1}) if tests or not x.get("test_only")}
    hearts = {}
    async for d in db.home_designs.find({}, {"_id": 0, "id": 1, "model_id": 1}):
        hearts[d["id"]] = d.get("model_id")
    per_model = {}
    async for r in db.card1_selections.find({"kind": "home"}, {"_id": 0, "key": 1}):
        mid = hearts.get(r["key"].split(":", 1)[1])
        if mid:
            per_model[mid] = per_model.get(mid, 0) + 1
    rows = {}
    async for t in db.towers.find({"site_id": {"$in": list(sites)}, "deleted_at": None}, {"_id": 0, "id": 1, "name": 1, "site_id": 1, "home_link": 1}):
        sx = sites[t["site_id"]]
        rows[t["id"]] = {"tower_id": t["id"], "tower": t.get("name") or "Tower", "project": sx.get("name") or "", "test_only": bool(sx.get("test_only")),
                         "tower_link": status_of(t.get("home_link")), "models": [], "_t": t}
    async for m in db.models.find({"tower_id": {"$in": list(rows)}, "deleted_at": None}, {"_id": 0, "id": 1, "name": 1, "tower_id": 1, "home_link": 1, "home_tower": 1, "spaces": 1}):
        row = rows[m["tower_id"]]
        h = home1.effective(m, row["_t"])
        row["models"].append({"id": m["id"], "name": m.get("name") or "Model", "status": status_of(h), "inherited": bool(h and h.get("inherited")),
                              "url": h and h.get("url"), "checked_at": h and (h.get("check") or {}).get("checked_at"), "hearts": per_model.get(m["id"], 0)})
    for r in rows.values():
        r.pop("_t")
    out = sorted(rows.values(), key=lambda r: (r["test_only"], r["project"].lower(), r["tower"].lower()))
    count = {}
    for r in out:
        for x in r["models"]:
            count[x["status"]] = count.get(x["status"], 0) + 1
    return {"towers": out, "count": count}


async def health():
    """REQ-3156 Live setup → Home: links, connected, last capture, Home errors in the last 7 days (test projects left out)."""
    from datetime import timedelta
    sites = [x["id"] async for x in db.sites.find({"vv1": True, "deleted_at": None, "test_only": {"$ne": True}}, {"_id": 0, "id": 1})]
    q = {"site_id": {"$in": sites}, "deleted_at": None, "home_link.url": {"$exists": True}}
    links = await db.towers.count_documents(q) + await db.models.count_documents(q)
    qc = {**q, "home_link.check.connected": True}
    connected = await db.towers.count_documents(qc) + await db.models.count_documents(qc)
    mids = [m["id"] async for m in db.models.find({"site_id": {"$in": sites}}, {"_id": 0, "id": 1})]
    last = await db.home_designs.find_one({"model_id": {"$in": mids}}, {"_id": 0, "at": 1}, sort=[("at", -1)])
    since = (datetime.now(timezone.utc) - timedelta(days=7)).isoformat()
    path = {"$regex": "^/api/(home1|home2|home4|home6)/|/home-link"}
    rows = await db.error_log.find({"at": {"$gte": since}, "$or": [{"path": path}, {"what": {"$regex": "^HOME"}}]}, {"_id": 0, "what": 1, "path": 1, "ids": 1, "status": 1}).to_list(5000)
    rows += await db.client_errors.find({"at": {"$gte": since}, "$or": [{"url": {"$regex": "^/(home1|home2|home4|home6)/|/home-link"}}, {"message": {"$regex": "^Home"}}]},
                                        {"_id": 0, "message": 1, "url": 1, "page": 1, "status": 1}).to_list(5000)
    errs = await _real_errors(rows, sites)
    when = None
    if last and last.get("at"):
        t = datetime.fromisoformat(last["at"]).astimezone(timezone(timedelta(hours=5, minutes=30)))
        when = f"{t.day} {t:%b}, {t.hour % 12 or 12}:{t:%M} {'am' if t.hour < 12 else 'pm'}"
    return {"links": links, "connected": connected, "last_capture": when, "errors_last_7_days": errs}


async def _real_errors(rows, real_sites):
    """Real Home errors only: no ids at all, or tied to a real (non-test) project. 429 refusals and test / gone records never count."""
    keep, all_ids = [], set()
    for r_ in rows:
        if r_.get("status") == 429 or "Too many saves" in (r_.get("what") or r_.get("message") or ""):
            continue
        found = set(re.findall(r"[0-9a-f]{12}", " ".join([r_.get("path") or r_.get("url") or "", r_.get("page") or "", *map(str, (r_.get("ids") or {}).values())])))
        keep.append(found)
        all_ids |= found
    if not all_ids:
        return len(keep)
    q = {"id": {"$in": list(all_ids)}}
    site_of = {}
    for col in ("models", "towers", "units"):
        async for x in db[col].find(q, {"_id": 0, "id": 1, "site_id": 1}):
            site_of[x["id"]] = x.get("site_id")
    async for x in db.present_sessions.find(q, {"_id": 0, "id": 1, "unit_id": 1}):
        u = await db.units.find_one({"id": x.get("unit_id")}, {"_id": 0, "site_id": 1}) if x.get("unit_id") else None
        site_of[x["id"]] = (u or {}).get("site_id")
    real = set(real_sites)
    return sum(1 for found in keep if not found or any(site_of.get(i) in real for i in found))
