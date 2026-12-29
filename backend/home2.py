"""HOME H2: ♥ the FINAL design on Home. A VV Connect `design` reply (or, for a site that isn't connected, one screenshot) becomes a Home design heart:
one card1_selections row (key hdesign:<id>, kind "home") in the EXISTING heart system + its details in home_designs (space, site space, look, story,
link, colours, finishes, picture / swatch asset refs — never Base64). Pictures are decoded and re-encoded with Pillow and stored once per sha."""
import base64
import binascii
import hashlib
import io
import json
import logging
import re
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, UploadFile
from fastapi.concurrency import run_in_threadpool

import home6
from PIL import Image, ImageOps, UnidentifiedImageError
from pydantic import BaseModel, Field

import card1
import home1
import hrt1
from core import AppError, db, now_iso, owner_only
from routes_studio import roles_only

log = logging.getLogger("vv.home2")
router = APIRouter(prefix="/api/home2", tags=["HOME2 Home design hearts"])
front = roles_only(["Owner", "Designer", "Consultant", "Front desk"], "Only studio staff can save designs")
MB = 1024 * 1024
RATE_MSG = "Too many saves in a minute — wait a moment and try again"
CAPTURE_MAX, SHOT_MAX, SWATCH_MAX = 8 * MB, 25 * MB, 2 * MB
OK_FORMATS = {"JPEG", "PNG", "WEBP"}
HEX = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$")
TWICE_S = 2  # REQ-3078: a second tap on the same design within 2 s is the same save
Image.MAX_IMAGE_PIXELS = 60_000_000


def ref():
    import errlog
    req = (errlog.CTX.get() or {}).get("request")
    return getattr(getattr(req, "state", None), "ref", None) or "VV-" + uuid.uuid4().hex[:12].upper()  # the response's own reference


def refuse(status, what, detail):
    r = ref()
    log.error("HOME2 refused %s: %s · Ref %s", what, detail, r)  # → Studio Error log (errlog keeps any logged "Ref X")
    raise AppError(status, f"{what} · Ref {r}", code="home_refused")


def _s(x, n):
    return x.strip()[:n] if isinstance(x, str) else ""


def reencode(data, limit, what, long_side=2400):
    """Decode with Pillow (JPEG / PNG / WebP only), strip metadata, re-encode as JPEG q90 — the bytes we store are always ours."""
    if not data:
        refuse(400, f"{what}: the picture is empty", "empty")
    if len(data) > limit:
        refuse(413, f"{what}: the picture is larger than {limit // MB} MB", f"{len(data)} bytes")
    head = data[:16]
    if head[4:12] in (b"ftypheic", b"ftypheix", b"ftypmif1", b"ftyphevc") or head[4:8] == b"ftyp":
        refuse(415, "HEIC photos can't be read here — please send a JPG, PNG or WebP", "heic")
    try:
        im = Image.open(io.BytesIO(data))
        fmt = im.format
        if fmt not in OK_FORMATS:
            refuse(415, f"{what}: only JPG, PNG or WebP pictures", f"format {fmt}")
        im.load()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError, SyntaxError, ValueError) as e:
        refuse(415, f"{what}: that isn't a readable JPG, PNG or WebP picture", type(e).__name__)
    im = ImageOps.exif_transpose(im)
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA")
        bg = Image.new("RGB", im.size, (255, 255, 255))
        bg.paste(im, mask=im.split()[-1])
        im = bg
    else:
        im = im.convert("RGB")
    if max(im.size) > long_side:
        im.thumbnail((long_side, long_side), Image.LANCZOS)
    out = io.BytesIO()
    im.save(out, "JPEG", quality=90, optimize=True)
    return out.getvalue()


async def store(data, label):
    """One asset per sha256 (re-encoded bytes) in object storage; returns the asset id."""
    from media import make_asset
    sha = hashlib.sha256(data).hexdigest()
    a = await db.assets.find_one({"source": "home2", "sha256": sha}, {"_id": 0, "id": 1})
    if not a:
        a = await run_in_threadpool(make_asset, "home2", f"home2/{sha}", data, "image/jpeg", {"label": label[:80]})
        await db.assets.update_one({"id": a["id"]}, {"$setOnInsert": a}, upsert=True)
    return a["id"], sha


