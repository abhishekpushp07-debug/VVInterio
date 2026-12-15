import re
from typing import Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from core import AppError, current_user, db, now_iso, owner_only
from routes_studio import editor
from sites import uid

router = APIRouter(prefix="/api", tags=["societies, blocks & flat types"], dependencies=[Depends(current_user)])

# code, name, id prefix, default L×W ft, suited catalogue families
AREA_TYPES = [
    ("foyer", "Foyer", "FOY", (7, 5), ["shoe", "benches", "consoles"]),
    ("living", "Living", "LIV", (16, 12), ["sofas", "coffee", "media", "falseceiling", "consoles", "chair", "display"]),
    ("drawing", "Drawing", "DRW", (14, 12), ["consoles", "chair", "display", "sofas", "coffee", "falseceiling"]),
    ("dining", "Dining", "DIN", (10, 10), ["dining", "crockery", "falseceiling", "display"]),
    ("kitchen", "Kitchen", "KIT", (10, 8), ["kitchenrun", "pantry"]),
    ("utility", "Utility", "UTL", (6, 4), ["utilitycabinet"]),
    ("master_bedroom", "Master bedroom", "MBR", (14, 12), ["bframe", "beds", "bedside", "wardrobes", "loftwardrobes", "dresser", "headboard", "falseceiling", "benches"]),
    ("bedroom", "Bedroom", "BED", (12, 11), ["bframe", "beds", "bedside", "wardrobes", "loftwardrobes", "dresser", "headboard", "falseceiling", "desk"]),
    ("kids_bedroom", "Kids bedroom", "KBR", (11, 10), ["bframe", "beds", "bedside", "wardrobes", "loftwardrobes", "desk", "studychair", "falseceiling"]),
    ("parents_bedroom", "Parents bedroom", "PBR", (12, 11), ["bframe", "beds", "bedside", "wardrobes", "loftwardrobes", "dresser", "falseceiling"]),
    ("guest_bedroom", "Guest bedroom", "GBR", (11, 10), ["bframe", "beds", "bedside", "wardrobes", "loftwardrobes", "falseceiling"]),
    ("study", "Study / home office", "STU", (10, 9), ["desk", "studychair", "display", "falseceiling"]),
    ("puja", "Puja", "PUJ", (5, 4), ["mandir"]),
    ("master_washroom", "Master washroom", "MBA", (8, 6), ["bathvanity", "bathmirror"]),
    ("common_washroom", "Common washroom", "CBA", (7, 5), ["bathvanity", "bathmirror"]),
    ("powder_room", "Powder room", "PWD", (5, 4), ["bathvanity", "bathmirror"]),
    ("balcony", "Balcony", "BAL", (10, 5), ["balcony", "benches"]),
    ("terrace", "Terrace", "TER", (22, 14), ["balcony", "benches"]),
    ("walk_in_wardrobe", "Walk-in wardrobe", "WIW", (7, 6), ["wardrobes", "loftwardrobes", "benches"]),
    ("servant_room", "Servant room", "SRV", (9, 8), ["beds", "wardrobes"]),
]
AT = {a[0]: a for a in AREA_TYPES}


async def ensure_area_types():
    for i, (code, name, prefix, size, fams) in enumerate(AREA_TYPES):
        await db.area_types.update_one({"code": code}, {"$setOnInsert": {"code": code, "name": name, "prefix": prefix, "default_size": {"L": size[0], "W": size[1]},
                                                                         "families": fams, "order": i, "created_at": now_iso()}}, upsert=True)


async def area_map():
    return {a["code"]: a async for a in db.area_types.find({}, {"_id": 0})}


# ---------- area types ----------
@router.get("/area-types", summary="Canonical area types (Owner-editable): name, suited catalogue families, default size")
async def area_types():
    return {"area_types": [a async for a in db.area_types.find({}, {"_id": 0}).sort("order", 1)]}


class AreaIn(BaseModel):
    name: Optional[str] = None
    families: Optional[list] = None


