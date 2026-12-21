"""GAL1 — our own gallery + inline plans (REQ-2112..2129). Reads a model's walkthrough site (tour.js `const rooms=[…]`, gallery/{i}.jpg, *_Plan.pdf),
stores each file once by sha256 through the SUPA adapter, keeps per-model `gallery_items` (room, order, source, sha256), maps rooms to spaces,
and serves the Your home player + inline 2D/3D plans to the meeting (session-scoped) and the paired TV (token-scoped)."""
import asyncio
import hashlib
import io
import re
import uuid
from typing import List, Optional
from urllib.parse import urljoin

import httpx
from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

import gal2
import mod1
import vv1
from core import AppError, db, now_iso
from families import front

router = APIRouter(prefix="/api", tags=["GAL1 gallery + inline plans"])
UA = "Mozilla/5.0 (compatible; VVInterio-Gallery/1.0)"
FAIL = "Couldn't read photos from this link — add photos manually"
IMG = {"image/jpeg", "image/png", "image/webp"}
MAX_IMG = 15 * 1024 * 1024
MAX_PDF = 40 * 1024 * 1024
MAX_PAGES = 12


# ---------- room names → spaces ----------
WEAK = {"room", "rooms", "the", "bed", "bedroom", "and", "area", "s"}
GROUPS = {"living": {"living", "lounge", "hall", "drawing"}, "dining": {"dining"}, "kitchen": {"kitchen"}, "master": {"master", "primary"},
          "child": {"kids", "kid", "child", "children", "guest", "second", "2"}, "balcony": {"balcony", "terrace", "deck"},
          "study": {"study", "office"}, "puja": {"puja", "pooja", "mandir", "prayer"}, "bath": {"bath", "bathroom", "toilet", "washroom", "ensuite", "powder"}}


def toks(name):
    s = (name or "").lower().replace("’", "'").replace("'s", " ").replace("'", "")
    return {"balcony" if w in ("balconies", "balconys") else w for w in re.findall(r"[a-z0-9]+", s)}


def norm(name):
    return " ".join(sorted(toks(name)))


def groups(t):
    return {g for g, ws in GROUPS.items() if t & ws}


def auto_map(rooms, spaces):
    """room name → space id by exact name, then a shared word (Guest ↔ Guest/Child), then synonym group (Kids ↔ Bedroom 2), unused spaces first."""
    sp = [(s["id"], toks(s["name"])) for s in spaces]
    out, used = {}, set()
    for r in rooms:  # pass 1: exact / shared strong word
        rt = toks(r)
        best = max(((len((rt - WEAK) & (st - WEAK)) + (10 if norm(r) == " ".join(sorted(st)) else 0), sid) for sid, st in sp), default=(0, None))
        if best[0] > 0:
            out[r] = best[1]
            used.add(best[1])
    for r in rooms:  # pass 2: synonym groups
        if r in out:
            continue
        g = groups(toks(r))
        cands = [sid for sid, st in sp if g & groups(st)]
        pick = next((x for x in cands if x not in used), cands[0] if cands else None)
        if pick:
            out[r] = pick
            used.add(pick)
    return out


# ---------- the link reader ----------
def parse_rooms(js):
    m = re.search(r"\b(?:const|let|var)\s+rooms\s*=\s*\[", js)
    if not m:
        return None
    i, depth, q, esc = m.end() - 1, 0, None, False
    for j in range(i, min(len(js), i + 500_000)):
        c = js[j]
        if q:
            esc = (not esc and c == "\\")
            if c == q and not esc:
                q = None
            continue
        if c in "\"'":
            q = c
        elif c == "[":
            depth += 1
        elif c == "]":
            depth -= 1
            if depth == 0:
                import json
                try:
                    rows = json.loads(js[i:j + 1])
                except ValueError:
                    return None
                rows = [r for r in rows if isinstance(r, dict) and str(r.get("name") or "").strip()]
                return [{k: str(r.get(k) or "")[:120] for k in ("name", "short", "area", "dims", "detail")} for r in rows][:60] or None
    return None


def root_of(url):
    u = url.strip().split("#")[0].split("?")[0]
    last = u.rsplit("/", 1)[-1]
    return u.rsplit("/", 1)[0] + "/" if "." in last and "/" in u.split("//", 1)[-1] else u.rstrip("/") + "/"


