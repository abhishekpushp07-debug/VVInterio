"""CAT1: the Owner's categories and tags — one live list (tag_groups / tags, stable ids). Existing documents keep their tag strings untouched;
labels resolve through tag ids, so string-returning APIs stay byte-compatible. vv_option_types.json stays the seed and the export."""
import json
import os
import re
import uuid
from datetime import datetime, timedelta, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from core import AppError, db, now_iso, owner_only
from routes_studio import editor

router = APIRouter(prefix="/api/tags", tags=["CAT1 categories and tags"])
SEED_JSON = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "memory", "product", "asset1", "vv_option_types.json")
GROUPS = [("categories", "Categories", "Items on pictures: Bed, Wardrobe, False ceiling…"), ("rooms", "Rooms", "Rooms of a home; the fit engine's rooms cannot be deleted"),
          ("styles", "Styles", "Design styles"), ("materials", "Materials", "Materials seen in pictures"), ("colours", "Colours", "Named colours")]
# rooms the fit engine uses (asset1.ROOMS / eng0_fit): renameable, never deletable
FIT_ROOMS = [("living", "Living", ["living room", "living and dining"]), ("master", "Master bedroom", ["master_bedroom", "master bedroom"]),
             ("bedroom", "Bedroom", ["bedroom1", "bedroom 2", "bedroom 3"]), ("guest", "Guest bedroom", []), ("kids", "Kids room", ["kids"]),
             ("kitchen", "Kitchen", ["kitchen_l", "kitchen_u", "kitchen_parallel", "kitchen_straight", "kitchen_island"]), ("dining", "Dining", []),
             ("study", "Study", []), ("pooja", "Pooja", []), ("foyer", "Foyer", []), ("balcony", "Balcony", []), ("bath", "Bath", ["ensuite", "common-bath", "common", "bathroom"])]
OTHER_ROOMS = [("utility", "Utility", []), ("studio", "Studio", ["studio designs"])]  # C1.19: FM4 "studio" is a room, not an item
ALL = [r[0] for r in FIT_ROOMS]
BEDS = ["master", "bedroom", "guest", "kids"]
CATEGORIES = [("Bed", BEDS, ["beds", "bed"]), ("Wardrobe", BEDS, ["wardrobes", "wardrobe_wall"]), ("False ceiling", ALL, ["ceiling", "false ceilings"]),
              ("TV unit", ["living", "master", "bedroom"], ["tv_wall", "tv-unit", "tv units"]), ("Kitchen", ["kitchen"], ["kitchens"]),
              ("Study", ["study", "bedroom", "kids"], ["study table"]), ("Pooja", ["pooja", "living"], ["pooja unit", "mandir"]), ("Dining", ["dining"], ["dining table"]),
              ("Sofa", ["living"], ["sofas"]), ("Crockery", ["dining", "living"], ["crockery / bar", "crockery-bar", "bar unit"]), ("Shoe rack", ["foyer"], []),
              ("Dresser", ["master", "bedroom", "guest"], ["dressing table"]), ("Lighting", ALL, ["lights"]), ("Wall panel", ["living", "master", "bedroom", "dining"], ["wall panelling"]),
              ("Flooring", ALL, ["floor"]), ("Curtains", ["living", "master", "bedroom", "guest", "kids", "dining"], []), ("Decor", ALL, ["decor"]),
              ("Storage", ["living", "dining", "master", "bedroom", "kitchen", "foyer"], ["storage unit"]),
              ("Coffee table", ["living"], ["coffee", "coffee tables", "centre table"]), ("Chair", ["living", "dining", "study", "master", "bedroom"], ["chairs", "accent chair"]),
              ("Console", ["living", "foyer", "dining"], ["consoles", "console table"]), ("Ottoman", ["living", "master", "bedroom"], ["ottomans", "pouf"]),
              ("Bench", ["foyer", "dining", "master", "bedroom", "balcony"], ["benches", "builtinbench", "built in bench"]),
              ("Bedside table", BEDS, ["bedside", "nightstand", "bedside tables"]), ("Bath vanity", ["bath"], ["bathvanity", "vanity"]),
              ("Bath mirror", ["bath"], ["bathmirror", "mirror"]), ("Soft furnishing", ["living", "master", "bedroom", "guest", "kids"], ["bathlinen", "upholstery", "soft furnishings"])]


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", str(s).lower()).strip("-")


def norm(s):
    return " ".join(re.sub(r"[_\-/]+", " ", str(s or "").lower()).split())


def tag_id(group, key):
    return f"tg-{group[:3]}-{slug(key)}"  # stable across preview and production (seeded, never random)


