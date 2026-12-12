import difflib
import hashlib
import io
import re
import uuid
from typing import Any, Optional

from fastapi import APIRouter, Depends, File, UploadFile
from PIL import Image
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

from core import AppError, current_user, db, fold, ist_label, now_iso
from media import make_asset
from routes_library import strip_internal

router = APIRouter(prefix="/api", tags=["design studio"], dependencies=[Depends(current_user)])
THEMES = ["minimal", "modern", "royal"]
ROOMS = ["Living", "Dining", "Kitchen", "Bedrooms", "Bathrooms", "Foyer", "Puja", "Study", "Balcony", "Utility", "Office"]
CHOICE = ["Single choice", "Multiple choice", "Kit", "Requirement"]
UNITS = ["Piece", "Pair", "Set", "Running ft", "Sq ft"]
VIEW_ROLES = ["Hero", "Opening", "Detail", "Context", "Raw", "Sample"]
RIGHTS = ["Own photo", "CC0", "Licensed", "Unknown"]
AUDIENCES = ["Private", "Showroom", "Public"]
MIME = {"JPEG": "image/jpeg", "PNG": "image/png", "WEBP": "image/webp"}


def roles_only(roles, message):
    async def dep(user=Depends(current_user)):
        if user["role"] not in roles:
            raise AppError(403, message)
        return user
    return dep


editor = roles_only(["Owner", "Designer"], "Only the owner or a designer can edit the design studio")
approver = roles_only(["Owner", "Publisher"], "Only a publisher or the owner can approve designs")


# ---------- categories ----------
class PlacementIn(BaseModel):
    theme: str
    label: Optional[str] = None
    sequence: int = 0
    rooms_include: list[str] = Field(default_factory=list)
    rooms_exclude: list[str] = Field(default_factory=list)


class CategoryIn(BaseModel):
    name: str = Field(default="", max_length=120)
    parent_id: Optional[str] = None
    aliases: list[str] = Field(default_factory=list)
    key: Optional[str] = None
    icon: Optional[str] = None
    choice_type: str = "Single choice"
    segment: str = "Home"
    supply: str = "Configurable"
    units: list[str] = Field(default_factory=lambda: ["Piece"])
    depends_on: list[str] = Field(default_factory=list)
    excludes: list[str] = Field(default_factory=list)
    placements: list[PlacementIn] = Field(default_factory=list)
    confirm_new: bool = False


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", fold(s)).strip("-")[:40] or uuid.uuid4().hex[:6]


async def design_counts():
    legacy = {r["_id"]: r["n"] async for r in db.items.aggregate([{"$match": {"source": {"$ne": "studio"}}}, {"$group": {"_id": "$family", "n": {"$sum": 1}}}])}
    studio = {r["_id"]: r["n"] async for r in db.items.aggregate([{"$match": {"source": "studio"}}, {"$group": {"_id": "$category_id", "n": {"$sum": 1}}}])}
    return legacy, studio


async def sync_retired():
    gone = [c["id"] async for c in db.categories.find({"$or": [{"retired": True}, {"merged_into": {"$ne": None}}]}, {"id": 1})]
    await db.items.update_many({"source": "studio", "category_id": {"$in": gone}}, {"$set": {"category_retired": True}})
    await db.items.update_many({"source": "studio", "category_id": {"$nin": gone}}, {"$set": {"category_retired": False}})


def with_state(c, legacy, studio):
    n = (legacy.get(c.get("legacy_family"), 0) if c.get("legacy_family") else 0) + studio.get(c["id"], 0)
    c["design_count"] = n
    c["state"] = "Merged" if c.get("merged_into") else "Retired" if c.get("retired") else "Draft" if c.get("draft") or not n else "Active"
    return c


def validate_cat(b: CategoryIn):
    if not b.name.strip():
        raise AppError(400, "Category name is required", fields=["name"])
    for v, allowed, label in ((b.choice_type, CHOICE, "choice type"), (b.segment, ["Home", "Office", "Both"], "Home / Office"),
                              (b.supply, ["Configurable", "Fixed supply"], "supply")):
        if v not in allowed:
            raise AppError(400, f"Choose a valid {label}")
    if any(u not in UNITS for u in b.units):
        raise AppError(400, "Unknown quantity unit")
    for p in b.placements:
        if p.theme not in THEMES or any(r not in ROOMS for r in p.rooms_include + p.rooms_exclude):
            raise AppError(400, "Placement theme or room is not recognised")