import contextvars

LOOPBACK = contextvars.ContextVar("gal1_loopback", default=False)


def production(request):
    """IND2 REQ-2152: the app runs in production (APP_URL without 'preview', or a request host that is not a preview / local host)."""
    import os
    app = os.environ.get("APP_URL") or ""
    host = (request.headers.get("x-forwarded-host") or request.headers.get("host") or "").split(":")[0].lower() if request else ""
    preview = os.environ.get("EXPERIENCE_PREVIEW_HOST_SUFFIX") or ".preview.emergentagent.com"
    return bool(app and "preview" not in app) or not (host.endswith(preview) or host in ("localhost", "127.0.0.1", ""))


def host_ok(host, port=None, loopback=False):
    """Public hosts only; loopback just for the local fake sites on ports 8765–8799 when GAL1_ALLOW_LOOPBACK=1 (preview / tests)."""
    import ipaddress
    import socket
    try:
        addrs = {a[4][0] for a in socket.getaddrinfo(host, None)}
    except OSError:
        return False
    for a in addrs:
        ip = ipaddress.ip_address(a.split("%")[0])
        if ip.is_loopback and loopback and port and 8765 <= port <= 8799:
            continue
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast or ip.is_unspecified:
            return False
    return True


async def guard(request):
    if not await run_in_threadpool(host_ok, request.url.host, request.url.port, LOOPBACK.get()):
        raise httpx.ConnectError("blocked host")


async def get(c, url, cap):
    try:
        r = await c.get(url)
    except httpx.HTTPError:
        return None
    if r.status_code != 200 or len(r.content) > cap or not r.content:
        return None
    return r.content


async def read_site(url):
    """→ {root, rooms, photos: [(i, url, bytes)], plans: [(name, url, bytes)]} or AppError(422, FAIL). Read-only GETs, no login."""
    root = root_of(url)
    async with httpx.AsyncClient(timeout=20, follow_redirects=True, headers={"User-Agent": UA}, event_hooks={"request": [guard]}) as c:
        js = await get(c, urljoin(root, "tour.js"), 3 * 1024 * 1024)
        rooms = parse_rooms(js.decode("utf-8", "replace")) if js else None  # UTF-8, or ′ ″ ’ come out garbled
        if not rooms:
            raise AppError(422, FAIL, code="gallery_unreadable")
        sem = asyncio.Semaphore(4)

        async def one(u, cap):
            async with sem:
                return await get(c, u, cap)
        photos = await asyncio.gather(*[one(urljoin(root, f"gallery/{i}.jpg"), MAX_IMG) for i in range(len(rooms))])
        index = await get(c, root, 2 * 1024 * 1024)
        names = sorted(set(re.findall(r"([A-Za-z0-9_\-]+_Plan\.pdf)", js.decode("utf-8", "replace") + (index or b"").decode("utf-8", "replace"))))[:4]
        pdfs = await asyncio.gather(*[one(urljoin(root, n), MAX_PDF) for n in names])
    got = [(i, urljoin(root, f"gallery/{i}.jpg"), b) for i, b in enumerate(photos) if b and b[:3] in (b"\xff\xd8\xff", b"\x89PN", b"RIF")]
    if not got:
        raise AppError(422, FAIL, code="gallery_unreadable")
    return {"root": root, "rooms": rooms, "photos": got, "plans": [(n, urljoin(root, n), b) for n, b in zip(names, pdfs) if b and b[:4] == b"%PDF"]}


# ---------- stored once by sha256 ----------
def mime_of(b):
    return "image/png" if b[:3] == b"\x89PN" else "image/webp" if b[:3] == b"RIF" else "image/jpeg"


async def store_image(data, meta, derived=None):
    """One asset per sha256 (Q-1924): an existing GAL1 asset with the same bytes is reused, never uploaded again."""
    import supa1
    from media import make_asset
    sha = hashlib.sha256(data).hexdigest()
    a = await db.assets.find_one({"source": "gal1", "sha256": sha}, {"_id": 0, "id": 1, "width": 1, "height": 1})
    if not a:
        a = await run_in_threadpool(make_asset, "gal1", f"gal1/{sha}", data, mime_of(data), meta, put=supa1.asset_put("gal1"), derived=derived)
        await db.assets.update_one({"id": a["id"]}, {"$setOnInsert": a}, upsert=True)
    return {"asset_id": a["id"], "sha256": sha, "w": a.get("width"), "h": a.get("height")}