async def seed():
    """Idempotent: inserts missing groups / seed tags only; never touches a tag the Owner has edited."""
    for i, (gid, name, note) in enumerate(GROUPS):
        await db.tag_groups.update_one({"id": gid}, {"$setOnInsert": {"id": gid, "name": name, "note": note, "order": i}}, upsert=True)
    rows = [("rooms", k, n, a, {"fit_room": True, "fit_key": k}) for k, n, a in FIT_ROOMS] + [("rooms", k, n, a, {"fit_room": False, "fit_key": None}) for k, n, a in OTHER_ROOMS]
    rows += [("categories", n, n, a, {"rooms": [tag_id("rooms", r) for r in rs]}) for n, rs, a in CATEGORIES]
    seen = {norm(n) for _, _, n, _, _ in rows} | {norm(x) for *_, a, _ in rows for x in a}
    for c in sorted({t["category"] for t in json.load(open(SEED_JSON)).get("optionTypes", []) if t.get("category")}):
        if norm(c) not in seen:
            rows.append(("categories", c, c, [], {"rooms": [tag_id("rooms", r) for r in ALL]}))
    strs = lambda *xs: sorted({v for x in xs for v in x if isinstance(v, str)})  # noqa: E731 — REL1: a picture with style_tags: null made boot warn
    dist = {"styles": strs(await db.pictures.distinct("style_tags"), await db.boards.distinct("style", {"mb23": True, "archived": {"$ne": True}})),
            "materials": strs(await db.pictures.distinct("materials"), await db.fit_cards.distinct("materials")),
            "colours": strs(await db.fit_cards.distinct("colours"))}
    rows += [(g, v, v, [], {}) for g, vals in dist.items() for v in vals if isinstance(v, str) and v.strip()]
    order, added = {}, 0
    for g, key, name, aliases, extra in rows:
        order[g] = order.get(g, -1) + 1
        r = await db.tags.update_one({"id": tag_id(g, key)}, {"$setOnInsert": {"id": tag_id(g, key), "group": g, "name": name, "name_hi": None, "order": order[g],
                                                                               "aliases": sorted({norm(x) for x in aliases} - {norm(name)}), "archived_at": None,
                                                                               "seeded": True, "created_at": now_iso(), **extra}}, upsert=True)
        added += bool(r.upserted_id)
        if not r.upserted_id and norm(key) != norm(name) or not r.upserted_id and g in dist:  # two raw values on one slug: keep the second as an alias
            await db.tags.update_one({"id": tag_id(g, key), "seeded": True, "name": {"$ne": name}}, {"$addToSet": {"aliases": norm(name)}})
    for sl, name in STYLE_SLUGS.items():  # C1.16: the 7 named fit styles are real Style tags (alias = the slug)
        t = await db.tags.find_one({"group": "styles", "name": name}, {"_id": 0, "id": 1})
        if not t:
            last = await db.tags.find_one({"group": "styles"}, {"_id": 0, "order": 1}, sort=[("order", -1)])
            await db.tags.update_one({"id": tag_id("styles", name)}, {"$setOnInsert": {"id": tag_id("styles", name), "group": "styles", "name": name, "name_hi": None, "aliases": [],
                                     "order": (last or {}).get("order", -1) + 1, "archived_at": None, "seeded": True, "created_at": now_iso()}}, upsert=True)
            t = {"id": tag_id("styles", name)}
            added += 1
        await db.tags.update_one({"id": t["id"]}, {"$addToSet": {"aliases": norm(sl)}})
    design_id = IGNORE[("fit_cards", "style")][0]
    async for t in db.tags.find({"group": "styles", "seeded": True, "archived_at": None, "name": {"$regex": "^[a-z0-9]+(-[a-z0-9]+)*$"}}, {"_id": 0, "id": 1, "name": 1}):
        if design_id.match(t["name"]):  # iteration_83: a numbered design id is not a style; its links go to Ignored
            await db.tags.update_one({"id": t["id"]}, {"$set": {"archived_at": now_iso(), "archived_reason": "internal design id"}})
            await db.tag_usage.update_many({"tag_id_seed": t["id"]}, {"$set": {"retired": True}})  # soft: kept, marked (one-time, when the tag is archived)
        else:  # a slug seeded as a name gets its display name; the slug stays an alias
            await db.tags.update_one({"id": t["id"]}, {"$set": {"name": t["name"].replace("-", " ").title()}, "$addToSet": {"aliases": norm(t["name"])}})
    await db.tags.create_index("id", unique=True)
    return f"CAT1 tags: +{added} (groups {len(GROUPS)})"


def out(t):
    return {k: t.get(k) for k in ("id", "group", "name", "name_hi", "order", "aliases", "rooms", "fit_room", "archived_at")}


@router.get("", summary="CAT1: the live tag list — five groups (Categories, Rooms, Styles, Materials, Colours) in the Owner's order; staff read, Owner writes")
async def list_tags(group: str = "", archived: bool = False, q: str = "", user=Depends(editor)):
    q, text = {**({"group": group} if group else {}), **({} if archived else {"archived_at": None})}, norm(q)
    if text:  # name or alias (a merged-away name still finds its tag)
        q["$or"] = [{"name": {"$regex": re.escape(text), "$options": "i"}}, {"aliases": {"$regex": re.escape(text)}}]
    tags = [out(t) async for t in db.tags.find(q, {"_id": 0}).sort([("group", 1), ("order", 1)])]
    groups = [g async for g in db.tag_groups.find({}, {"_id": 0}).sort("order", 1)]
    return {"groups": [{**g, "tags": [t for t in tags if t["group"] == g["id"]]} for g in groups if not group or g["id"] == group]}


@router.get("/export", summary="CAT1: vv_option_types-style export regenerated from the live list (categories_by_room + every tag), for the Experience team")
async def export(user=Depends(editor)):
    tags = [t async for t in db.tags.find({"archived_at": None}, {"_id": 0}).sort("order", 1)]
    room = {t["id"]: t["name"] for t in tags if t["group"] == "rooms"}
    by_room = {}
    for t in (t for t in tags if t["group"] == "categories"):
        for r in t.get("rooms") or []:
            if r in room:  # live rooms only
                by_room.setdefault(room[r], []).append(t["name"])
    seed_file = json.load(open(SEED_JSON))
    return {"source": "live tag list (CAT1)", "seed": "memory/product/asset1/vv_option_types.json", "categories_by_room": by_room,
            "optionTypes": seed_file.get("optionTypes", []), "size_classes": seed_file.get("size_classes"), "tags": {g: [out(t) for t in tags if t["group"] == g] for g, *_ in GROUPS}}