async def similar(name, exclude=None):
    f = fold(name)
    out = []
    async for c in db.categories.find({"merged_into": None, "retired": {"$ne": True}}, {"_id": 0, "id": 1, "name": 1, "aliases": 1, "parent_id": 1}):
        if c["id"] == exclude:
            continue
        for i, n in enumerate([c["name"], *c.get("aliases", [])]):
            g = fold(n)
            words = re.findall(r"[a-z0-9]+", g)
            prefix = i == 0 and len(f) > 3 and any(w.startswith(f) or (f.startswith(w) and len(w) > 3) for w in words)
            if g == f or prefix or difflib.SequenceMatcher(None, f, g).ratio() >= 0.8:
                out.append(c)
                break
    return out


@router.get("/studio/meta", summary="Design-studio vocabularies")
async def meta():
    return {"themes": THEMES, "rooms": ROOMS, "choice_types": CHOICE, "units": UNITS, "view_roles": VIEW_ROLES,
            "rights": RIGHTS, "audiences": AUDIENCES, "segments": ["Home", "Office", "Both"]}


@router.get("/studio/categories", summary="Category tree (staff) with state and design counts")
async def categories(include_retired: bool = False):
    legacy, studio = await design_counts()
    rows = [with_state(c, legacy, studio) async for c in db.categories.find({} if include_retired else {"merged_into": None}, {"_id": 0}).sort([("order", 1), ("name", 1)])]
    return {"categories": rows, "current_version": (await db.tree_meta.find_one({"id": "tree"}) or {}).get("current_version")}


@router.get("/studio/categories/similar", summary="Similar-name suggestions")
async def similar_route(name: str):
    return {"similar": await similar(name)}


@router.get("/studio/categories/{cid}", summary="One category (merged IDs resolve to their target)")
async def category(cid: str):
    c = await db.categories.find_one({"$or": [{"id": cid}, {"key": cid}, {"alias_ids": cid}]}, {"_id": 0})
    if not c:
        raise AppError(404, "Category not found")
    resolved_from = None
    while c.get("merged_into"):
        resolved_from = resolved_from or c["id"]
        c = await db.categories.find_one({"id": c["merged_into"]}, {"_id": 0})
    if c["id"] != cid and cid in c.get("alias_ids", []):
        resolved_from = cid
    legacy, studio = await design_counts()
    c = with_state(c, legacy, studio)
    c["resolved_from"] = resolved_from
    q = {"$or": [{"category_id": c["id"]}] + ([{"family": c["legacy_family"]}] if c.get("legacy_family") else [])}
    c["designs"] = [d async for d in db.items.find(q, {"_id": 0, "key": 1, "title": 1, "status": 1, "hero_asset": 1, "image_count": 1, "approved_themes": 1, "field_values": 1, "source": 1}).limit(60)]
    for d in c["designs"]:
        d["missing_required"] = missing_required(c, d.get("field_values") or {}) if d.get("source") == "studio" else []
        d.pop("field_values", None)
    parents, p = [], c.get("parent_id")
    while p:
        pc = await db.categories.find_one({"id": p}, {"_id": 0, "id": 1, "name": 1, "parent_id": 1})
        if not pc:
            break
        parents.insert(0, {"id": pc["id"], "name": pc["name"]})
        p = pc.get("parent_id")
    c["parents"] = parents
    return c


@router.post("/studio/categories", summary="Create a category (owner/designer)")
async def create_category(b: CategoryIn, user=Depends(editor)):
    validate_cat(b)
    if not b.confirm_new and await similar(b.name):
        raise AppError(409, "A similar category already exists — open it or confirm a new one", code="similar_exists")
    key = b.key or slug(b.name)
    if await db.categories.find_one({"key": key}):
        key = f"{key}-{uuid.uuid4().hex[:4]}"
    sib = await db.categories.count_documents({"parent_id": b.parent_id})
    doc = {**b.model_dump(exclude={"confirm_new"}), "id": uuid.uuid4().hex[:12], "key": key, "order": sib, "fields": [],
           "fields_version": 1, "field_history": [], "legacy_family": None, "merged_into": None, "alias_ids": [],
           "retired": False, "created_by": user["name"], "created_at": now_iso()}
    await db.categories.insert_one(dict(doc))
    return await category(doc["id"])


@router.put("/studio/categories/{cid}", summary="Update a category")
async def update_category(cid: str, b: CategoryIn, user=Depends(editor)):
    validate_cat(b)
    data = b.model_dump(exclude={"confirm_new", "key"})
    r = await db.categories.update_one({"id": cid}, {"$set": {**data, "draft": False, "updated_at": now_iso()}})
    if not r.matched_count:
        raise AppError(404, "Category not found")
    return await category(cid)


class OrderIn(BaseModel):
    ids: list[str]