async def store_pdf(name, data):
    import supa1
    sha = hashlib.sha256(data).hexdigest()
    f = await db.gal1_files.find_one({"sha256": sha}, {"_id": 0})
    if not f or not await run_in_threadpool(_readable, f.get("path")):  # same rule as DRM1 dedupe: never an empty, unreadable or (outside tests) fake:// row
        path = (await run_in_threadpool(supa1.put_bytes, f"gal1/{sha[:24]}.pdf", data, "application/pdf", "gal1"))["path"]
        f = {"sha256": sha, "path": path, "name": name, "size": len(data), "content_type": "application/pdf", "at": now_iso()}
        await db.gal1_files.update_one({"sha256": sha}, {"$set": f, "$unset": {"file_swept": 1}}, upsert=True)
    return f


def _readable(path):
    import supa1
    from storage import get_object
    if not path or (path.startswith("fake://") and not supa1.TEST.get()):
        return False
    try:
        get_object(path)
        return True
    except Exception:  # noqa: BLE001
        return False


async def _pages_ok(pages):
    import supa1
    ids = [p.get("asset_id") for p in pages or []]
    if not ids or not all(ids):
        return False
    q = {"id": {"$in": ids}, "gone": {"$ne": True}, **({} if supa1.TEST.get() else {"variants.large.path": {"$not": {"$regex": "^fake://"}}})}
    return await db.assets.count_documents(q) == len(set(ids))


async def collect(url, user):
    """Read the link and store every file (deduped) → the link items + plan files, without touching the model."""
    site = await read_site(url)
    items, seen = [], {}
    for i, src, data in site["photos"]:
        r = site["rooms"][i]
        dup = seen[norm(r["name"])] = seen.get(norm(r["name"]), -1) + 1
        try:
            a = await store_image(data, {"label": "Gallery photo", "room": r["name"], "url": src})
        except Exception:  # noqa: BLE001 — a broken photo is skipped, the rest import
            continue
        items.append({"src_index": i, "src_room": r["name"], "short": r.get("short") or r["name"], "dims": r.get("dims"), "area": r.get("area"), "source_url": src, "src_dup": dup, **a})
    if not items:
        raise AppError(422, FAIL, code="gallery_unreadable")
    plans = []
    for name, src, data in site["plans"]:
        f = await store_pdf(name, data)
        plans.append({"name": name, "source_url": src, "sha256": f["sha256"], "path": f["path"], "size": f["size"]})
    return {"root": site["root"], "rooms": site["rooms"], "items": items, "plans": plans, "by": user["name"]}


# ---------- Studio ----------
async def model_spaces(m):
    return [{"id": s["id"], "name": s["name"]} for s in sorted(m.get("spaces") or [], key=lambda s: s["order"])]


def resolve(m, spaces):
    """Each item → its space (manual pick, staff map, else automatic) and whether its room is skipped."""
    names = {s["id"]: s["name"] for s in spaces}
    auto = auto_map(sorted({i["src_room"] for i in m.get("gallery_items") or [] if i.get("src_room")}), spaces)
    mp = m.get("gallery_map") or {}
    out = []
    for n, it in enumerate(m.get("gallery_items") or []):
        staff = mp.get(norm(it.get("src_room"))) if it.get("src_room") else None
        sid = it.get("space_id") if it.get("manual") else (None if staff == "skip" else staff or auto.get(it["src_room"]))
        sid = sid if sid in names else None
        out.append({**{k: it.get(k) for k in ("id", "src_room", "short", "dims", "asset_id", "w", "h", "manual", "source_url", "sha256")},
                    "order": n, "space_id": sid, "space": names.get(sid), "skipped": staff == "skip", "mapped": "photo" if it.get("manual") else "staff" if staff else "auto" if sid else None})
    return out