async def get_tag(tid):
    t = await db.tags.find_one({"id": tid}, {"_id": 0})
    if not t:
        raise AppError(404, "No such tag")
    return t


OWNER = owner_only("Only the Owner can change categories and tags")
UNDO_DAYS = 30
FIT_ROOM_MSG = "This room is used for fitting designs. Rename it instead."


class TagIn(BaseModel):
    group: str
    name: str
    name_hi: Optional[str] = None
    rooms: Optional[List[str]] = None


class TagEdit(BaseModel):
    name: Optional[str] = None
    name_hi: Optional[str] = None
    rooms: Optional[List[str]] = None


class Reorder(BaseModel):
    group: str
    ids: List[str]


class DeleteIn(BaseModel):
    move_to: Optional[str] = None
    untag: bool = False


class MergeIn(BaseModel):
    into: str


async def log(user, action, tag_id, before=None, after=None, **extra):
    h = {"id": uuid.uuid4().hex[:12], "at": now_iso(), "by": user.get("name") or user.get("email"), "by_id": user.get("id"), "action": action, "tag_id": tag_id,
         "before": before, "after": after, "undone_at": None, **extra}
    await db.tag_history.insert_one(dict(h))
    return h


async def check_name(group, name, skip=None):
    name = " ".join(str(name or "").split())
    if not name:
        raise AppError(400, "Give the tag a name")
    async for t in db.tags.find({"group": group, "archived_at": None, "id": {"$ne": skip}}, {"_id": 0, "name": 1, "aliases": 1}):
        if norm(t["name"]) == norm(name) or norm(name) in (t.get("aliases") or []):
            raise AppError(409, f"“{t['name']}” already exists in this group")
    return name


async def check_rooms(rooms):
    if not rooms:
        raise AppError(400, "A category needs at least one room")
    ok = {t["id"] async for t in db.tags.find({"group": "rooms", "archived_at": None, "id": {"$in": rooms}}, {"id": 1})}
    if set(rooms) - ok:
        raise AppError(400, "Pick rooms from the Rooms list")
    return list(dict.fromkeys(rooms))


async def usage_count(tid):
    return await db.tag_usage.count_documents({"tag_id": tid})


@router.post("", summary="CAT1: add a tag (Owner). Names are unique within a group; a category needs at least one room")
async def add_tag(body: TagIn, user=Depends(OWNER)):
    if body.group not in [g for g, *_ in GROUPS]:
        raise AppError(400, "No such group")
    name = await check_name(body.group, body.name)
    rooms = await check_rooms(body.rooms) if body.group == "categories" else None
    last = await db.tags.find_one({"group": body.group}, {"_id": 0, "order": 1}, sort=[("order", -1)])
    t = {"id": f"tg-{body.group[:3]}-{slug(name)}-{uuid.uuid4().hex[:6]}", "group": body.group, "name": name, "name_hi": body.name_hi, "order": (last or {}).get("order", -1) + 1,
         "aliases": [], "archived_at": None, "seeded": False, "created_at": now_iso(), "created_by": user.get("id"), **({"rooms": rooms} if rooms else {}),
         **({"fit_room": False} if body.group == "rooms" else {})}
    await db.tags.insert_one(dict(t))
    await log(user, "add", t["id"], None, out(t))
    return out(t)


@router.patch("/{tid}", summary="CAT1: rename a tag / set its Hindi name / rooms (Owner). Pictures keep the tag id, so nothing is rewritten")
async def edit_tag(tid: str, body: TagEdit, user=Depends(OWNER)):
    t = await get_tag(tid)
    ch = {}
    if body.name is not None and body.name.strip() != t["name"]:
        ch["name"] = await check_name(t["group"], body.name, skip=tid)
    if body.name_hi is not None:
        ch["name_hi"] = body.name_hi.strip() or None
    if body.rooms is not None and t["group"] == "categories":
        ch["rooms"] = await check_rooms(body.rooms)
    if ch:
        alias = {"$addToSet": {"aliases": norm(t["name"])}} if "name" in ch and norm(t["name"]) != norm(ch["name"]) else {}  # old values keep resolving to the same tag
        await db.tags.update_one({"id": tid}, {"$set": {**ch, "updated_at": now_iso()}, **alias})
        await log(user, "rename" if "name" in ch else "edit", tid, {k: t.get(k) for k in ch}, ch)
    return out(await get_tag(tid))


@router.post("/reorder", summary="CAT1: set the order of a group's tags (Owner); lists, filters and Move to… follow it")
async def reorder(body: Reorder, user=Depends(OWNER)):
    cur = {t["id"]: t["order"] async for t in db.tags.find({"group": body.group, "archived_at": None}, {"_id": 0, "id": 1, "order": 1})}
    if set(body.ids) != set(cur):
        raise AppError(400, "Send every live tag of the group once")
    for i, x in enumerate(body.ids):
        await db.tags.update_one({"id": x}, {"$set": {"order": i}})
    await log(user, "reorder", None, cur, {x: i for i, x in enumerate(body.ids)}, group=body.group)
    return {"group": body.group, "order": body.ids}


@router.get("/history", summary="CAT1: Tag history — who changed what, when, old → new; Undo within 30 days")
async def history(tag_id: str = "", skip: int = 0, limit: int = 100, user=Depends(editor)):
    q = {"tag_id": tag_id} if tag_id else {}
    rows = [h async for h in db.tag_history.find(q, {"_id": 0}).sort("at", -1).skip(max(0, skip)).limit(min(max(1, limit), 500))]
    lim = (datetime.now(timezone.utc) - timedelta(days=UNDO_DAYS)).isoformat()
    return [{**{k: v for k, v in h.items() if k != "refs"}, "moved": len(h.get("refs") or []), "can_undo": not h["undone_at"] and h["at"] >= lim and h["action"] != "undo"} for h in rows]