@router.post("/studio/categories/order", summary="Save sibling order")
async def reorder(b: OrderIn, user=Depends(editor)):
    for i, cid in enumerate(b.ids):
        await db.categories.update_one({"id": cid}, {"$set": {"order": i}})
    return {"ok": True}


@router.post("/studio/categories/{cid}/clone", summary="Clone a branch as Draft (designs keep image rights/audience)")
async def clone(cid: str, user=Depends(editor)):
    src = await db.categories.find_one({"id": cid}, {"_id": 0})
    if not src:
        raise AppError(404, "Category not found")
    return await category(await clone_branch(src, src.get("parent_id"), f"Copy of {src['name']}"))


async def clone_branch(src, parent_id, name):
    new_id = uuid.uuid4().hex[:12]
    doc = {**src, "id": new_id, "key": f"{src['key']}-copy-{uuid.uuid4().hex[:4]}", "name": name, "parent_id": parent_id, "draft": True,
           "legacy_family": None, "alias_ids": [], "order": src.get("order", 0) + 1, "cloned_from": src["id"], "created_at": now_iso()}
    await db.categories.insert_one(dict(doc))
    async for d in db.items.find({"category_id": src["id"], "source": "studio"}, {"_id": 0}):
        sid = uuid.uuid4().hex[:8]
        await db.items.insert_one({**d, "id": sid, "key": f"studio:{sid}", "string_id": sid, "category_id": new_id,
                                   "category_name": name, "status": "draft", "approved_themes": [], "approvals": {},
                                   "theme": "unassigned", "cloned_from": d["key"], "created_at": now_iso()})
    async for ch in db.categories.find({"parent_id": src["id"], "merged_into": None, "retired": {"$ne": True}}, {"_id": 0}):
        await clone_branch(ch, new_id, ch["name"])
    return new_id


class MergeIn(BaseModel):
    into: str


@router.post("/studio/categories/{cid}/merge", summary="Merge a duplicate into another; old ID stays an alias")
async def merge(cid: str, b: MergeIn, user=Depends(editor)):
    src = await db.categories.find_one({"id": cid}, {"_id": 0})
    tgt = await db.categories.find_one({"id": b.into}, {"_id": 0})
    if not src or not tgt or cid == b.into:
        raise AppError(400, "Choose two different categories to merge")
    await db.items.update_many({"category_id": cid}, {"$set": {"category_id": b.into, "category_name": tgt["name"]}})
    await db.categories.update_one({"id": b.into}, {"$addToSet": {"alias_ids": {"$each": [cid, src["key"], *src.get("alias_ids", [])]},
                                                                  "aliases": {"$each": [src["name"], *src.get("aliases", [])]}}})
    await db.categories.update_one({"id": cid}, {"$set": {"merged_into": b.into, "merged_at": now_iso()}})
    return await category(b.into)


@router.get("/studio/categories/{cid}/impact", summary="Impact list before retiring")
async def impact(cid: str):
    c = await category(cid)
    children = [x["name"] async for x in db.categories.find({"parent_id": c["id"], "merged_into": None}, {"name": 1})]
    keys = [d["key"] for d in c["designs"]]
    return {"designs": [{"key": d["key"], "title": d["title"] or "Untitled draft"} for d in c["designs"]], "design_count": c["design_count"],
            "placements": [p["theme"].capitalize() for p in c.get("placements", [])], "children": children,
            "ideas": await db.ideas.count_documents({"code": {"$in": keys}})}


@router.post("/studio/categories/{cid}/retire", summary="Retire a category")
async def retire(cid: str, user=Depends(editor)):
    if not await db.categories.find_one({"id": cid}, {"_id": 1}):
        raise AppError(404, "Category not found")
    await db.categories.update_one({"id": cid}, {"$set": {"retired": True, "retired_at": now_iso()}})
    await sync_retired()
    return {"ok": True}


# ---------- fields ----------
class FieldIn(BaseModel):
    label: str = Field(min_length=1, max_length=80)
    type: str
    unit: Optional[str] = None
    min: Optional[float] = None
    max: Optional[float] = None
    options: list[str] = Field(default_factory=list)
    condition_field: Optional[str] = None
    condition_value: Optional[str] = None
    internal: bool = False
    required_quote: bool = False