async def gallery_out(m, user=None):
    spaces = await model_spaces(m)
    items = resolve(m, spaces)
    rooms = {}
    for it in items:
        if it["src_room"] and not it["manual"]:
            rooms.setdefault(it["src_room"], {"room": it["src_room"], "photos": 0, "space_id": it["space_id"], "space": it["space"], "skipped": it["skipped"], "mapped": it["mapped"]})["photos"] += 1
    imp = m.get("gallery_import") or {}
    w = (m.get("walkthrough") or {}).get("url")
    return {"model_id": m["id"], "items": items, "spaces": spaces, "rooms": list(rooms.values()),
            "unmapped": [r for r in rooms.values() if not r["space_id"] and not r["skipped"]],
            "import": imp and {k: imp.get(k) for k in ("url", "at", "by")} | {"plans": [p["name"] for p in imp.get("plans") or []]},
            "link": imp.get("url") or w or m.get("gallery_url"), "can_edit": bool(user and user["role"] in ("Owner", "Designer")), "auto": await gal2.status(m)}


async def snapshot(m, user, why):
    u = {"id": uuid.uuid4().hex[:12], "model_id": m["id"], "items": m.get("gallery_items") or [], "import": m.get("gallery_import"), "plan2d": m.get("plan2d"),
         "why": why, "by": user["name"], "at": now_iso()}
    await db.gal1_undo.insert_one({**u})
    return u["id"]


def rk(it):
    """Same photo across reads = same room name (+ repeat number), so a moved link or an inserted room isn't 'everything changed'."""
    return f"{norm(it.get('src_room'))}#{it.get('src_dup') or 0}"


def stamp(m):
    return hashlib.sha256("|".join(f"{i['id']}:{i.get('sha256')}" for i in m.get("gallery_items") or []).encode()).hexdigest()[:16]


def link_items(m):
    return [i for i in m.get("gallery_items") or [] if not i.get("manual")]


def merged(m, new):
    """New link read applied in place: same source URL keeps its id + position, removed ones go, added ones append; manual photos stay."""
    by = {rk(n): n for n in new}
    out, seen = [], set()
    for it in m.get("gallery_items") or []:
        if it.get("manual"):
            out.append(it)
        elif rk(it) in by:
            out.append({**it, **by[rk(it)], "id": it["id"]})
            seen.add(rk(it))
    return out + [{**n, "id": uuid.uuid4().hex[:12], "manual": False} for n in new if rk(n) not in seen]


async def apply_read(m, got, url, user):
    upd = {"gallery_items": merged(m, got["items"]), "gallery_import": {"url": url, "root": got["root"], "rooms": got["rooms"], "plans": got["plans"], "at": now_iso(), "by": user["name"]}}
    main = next((p for p in got["plans"] if "_360_" not in p["name"]), None)
    if main and (not m.get("plan2d") or (m["plan2d"] or {}).get("from_link")):  # the link's plan PDF becomes the 2D plan, never over an uploaded one
        upd["plan2d"] = {"name": main["name"], "ext": "pdf", "path": main["path"], "asset_id": await first_page(main["path"]), "content_type": "application/pdf",
                         "size": main["size"], "at": now_iso(), "by": "Import from link", "from_link": True}
    await mod1.touch(m, upd, user, f"{m['name']}: gallery {len(got['items'])} photos from link")


def allow_loopback(request):
    """Loopback (the local fake sites) only with GAL1_ALLOW_LOOPBACK=1 and never in production, whatever the env says."""
    import os
    LOOPBACK.set(os.environ.get("GAL1_ALLOW_LOOPBACK") == "1" and not production(request))


class LinkIn(BaseModel):
    url: Optional[str] = Field(None, max_length=600)


async def link_for(m, b):
    url = (b.url or "").strip() or ((m.get("gallery_import") or {}).get("url")) or (m.get("walkthrough") or {}).get("url") or m.get("gallery_url")
    if not url:
        raise AppError(400, "Add the walkthrough or gallery link first", fields=["url"])
    if not re.match(r"^https?://[^\s/]+", url):
        raise AppError(400, "This link doesn't look right — check it starts with https://", fields=["url"])
    return url