@router.get("/counts", summary="CAT1: usage count of every tag (pictures, cards and boards tagged with it)")
async def counts(user=Depends(editor)):
    return {r["_id"]: r["n"] async for r in db.tag_usage.aggregate([{"$match": {"tag_id": {"$ne": None}}}, {"$group": {"_id": "$tag_id", "n": {"$sum": 1}}}])}


PIC_KINDS = {"picture": "pictures", "eng0_picture": "eng0_pictures"}


@router.get("/{tid}/usage", summary="CAT1: how many pictures / cards use a tag, with examples (pictures first, with thumbnails)")
async def usage(tid: str, limit: int = 12, user=Depends(editor)):
    await get_tag(tid)
    lim = min(max(1, limit), 60)
    ex = []
    for kinds in (list(PIC_KINDS), {"$nin": list(PIC_KINDS)}):  # pictures first: tapping the count opens them
        q = {"tag_id": tid, "kind": {"$in": kinds} if isinstance(kinds, list) else kinds}
        ex += [u async for u in db.tag_usage.find(q, {"_id": 0, "kind": 1, "ref_id": 1, "field": 1, "value": 1}).limit((lim - len(ex)) * (3 if isinstance(kinds, list) else 1))]
        if len(ex) >= lim * 3:
            break
    for kind, col in PIC_KINDS.items():
        ids = [u["ref_id"] for u in ex if u["kind"] == kind]
        if ids:
            meta = {p["id"]: p async for p in db[col].find({"id": {"$in": ids}}, {"_id": 0, "id": 1, "asset_id": 1, "title": 1, "name": 1, "display.thumb": 1, "path": 1})}
            for u in ex:
                m = meta.get(u["ref_id"]) if u["kind"] == kind else None
                if m and kind == "eng0_picture" and m.get("path"):  # ENG0 proof pictures are served Owner-only by /api/eng0/pic
                    u.update({"thumb_url": f"/api/eng0/pic/{m['id']}.jpg", "title": m.get("title") or m.get("name")})
                elif m and (m.get("asset_id") or (m.get("display") or {}).get("thumb")):  # our stored copy, else the provider thumbnail the Pictures library shows
                    u.update({"asset_id": m.get("asset_id"), "thumb_url": f"/api/media/{m['asset_id']}/card" if m.get("asset_id") else m["display"]["thumb"], "title": m.get("title") or m.get("name")})
    ex = sorted(ex, key=lambda u: not u.get("thumb_url"))[:lim]  # pictures that have an image first
    return {"tag_id": tid, "count": await usage_count(tid), "examples": ex}


async def move_refs(src, dst, user_note):
    refs = [u["_id"] async for u in db.tag_usage.find({"tag_id": src}, {"_id": 1})]
    if refs:
        await db.tag_usage.update_many({"_id": {"$in": refs}}, {"$set": {"tag_id": dst, "moved_from": src, "moved_at": now_iso(), "moved_note": user_note}})
    return [str(r) for r in refs]


@router.post("/{tid}/delete", summary="CAT1: delete a tag (Owner). In use → move its pictures to another tag or leave them untagged; archived, Undo 30 days. Fit-engine rooms cannot be deleted")
async def delete_tag(tid: str, body: DeleteIn, user=Depends(OWNER)):
    t = await get_tag(tid)
    if t.get("archived_at"):
        raise AppError(409, "This tag is already deleted")
    if t.get("fit_room"):
        raise AppError(409, FIT_ROOM_MSG)
    if t["group"] == "rooms":
        cats = [c["name"] async for c in db.tags.find({"group": "categories", "archived_at": None, "rooms": tid}, {"_id": 0, "name": 1})]
        if cats:
            raise AppError(409, f"{len(cats)} categories use this room ({', '.join(cats[:5])}). Take it off them first, or merge it into another room.")
    n = await usage_count(tid)
    if n and not body.move_to and not body.untag:
        raise AppError(409, f"{n} pictures use “{t['name']}”. Move them to another tag, or leave them untagged.")
    if body.move_to:
        to = await get_tag(body.move_to)
        if to["group"] != t["group"] or to["id"] == tid or to.get("archived_at"):
            raise AppError(400, "Move them to a live tag of the same group")
    refs = await move_refs(tid, body.move_to, "delete") if n else []
    await db.tags.update_one({"id": tid}, {"$set": {"archived_at": now_iso(), "archived_by": user.get("id")}})
    await log(user, "delete", tid, out(t), {"move_to": body.move_to, "untagged": bool(n and not body.move_to)}, refs=refs)
    return {"deleted": tid, "moved": len(refs), "move_to": body.move_to}