@router.post("/studio/categories/{cid}/fields", summary="Add a custom field (new field version)")
async def add_field(cid: str, b: FieldIn, user=Depends(editor), fid: Optional[str] = None):
    if b.type not in ("text", "choice", "number", "switch"):
        raise AppError(400, "Field type must be text, choice list, number or switch")
    if b.type == "choice" and not b.options:
        raise AppError(400, "Add at least one choice")
    c = await db.categories.find_one({"id": cid}, {"_id": 0, "fields": 1, "fields_version": 1})
    if not c:
        raise AppError(404, "Category not found")
    fields = c.get("fields", [])
    f = {**b.model_dump(), "id": fid or uuid.uuid4().hex[:8], "key": slug(b.label)}
    fields = [f if x["id"] == f["id"] else x for x in fields] if fid else fields + [f]
    v = c.get("fields_version", 1) + 1
    await db.categories.update_one({"id": cid}, {"$set": {"fields": fields, "fields_version": v},
                                                 "$push": {"field_history": {"version": v, "fields": fields, "by": user["name"], "at": now_iso()}}})
    return await category(cid)


@router.put("/studio/categories/{cid}/fields/{fid}", summary="Edit a field (new field version)")
async def edit_field(cid: str, fid: str, b: FieldIn, user=Depends(editor)):
    return await add_field(cid, b, user, fid)


@router.delete("/studio/categories/{cid}/fields/{fid}", summary="Remove a field")
async def del_field(cid: str, fid: str, user=Depends(editor)):
    c = await db.categories.find_one({"id": cid}, {"_id": 0, "fields": 1, "fields_version": 1})
    if not c or not any(x["id"] == fid for x in c.get("fields", [])):
        raise AppError(404, "Field not found")
    fields = [x for x in c.get("fields", []) if x["id"] != fid]
    v = c.get("fields_version", 1) + 1
    await db.categories.update_one({"id": cid}, {"$set": {"fields": fields, "fields_version": v},
                                                 "$push": {"field_history": {"version": v, "fields": fields, "by": user["name"], "at": now_iso()}}})
    return await category(cid)


def field_visible(f, values, fields):
    if not f.get("condition_field"):
        return True
    cf = next((x for x in fields if x["id"] == f["condition_field"]), {})
    v = bool(values.get(f["condition_field"])) if cf.get("type") == "switch" else values.get(f["condition_field"], "")
    return str(v).lower() == str(f.get("condition_value") or "").lower()


def missing_required(cat, values):
    fs = cat.get("fields", [])
    return [f["label"] for f in fs if f.get("required_quote") and field_visible(f, values, fs) and values.get(f["id"]) in (None, "", [])]


def check_values(cat, values):
    fs = cat.get("fields", [])
    clean = {}
    for f in fs:
        v = values.get(f["id"])
        if v in (None, "") or not field_visible(f, values, fs):
            continue
        if f["type"] == "number":
            try:
                v = float(v)
            except (TypeError, ValueError):
                raise AppError(400, f"{f['label']} must be a number", fields=[f["id"]])
            u = f" {f['unit']}" if f.get("unit") else ""
            if f.get("min") is not None and v < f["min"]:
                raise AppError(400, f"{f['label']} must be at least {f['min']:g}{u}", fields=[f["id"]])
            if f.get("max") is not None and v > f["max"]:
                raise AppError(400, f"{f['label']} must be at most {f['max']:g}{u}", fields=[f["id"]])
        if f["type"] == "choice" and v not in f.get("options", []):
            raise AppError(400, f"Choose one of the options for {f['label']}", fields=[f["id"]])
        clean[f["id"]] = v
    return clean


# ---------- tree versions ----------
@router.post("/studio/tree/publish", summary="Publish the tree as a numbered version")
async def publish(user=Depends(editor)):
    snap = [c async for c in db.categories.find({}, {"_id": 0})]
    n = await db.tree_versions.count_documents({}) + 1
    await db.tree_versions.insert_one({"number": n, "categories": snap, "by": user["name"], "at": now_iso(), "count": len(snap)})
    await db.tree_meta.update_one({"id": "tree"}, {"$set": {"current_version": n}}, upsert=True)
    return {"number": n}


@router.get("/studio/tree/versions", summary="Published tree versions")
async def versions():
    rows = [v async for v in db.tree_versions.find({}, {"_id": 0, "categories": 0}).sort("number", -1)]
    for v in rows:
        v["label"] = ist_label(v["at"])
    return {"versions": rows, "current_version": (await db.tree_meta.find_one({"id": "tree"}) or {}).get("current_version")}


@router.post("/studio/tree/versions/{n}/restore", summary="Restore a published tree version in one action")
async def restore(n: int, user=Depends(editor)):
    v = await db.tree_versions.find_one({"number": n})
    if not v:
        raise AppError(404, "Tree version not found")
    snap = {c["id"]: c for c in v["categories"]}
    for c in snap.values():
        await db.categories.replace_one({"id": c["id"]}, dict(c), upsert=True)
    await db.categories.update_many({"id": {"$nin": list(snap)}, "retired": {"$ne": True}},
                                    {"$set": {"retired": True, "retired_at": now_iso(), "retired_by_restore": n}})
    await db.tree_meta.update_one({"id": "tree"}, {"$set": {"current_version": n, "restored_at": now_iso()}}, upsert=True)
    await sync_retired()
    return {"current_version": n}