def data_url_bytes(u, limit, what):
    if not isinstance(u, str) or not u.startswith("data:") or "," not in u[:120]:
        refuse(400, f"{what}: the site didn't send a picture", "not a data URL")
    head, b64 = u.split(",", 1)
    if ";base64" not in head:
        refuse(400, f"{what}: the site didn't send a picture", "not base64")
    if len(b64) > limit * 4 // 3 + 16:
        refuse(413, f"{what}: the picture is larger than {limit // MB} MB", f"{len(b64)} base64 chars")
    try:
        return base64.b64decode(b64, validate=False)
    except (binascii.Error, ValueError):
        refuse(400, f"{what}: the picture couldn't be read", "bad base64")


async def meeting(sid):
    s, fid, uid = await card1.ctx(sid)
    m = await home1.session_model(sid)
    h = await home1.resolve(m)
    if not h:
        raise AppError(409, "This flat's model has no Home site", code="no_home")
    return s, fid, uid, m, h


def same_origin(link, origin):
    try:
        return home1.clean_link(link)[1] == origin
    except AppError:
        return False


async def room_for(m, h, fid, uid, site_space, room_id):
    spaces = {x["id"]: x["name"] for x in await card1.flat_spaces(fid, uid, None)}
    if room_id:
        if room_id not in spaces:
            raise AppError(400, "That space is not in this flat", fields=["room_id"])
        if site_space.get("id"):  # REQ-3056: remember the answer for this model (against the link it uses: own or tower's)
            await home1.remember_match(m, site_space["id"], room_id)
        return room_id, spaces[room_id]
    rid = (h.get("matches") or {}).get(site_space.get("id"))
    if rid in spaces:
        return rid, spaces[rid]
    raise AppError(409, "Which space is this for?", code="which_space", fields=["room_id"])


async def fail_switch():
    return bool((await db.settings.find_one({"id": "home2_test"}, {"_id": 0, "fail_save": 1}) or {}).get("fail_save"))


async def save(sid, fid, uid, m, h, user, d):
    if await fail_switch():
        raise RuntimeError("HOME2 TEST-ONLY server-fail switch is on")
    key = f"hdesign:{d['id']}"
    row = {"id": uuid.uuid4().hex[:12], "family_id": fid, "unit_id": uid, "key": key, "kind": "home", "title": d["title"][:120], "asset_id": d["picture_asset"], "img": None,
           "room_id": d["room_id"], "room": d["room"], "category_id": None, "category": None, "look": None, "source": "Home", "at": d["at"], "by": user["name"], "session_id": sid}
    await db.home_designs.insert_one(dict(d))
    await db.card1_selections.insert_one(dict(row))
    await card1.ping(sid, key)
    await card1.audit(user, fid, "heart", key, d["title"], [d["room"]])
    return row


def out(d, sel=None):
    return {"id": d["id"], "key": f"hdesign:{d['id']}", "title": d["title"], "story": d.get("story"), "link": d.get("link"), "room_id": d["room_id"], "room": d["room"],
            "site_space": d.get("site_space"), "colours": d.get("colours") or [], "finishes": d.get("finishes") or [], "picture_asset": d["picture_asset"],
            "source": d["source"], "at": d["at"], "sel_id": sel and sel["id"], "hearted": bool(sel)}


async def recent_same(fid, uid, link, req_id):
    q = {"family_id": fid, "unit_id": uid, "$or": [{"req_id": req_id}] if req_id else []}
    since = (datetime.now(timezone.utc) - timedelta(seconds=TWICE_S)).isoformat()
    if link:
        q["$or"].append({"link": link, "at": {"$gte": since}})
    if not q["$or"]:
        return None
    return await db.home_designs.find_one(q, {"_id": 0}, sort=[("at", -1)])


async def listing(fid, uid):
    sels = {r["key"]: r async for r in db.card1_selections.find({"family_id": fid, "unit_id": uid, "kind": "home"}, {"_id": 0})}
    ids = [k.split(":", 1)[1] for k in sels]
    ds = [d async for d in db.home_designs.find({"id": {"$in": ids}}, {"_id": 0}).sort("at", 1)]
    return [out(d, sels.get(f"hdesign:{d['id']}")) for d in ds]


@router.get("/{sid}/designs", summary="HOME2: this family's hearted Home designs (filled ♥ by link) + the flat's spaces for 'Which space is this for?'")
async def designs(sid: str, user=Depends(front)):
    s, fid, uid = await card1.ctx(sid)
    return {"designs": await listing(fid, uid), "spaces": [{"id": x["id"], "name": x["name"]} for x in await card1.flat_spaces(fid, uid, None)]}