@router.post("/{tid}/merge", summary="CAT1: merge this tag into another (Owner): its pictures move, its name becomes an alias of the kept tag")
async def merge(tid: str, body: MergeIn, user=Depends(OWNER)):
    a, b = await get_tag(tid), await get_tag(body.into)
    if a["group"] != b["group"] or a["id"] == b["id"] or a.get("archived_at") or b.get("archived_at"):
        raise AppError(400, "Merge two live tags of the same group")
    if a.get("fit_room"):
        raise AppError(409, FIT_ROOM_MSG)
    refs = await move_refs(tid, b["id"], "merge")
    add = sorted({norm(a["name"]), *a.get("aliases", [])} - set(b.get("aliases") or []) - {norm(b["name"])})
    await db.tags.update_one({"id": b["id"]}, {"$addToSet": {"aliases": {"$each": add}}})
    had = [c async for c in db.tags.find({"group": "categories", "rooms": tid}, {"_id": 0, "id": 1, "rooms": 1})] if a["group"] == "rooms" else []
    cats, fresh = [c["id"] for c in had], [c["id"] for c in had if b["id"] not in c["rooms"]]
    for c in cats:
        await db.tags.update_one({"id": c}, {"$addToSet": {"rooms": b["id"]}})
        await db.tags.update_one({"id": c}, {"$pull": {"rooms": tid}})
    await db.tags.update_one({"id": tid}, {"$set": {"archived_at": now_iso(), "merged_into": b["id"]}})
    await log(user, "merge", tid, out(a), {"into": b["id"], "aliases_added": add, "categories_repointed": cats, "kept_room_added_to": fresh}, refs=refs)
    return {"merged": tid, "into": b["id"], "moved": len(refs), "aliases_added": add}


@router.post("/history/{hid}/undo", summary="CAT1: undo a tag change within 30 days (Owner)")
async def undo(hid: str, user=Depends(OWNER)):
    from bson import ObjectId
    h = await db.tag_history.find_one({"id": hid}, {"_id": 0})
    lim = (datetime.now(timezone.utc) - timedelta(days=UNDO_DAYS)).isoformat()
    if not h or h["undone_at"] or h["action"] == "undo" or h["at"] < lim:
        raise AppError(409, "This change can no longer be undone")
    a, tid, refs = h["action"], h["tag_id"], [ObjectId(r) for r in h.get("refs") or []]
    if tid and await db.tag_history.find_one({"tag_id": tid, "at": {"$gt": h["at"]}, "undone_at": None, "action": {"$in": ["rename", "edit", "delete", "merge"]}}, {"_id": 1}):
        raise AppError(409, "Undo the newer change to this tag first")
    if a in ("delete", "merge"):
        added = h["after"].get("aliases_added") if a == "merge" else None
        if added:  # the merged name lives on the kept tag as an alias; it is not a clash
            await db.tags.update_one({"id": h["after"]["into"]}, {"$pull": {"aliases": {"$in": added}}})
        try:
            await check_name((await get_tag(tid))["group"], h["before"]["name"], skip=tid)  # a new tag may have taken the name meanwhile
        except AppError:
            if added:
                await db.tags.update_one({"id": h["after"]["into"]}, {"$addToSet": {"aliases": {"$each": added}}})
            raise
    if a == "add":
        if await usage_count(tid):
            raise AppError(409, "Pictures use this tag now; delete it with a move instead")
        await db.tags.update_one({"id": tid}, {"$set": {"archived_at": now_iso()}})
    elif a in ("rename", "edit"):
        if "name" in h["before"]:
            await check_name((await get_tag(tid))["group"], h["before"]["name"], skip=tid)
        await db.tags.update_one({"id": tid}, {"$set": h["before"]})
        if "name" in h["before"]:
            await db.tags.update_one({"id": tid}, {"$pull": {"aliases": norm(h["before"]["name"])}})
    elif a == "reorder":
        for x, o in h["before"].items():
            await db.tags.update_one({"id": x}, {"$set": {"order": o}})
        later = [t["id"] async for t in db.tags.find({"group": h.get("group"), "id": {"$nin": list(h["before"])}}, {"_id": 0, "id": 1}).sort("order", 1)]
        for i, x in enumerate(later):  # tags added since go after the restored order
            await db.tags.update_one({"id": x}, {"$set": {"order": len(h["before"]) + i}})
    elif a == "assign":  # put the picture's previous manual category back (or none) — newest assign first
        if await db.tag_history.find_one({"action": "assign", "after.ref_id": h["before"]["ref_id"], "at": {"$gt": h["at"]}, "undone_at": None}, {"_id": 1}):
            raise AppError(409, "Undo the newer category change on this picture first")
        key = {"kind": "picture", "ref_id": h["before"]["ref_id"], "field": "category", "value": "manual", "tag_id_seed": "manual"}
        if h["before"].get("tag_id"):
            await db.tag_usage.update_one(key, {"$set": {**key, "tag_id": h["before"]["tag_id"], "at": now_iso()}}, upsert=True)
        else:
            await db.tag_usage.delete_one(key)
    elif a in ("delete", "merge"):
        await db.tags.update_one({"id": tid}, {"$set": {"archived_at": None}, "$unset": {"merged_into": 1}})
        if refs:
            await db.tag_usage.update_many({"_id": {"$in": refs}}, {"$set": {"tag_id": tid}, "$unset": {"moved_from": 1, "moved_at": 1, "moved_note": 1}})
        if a == "merge" and h["after"]["aliases_added"]:
            await db.tags.update_one({"id": h["after"]["into"]}, {"$pull": {"aliases": {"$in": h["after"]["aliases_added"]}}})
        for c in (h["after"] or {}).get("categories_repointed") or []:
            await db.tags.update_one({"id": c}, {"$addToSet": {"rooms": tid}})
        for c in (h["after"] or {}).get("kept_room_added_to") or []:  # exact: only where the merge added the kept room
            await db.tags.update_one({"id": c}, {"$pull": {"rooms": h["after"]["into"]}})
    await db.tag_history.update_one({"id": hid}, {"$set": {"undone_at": now_iso(), "undone_by": user.get("id")}})
    await log(user, "undo", tid, None, {"undid": hid, "action": a, "name": (h.get("before") or {}).get("name") or (h.get("after") or {}).get("name"), "group": h.get("group")})
    return {"undone": hid, "action": a}