@router.patch("/area-types/{code}", summary="Owner: rename an area type or change the designs suited to it (code never changes)")
async def edit_area(code: str, b: AreaIn, user=Depends(owner_only("Only the owner can edit area types"))):
    upd = {k: v for k, v in b.model_dump().items() if v is not None}
    if "name" in upd and not upd["name"].strip():
        raise AppError(400, "Enter an area type name", fields=["name"])
    r = await db.area_types.update_one({"code": code}, {"$set": upd})
    if not r.matched_count:
        raise AppError(404, "Area type not found")
    return await db.area_types.find_one({"code": code}, {"_id": 0})


class AreaNew(BaseModel):
    name: str
    families: list = Field(default_factory=list)


@router.post("/area-types", summary="Owner: add an area type (its three room styles start Missing)")
async def add_area(b: AreaNew, user=Depends(owner_only("Only the owner can edit area types"))):
    name = b.name.strip()
    code = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
    if not code:
        raise AppError(400, "Enter an area type name", fields=["name"])
    if await db.area_types.find_one({"code": code}, {"_id": 1}):
        raise AppError(409, "This area type already exists", fields=["name"])
    n = await db.area_types.count_documents({})
    doc = {"code": code, "name": name, "prefix": re.sub(r"[^A-Z]", "", name.upper())[:3] or "RM", "default_size": {"L": 10, "W": 10},
           "families": b.families, "order": n, "created_at": now_iso()}
    await db.area_types.insert_one(dict(doc))
    return doc


# ---------- societies ----------
async def society(sid):
    s = await db.sites.find_one({"id": sid, "kind": "development"}, {"_id": 0})
    if not s:
        raise AppError(404, "Society not found")
    return s


def short_code(s):
    al = [a for a in s.get("aliases", []) if a.isupper() and len(a) <= 4]
    return al[0] if al else "".join(w[0] for w in s["name"].split()).upper()


@router.get("/societies", summary="Societies with block, flat-type and flat counts")
async def societies():
    out = []
    async for s in db.sites.find({"kind": "development", "archived": {"$ne": True}}, {"_id": 0}).sort("created_at", 1):
        flats = await db.units.count_documents({"site_id": s["id"]})
        out.append({**s, "blocks": await db.towers.count_documents({"site_id": s["id"]}), "flat_types": await db.layouts.count_documents({"site_id": s["id"], "variant_of": None}),
                    "flats": flats, "unmapped": await db.units.count_documents({"site_id": s["id"], "layout_id": None})})
    return {"societies": out}


@router.get("/societies/{sid}", summary="Society: blocks (flats and flat types per block), flat types (BHK, areas, flat counts), unmapped count")
async def society_detail(sid: str):
    s = await society(sid)
    from mas1 import used_type_ids
    lays = [{**x, "from_library": x.get("site_id") != sid} async for x in db.layouts.find({"id": {"$in": list(await used_type_ids(sid))}, "variant_of": None}, {"_id": 0}).sort("code", 1)]  # MAS1: master types this project's flats use
    by_id = {x["id"]: x for x in lays}
    agg = db.units.aggregate([{"$match": {"site_id": sid}}, {"$group": {"_id": {"t": "$tower_id", "l": "$layout_id"}, "n": {"$sum": 1}}}])
    counts = [x async for x in agg]
    blocks = []
    async for t in db.towers.find({"site_id": sid}, {"_id": 0}).sort("code", 1):
        mine = [c for c in counts if c["_id"]["t"] == t["id"]]
        types = {by_id[c["_id"]["l"]]["code"]: c["n"] for c in mine if c["_id"]["l"] in by_id}
        blocks.append({"id": t["id"], "code": t["code"], "name": t["name"], "floors": await db.floors.count_documents({"tower_id": t["id"]}),
                       "flats": sum(c["n"] for c in mine), "unmapped": sum(c["n"] for c in mine if not c["_id"]["l"]), "flat_types": dict(sorted(types.items()))})
    codes = {b["id"]: b["code"] for b in blocks}
    fts = []
    for x in lays:
        mine = [c for c in counts if c["_id"]["l"] == x["id"]]
        r = await db.layout_revs.find_one({"layout_id": x["id"], "rev": x["current_rev"]}, {"rooms.id": 1})
        fts.append({"id": x["id"], "key": x["key"], "code": x.get("code", x["key"]), "name": x["name"], "bhk": x["bhk"], "carpet_sqft": x.get("carpet_sqft"),
                    "super_sqft": x.get("super_sqft"), "current_rev": x["current_rev"], "rooms": len(r["rooms"]) if r else 0, "flat_count": sum(c["n"] for c in mine),
                    "blocks": sorted({codes[c["_id"]["t"]] for c in mine if c["_id"]["t"] in codes}), "from_library": x["from_library"]})
    total = sum(c["n"] for c in counts)
    unmapped = sum(c["n"] for c in counts if not c["_id"]["l"])
    rules = [r async for r in db.mapping_rules.find({"site_id": sid}, {"_id": 0}).sort("at", -1).limit(20)]
    return {**s, "short": short_code(s), "blocks": blocks, "flat_types": fts, "totals": {"flats": total, "mapped": total - unmapped, "unmapped": unmapped}, "rules": rules}