# ---------- uploads & assets ----------
@router.post("/studio/uploads", summary="Upload one photo (private original + derivatives)")
async def upload(file: UploadFile = File(...), user=Depends(editor)):
    data = await file.read()
    if len(data) > 25 * 1024 * 1024:
        raise AppError(413, "File is larger than 25 MB — export a smaller copy and retry")
    try:
        im = Image.open(io.BytesIO(data))
        im.load()
        mime = MIME[im.format]
    except Exception:
        raise AppError(400, "This file is not a readable JPEG, PNG or WebP image — export it again and retry")
    sha = hashlib.sha256(data).hexdigest()
    dup = await db.assets.find_one({"sha256": sha}, {"_id": 0, "id": 1, "meta": 1})
    meta = {"filename": file.filename, "uploader": user["name"], "uploader_id": user["id"], "uploaded_at": now_iso()}
    try:
        doc = await run_in_threadpool(make_asset, "upload", f"upload:{uuid.uuid4().hex}", data, mime, meta)
    except Exception:
        raise AppError(502, "The image store did not accept this file — retry this file")
    doc.update({"rights": "Unknown", "duplicate_of": dup["id"] if dup else None})
    await db.assets.insert_one(dict(doc))
    return {"asset_id": doc["id"], "filename": file.filename, "sha256": sha, "width": doc["width"], "height": doc["height"],
            "duplicate": bool(dup), "duplicate_of": dup["id"] if dup else None,
            "duplicate_message": "Same file already in library" if dup else None}


class AssetIn(BaseModel):
    rights: Optional[str] = None
    audience: Optional[str] = None


async def where_used(asset_id):
    out = []
    async for d in db.items.find({"$or": [{"images.asset_id": asset_id}, {"images.history": asset_id}, {"images.pending": asset_id}]},
                                 {"_id": 0, "key": 1, "title": 1, "images": 1, "variants": 1, "approved_themes": 1}):
        for im in d["images"]:
            if asset_id in [im.get("asset_id"), im.get("pending"), *im.get("history", []), *(im.get("overrides") or {}).values()]:
                var = next((v["name"] for v in d.get("variants") or [] if v["id"] == im.get("variant_id")), None)
                out.append({"key": d["key"], "title": d.get("title") or "Untitled draft", "view_role": im.get("role"), "variant": var,
                            "placements": [t.capitalize() for t in d.get("approved_themes") or []],
                            "as": "current" if im.get("asset_id") == asset_id else "previous / pending version"})
    return out


@router.get("/studio/assets/{aid}", summary="Image details: file name, uploader, time, hash, rights, where used")
async def asset(aid: str):
    a = await db.assets.find_one({"id": aid}, {"_id": 0, "variants": 0})
    if not a:
        raise AppError(404, "Image not found")
    a.setdefault("rights", "Unknown" if a["source"] == "upload" else "Legacy — unreviewed")
    a["uploaded_label"] = ist_label(a.get("meta", {}).get("uploaded_at") or a.get("created_at"))
    a["where_used"] = await where_used(aid)
    return a


@router.patch("/studio/assets/{aid}", summary="Set image rights and audience")
async def set_asset(aid: str, b: AssetIn, user=Depends(editor)):
    a = await db.assets.find_one({"id": aid}, {"_id": 0, "rights": 1, "audience": 1})
    if not a:
        raise AppError(404, "Image not found")
    rights = b.rights or a.get("rights") or "Unknown"
    audience = (b.audience or a.get("audience") or "Private").capitalize()
    if rights not in [*RIGHTS, "Legacy — unreviewed"] or audience not in AUDIENCES:
        raise AppError(400, "Choose a valid rights source and audience")
    if rights == "Unknown" and audience != "Private":
        raise AppError(400, "Rights must be confirmed before release", fields=["audience"])
    await db.assets.update_one({"id": aid}, {"$set": {"rights": rights, "audience": audience}})
    return await asset(aid)


# ---------- designs ----------
class ViewIn(BaseModel):
    asset_id: str
    role: str = "Detail"


class DesignIn(BaseModel):
    category_id: str
    title: str = ""
    code: Optional[str] = None
    theme: Optional[str] = None
    room: Optional[str] = None
    views: list[ViewIn] = Field(default_factory=list)


