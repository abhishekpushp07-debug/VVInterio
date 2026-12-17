"""CAT1: the Owner's categories and tags — one live list (tag_groups / tags, stable ids). Existing documents keep their tag strings untouched;
labels resolve through tag ids, so string-returning APIs stay byte-compatible. vv_option_types.json stays the seed and the export."""
import json
import os
import re

from fastapi import APIRouter, Depends

from core import AppError, db, now_iso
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
OTHER_ROOMS = [("utility", "Utility", [])]
ALL = [r[0] for r in FIT_ROOMS]
BEDS = ["master", "bedroom", "guest", "kids"]
CATEGORIES = [("Bed", BEDS, ["beds", "bed"]), ("Wardrobe", BEDS, ["wardrobes", "wardrobe_wall"]), ("False ceiling", ALL, ["ceiling", "false ceilings"]),
              ("TV unit", ["living", "master", "bedroom"], ["tv_wall", "tv-unit", "tv units"]), ("Kitchen", ["kitchen"], ["kitchens"]),
              ("Study", ["study", "bedroom", "kids"], ["study table"]), ("Pooja", ["pooja", "living"], ["pooja unit", "mandir"]), ("Dining", ["dining"], ["dining table"]),
              ("Sofa", ["living"], ["sofas"]), ("Crockery", ["dining", "living"], ["crockery / bar", "crockery-bar", "bar unit"]), ("Shoe rack", ["foyer"], []),
              ("Dresser", ["master", "bedroom", "guest"], ["dressing table"]), ("Lighting", ALL, ["lights"]), ("Wall panel", ["living", "master", "bedroom", "dining"], ["wall panelling"]),
              ("Flooring", ALL, ["floor"]), ("Curtains", ["living", "master", "bedroom", "guest", "kids", "dining"], []), ("Decor", ALL, ["decor"]),
              ("Storage", ["living", "dining", "master", "bedroom", "kitchen", "foyer"], ["storage unit"])]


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
    dist = {"styles": sorted(set(await db.pictures.distinct("style_tags")) | set(await db.boards.distinct("style", {"mb23": True}))),
            "materials": sorted(set(await db.pictures.distinct("materials")) | set(await db.fit_cards.distinct("materials"))),
            "colours": sorted(set(await db.fit_cards.distinct("colours")))}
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
    await db.tags.create_index("id", unique=True)
    return f"CAT1 tags: +{added} (groups {len(GROUPS)})"


def out(t):
    return {k: t.get(k) for k in ("id", "group", "name", "name_hi", "order", "aliases", "rooms", "fit_room", "archived_at")}


@router.get("", summary="CAT1: the live tag list — five groups (Categories, Rooms, Styles, Materials, Colours) in the Owner's order; staff read, Owner writes")
async def list_tags(group: str = "", archived: bool = False, user=Depends(editor)):
    q = {**({"group": group} if group else {}), **({} if archived else {"archived_at": None})}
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
            by_room.setdefault(room.get(r, r), []).append(t["name"])
    seed_file = json.load(open(SEED_JSON))
    return {"source": "live tag list (CAT1)", "seed": "memory/product/asset1/vv_option_types.json", "categories_by_room": by_room,
            "optionTypes": seed_file.get("optionTypes", []), "size_classes": seed_file.get("size_classes"), "tags": {g: [out(t) for t in tags if t["group"] == g] for g, *_ in GROUPS}}


async def get_tag(tid):
    t = await db.tags.find_one({"id": tid}, {"_id": 0})
    if not t:
        raise AppError(404, "No such tag")
    return t
