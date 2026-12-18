"""SPEC1 — Specific pictures placed on a project (society), tower or flat / independent home, by category and room (CAT1).
Pictures live in Object Storage (media.make_asset); an item never touches films, walkthroughs, plans, meetings, fit results or units."""
import io
import uuid
from datetime import datetime, timedelta, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, UploadFile
from PIL import Image, UnidentifiedImageError
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

from core import AppError, db, now_iso
from media import make_asset
from routes_studio import roles_only
from sim1 import LIVE, code_of

try:  # HEIC only when a converter is already installed (no new packages)
    import pillow_heif
    pillow_heif.register_heif_opener()
    HEIC = True
except ImportError:
    HEIC = False

router = APIRouter(prefix="/api/spec", tags=["SPEC1 specific pictures"])
WRITE = roles_only(["Owner", "Designer"], "Only the owner or a designer can change specific pictures")
READ = roles_only(["Owner", "Designer", "Consultant", "Front desk"], "Only studio staff can see specific pictures")
LEVELS = {"any": "Any", "minimal": "Minimal", "modern": "Modern", "luxe": "Luxe"}
MIME = {"JPEG": "image/jpeg", "PNG": "image/png", "WEBP": "image/webp"}
MAX_MB, KEEP_DAYS, PH_ID = 25, 30, "personal-homes"


async def place(kind, pid):
    """The place an item sits on: name, society, tower; Beautiful personal homes only take items on each home."""
    if kind == "project":
        s = await db.sites.find_one({"id": pid, **LIVE}, {"_id": 0, "id": 1, "name": 1})
        t = None
    elif kind == "tower":
        t = await db.towers.find_one({"id": pid, **LIVE}, {"_id": 0, "id": 1, "code": 1, "site_id": 1, "hidden": 1})
        s = t and await db.sites.find_one({"id": t["site_id"]}, {"_id": 0, "id": 1, "name": 1})
    elif kind == "flat":
        u = await db.units.find_one({"id": pid, **LIVE}, {"_id": 0})
        if not u:
            raise AppError(404, "Flat not found")
        t = await db.towers.find_one({"id": u.get("tower_id")}, {"_id": 0, "id": 1, "code": 1, "site_id": 1, "hidden": 1})
        s = await db.sites.find_one({"id": u["site_id"]}, {"_id": 0, "id": 1, "name": 1})
        return {"kind": "flat", "id": pid, "name": code_of(u, t or {}), "site_id": u["site_id"], "society": (s or {}).get("name"), "tower_id": u.get("tower_id"),
                "tower": (t or {}).get("code"), "personal": u["site_id"] == PH_ID}
    else:
        raise AppError(404, "Place not found — use project, tower or flat")
    if not s:
        raise AppError(404, "Society not found" if kind == "project" else "Tower not found")
    return {"kind": kind, "id": pid, "name": s["name"] if kind == "project" else (f"{s['name']} homes" if t.get("hidden") else f"Tower {t['code']}"),
            "site_id": s["id"], "society": s["name"], "tower_id": t and t["id"], "tower": t and t["code"], "personal": s["id"] == PH_ID}


async def tags_of(group):
    return {t["id"]: t async for t in db.tags.find({"group": group, "archived_at": None}, {"_id": 0, "id": 1, "name": 1, "order": 1, "rooms": 1})}


async def check_tags(category_id, room_id):
    """Category must be a live CAT1 category; room defaults to the category's first room."""
    cat = (await tags_of("categories")).get(category_id or "")
    if not cat:
        raise AppError(400, "Choose a category for the photos")
    room_id = room_id or (cat.get("rooms") or [None])[0]
    if not room_id or room_id not in await tags_of("rooms"):
        raise AppError(400, "Choose a room for the photos")
    return category_id, room_id


def level_of(v):
    v = (v or "any").lower()
    if v not in LEVELS:
        raise AppError(400, "Level must be Any, Minimal, Modern or Luxe")
    return v