async def view_entry(asset_id, role):
    a = await db.assets.find_one({"id": asset_id}, {"_id": 0, "variants.card": 1})
    if not a:
        raise AppError(400, "One of the photos is not in the library")
    return {"view_id": uuid.uuid4().hex[:8], "asset_id": asset_id, "role": role if role in VIEW_ROLES else "Detail", "caption": "",
            "alt": "", "focal": {"x": 50, "y": 50}, "variant_id": None, "history": [], "pending": None, "overrides": {},
            "w": a["variants"]["card"]["w"], "h": a["variants"]["card"]["h"]}


def sync_fields(d):
    imgs = d.get("images", [])
    title = (d.get("title") or "").strip()
    return {"images": imgs, "image_count": len(imgs), "hero_asset": imgs[0]["asset_id"] if imgs else None,
            "status": d.get("status") if title and d.get("status") not in (None, "draft") else ("unreviewed" if title else "draft"),
            "search_text": fold(" | ".join(str(x) for x in [title, d.get("form"), d.get("finish"), d.get("category_name"), d.get("code"),
                                                            d.get("source_room"), d.get("key"), "studio design"] if x))}


@router.post("/studio/designs", summary="Add a design inside a category (untitled = Draft)")
async def create_design(b: DesignIn, user=Depends(editor)):
    cat = await db.categories.find_one({"id": b.category_id}, {"_id": 0})
    if not cat:
        raise AppError(404, "Category not found")
    sid = uuid.uuid4().hex[:8]
    room = b.room or next((r for p in cat.get("placements", []) for r in p.get("rooms_include", [])), None)
    theme = b.theme or next((p["theme"] for p in cat.get("placements", [])), None)
    d = {"id": sid, "key": f"studio:{sid}", "family": "studio", "family_name": "Studio designs", "string_id": sid, "family_order": 1000,
         "source": "studio", "source_label": "Design studio", "category_id": cat["id"], "category_name": cat["name"], "code": b.code,
         "title": b.title.strip(), "context": {"theme": theme, "room": room}, "source_room": room, "rooms": [room] if room else [],
         "form": "", "finish": "", "dimension_text": "", "dimension_accuracy": "Approximate", "samples": [], "field_values": {},
         "variants": [], "theme": "unassigned", "approved_themes": [], "approvals": {}, "audience": "private", "hidden_public": False,
         "status": "draft", "created_by": user["name"], "created_at": now_iso(),
         "images": [await view_entry(v.asset_id, v.role) for v in b.views]}
    d.update(sync_fields(d))
    await db.items.insert_one(dict(d))
    return await get_design(d["key"], user)


async def load_design(key):
    d = await db.items.find_one({"key": key}, {"_id": 0, "search_text": 0})
    if not d:
        raise AppError(404, "Design not found")
    return d


@router.get("/studio/designs/{key:path}", summary="Design editor payload with category, flags and readiness")
async def get_design(key: str, user=Depends(current_user)):
    d = await strip_internal(await load_design(key), user)
    cat = await db.categories.find_one({"id": d.get("category_id")}, {"_id": 0}) or {}
    d["category"] = {k: cat.get(k) for k in ("id", "name", "fields", "supply", "units", "placements", "segment", "fields_version")}
    d["missing_required"] = missing_required(cat, d.get("field_values") or {})
    d["readiness"] = await readiness_of(d)
    return d


class DesignPatch(BaseModel):
    title: Optional[str] = None
    form: Optional[str] = None
    finish: Optional[str] = None
    dimension_text: Optional[str] = None
    dimension_accuracy: Optional[str] = None
    samples: Optional[list[dict]] = None
    field_values: Optional[dict[str, Any]] = None
    hidden_public: Optional[bool] = None
    variants: Optional[list[dict]] = None
    images: Optional[list[dict]] = None


@router.patch("/studio/designs/{key:path}", summary="Edit a design (fields validated against the category)")
async def patch_design(key: str, b: DesignPatch, user=Depends(editor)):
    d = await load_design(key)
    if d.get("source") != "studio":
        raise AppError(400, "Legacy items are edited through review, not the design form")
    cat = await db.categories.find_one({"id": d["category_id"]}, {"_id": 0}) or {}
    upd = {k: v for k, v in b.model_dump().items() if v is not None}
    if "dimension_accuracy" in upd and upd["dimension_accuracy"] not in ("Approximate", "Measured"):
        raise AppError(400, "Dimensions must be Approximate or Measured")
    if "field_values" in upd:
        upd["field_values"] = check_values(cat, upd["field_values"])
    if "samples" in upd:
        upd["samples"] = [{"ref": str(s.get("ref", ""))[:120], "verified": bool(s.get("verified"))} for s in upd["samples"] if s.get("ref")]
    if "images" in upd:
        known = {im["view_id"]: im for im in d["images"]}
        imgs = []
        for im in upd["images"]:
            base = known.get(im.get("view_id"))
            if not base:
                raise AppError(400, "Unknown view")
            fx, fy = (im.get("focal") or {}).get("x", 50), (im.get("focal") or {}).get("y", 50)
            imgs.append({**base, "role": im.get("role") if im.get("role") in VIEW_ROLES else base["role"], "caption": str(im.get("caption", ""))[:200],
                         "alt": str(im.get("alt", ""))[:200], "focal": {"x": max(0, min(100, float(fx))), "y": max(0, min(100, float(fy)))},
                         "variant_id": im.get("variant_id")})
        upd["images"] = imgs
    d.update(upd)
    d.update(sync_fields(d))
    d["updated_at"] = now_iso()
    await db.items.update_one({"key": key}, {"$set": {k: v for k, v in d.items() if k not in ("id", "key")}})
    return await get_design(key, user)


