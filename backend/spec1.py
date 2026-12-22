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
from meetings import KINDS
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
        if heic:  # REL3: HEIC is readable now (pillow-heif) — a HEIC that still won't open says so in plain words
            return f"{name} couldn't be read as a HEIC photo — save it as JPG (on iPhone: Settings → Camera → Formats → Most Compatible) and upload again", None, None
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
        "hidden_flats": it.get("hidden_flats") or [], "origin": it.get("origin"),
        "origin_label": (lambda o: f"From {o['pdf_name']} p. {o['page']}" if o.get("pdf_name") else None)(
            it.get("origin") or {}), "shown_in": await shown_count(it), "thumb": f"/api/media/{it['asset_id']}/thumb", "card": f"/api/media/{it['asset_id']}/card"}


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
        try:
            items.append(await create_item(p, user, data, mime, name, category_id, room_id, level, caption))
        except Exception:
            refused.append({"name": name, "reason": f"{name} could not be stored — the picture store is not answering; try again"})
    return {"items": items, "refused": refused}


async def create_item(p, user, data, mime, name, category_id, room_id, level, caption, origin=None):
    """One Specific item on place p (tags already checked); origin = {pdf_job, pdf_name, page} for PDF1 pictures."""
    iid = f"sp-{uuid.uuid4().hex[:12]}"
    asset = await run_in_threadpool(make_asset, "spec1", f"spec1/{p['kind']}/{p['id']}/{iid}", data, mime, {"spec_item": iid, "place": f"{p['kind']}:{p['id']}", "name": name})
    await db.assets.update_one({"id": asset["id"]}, {"$setOnInsert": asset}, upsert=True)
    from pdf1_filters import phash  # POOL1: stored so the pool can dedupe by look without re-reading the picture
    ph = await run_in_threadpool(lambda: phash(Image.open(io.BytesIO(data))))
    it = {"id": iid, "place_kind": p["kind"], "place_id": p["id"], "site_id": p["site_id"], "tower_id": p["tower_id"], "asset_id": asset["id"], "sha256": asset["sha256"], "name": name,
          "category_id": category_id, "room_id": room_id, "level": level, "caption": (caption or "").strip(), "private": False, "hidden_flats": [], "archived_at": None,
          "origin": origin, "phash": ph, "created_by": user.get("email"), "created_at": now_iso(), "updated_at": now_iso()}
    await db.spec_items.insert_one(dict(it))
    return await out(it)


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


async def item(iid, live=False):
    it = await db.spec_items.find_one({"id": iid}, {"_id": 0})
    if not it:
        raise AppError(404, "Specific picture not found")
    if live and it.get("archived_at"):
        raise AppError(409, "This picture is archived — restore it first")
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
    it = await item(iid, live=True)
    s = await patch_of(b, it)
    await db.spec_items.update_one({"id": iid}, {"$set": s})
    return await out({**it, **s})


class BulkIn(EditIn):
    ids: List[str] = Field(min_length=1, max_length=500)


@router.post("/items/bulk", summary="SPEC1: set category, room or level on many Specific pictures at once")
async def bulk(b: BulkIn, user=Depends(WRITE)):
    its = {i["id"]: i async for i in db.spec_items.find({"id": {"$in": b.ids}, "archived_at": None}, {"_id": 0})}
    if len(its) != len(set(b.ids)):
        raise AppError(404, f"{len(set(b.ids)) - len(its)} of the chosen pictures are gone or archived — nothing was changed")
    done = []
    for iid in dict.fromkeys(b.ids):
        it = its[iid]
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


def label(it, p, names):
    if it["place_kind"] == "flat":
        return "From this home" if p["personal"] else "From this flat"
    return f"From tower {names.get(it['place_id'], '')}".strip() if it["place_kind"] == "tower" else f"From project {names.get(it['place_id'], '')}".strip()