def refusal(name, data, ctype):
    """A plain reason why one file can't be a Specific picture, or (None, data, mime) when it can."""
    if len(data) > MAX_MB * 1024 * 1024:
        return f"{name} is larger than {MAX_MB} MB", None, None
    heic = (ctype or "").lower() in ("image/heic", "image/heif") or name.lower().endswith((".heic", ".heif"))
    if heic and not HEIC:
        return f"{name} is a HEIC photo, which this studio can't convert yet — save it as JPG (on iPhone: Settings → Camera → Formats → Most Compatible) and upload again", None, None
    try:
        img = Image.open(io.BytesIO(data))
        img.load()
    except UnidentifiedImageError:
        return f"{name} is not a photo — use JPG, PNG or WebP", None, None
    except Exception:
        return f"{name} could not be read — it may be damaged", None, None
    if img.format in MIME:
        return None, data, MIME[img.format]
    if heic:
        buf = io.BytesIO()
        img.convert("RGB").save(buf, "JPEG", quality=90)
        return None, buf.getvalue(), "image/jpeg"
    return f"{name} is a {img.format or 'different'} file — use JPG, PNG or WebP", None, None


async def shown_count(it):
    q = {"flat": {"id": it["place_id"]}, "tower": {"tower_id": it["place_id"]}, "project": {"site_id": it["place_id"]}}[it["place_kind"]]
    ids = [u["id"] async for u in db.units.find({**q, **LIVE}, {"_id": 0, "id": 1})]
    return len(set(ids) - set(it.get("hidden_flats") or []))


async def out(it, cats=None, rooms=None):
    cats, rooms = cats or await tags_of("categories"), rooms or await tags_of("rooms")
    c, r = cats.get(it["category_id"]) or {}, rooms.get(it["room_id"]) or {}
    return {k: it.get(k) for k in ("id", "place_kind", "place_id", "asset_id", "name", "category_id", "room_id", "level", "caption", "private", "archived_at", "created_at", "updated_at")} | {
        "category": c.get("name") or "(archived category)", "room": r.get("name") or "(archived room)", "level_label": LEVELS.get(it.get("level"), "Any"),
        "hidden_flats": it.get("hidden_flats") or [], "shown_in": await shown_count(it), "thumb": f"/api/media/{it['asset_id']}/thumb", "card": f"/api/media/{it['asset_id']}/card"}


@router.post("/{kind}/{pid}/photos", summary="SPEC1: upload many photos to a project / tower / flat at once — category required (CAT1), room defaults to its first room; bad files are refused with a plain reason, the rest upload")
async def upload(kind: str, pid: str, files: List[UploadFile] = File(...), category_id: str = Form(""), room_id: str = Form(""), level: str = Form("any"),
                 caption: str = Form("", max_length=200), user=Depends(WRITE)):
    p = await place(kind, pid)
    if p["personal"] and kind != "flat":
        raise AppError(400, "Beautiful personal homes don't share pictures — add them on each home")
    category_id, room_id = await check_tags(category_id, room_id)
    level = level_of(level)
    items, refused = [], []
    for f in files:
        name = f.filename or "photo"
        data = await f.read(MAX_MB * 1024 * 1024 + 1)
        reason, data, mime = await run_in_threadpool(refusal, name, data, f.content_type)
        if reason:
            refused.append({"name": name, "reason": reason})
            continue
        iid = f"sp-{uuid.uuid4().hex[:12]}"
        try:
            asset = await run_in_threadpool(make_asset, "spec1", f"spec1/{kind}/{pid}/{iid}", data, mime, {"spec_item": iid, "place": f"{kind}:{pid}", "name": name})
        except Exception:
            refused.append({"name": name, "reason": f"{name} could not be stored — the picture store is not answering; try again"})
            continue
        await db.assets.update_one({"id": asset["id"]}, {"$setOnInsert": asset}, upsert=True)
        it = {"id": iid, "place_kind": kind, "place_id": pid, "site_id": p["site_id"], "tower_id": p["tower_id"], "asset_id": asset["id"], "sha256": asset["sha256"], "name": name,
              "category_id": category_id, "room_id": room_id, "level": level, "caption": caption.strip(), "private": False, "hidden_flats": [], "archived_at": None,
              "created_by": user.get("email"), "created_at": now_iso(), "updated_at": now_iso()}
        await db.spec_items.insert_one(dict(it))
        items.append(await out(it))
    return {"items": items, "refused": refused}