class AddViewsIn(BaseModel):
    views: list[ViewIn]


@router.post("/studio/designs/{key:path}/views", summary="Add photos as views")
async def add_views(key: str, b: AddViewsIn, user=Depends(editor)):
    d = await load_design(key)
    d["images"] = d["images"] + [await view_entry(v.asset_id, v.role) for v in b.views]
    d.update(sync_fields(d))
    await db.items.update_one({"key": key}, {"$set": sync_fields(d)})
    return await get_design(key, user)


class ReplaceIn(BaseModel):
    view_id: str
    asset_id: Optional[str] = None
    themes: list[str] = Field(default_factory=list)
    all_placements: bool = False


async def _view(key, view_id):
    d = await load_design(key)
    i = next((i for i, im in enumerate(d["images"]) if im["view_id"] == view_id), None)
    if i is None:
        raise AppError(404, "View not found")
    return d, i


async def _save_images(key, d, user):
    await db.items.update_one({"key": key}, {"$set": sync_fields(d)})
    return await get_design(key, user)


@router.post("/studio/designs/{key:path}/replace", summary="Upload a replacement as a pending new version")
async def replace(key: str, b: ReplaceIn, user=Depends(editor)):
    d, i = await _view(key, b.view_id)
    cat = await db.categories.find_one({"id": d.get("category_id")}, {"supply": 1}) or {}
    if cat.get("supply") == "Fixed supply":
        raise AppError(400, "Fixed-supply designs cannot be replaced")
    if not await db.assets.find_one({"id": b.asset_id}):
        raise AppError(400, "Replacement photo not found")
    d["images"][i]["pending"] = b.asset_id
    return await _save_images(key, d, user)


@router.post("/studio/designs/{key:path}/approve-replacement", summary="Approve the pending version for all or selected placements")
async def approve_replacement(key: str, b: ReplaceIn, user=Depends(editor)):
    d, i = await _view(key, b.view_id)
    im = d["images"][i]
    if not im.get("pending"):
        raise AppError(400, "No replacement is waiting for approval")
    if b.all_placements:
        im["history"] = [im["asset_id"], *im.get("history", [])]
        im["asset_id"], im["overrides"] = im["pending"], {}
    else:
        if not b.themes or any(t not in THEMES for t in b.themes):
            raise AppError(400, "Choose at least one placement")
        im["overrides"] = {**(im.get("overrides") or {}), **{t: im["pending"] for t in b.themes}}
        im["history"] = [x for x in im.get("history", []) if x != im["pending"]]
    im["pending"] = None
    im["versions_log"] = [*im.get("versions_log", []), {"at": now_iso(), "by": user["name"], "all": b.all_placements, "themes": b.themes}]
    return await _save_images(key, d, user)


@router.post("/studio/designs/{key:path}/restore-version", summary="Make a prior image version current again")
async def restore_version(key: str, b: ReplaceIn, user=Depends(editor)):
    d, i = await _view(key, b.view_id)
    im = d["images"][i]
    pool = [*im.get("history", []), *(im.get("overrides") or {}).values()]
    if b.asset_id not in pool:
        raise AppError(400, "That version is not in this view's history")
    im["history"] = [x for x in [im["asset_id"], *im.get("history", [])] if x != b.asset_id]
    im["asset_id"], im["overrides"], im["pending"] = b.asset_id, {}, None
    return await _save_images(key, d, user)