@router.get("/vv/models/{mid}/gallery", summary="GAL1: the model's gallery — photos in Present order with their space, rooms from the link, Not mapped rooms")
async def studio_gallery(mid: str, user=Depends(vv1.viewer)):
    return await gallery_out(await mod1.model(mid), user)


@router.post("/vv/models/{mid}/gallery/import", summary="GAL1: Import from link — tour.js rooms, gallery photos and plan PDFs, each stored once by sha256; unreadable → nothing changes")
async def import_link(mid: str, b: LinkIn, request: Request, user=Depends(vv1.editor)):
    allow_loopback(request)
    m = await mod1.model(mid)
    url = await link_for(m, b)
    got = await collect(url, user)
    undo = await snapshot(m, user, "import")
    await apply_read(m, got, url, user)
    return {**await gallery_out(await mod1.model(mid), user), "undo_id": undo, "added": len(got["items"])}


@router.post("/vv/models/{mid}/gallery/refresh", summary="GAL1: Refresh from link — reads the link again and previews added / changed / removed photos (nothing applied yet)")
async def refresh(mid: str, b: LinkIn, request: Request, user=Depends(vv1.editor)):
    allow_loopback(request)
    m = await mod1.model(mid)
    url = await link_for(m, b)
    got = await collect(url, user)
    old = {rk(i): i for i in link_items(m)}
    new = {rk(i): i for i in got["items"]}
    row = lambda i: {"room": i["src_room"], "asset_id": i["asset_id"], "source_url": i["source_url"]}  # noqa: E731
    pv = {"id": uuid.uuid4().hex[:12], "model_id": mid, "url": url, "got": got, "at": now_iso(), "by": user["name"], "stamp": stamp(m),
          "added": [row(i) for u, i in new.items() if u not in old], "changed": [row(i) for u, i in new.items() if u in old and old[u]["sha256"] != i["sha256"]],
          "removed": [row(i) for u, i in old.items() if u not in new]}
    pv["same"] = len(new) - len(pv["added"]) - len(pv["changed"])
    await db.gal1_previews.insert_one({**pv})
    return {k: pv[k] for k in ("id", "added", "changed", "removed", "same", "url")}


@router.post("/vv/models/{mid}/gallery/refresh/{pid}/apply", summary="GAL1: apply a Refresh preview (Undo after)")
async def apply_refresh(mid: str, pid: str, user=Depends(vv1.editor)):
    pv = await db.gal1_previews.find_one({"id": pid, "model_id": mid, "applied_at": None}, {"_id": 0})
    if not pv:
        raise AppError(404, "This preview has expired — refresh again")
    m = await mod1.model(mid)
    if pv.get("stamp") and pv["stamp"] != stamp(m):
        raise AppError(409, "The gallery changed since this preview — refresh again")
    undo = await snapshot(m, user, "refresh")
    await apply_read(m, pv["got"], pv["url"], user)
    await db.gal1_previews.update_one({"id": pid}, {"$set": {"applied_at": now_iso()}})
    return {**await gallery_out(await mod1.model(mid), user), "undo_id": undo}


class UndoIn(BaseModel):
    undo_id: str


@router.post("/vv/models/{mid}/gallery/undo", summary="GAL1: Undo the last import / refresh / removal — the gallery goes back exactly as it was")
async def undo(mid: str, b: UndoIn, user=Depends(vv1.editor)):
    u = await db.gal1_undo.find_one({"id": b.undo_id, "model_id": mid, "undone_at": None}, {"_id": 0})
    if not u:
        raise AppError(404, "Nothing to undo")
    m = await mod1.model(mid)
    await mod1.touch(m, {"gallery_items": u["items"], "gallery_import": u["import"], "plan2d": u["plan2d"]}, user, f"{m['name']}: gallery change undone")
    await db.gal1_undo.update_one({"id": b.undo_id}, {"$set": {"undone_at": now_iso()}})
    return await gallery_out(await mod1.model(mid), user)


class MapIn(BaseModel):
    room: str = Field(..., max_length=120)
    space_id: Optional[str] = None
    skip: bool = False