def hex_of(v):
    """H6 REQ-3147: '#2d7f7a', '2D7F7A' and ' #2D7F7A ' all read as #2D7F7A; anything else is not a colour."""
    if not isinstance(v, str):
        return None
    v = v.strip()
    v = v if v.startswith("#") else "#" + v
    return v.upper() if HEX.match(v) else None


def colours_of(raw):
    out_ = []
    for c in raw if isinstance(raw, list) else []:
        if isinstance(c, (list, tuple)) and len(c) in (2, 3):  # H6 REQ-3147: [name, hex] / [part, name, hex] pairs
            c = dict(zip(("name", "hex") if len(c) == 2 else ("part", "name", "hex"), c))
        elif isinstance(c, str):
            c = {"hex": c}
        if isinstance(c, dict) and (h := hex_of(c.get("hex"))):
            out_.append({"part": _s(c.get("part"), 80), "name": _s(c.get("name"), 80), "hex": h})
    return out_[:40]


async def finishes_of(raw):
    res = []
    for f in (raw if isinstance(raw, list) else [])[:80]:
        if not isinstance(f, dict) or not (_s(f.get("where"), 80) or _s(f.get("finish"), 160)):
            continue
        x = {"where": _s(f.get("where"), 80), "finish": _s(f.get("finish"), 160)}
        if hex_of(f.get("hex")):
            x["hex"] = hex_of(f.get("hex"))
        if isinstance(f.get("swatch"), str) and f["swatch"].startswith("data:"):
            try:
                b = await run_in_threadpool(reencode, data_url_bytes(f["swatch"], SWATCH_MAX, "A finish swatch"), SWATCH_MAX, "A finish swatch", 480)
                x["swatch_asset"] = (await store(b, f"Swatch · {x['finish']}"))[0]
            except AppError:
                pass  # tolerant: one unreadable swatch never loses the design (its name stays)
        res.append(x)
    return res


@router.post("/{sid}/designs", summary="HOME2: save the design on screen (VV Connect `design` reply: meta JSON + the picture file) as one Home design heart")
async def capture(sid: str, meta: str = Form(..., max_length=400_000), picture: UploadFile = File(...), room_id: Optional[str] = Form(None, max_length=60), user=Depends(front)):
    s, fid, uid, m, h = await meeting(sid)
    if not home6.rate_ok(sid):  # H6 REQ-3151
        refuse(429, RATE_MSG, "rate limit")
    try:
        d = json.loads(meta)
        assert isinstance(d, dict)
    except (ValueError, AssertionError):
        refuse(400, "Couldn't take this design — the site's reply wasn't readable", "meta json")
    link = _s(d.get("link"), 4000)
    if not same_origin(link, h["origin"]):  # REQ-3046: the design must come from this model's own Home site
        refuse(400, "Couldn't take this design — it isn't from this flat's Home site", f"link origin != {h['origin']}")
    req_id = _s(d.get("reqId"), 60)
    again = await recent_same(fid, uid, link, req_id)
    if again:  # REQ-3078: double tap → one design
        return {"design": out(again, await db.card1_selections.find_one({"key": f"hdesign:{again['id']}", "family_id": fid}, {"_id": 0, "id": 1})), "again": True}
    sp = d.get("space") if isinstance(d.get("space"), dict) else {"id": d["space"], "name": d["space"]} if isinstance(d.get("space"), str) else {}  # H6 REQ-3147: a plain space name
    site_space = {"id": _s(sp.get("id"), 80), "name": _s(sp.get("name"), 120)}
    rid, rname = await room_for(m, h, fid, uid, site_space, room_id)
    raw = await picture.read(CAPTURE_MAX + 1)
    pic = await run_in_threadpool(reencode, raw, CAPTURE_MAX, "Couldn't take this design")
    aid, sha = await store(pic, f"Home design · {rname}")
    rec = {"id": uuid.uuid4().hex[:12], "family_id": fid, "unit_id": uid, "model_id": m["id"], "session_id": sid, "req_id": req_id or None, "source": "capture",
           "origin": h["origin"], "link": link, "site_space": site_space, "room_id": rid, "room": rname, "title": _s(d.get("title"), 200) or "Home design",
           "story": _s(d.get("story"), 2000), "colours": colours_of(d.get("colours")), "finishes": await finishes_of(d.get("finishes")),
           "picture_asset": aid, "picture_sha": sha, "at": now_iso(), "by": user["name"]}
    sel = await save(sid, fid, uid, m, h, user, rec)
    return {"design": out(rec, sel), "again": False}