@router.get("/{kind}/{pid}", summary="SPEC1: the Specific pictures placed on this project / tower / flat, plus archived ones still restorable (30 days); on a flat also what it inherits")
async def place_items(kind: str, pid: str, user=Depends(READ)):
    p = await place(kind, pid)
    cats, rooms = await tags_of("categories"), await tags_of("rooms")
    since = (datetime.now(timezone.utc) - timedelta(days=KEEP_DAYS)).isoformat()
    own = [await out(i, cats, rooms) async for i in db.spec_items.find({"place_kind": kind, "place_id": pid, "archived_at": None}, {"_id": 0}).sort("created_at", -1)]
    gone = [await out(i, cats, rooms) async for i in db.spec_items.find({"place_kind": kind, "place_id": pid, "archived_at": {"$gte": since}}, {"_id": 0}).sort("archived_at", -1)]
    res = {"place": p, "items": own, "archived": gone, "can_edit": user["role"] in ("Owner", "Designer"), "heic": HEIC, "max_mb": MAX_MB, "levels": LEVELS}
    if kind == "flat":
        res["inherited"] = [x for x in await resolve(pid, with_hidden=True) if x["place_kind"] != "flat"]
    return res


class EditIn(BaseModel):
    category_id: Optional[str] = None
    room_id: Optional[str] = None
    level: Optional[str] = None
    caption: Optional[str] = Field(None, max_length=200)
    private: Optional[bool] = None


async def item(iid):
    it = await db.spec_items.find_one({"id": iid}, {"_id": 0})
    if not it:
        raise AppError(404, "Specific picture not found")
    return it


async def patch_of(b: EditIn, it):
    s = {}
    if b.category_id is not None or b.room_id is not None:
        cid = b.category_id or it["category_id"]
        room = b.room_id if b.room_id is not None else (None if b.category_id and b.category_id != it["category_id"] else it["room_id"])
        s["category_id"], s["room_id"] = await check_tags(cid, room)
    if b.level is not None:
        s["level"] = level_of(b.level)
    if b.caption is not None:
        s["caption"] = b.caption.strip()
    if b.private is not None:
        s["private"] = b.private
    return {**s, "updated_at": now_iso()}


@router.patch("/items/{iid}", summary="SPEC1: edit category, room, level, caption or the 'Private to this place' flag — every flat shows the change at once")
async def edit(iid: str, b: EditIn, user=Depends(WRITE)):
    it = await item(iid)
    s = await patch_of(b, it)
    await db.spec_items.update_one({"id": iid}, {"$set": s})
    return await out({**it, **s})


class BulkIn(EditIn):
    ids: List[str] = Field(min_length=1, max_length=500)


@router.post("/items/bulk", summary="SPEC1: set category, room or level on many Specific pictures at once")
async def bulk(b: BulkIn, user=Depends(WRITE)):
    done = []
    for iid in b.ids:
        it = await item(iid)
        s = await patch_of(b, it)
        await db.spec_items.update_one({"id": iid}, {"$set": s})
        done.append(await out({**it, **s}))
    return {"items": done}


@router.post("/items/{iid}/archive", summary="SPEC1: archive — gone from every flat; restorable for 30 days")
async def archive(iid: str, user=Depends(WRITE)):
    it = await item(iid)
    s = {"archived_at": now_iso(), "archived_by": user.get("email")}
    await db.spec_items.update_one({"id": iid}, {"$set": s})
    return await out({**it, **s})


@router.post("/items/{iid}/restore", summary="SPEC1: restore an archived Specific picture (within 30 days)")
async def restore(iid: str, user=Depends(WRITE)):
    it = await item(iid)
    if not it.get("archived_at"):
        raise AppError(409, "This picture is not archived")
    if datetime.fromisoformat(it["archived_at"]) < datetime.now(timezone.utc) - timedelta(days=KEEP_DAYS):
        raise AppError(410, f"Archived more than {KEEP_DAYS} days ago — it can't be restored")
    await db.spec_items.update_one({"id": iid}, {"$set": {"archived_at": None, "updated_at": now_iso()}})
    return await out({**it, "archived_at": None})


async def resolve(fid, with_hidden=False):  # S1.3
    return []