@router.put("/vv/models/{mid}/gallery/map", summary="GAL1: Map rooms — put a link room under a space, Skip it, or clear (back to automatic)")
async def map_room(mid: str, b: MapIn, user=Depends(vv1.editor)):
    m = await mod1.model(mid)
    if b.space_id and b.space_id not in {s["id"] for s in await model_spaces(m)}:
        raise AppError(400, "Choose one of this model's spaces", fields=["space_id"])
    mp = {**(m.get("gallery_map") or {})}
    k = norm(b.room)
    if b.skip:
        mp[k] = "skip"
    elif b.space_id:
        mp[k] = b.space_id
    else:
        mp.pop(k, None)
    await mod1.touch(m, {"gallery_map": mp}, user, f"{m['name']}: gallery room {b.room} {'skipped' if b.skip else 'mapped' if b.space_id else 'automatic'}")
    return await gallery_out(await mod1.model(mid), user)


@router.post("/vv/models/{mid}/gallery/photos", summary="GAL1: add a photo by hand to a space (PNG / JPG / WEBP ≤ 15 MB) — stored once by sha256")
async def add_photo(mid: str, space_id: str = Form(...), file: UploadFile = File(...), user=Depends(vv1.editor)):
    m = await mod1.model(mid)
    sp = {s["id"]: s["name"] for s in await model_spaces(m)}
    if space_id not in sp:
        raise AppError(400, "Choose one of this model's spaces", fields=["space_id"])
    data = await file.read(MAX_IMG + 1)
    if len(data) > MAX_IMG:
        raise AppError(413, "Too large (max 15 MB)")
    if not data or data[:3] not in (b"\xff\xd8\xff", b"\x89PN", b"RIF"):
        raise AppError(400, "Use a photo (PNG, JPG or WEBP)")
    try:
        a = await store_image(data, {"label": "Gallery photo", "file": (file.filename or "")[:120]})
    except Exception:  # noqa: BLE001
        raise AppError(400, "This photo couldn't be read")
    it = {"id": uuid.uuid4().hex[:12], "manual": True, "space_id": space_id, "src_room": None, "short": sp[space_id], "source_url": None, **a}
    await mod1.touch(m, {"gallery_items": (m.get("gallery_items") or []) + [it]}, user, f"{m['name']}: gallery photo added to {sp[space_id]}")
    return await gallery_out(await mod1.model(mid), user)


@router.delete("/vv/models/{mid}/gallery/photos/{iid}", summary="GAL1: remove a photo from the gallery (the stored file is kept; Undo)")
async def remove_photo(mid: str, iid: str, user=Depends(vv1.editor)):
    m = await mod1.model(mid)
    items = m.get("gallery_items") or []
    if not any(i["id"] == iid for i in items):
        raise AppError(404, "Photo not found")
    u = await snapshot(m, user, "remove")
    await mod1.touch(m, {"gallery_items": [i for i in items if i["id"] != iid]}, user, f"{m['name']}: gallery photo removed")
    return {**await gallery_out(await mod1.model(mid), user), "undo_id": u}


class OrderIn(BaseModel):
    ids: List[str]


@router.put("/vv/models/{mid}/gallery/order", summary="GAL1: reorder the photos (Present follows this order)")
async def reorder(mid: str, b: OrderIn, user=Depends(vv1.editor)):
    m = await mod1.model(mid)
    items = {i["id"]: i for i in m.get("gallery_items") or []}
    if sorted(b.ids) != sorted(items):
        raise AppError(409, "The gallery changed — reload and try again")
    await mod1.touch(m, {"gallery_items": [items[i] for i in b.ids]}, user, f"{m['name']}: gallery reordered")
    return await gallery_out(await mod1.model(mid), user)


# ---------- plans as pages ----------
def render_pdf(data):
    import pymupdf
    from PIL import Image
    doc = pymupdf.open(stream=data, filetype="pdf")
    out = []
    for page in list(doc)[:MAX_PAGES]:
        z = 2400 / max(page.rect.width, page.rect.height)
        pix = page.get_pixmap(matrix=pymupdf.Matrix(z, z), alpha=False)
        im = Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGB")
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=86, optimize=True)
        out.append(buf.getvalue())
    return out