# C1.5 migration: every existing tag value → tag_usage (kind, ref_id, field, value → tag_id). Writes ONLY tag_usage / tag_unmapped; existing documents are never touched.
ROOM_AS_CATEGORY = {"ceiling": "False ceiling", "tv wall": "TV unit", "wardrobe wall": "Wardrobe"}
_DESIGN_ID = (re.compile(r"^(minimal|modern|royal|general)-\d+$"), "Ignored: internal design ids")
IGNORE = {("fit_cards", "style"): _DESIGN_ID, ("pictures", "style_tags"): _DESIGN_ID}  # root: only numbered design ids; anything else unmatched → Unmapped, never hidden
STYLE_SLUGS = {"sage-stone": "Sage & Stone", "neutral-minimal": "Neutral Minimalism", "monochrome": "Modern Monochrome", "indian-contemporary": "Contemporary Indian",
               "new-deco": "Luxury New Deco", "indo-boho": "Indo Boho", "chettinad": "Chettinad Heritage"}  # C1.16: fit style slugs that ARE styles → alias on the style tag
TYPE_FIELDS = {"bed_type": "Bed", "storage_type": "Storage", "sofa_type": "Sofa", "ceiling_type": "False ceiling", "kitchen_shape": "Kitchen"}
SOURCES = [("pictures", "picture", {"room_class": "rooms", "style_tags": "styles", "materials": "materials"}),
           ("fit_cards", "fit_card", {"room": "rooms", "room_class": "rooms", "style": "styles", "colours": "colours", "materials": "materials", **{f: "categories" for f in TYPE_FIELDS}}),
           ("eng0_pictures", "eng0_picture", {"room": "rooms", "category": "categories"}),
           ("boards", "board", {"hero_room": "rooms", "style": "styles"})]


async def index():
    ix = {}
    async for t in db.tags.find({}, {"_id": 0, "id": 1, "group": 1, "name": 1, "aliases": 1, "archived_at": 1, "merged_into": 1}):
        tid = t.get("merged_into") or t["id"]
        for k in [t["name"], *t.get("aliases", [])]:
            if not t["archived_at"] or t.get("merged_into"):
                ix.setdefault((t["group"], norm(k)), tid)
    return ix


def lookup(ix, group, field, v):
    """→ [(group, tag_id)] or [] when unmapped."""
    if field in TYPE_FIELDS:  # classifier dict {v, p, v2, p2}: the field itself names the category
        return [("categories", ix.get(("categories", norm(TYPE_FIELDS[field]))))] if isinstance(v, dict) and v.get("v") not in (None, "none") else None
    n = norm(v)
    if group == "rooms" and n in ROOM_AS_CATEGORY:
        return [("categories", ix.get(("categories", norm(ROOM_AS_CATEGORY[n]))))]
    if group == "rooms" and " and " in n:  # "Living and Dining"
        parts = [lookup(ix, group, field, p) for p in n.split(" and ")]
        return [x for p in parts for x in p] if all(parts) else []
    for k in (n, re.sub(r"\s+\d+$", "", n), n.rstrip("s"), re.sub(r"\s+room$", "", n)):  # "minimal-1" → minimal, "Beds" → bed, "Living room" → living
        if (group, k) in ix:
            return [(group, ix[(group, k)])]
    return []


# C1.17 category coverage from item data we already hold (synonyms; links only, never a rewrite)
PRESENCE_CATEGORY = {"bed": "Bed", "wardrobe": "Wardrobe", "sofa": "Sofa", "tv_unit": "TV unit", "crockery": "Crockery", "ceiling_feature": "False ceiling"}
PRESENCE_MIN = 0.5  # the ASSET1 item classifier's score for "this item is in the picture"
FAMILY_CATEGORY = {"falseceiling": "False ceiling", "headboard": "Bed", "bframe": "Bed", "beds": "Bed", "mattresses": "Bed", "studychair": "Study", "desk": "Study",
                   "crockery": "Crockery", "trolley": "Crockery", "dbench": "Dining", "dining": "Dining", "banquette": "Dining", "sofas": "Sofa",
                   "wardrobes": "Wardrobe", "loftwardrobes": "Wardrobe", "shoe": "Shoe rack", "media": "TV unit", "mandir": "Pooja", "dresser": "Dresser",
                   "display": "Storage", "utilitycabinet": "Storage", "balconycabinet": "Storage", "smartstorage": "Kitchen", "kitchenrun": "Kitchen", "pantry": "Kitchen",
                   "appliance": "Kitchen", "cornercabinet": "Kitchen", "sinkcabinet": "Kitchen", "pillows": "Decor", "blanketthrows": "Decor", "sheetsduvets": "Decor",
                   "bedspreads": "Decor", "bedrunners": "Decor", "slipcovers": "Decor", "sofacushions": "Decor",
                   "coffee": "Coffee table", "chair": "Chair", "consoles": "Console", "ottoman": "Ottoman", "benches": "Bench", "builtinbench": "Bench",
                   "bedside": "Bedside table", "bathvanity": "Bath vanity", "bathmirror": "Bath mirror", "bathlinen": "Soft furnishing", "upholstery": "Soft furnishing"}
FAMILY_ROOM = {"studio": "Studio", "balcony": "Balcony"}  # C1.19: FM4 families that are rooms
MEDIA_KINDS = "Ignored: media types (asset cards hold no item type)"