@router.get("/societies/{sid}/unmapped", summary="Unmapped flats (no flat type) of the society")
async def unmapped(sid: str, block: Optional[str] = None):
    await society(sid)
    codes = {t["id"]: t["code"] async for t in db.towers.find({"site_id": sid}, {"id": 1, "code": 1})}
    q = {"site_id": sid, "layout_id": None}
    if block:
        q["tower_id"] = {"$in": [k for k, v in codes.items() if v == block.upper()]}
    flats = [{"id": u["id"], "label": u["label"], "block": codes.get(u["tower_id"]), "number": u["number"]} async for u in db.units.find(q, {"_id": 0}).sort("label", 1)]
    return {"count": len(flats), "flats": flats}


# ---------- flat types ----------
class RoomNew(BaseModel):
    name: str
    area_type: str
    L: float
    W: float
    in_scope_default: bool = True


class FlatTypeIn(BaseModel):
    code: str
    name: str
    bhk: str
    carpet_sqft: float
    super_sqft: Optional[float] = None
    facing: str = ""
    ceiling_ft: float = 10
    rooms: list[RoomNew]


def plan_rooms(rooms):
    out, n = [], {}
    for i, r in enumerate(rooms):
        n[r["prefix"]] = n.get(r["prefix"], 0) + 1
        cx, cy = i % 5, i // 5
        rows = max(1, (len(rooms) + 4) // 5)
        h = round(0.94 / rows - 0.02, 4)
        x0, y0, w = 0.02 + cx * 0.196, 0.03 + cy * (h + 0.02), 0.18
        out.append({"id": f"{r['prefix']}{n[r['prefix']]:02d}", "name": r["name"], "display_name": r["name"], "kind": r["area_type"], "area_type": r["area_type"],
                    "size": {"L": r["L"], "W": r["W"], "unit": "ft"}, "tour_order": i + 1, "in_scope_default": r.get("in_scope_default", True),
                    "outline": [{"x": round(x0, 4), "y": round(y0, 4)}, {"x": round(x0 + w, 4), "y": round(y0, 4)}, {"x": round(x0 + w, 4), "y": round(y0 + h, 4)}, {"x": round(x0, 4), "y": round(y0 + h, 4)}],
                    "pin": {"x": round(x0 + w / 2, 4), "y": round(y0 + h / 2, 4)}})
    return out


async def create_flat_type_doc(s, code, name, bhk, carpet, super_, rooms, by, test_only=False, facing="", ceiling_ft=10):
    if await db.layouts.find_one({"site_id": s["id"], "code": code, "variant_of": None}, {"_id": 1}):
        raise AppError(409, "This flat type code is already used in this project", fields=["code"])
    key, n = f"{short_code(s)}-{code}", 1
    while await db.layouts.find_one({"key": key}, {"_id": 1}):
        n += 1
        key = f"{short_code(s)}{n}-{code}"
    lid = uid()
    await db.layouts.insert_one({"id": lid, "key": key, "code": code, "site_id": s["id"], "bhk": bhk, "name": name, "carpet_sqft": carpet, "super_sqft": super_,
                                 "facing": facing, "ceiling_ft": ceiling_ft, "variant_of": None, "current_rev": 1, "test_only": test_only, "created_at": now_iso()})
    await db.layout_revs.insert_one({"id": uid(), "layout_id": lid, "rev": 1, "status": "Provisional", "rooms": plan_rooms(rooms), "walls": [], "measurements": [],
                                     "plan": {"source": "Generated plan", "asset_id": None, "orientation": "North up"}, "created_by": by, "created_at": now_iso()})
    from looks import prepare_soon
    prepare_soon(lid)  # HOT1 REQ-765: looks for every Live design, in the background
    return lid, key


@router.post("/societies/{sid}/flat-types", summary="Create a flat type in this society (code unique per society) with rooms: area type + size L × W ft")
async def create_flat_type(sid: str, b: FlatTypeIn, user=Depends(editor)):
    s = await society(sid)
    code = b.code.strip().upper()
    if not code or not b.name.strip():
        raise AppError(400, "Enter a flat type code and name", fields=["code", "name"])
    if not (100 <= b.carpet_sqft <= 20000):
        raise AppError(400, "Enter a carpet area between 100 and 20,000 sq ft", fields=["carpet_sqft"])
    if not b.rooms:
        raise AppError(400, "Add at least one room", fields=["rooms"])
    at = await area_map()
    rooms = []
    for r in b.rooms:
        if r.area_type not in at:
            raise AppError(400, "Choose an area type for every room", fields=["rooms"])
        if not (2 <= r.L <= 60 and 2 <= r.W <= 60):
            raise AppError(400, "Enter room length and width between 2 and 60 ft", fields=["rooms"])
        rooms.append({**r.model_dump(), "name": r.name.strip() or at[r.area_type]["name"], "prefix": at[r.area_type]["prefix"]})
    lid, key = await create_flat_type_doc(s, code, b.name.strip(), b.bhk, b.carpet_sqft, b.super_sqft, rooms, user["name"], False, b.facing, b.ceiling_ft)
    return await flat_type(lid)


@router.get("/flat-types/{fid}", summary="Flat type: society, BHK, areas, rooms (area type + size), flat count, blocks and its three looks")
async def flat_type(fid: str):
    lay = await db.layouts.find_one({"$or": [{"id": fid}, {"key": fid}]}, {"_id": 0})
    if not lay:
        raise AppError(404, "Flat type not found")
    r = await db.layout_revs.find_one({"layout_id": lay["id"], "rev": lay["current_rev"]}, {"_id": 0})
    at = await area_map()
    rooms = [{**x, "area_name": at.get(x.get("area_type"), {}).get("name")} for x in sorted(r["rooms"], key=lambda x: x["tour_order"])]
    s = await db.sites.find_one({"id": lay.get("site_id")}, {"_id": 0, "id": 1, "name": 1})
    codes = {t["id"]: t["code"] async for t in db.towers.find({"site_id": lay.get("site_id")}, {"id": 1, "code": 1})}
    tids = await db.units.distinct("tower_id", {"layout_id": lay["id"]})
    looks = []
    labels = {t["code"]: t["label"] async for t in db.themes.find({}, {"_id": 0})}
    async for st in db.indesign_styles.find({}, {"_id": 0}).sort([("theme", 1), ("order", 1)]):
        p = await db.packages.find_one({"layout_id": lay["id"], "theme": st["theme"], "style_no": st["order"]}, {"_id": 0})
        looks.append({"theme": st["theme"], "label": labels.get(st["theme"]), "style_id": st["id"], "style": st["name"], "package_id": p and p["id"], "active_rev": p and p.get("active_rev"),
                      "draft_rev": p and p.get("draft_rev"), "status": "Active" if p and p.get("active_rev") else "Draft" if p else "Missing"})
    return {**lay, "code": lay.get("code", lay["key"]), "society": s, "revision": {"rev": r["rev"], "status": r["status"]}, "rooms": rooms,
            "flat_count": await db.units.count_documents({"layout_id": lay["id"]}), "blocks": sorted(codes[t] for t in tids if t in codes), "looks": looks}