async def resolve(fid, with_hidden=False):
    """S1.3: a flat's items — its own, its tower's and its project's (meetings.KINDS: flat before tower before project). A photo placed twice shows once,
    from its most specific place. Items hidden from this flat are dropped (or, with_hidden, kept and marked for the flat page's restore switch)."""
    p = await place("flat", fid)
    ors = [{"place_kind": "flat", "place_id": fid}]
    if not p["personal"]:
        ors += [{"place_kind": "project", "place_id": p["site_id"]}] + ([{"place_kind": "tower", "place_id": p["tower_id"]}] if p["tower_id"] else [])
    names = {p["site_id"]: p["society"], p["tower_id"]: p["tower"]}
    cats, rooms = await tags_of("categories"), await tags_of("rooms")
    rows = [i async for i in db.spec_items.find({"$or": ors, "archived_at": None}, {"_id": 0})]
    rows.sort(key=lambda i: i["created_at"], reverse=True)
    rows.sort(key=lambda i: KINDS[i["place_kind"]])
    seen, res = set(), []
    for i in rows:
        hidden = fid in (i.get("hidden_flats") or [])
        if i["sha256"] in seen:
            continue
        seen.add(i["sha256"])  # a hide hides the photo here: its less specific twin stays away too
        if hidden and not with_hidden:
            continue
        res.append({**await out(i, cats, rooms), "from": label(i, p, names), "hidden": hidden})
    return res


@router.get("/flats/{fid}/resolved", summary="SPEC1: one flat's Specific pictures after inheritance, dedupe and hides, grouped by category and room (CAT1 order) — for INSP2 and the mobile app")
async def resolved(fid: str, user=Depends(READ)):
    p = await place("flat", fid)
    cats, rooms = await tags_of("categories"), await tags_of("rooms")
    groups = {}
    for x in await resolve(fid):
        g = groups.setdefault(x["category_id"], {"category_id": x["category_id"], "category": x["category"], "order": (cats.get(x["category_id"]) or {}).get("order", 10 ** 6), "rooms": {}})
        g["rooms"].setdefault(x["room_id"], {"room_id": x["room_id"], "room": x["room"], "order": (rooms.get(x["room_id"]) or {}).get("order", 10 ** 6), "items": []})["items"].append(x)
    out_ = sorted(groups.values(), key=lambda g: (g["order"], g["category"]))
    for g in out_:
        g["rooms"] = sorted(g["rooms"].values(), key=lambda r: (r["order"], r["room"]))
    return {"flat": p, "count": sum(len(r["items"]) for g in out_ for r in g["rooms"]), "groups": out_}


async def scope_flats(it):
    q = {"flat": {"id": it["place_id"]}, "tower": {"tower_id": it["place_id"]}, "project": {"site_id": it["place_id"]}}[it["place_kind"]]
    return [u async for u in db.units.find({**q, **LIVE}, {"_id": 0})]


@router.get("/items/{iid}/flats", summary="SPEC1: 'Shown in N flats' — every flat the item reaches, by tower, hidden ones marked")
async def item_flats(iid: str, user=Depends(READ)):
    it = await item(iid)
    units = await scope_flats(it)
    towers = {t["id"]: t async for t in db.towers.find({"id": {"$in": list({u.get("tower_id") for u in units})}}, {"_id": 0, "id": 1, "code": 1, "hidden": 1})}
    hid, by = set(it.get("hidden_flats") or []), {}
    for u in units:
        t = towers.get(u.get("tower_id")) or {}
        g = by.setdefault(t.get("id"), {"tower_id": t.get("id"), "tower": "Homes" if t.get("hidden") else f"Tower {t.get('code', '')}", "code": t.get("code") or "", "flats": []})
        g["flats"].append({"id": u["id"], "code": code_of(u, t), "hidden": u["id"] in hid})
    rows = sorted(by.values(), key=lambda g: g["code"])
    for g in rows:
        g["flats"].sort(key=lambda f: (len(f["code"]), f["code"]))
    return {"item_id": iid, "total": len(units), "shown_in": sum(1 for u in units if u["id"] not in hid), "towers": rows}


class HideIn(BaseModel):
    flats: List[str] = Field(min_length=1, max_length=2000)
    hidden: bool = True


@router.post("/items/{iid}/hide", summary="SPEC1: 'Hide from flats…' — hide (or restore, hidden=false) one item for the chosen flats only; never deletes it")
async def hide(iid: str, b: HideIn, user=Depends(WRITE)):
    it = await item(iid, live=True)
    ok = {u["id"] for u in await scope_flats(it)}
    bad = [f for f in b.flats if f not in ok]
    if bad:
        raise AppError(400, f"{len(bad)} of the chosen flats don't get this picture")
    op = {"$addToSet": {"hidden_flats": {"$each": b.flats}}} if b.hidden else {"$pull": {"hidden_flats": {"$in": b.flats}}}
    await db.spec_items.update_one({"id": iid}, {**op, "$set": {"updated_at": now_iso()}})
    return await item_flats(iid, user)