async def coverage(ix, ops, unmapped, ignored):
    from pymongo import UpdateOne
    cat = lambda name: ix.get(("categories", norm(name)))  # noqa: E731
    pics = {p["id"] async for p in db.pictures.find({}, {"_id": 0, "id": 1})}
    n = 0

    def link(kind, ref, field, value, tid):
        ops.append(UpdateOne({"kind": kind, "ref_id": ref, "field": field, "value": value, "tag_id_seed": tid},
                             {"$setOnInsert": {"kind": kind, "ref_id": ref, "field": field, "value": value, "tag_id_seed": tid, "tag_id": tid, "at": now_iso()}}, upsert=True))

    def miss(field, value):
        u = unmapped.setdefault(f"categories|{value}", {"group": "categories", "value": value, "fields": set(), "count": 0})
        u["fields"].add(field)
        u["count"] += 1
    async for f in db.fit_cards.find({"presence": {"$exists": True}}, {"_id": 0, "id": 1, "presence": 1}):
        for item, p in (f.get("presence") or {}).items():
            if not isinstance(p, (int, float)) or p < PRESENCE_MIN:
                continue
            tid = cat(PRESENCE_CATEGORY.get(item, item))
            if not tid:
                miss("fit_cards.presence", item)
                continue
            link("fit_card", f["id"], "presence", item, tid)
            if f["id"] in pics:  # the fit option picture is a library picture: boards using it inherit the category
                link("picture", f["id"], "presence (fit card)", item, tid)
                n += 1
            n += 1
    async for i in db.items.find({}, {"_id": 0, "id": 1, "family": 1}):
        tid = cat(FAMILY_CATEGORY.get(i.get("family"), i.get("family") or ""))
        rid = ix.get(("rooms", norm(FAMILY_ROOM[i["family"]]))) if i.get("family") in FAMILY_ROOM else None
        if rid:
            link("item", i["id"], "family", i["family"], rid)
            n += 1
        elif tid:
            link("item", i["id"], "family", i["family"], tid)
            n += 1
        elif i.get("family"):
            miss("items.family", i["family"])
    async for a in db.asset_cards.find({}, {"_id": 0, "id": 1, "card": 1}):
        k = (a.get("card") or {}).get("kind") if isinstance(a.get("card"), dict) else None
        tid = cat(k) if k else None
        if tid:
            link("asset_card", a["id"], "card.kind", k, tid)
            n += 1
        elif k:  # C1.19 (root): media kinds are not item types → Ignored, not Unmapped
            u = ignored.setdefault(f"media|{k}", {"group": "categories", "value": k, "fields": set(), "count": 0, "reason": MEDIA_KINDS})
            u["fields"].add("asset_cards.card.kind")
            u["count"] += 1
    if len(ops) >= 1:
        await db.tag_usage.bulk_write(ops, ordered=False)
        ops.clear()
    return n


async def migrate():
    from pymongo import UpdateOne
    ix, ops, unmapped, ignored, n = await index(), [], {}, {}, 0
    await db.tag_usage.create_index([("kind", 1), ("ref_id", 1), ("field", 1), ("value", 1), ("tag_id_seed", 1)], unique=True)
    await db.tag_usage.create_index("tag_id")
    for col, kind, fields in SOURCES:
        q = {"mb23": True, "archived": {"$ne": True}} if col == "boards" else {}  # TST1: archived (test) boards are not live data
        async for d in db[col].find(q, {"_id": 0, "id": 1, **{f: 1 for f in fields}}):
            for f, g in fields.items():
                vals = d.get(f)
                for v in (vals if isinstance(vals, list) else [vals]):
                    if v in (None, "", "None"):
                        continue
                    hit = [] if (col, f) in IGNORE and IGNORE[(col, f)][0].match(str(v)) else lookup(ix, g, f, v)  # design ids never map, even if a tag is named like one
                    if hit is None:
                        continue
                    sv = v.get("v") if isinstance(v, dict) else v
                    if not hit or not all(t for _, t in hit):
                        if (col, f) in IGNORE and IGNORE[(col, f)][0].match(str(sv)):  # root 18 Dec: numbered fit design ids are internal ids, not tags
                            u = ignored.setdefault(f"{g}|{sv}", {"group": g, "value": sv, "fields": set(), "count": 0, "reason": IGNORE[(col, f)][1]})
                            u["fields"].add(f"{col}.{f}")
                            u["count"] += 1
                            continue
                        u = unmapped.setdefault(f"{g}|{sv}", {"group": g, "value": sv, "fields": set(), "count": 0})
                        u["fields"].add(f"{col}.{f}")
                        u["count"] += 1
                        continue
                    for _, tid in hit:
                        n += 1
                        ops.append(UpdateOne({"kind": kind, "ref_id": d["id"], "field": f, "value": sv, "tag_id_seed": tid},
                                             {"$setOnInsert": {"kind": kind, "ref_id": d["id"], "field": f, "value": sv, "tag_id_seed": tid, "tag_id": tid, "at": now_iso()}}, upsert=True))
                    if len(ops) >= 2000:
                        await db.tag_usage.bulk_write(ops, ordered=False)
                        ops = []
    n += await coverage(ix, ops, unmapped, ignored)
    if ops:
        await db.tag_usage.bulk_write(ops, ordered=False)
    res = {"links": n, "usage_rows": await db.tag_usage.count_documents({}), "at": now_iso()}
    for name, src in (("unmapped", unmapped), ("ignored", ignored)):
        rows = sorted(({**u, "fields": sorted(u["fields"])} for u in src.values()), key=lambda u: (-u["count"], u["group"], str(u["value"])))
        stamp = now_iso()  # REL2: idempotent upserts, then drop rows this run didn't see — readers never see an empty set
        if rows:
            await db[f"tag_{name}"].bulk_write([UpdateOne({"group": r["group"], "value": r["value"]}, {"$set": {**r, "run_at": stamp, "stale": False}}, upsert=True) for r in rows], ordered=False)
        await db[f"tag_{name}"].update_many({"run_at": {"$ne": stamp}}, {"$set": {"stale": True}})  # soft-retire (never a delete at boot); readers skip stale rows
        res.update({f"{name}_values": len(rows), f"{name}_refs": sum(r["count"] for r in rows)})
    return res