async def pdf_pages(path):
    """PDF → page images, rendered once per stored file and cached (each page stored once by sha256)."""
    hit = path and await db.gal1_pages.find_one({"path": path}, {"_id": 0, "pages": 1})
    if hit and await _pages_ok(hit["pages"]):
        return hit["pages"]
    from storage import get_object
    data, _ = await run_in_threadpool(get_object, path)
    pages = [await store_image(b, {"label": "Plan page", "page": n + 1}) for n, b in enumerate(await run_in_threadpool(render_pdf, data))]
    pages = [{"asset_id": p["asset_id"], "w": p["w"], "h": p["h"]} for p in pages]
    await db.gal1_pages.update_one({"path": path}, {"$set": {"path": path, "pages": pages, "at": now_iso()}}, upsert=True)
    return pages


async def first_page(path):
    return (await pdf_pages(path) or [{}])[0].get("asset_id")


async def unit_model(uid):
    import present2
    p = await present2.unit_pack(uid)
    m = p and p.get("model") and await db.models.find_one({"id": p["model"]["id"], "deleted_at": None}, {"_id": 0})
    return p, m


async def plans_for(uid):
    """{2d: {name, pages}, 3d: {name, kind glb|images, pages}} for the flat (flat → model → tower → project), images or rendered PDF pages."""
    p, m = await unit_model(uid)
    out = {}
    for kind in ("2d", "3d"):
        src = ((p or {}).get("plans") or {}).get(kind)
        if not src:
            out[kind] = None
            continue
        doc = (m or {}).get(f"plan{kind}") if src.get("source") == "model" else None
        ext = (doc or {}).get("ext") or ""
        if doc and ext in mod1.MODEL3D:
            out[kind] = {"name": doc["name"], "kind": "glb", "pages": [], "poster": doc.get("poster_asset_id")}
        elif doc and ext == "pdf":
            out[kind] = {"name": doc["name"], "kind": "pages", "pages": await pdf_pages(doc["path"])}
        elif src.get("asset_id"):
            a = await db.assets.find_one({"id": src["asset_id"]}, {"_id": 0, "width": 1, "height": 1})
            out[kind] = {"name": src.get("name"), "kind": "pages", "pages": [{"asset_id": src["asset_id"], "w": (a or {}).get("width"), "h": (a or {}).get("height")}]}
        else:
            out[kind] = None
    return out


async def glb_of(uid):
    _, m = await unit_model(uid)
    doc = (m or {}).get("plan3d")
    if not doc or doc.get("ext") not in mod1.MODEL3D:
        raise AppError(404, "No 3D model")
    from storage import get_object
    data, _ = await run_in_threadpool(get_object, doc["path"])
    return Response(data, media_type=doc["content_type"], headers={"Cache-Control": "private, max-age=600", "Content-Disposition": f'inline; filename="{doc["name"]}"'})


# ---------- the meeting (session-scoped) ----------
async def present_items(uid):
    _, m = await unit_model(uid)
    if not m:
        return []
    return [{"id": i["id"], "asset_id": i["asset_id"], "w": i.get("w"), "h": i.get("h"), "space_id": i["space_id"], "label": i["short"] or i["space"] or i["src_room"] or "Photo"}
            for i in resolve(m, await model_spaces(m)) if not i["skipped"]]


@router.get("/present2/{sid}/gallery", summary="GAL1/GAL2: Your home player — this flat's imported photos in order (room label, space for ♥), the flat's spaces and ♥ chips; none → the model imports itself (import.state)")
async def meeting_gallery(sid: str, request: Request, user=Depends(front)):
    import card1
    import present2
    uid = await present2.unit_of(sid)
    items = await present_items(uid) if uid else []
    out = {"items": items, "total": len(items), "spaces": [], "hearts": {}, "import": None}
    if uid and not items:
        _, m = await unit_model(uid)
        if m:
            await gal2.kick(m, request)  # GAL2 REQ-2342: first Present of a linked, unimported model starts the import
            out["import"] = await gal2.status(await mod1.model(m["id"]))
    if items:
        from families import session
        fid = (await session(sid)).get("family_id")
        out["spaces"] = [{"id": x["id"], "name": x["name"]} for x in await card1.flat_spaces(fid, uid, user)] if fid else []
        out["hearts"] = {k: v for k, v in (await card1.state(fid, uid))["hearts"].items() if k.startswith("gallery:")} if fid else {}
    return out