@router.post("/{sid}/screenshots", summary="HOME2: not connected — 'Add screenshot of the final design' (one JPG / PNG / WebP ≤ 25 MB, a space, an optional name)")
async def screenshot(sid: str, file: UploadFile = File(...), room_id: str = Form(..., max_length=60), name: str = Form("", max_length=120),
                     link: str = Form("", max_length=4000), user=Depends(front)):
    s, fid, uid, m, h = await meeting(sid)
    if not home6.rate_ok(sid):  # H6 REQ-3151
        refuse(429, RATE_MSG, "rate limit")
    if (file.filename or "").lower().endswith((".heic", ".heif")) or (file.content_type or "").lower() in ("image/heic", "image/heif"):
        refuse(415, "HEIC photos can't be read here — please send a JPG, PNG or WebP", "heic by name/type")
    rid, rname = await room_for(m, h, fid, uid, {}, room_id)
    raw = await file.read(SHOT_MAX + 1)
    pic = await run_in_threadpool(reencode, raw, SHOT_MAX, "Couldn't add the screenshot")
    aid, sha = await store(pic, f"Home screenshot · {rname}")
    rec = {"id": uuid.uuid4().hex[:12], "family_id": fid, "unit_id": uid, "model_id": m["id"], "session_id": sid, "req_id": None, "source": "screenshot",
           "origin": h["origin"], "link": link if link and same_origin(link, h["origin"]) else h["url"], "site_space": {}, "room_id": rid, "room": rname,
           "title": name.strip()[:120] or "Home design", "story": "", "colours": [], "finishes": [], "picture_asset": aid, "picture_sha": sha, "at": now_iso(), "by": user["name"]}
    sel = await save(sid, fid, uid, m, h, user, rec)
    return {"design": out(rec, sel)}


@router.delete("/{sid}/designs/{did}", summary="HOME2: un-heart a Home design (10 s Undo via /hrt1/{sid}/undo); its details stay for Undo")
async def remove(sid: str, did: str, user=Depends(front)):
    s, fid, uid = await card1.ctx(sid)
    r = await db.card1_selections.find_one({"family_id": fid, "unit_id": uid, "key": f"hdesign:{did}"}, {"_id": 0})
    if not r:
        raise AppError(404, "That design isn't hearted any more")
    await db.card1_selections.delete_one({"id": r["id"]})
    await db.home_designs.update_one({"id": did}, {"$set": {"removed_at": now_iso()}})  # H6 REQ-3153: kept 30 days for Undo / History, then tidy_orphans may drop it
    undo = await hrt1.undo_rows(fid, uid, [r], [r["id"]])
    await card1.ping(sid, r["key"])
    await card1.audit(user, fid, "remove", r["key"], r.get("title"), [r.get("room") or "Whole home"])
    return {"removed": True, "undo_id": undo}


async def details(keys):
    """hrt1 / share: home_designs for hdesign:<id> keys."""
    ids = [k.split(":", 1)[1] for k in keys if str(k).startswith("hdesign:")]
    return {f"hdesign:{d['id']}": d async for d in db.home_designs.find({"id": {"$in": ids}}, {"_id": 0})} if ids else {}


class FailIn(BaseModel):
    fail_save: bool = Field(..., description="TEST-ONLY: make the next Home heart saves fail on the server (Error log Ref)")


@router.put("/test/fail-switch", summary="HOME2 TEST-ONLY (Owner): the server-fail switch for the REQ-3081 check", include_in_schema=False)
async def set_fail(b: FailIn, user=Depends(owner_only("Only the Owner can use test switches"))):
    await db.settings.update_one({"id": "home2_test"}, {"$set": {"fail_save": b.fail_save, "at": now_iso()}}, upsert=True)
    return {"fail_save": b.fail_save}


class FreezeFailIn(BaseModel):
    fail_freeze: bool


@router.put("/test/freeze-fail-switch", summary="HOME3 TEST-ONLY (Owner): make the Home part of the next Confirm fail (REQ-3084 check)", include_in_schema=False)
async def set_freeze_fail(b: FreezeFailIn, user=Depends(owner_only("Only the Owner can use test switches"))):
    await db.settings.update_one({"id": "home3_test"}, {"$set": {"fail_freeze": b.fail_freeze, "at": now_iso()}}, upsert=True)
    return {"fail_freeze": b.fail_freeze}