@router.post("/migrate", summary="CAT1: map every existing tag value to the live list (Owner; idempotent; writes only the tag links, never a picture or card)")
async def migrate_route(user=Depends(OWNER)):
    return await migrate()


@router.get("/ignored", summary="CAT1: values deliberately not mapped — 'Ignored: internal design ids' (fit design ids such as modern-1, royal-3)")
async def ignored_list(user=Depends(editor)):
    return [u async for u in db.tag_ignored.find({"stale": {"$ne": True}}, {"_id": 0, "run_at": 0, "stale": 0}).sort([("count", -1), ("group", 1), ("value", 1)])]


@router.get("/unmapped", summary="CAT1: existing tag values that match no tag yet — the Owner maps them by adding a tag or an alias, then re-runs the migration")
async def unmapped(user=Depends(editor)):
    return [u async for u in db.tag_unmapped.find({"stale": {"$ne": True}}, {"_id": 0, "run_at": 0, "stale": 0}).sort([("count", -1), ("group", 1), ("value", 1)])]


@router.get("/of/{kind}/{ref_id}", summary="CAT1: the tags on one picture / card / board, with the live names (a rename shows at once)")
async def tags_of(kind: str, ref_id: str, user=Depends(editor)):
    links = [u async for u in db.tag_usage.find({"kind": kind, "ref_id": ref_id, "tag_id": {"$ne": None}}, {"_id": 0, "field": 1, "value": 1, "tag_id": 1})]
    tags = {t["id"]: t async for t in db.tags.find({"id": {"$in": [x["tag_id"] for x in links]}}, {"_id": 0})}
    return [{"field": x["field"], "value": x["value"], **out(tags[x["tag_id"]])} for x in links if x["tag_id"] in tags]


async def boot_migrate():
    r = await migrate()
    return f"CAT1 tag links: {r['usage_rows']} ({r['unmapped_values']} unmapped values)"


async def live(group, values, labels=None):
    """C1.6: existing values (unchanged strings) → the live tag name and order, for lists, filters and Move to…; unknown values keep their own label, last."""
    ix = await index()
    tags = {t["id"]: t async for t in db.tags.find({"group": group, "archived_at": None}, {"_id": 0, "id": 1, "name": 1, "order": 1})}
    rows = []
    for v in values:
        hit = lookup(ix, group, "", v) or []
        t = tags.get(hit[0][1]) if hit and hit[0][0] == group else None
        rows.append({"value": v, "tag_id": t and t["id"], "name": t["name"] if t else (labels or {}).get(v, v), "order": t["order"] if t else 10 ** 6})
    return sorted(rows, key=lambda r: (r["order"], str(r["name"])))


async def categories_of(pids):
    """C1.14: picture id → its category tag ids. A category the Owner / Designer set (Move to…) wins over migrated ones."""
    out, manual = {}, {}
    async for u in db.tag_usage.find({"kind": "picture", "ref_id": {"$in": list(pids)}, "tag_id": {"$regex": "^tg-cat-"}}, {"_id": 0, "ref_id": 1, "tag_id": 1, "tag_id_seed": 1}):
        (manual if u.get("tag_id_seed") == "manual" else out).setdefault(u["ref_id"], set()).add(u["tag_id"])
    return {**out, **manual}


async def live_tags(group):
    return [{"value": t["id"], "tag_id": t["id"], "name": t["name"], "order": t["order"]} async for t in db.tags.find({"group": group, "archived_at": None}, {"_id": 0}).sort("order", 1)]


class AssignIn(BaseModel):
    kind: str = "picture"
    ref_id: str
    tag_id: Optional[str] = None


@router.post("/assign", summary="CAT1: set a picture's category (Move to…, Owner / Designer). Writes only the tag link; the picture document is untouched. tag_id null clears it")
async def assign(body: AssignIn, user=Depends(editor)):
    if body.kind != "picture" or not await db.pictures.find_one({"id": body.ref_id}, {"_id": 1}):
        raise AppError(404, "No such picture")
    key = {"kind": "picture", "ref_id": body.ref_id, "field": "category", "value": "manual", "tag_id_seed": "manual"}
    before = await db.tag_usage.find_one(key, {"_id": 0, "tag_id": 1})
    if body.tag_id:
        t = await get_tag(body.tag_id)
        if t["group"] != "categories" or t.get("archived_at"):
            raise AppError(400, "Pick a live category")
        await db.tag_usage.update_one(key, {"$set": {**key, "tag_id": t["id"], "at": now_iso(), "by": user.get("id")}}, upsert=True)
    else:
        await db.tag_usage.delete_one(key)
    await log(user, "assign", body.tag_id, {"ref_id": body.ref_id, "tag_id": (before or {}).get("tag_id")}, {"ref_id": body.ref_id, "tag_id": body.tag_id})
    return {"ref_id": body.ref_id, "categories": sorted((await categories_of([body.ref_id])).get(body.ref_id, []))}