@router.get("/present2/{sid}/plans", summary="GAL1: Your home inline plans — 2D pages (rendered, cached) and 3D (GLB orbit viewer or images), for this meeting's flat")
async def meeting_plans(sid: str, user=Depends(front)):
    import present2
    uid = await present2.unit_of(sid)
    return await plans_for(uid) if uid else {"2d": None, "3d": None}


@router.get("/present2/{sid}/plans/3d.glb", summary="GAL1: the meeting flat's 3D model (GLB / GLTF) for the inline orbit viewer — meeting staff, no Studio rights needed")
async def meeting_glb(sid: str, user=Depends(front)):
    import present2
    return await glb_of(await present2.unit_of(sid))


@router.post("/present2/{sid}/plans/3d-poster", summary="SEL1: the GLB 3D plan's poster (model-viewer toBlob, sent the first time staff open the 3D viewer) — stored once per model for the book")
async def meeting_glb_poster(sid: str, file: UploadFile = File(...), user=Depends(front)):
    import present2
    _, m = await unit_model(await present2.unit_of(sid))
    doc = (m or {}).get("plan3d")
    if not doc or doc.get("ext") not in mod1.MODEL3D:
        raise AppError(404, "No 3D model")
    if doc.get("poster_asset_id"):
        return {"asset_id": doc["poster_asset_id"], "stored": False}
    data = await file.read(6 * 1024 * 1024 + 1)
    if len(data) > 6 * 1024 * 1024 or data[:3] not in (b"\xff\xd8\xff", b"\x89PN", b"RIF"):
        raise AppError(400, "The 3D picture must be a JPEG, PNG or WebP under 6 MB")
    a = await store_image(data, {"kind": "plan3d_poster", "model_id": m["id"]})
    await db.models.update_one({"id": m["id"], "plan3d.poster_asset_id": None}, {"$set": {"plan3d.poster_asset_id": a["asset_id"]}})
    return {"asset_id": a["asset_id"], "stored": True}


# ---------- the TV ----------
GAL_TABS = ("photos", "2d", "3d")


def num(x, hi):
    try:
        return max(0, min(int(x or 0), hi))
    except (TypeError, ValueError):
        return 0


def clean_gal(v):
    v = v if isinstance(v, dict) else {}
    return {"i": num(v.get("i"), 999), "tab": v.get("tab") if v.get("tab") in GAL_TABS else "photos", "page": num(v.get("page"), MAX_PAGES),
            "orbit": re.sub(r"[^0-9a-z.\- %]", "", str(v.get("orbit") or ""))[:80] or None}


async def tv_gallery(link, s, f):
    """TV on Your home: the photo the tablet shows, or the plan tab / page / 3D view (only when the flat has imported photos)."""
    uid = s.get("unit_id") or ((f.get("flats") or [{}])[0]).get("unit_id")
    items = await present_items(uid) if uid else []
    if not items:
        return None
    plans = await plans_for(uid)
    ids = {i["asset_id"] for i in items} | {p["asset_id"] for k in ("2d", "3d") for p in ((plans.get(k) or {}).get("pages") or [])}
    if set(link.get("assets") or []) != ids:
        await db.tv_links.update_one({"token": link["token"]}, {"$set": {"assets": sorted(ids)}})
    return {**clean_gal(s.get("gal")), "items": [{"asset_id": i["asset_id"], "label": i["label"]} for i in items],
            "plans": {k: v and {"name": v["name"], "kind": v["kind"], "pages": v["pages"]} for k, v in plans.items()}}


@router.get("/public/tv/plan3d", summary="GAL1: the 3D model for the paired TV's Your home (live TV token only)")
async def tv_glb(token: str):
    link = await db.tv_links.find_one({"token": token, "revoked": False}, {"_id": 0, "session_id": 1})
    s = link and await db.present_sessions.find_one({"id": link["session_id"], "ended_at": None}, {"_id": 0, "unit_id": 1, "family_id": 1})
    if not s:
        raise AppError(404, "No 3D model")
    import present2
    return await glb_of(s.get("unit_id") or await present2.unit_of(link["session_id"]))