# ---------- approvals & readiness (legacy + studio) ----------
async def readiness_of(d):
    reasons_common = []
    if not (d.get("title") or "").strip():
        reasons_common.append("Title missing — the design stays Draft")
    if not (d.get("form") or "").strip():
        reasons_common.append("Add a form description first")
    if not d.get("images"):
        reasons_common.append("No photo yet")
    elif d.get("source") in ("studio",):
        hero = await db.assets.find_one({"id": d["images"][0]["asset_id"]}, {"rights": 1})
        if (hero or {}).get("rights", "Unknown") == "Unknown":
            reasons_common.append("Hero image rights are Unknown — release stays Private")
    if d.get("source") == "studio":
        cat = await db.categories.find_one({"id": d.get("category_id")}, {"_id": 0, "fields": 1}) or {}
        reasons_common += [f"Missing required value: {m}" for m in missing_required(cat, d.get("field_values") or {})]
    out = []
    for t in THEMES:
        ok = t in (d.get("approved_themes") or [])
        out.append({"theme": t.capitalize(), "approved": ok, "by": (d.get("approvals") or {}).get(t, {}).get("by"),
                    "reasons": [] if ok else [f"Not approved for {t.capitalize()} yet"] + reasons_common})
    return out


class ApproveIn(BaseModel):
    theme: str


@router.get("/library/items/{key:path}/readiness", summary="Readiness panel: each missing approval with reasons")
async def readiness(key: str):
    return {"themes": await readiness_of(await load_design(key))}


@router.post("/library/items/{key:path}/approve", summary="Approve a design/item for one theme (publisher/owner)")
async def approve(key: str, b: ApproveIn, user=Depends(approver)):
    d = await load_design(key)
    t = b.theme.lower()
    if t not in THEMES:
        raise AppError(400, "Choose Minimal, Modern or Luxe")
    if not (d.get("form") or "").strip():
        raise AppError(400, "Add a form description first", fields=["form"])
    if not (d.get("title") or "").strip():
        raise AppError(400, "Add a title first — untitled designs stay Draft", fields=["title"])
    if d.get("source") == "studio" and d.get("images"):
        hero = await db.assets.find_one({"id": d["images"][0]["asset_id"]}, {"rights": 1})
        if (hero or {}).get("rights", "Unknown") == "Unknown":
            raise AppError(400, "Rights must be confirmed before release", fields=["rights"])
    themes = sorted({*(d.get("approved_themes") or []), t})
    await db.items.update_one({"key": key}, {"$set": {"approved_themes": themes, "theme": ", ".join(themes), f"approvals.{t}": {"by": user["name"], "at": now_iso()},
                                                      "status": "approved"}})
    return {"approved_themes": themes, "themes": await readiness_of(await load_design(key))}


@router.post("/library/items/{key:path}/unapprove", summary="Withdraw a theme approval (publisher/owner)")
async def unapprove(key: str, b: ApproveIn, user=Depends(approver)):
    d = await load_design(key)
    themes = [x for x in d.get("approved_themes") or [] if x != b.theme.lower()]
    await db.items.update_one({"key": key}, {"$set": {"approved_themes": themes, "theme": ", ".join(themes) or "unassigned",
                                                      "status": "approved" if themes else "unreviewed"}, "$unset": {f"approvals.{b.theme.lower()}": ""}})
    return {"approved_themes": themes}


# ---------- client preview (what a client list would show) ----------
@router.get("/client/preview", summary="Client-facing list preview: placed, non-draft categories with designs approved for the theme")
async def client_preview(theme: str = "modern", segment: str = "Home", room: Optional[str] = None):
    theme = theme.lower()
    legacy, studio = await design_counts()
    out = []
    async for c in db.categories.find({"merged_into": None, "retired": {"$ne": True}, "placements.theme": theme}, {"_id": 0}):
        c = with_state(c, legacy, studio)
        if c["state"] != "Active" or (segment in ("Home", "Office") and c.get("segment") not in (segment, "Both")):
            continue
        p = next(p for p in c["placements"] if p["theme"] == theme)
        if room and (room in p.get("rooms_exclude", []) or (p.get("rooms_include") and room not in p["rooms_include"])):
            continue
        q = {"approved_themes": theme, "hidden_public": {"$ne": True},
             "$or": [{"category_id": c["id"]}] + ([{"family": c["legacy_family"]}] if c.get("legacy_family") else [])}
        designs = []
        async for d in db.items.find(q, {"_id": 0, "key": 1, "title": 1, "images": 1, "variants": 1}).limit(24):
            imgs = [{**im, "asset_id": (im.get("overrides") or {}).get(theme, im["asset_id"])} for im in d["images"]]
            designs.append({"key": d["key"], "title": d["title"], "variants": d.get("variants") or [],
                            "images": [{k: im.get(k) for k in ("asset_id", "role", "caption", "alt", "focal", "variant_id")} for im in imgs]})
        if designs:
            out.append({"id": c["id"], "label": p.get("label") or c["name"], "sequence": p.get("sequence", 0), "designs": designs})
    return {"theme": theme, "segment": segment, "categories": sorted(out, key=lambda x: x["sequence"])}
