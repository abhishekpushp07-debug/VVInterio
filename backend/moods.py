import re
from typing import Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from core import MB_VISIBLE, AppError, db, now_iso, current_user
from families import front, ist
from routes_studio import roles_only
from selection import EXTRA_OPS, ITEM_FIELDS, context, tag_item, uid

router = APIRouter(prefix="/api", tags=["Mood boards & colour per room (cycle 7)"])
staff = Depends(current_user)
designer = roles_only(["Owner", "Designer"], "Only the owner or a designer can manage mood boards")
LEVELS = ("minimal", "modern", "royal")
NAMED = {"Rice white": "#FAF6EC", "Ivory": "#FFFFF0", "Cream": "#F3E9D2", "Sand": "#E2D7C1", "Oat": "#D6C5AC", "Beige": "#D9C7A7", "Camel": "#B59472", "Walnut": "#6B4A32",
         "Teak": "#9A6A3E", "Oak": "#C49A6C", "Terracotta": "#C0663F", "Clay": "#B5734F", "Ochre": "#C9973A", "Brass": "#B8913F", "Gold": "#C9A646", "Cognac": "#9B4F2A",
         "Olive": "#555B4A", "Sage": "#9CAF88", "Moss": "#6B7A4B", "Forest": "#2F4A3A", "Sky": "#A9D2E8", "Mist blue": "#C9DCE6", "Denim": "#4A6A8A", "Navy": "#1F2A44",
         "Teal": "#2E7A7A", "Blush": "#F2D3DD", "Rose": "#C77B8B", "Plum": "#5E3A55", "Emerald": "#2F6B4F", "Sapphire": "#2B4C8C", "Ruby": "#8E2C3A", "Charcoal": "#3A3D40",
         "Graphite": "#55585C", "Stone": "#A8A39A", "Pebble": "#C9C4BB", "Ash": "#D8D5CF", "Black": "#1C1C1C", "Pearl": "#F4F1EC", "Silver": "#BFC3C7"}
TONE_WORDS = {"white": "#F7F4EE", "ivory": "#FFFFF0", "cream": "#F3E9D2", "beige": "#D9C7A7", "grey": "#9A9A9A", "black": "#1C1C1C", "walnut": "#6B4A32", "oak": "#C49A6C",
              "teak": "#9A6A3E", "brass": "#B8913F", "gold": "#C9A646", "blue": "#4A6A8A", "pink": "#E8A9BC", "rose": "#C77B8B", "cognac": "#9B4F2A", "brown": "#7A5638",
              "natural": "#CDB79A", "charcoal": "#3A3D40", "silver": "#BFC3C7"}
ROOMS_FOR = {"Warm neutrals": ["living", "master_bedroom", "bedroom", "foyer"], "Clay and sunlight": ["living", "dining", "kitchen", "balcony"],
             "Garden greens": ["balcony", "study", "kids", "living"], "Water and sky": ["bedroom", "kids", "bathroom", "study"],
             "Jewel tones": ["drawing", "dining", "master_bedroom", "pooja"], "Stone and shadow": ["kitchen", "study", "drawing", "bathroom"],
             "Editorial": ["living", "dining", "master_bedroom", "bedroom", "kids", "kitchen", "study", "foyer", "pooja", "balcony", "bathroom"]}


def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def nearest(hexv, table):
    r = rgb(hexv)
    return min(table, key=lambda k: sum((a - b) ** 2 for a, b in zip(r, rgb(table[k]))))


def tones(board):
    return list(dict.fromkeys(nearest(x["hex"], TONE_WORDS) for x in board["roles"]))


async def ensure_boards():
    anchors = {}
    async for s in db.indesign_styles.find({}, {"_id": 0, "anchor": 1, "theme": 1}):
        anchors.setdefault(s.get("anchor"), set()).add(s["theme"])
    async for b in db.boards.find({"approved_levels": {"$exists": False}}, {"_id": 0, "code": 1}):
        await db.boards.update_one({"code": b["code"]}, {"$set": {"approved_levels": sorted(anchors.get(b["code"], set(LEVELS))), "hidden": False}})


async def swatches_for(board):
    words = [w.lower() for w in re.findall(r"[A-Za-z]{3,}", board.get("material_direction", ""))]
    rows = [r async for r in db.free_refs.find({"kind": "swatch"}, {"_id": 0, "code": 1, "name": 1, "area": 1, "asset_id": 1, "img": 1, "credit": 1, "licence": 1}).sort("code", 1)]
    hit = [r for r in rows if any(w in (r["name"] + " " + r.get("area", "")).lower() for w in words)]
    seed = sum(map(ord, board["code"]))
    rest = [r for r in rows if r not in hit]
    return (hit + rest[seed % max(1, len(rest)):] + rest)[:4]


ED_FIELDS = ("type", "subtitle", "level", "story", "materials", "furniture", "lighting", "feature_wall", "decor", "hero_room", "secondary_rooms")


def ed_image(i, all_images=False):
    o = {k: i.get(k) for k in ("slot", "kind", "caption", "label", "w", "h")}
    if i["status"] == "ready" and (i.get("approved") is True or all_images):
        o.update(status="ready", asset_id=i["asset_id"])
    elif i["status"] == "ready":
        o["status"] = "rejected" if i.get("approved") is False else "awaiting approval"
    else:
        o["status"] = "Pending generation" if i["status"] in ("failed", "pending") else "generating"
        if i["status"] == "failed":
            o["failed"] = True
    if all_images:
        o.update({k: i.get(k) for k in ("approved", "reviewed_by", "error", "attempts")})
    return o


def board_out(b, detail=False, all_images=False):
    o = {k: b.get(k) for k in ("code", "name", "collection", "material_direction", "approved_levels", "hidden")}
    o["roles"] = [{**r, "name": r.get("name") if b.get("type") == "editorial" and r.get("name") else nearest(r["hex"], NAMED)} for r in b["roles"]]
    o["tones"] = tones(b)
    o["rooms"] = b.get("rooms") or ROOMS_FOR.get(b["collection"], [])  # MB23 library boards carry their own room focus
    if b.get("type") == "editorial":
        o.update({k: b.get(k) for k in ED_FIELDS})
        o["images"] = [ed_image(i, all_images) for i in b.get("images", [])]
    return o


async def get_board(code, any_state=True):
    b = await db.boards.find_one({"code": code}, {"_id": 0})
    if not b:
        raise AppError(404, "Board not found")
    return b


@router.get("/moodboards", summary="Mood-board gallery: category (level) and colour-collection filters; hidden boards excluded")
async def gallery(level: Optional[str] = None, collection: Optional[str] = None, type: Optional[str] = None, user=staff):
    await ensure_boards()
    kind = {"type": "editorial"} if type == "editorial" else {"type": {"$ne": "editorial"}}
    q = {"hidden": {"$ne": True}, **kind, **MB_VISIBLE}
    if level:
        q["approved_levels"] = level
    if collection:
        q["collection"] = collection
    rows = [board_out(b) async for b in db.boards.find({**q, "roles": {"$type": "array"}}, {"_id": 0}).sort("code", 1)]  # REL3: a half-made board (no colour roles) never 500s the gallery
    vis = {"hidden": {"$ne": True}, "test_only": {"$ne": True}, **kind, **MB_VISIBLE}  # REL3: a hidden / test board's collection never shows as a chip
    return {"boards": rows, "total": len(rows), "collections": sorted(c for c in await db.boards.distinct("collection", vis) if c), "levels": list(LEVELS)}


@router.get("/moodboards/{code}", summary="One board: 5 colour roles with name + hex, material direction, swatches, products in these tones, suitable rooms")
async def board(code: str, user=staff):
    await ensure_boards()
    b = await get_board(code)
    t = tones(b)
    prods = [tag_item(i) async for i in db.items.find({"status": {"$ne": "draft"}, "category_retired": {"$ne": True}, "approved_themes": {"$in": b.get("approved_levels") or list(LEVELS)}}, ITEM_FIELDS).limit(600)]
    prods = [{k: i.get(k) for k in ("key", "title", "hero_asset", "family_name")} for i in prods if set(i["colours"]) & set(t)][:12]
    out = {**board_out(b, all_images=user["role"] in ("Owner", "Designer")), "swatches": await swatches_for(b), "products": prods}
    if b.get("type") == "editorial":
        out["mood_words"] = b.get("mood_words", [])
    return out


class BoardIn(BaseModel):
    name: str = Field(min_length=2, max_length=60)
    collection: str
    material_direction: str = ""
    roles: list = Field(description="5 × {role, hex}")
    approved_levels: list = Field(default_factory=list)


@router.post("/moodboards", summary="Designer adds a board")
async def add_board(b: BoardIn, user=Depends(designer)):
    if len(b.roles) != 5 or not all(re.fullmatch(r"#[0-9A-Fa-f]{6}", r.get("hex", "")) for r in b.roles):
        raise AppError(400, "A board needs 5 colours as #RRGGBB")
    n = max([int(x[1:]) for x in await db.boards.distinct("code", {"code": {"$regex": "^D\\d+$"}})] or [0]) + 1
    doc = {"id": uid(), "code": f"D{n:02d}", "name": b.name.strip(), "collection": b.collection, "material_direction": b.material_direction, "status": "approved",
           "roles": [{"role": r.get("role") or ["Base", "Secondary", "Joinery", "Textile", "Accent"][i], "hex": r["hex"].upper()} for i, r in enumerate(b.roles)],
           "approved_levels": [x for x in b.approved_levels if x in LEVELS], "hidden": False, "by": user["name"], "created_at": now_iso()}
    await db.boards.insert_one(dict(doc))
    return board_out(doc)


class BoardPatch(BaseModel):
    approved_levels: Optional[list] = None
    hidden: Optional[bool] = None


@router.patch("/moodboards/{code}", summary="Designer approves a board per category or hides it (kept on selections already using it)")
async def patch_board(code: str, b: BoardPatch, user=Depends(designer)):
    await get_board(code)
    upd = {k: v for k, v in b.model_dump(exclude_none=True).items()}
    if "approved_levels" in upd:
        upd["approved_levels"] = [x for x in upd["approved_levels"] if x in LEVELS]
    await db.boards.update_one({"code": code}, {"$set": upd})
    return board_out(await get_board(code))


# ---------- per-family room boards ----------
async def anchor_code(sel):
    ch = sel.get("chosen")
    st = ch and await db.indesign_styles.find_one({"id": ch["style_id"]}, {"_id": 0, "anchor": 1})
    return st and st.get("anchor")


async def rooms_view(c, public=False):
    sel = c["sel"]
    anc = await anchor_code(sel)
    codes = {x["code"] for x in sel["boards"].values()} | ({anc} if anc else set())
    bs = {b["code"]: board_out(b) async for b in db.boards.find({"code": {"$in": list(codes)}}, {"_id": 0})}
    rows = []
    for rid, r in c["rooms"].items():
        if r["scope"] != "in":
            continue
        a = sel["boards"].get(rid)
        flat = sel["boards"].get(FLAT)
        code = a["code"] if a else (flat["code"] if flat else anc)
        row = {"room_id": rid, "room": r["name"], "board": bs.get(code), "state": "Custom" if a else "Inherited", "inherits": None if a else ("flat" if flat else "style")}
        if not public:
            row["mood_words"] = sel["mood_words"].get(rid, "")
            row["history"] = [{**h, "ist": ist(h["at"])} for h in sel["board_hist"] if h["room_id"] == rid]
        rows.append(row)
    return {"anchor": anc, "flat_board": (sel["boards"].get(FLAT) or {}).get("code"), "rooms": rows}


@router.get("/families/{fid}/moodboards", summary="Family's boards per in-scope room (Inherited = style anchor, Custom = assigned), mood words, history, compare set, sample list")
async def family_boards(fid: str, unit_id: Optional[str] = None, user=Depends(front)):
    await ensure_boards()
    c = await context(fid, unit_id)
    sel = c["sel"]
    cmp = [board_out(b) async for b in db.boards.find({"code": {"$in": sel["board_compare"]}}, {"_id": 0})]
    return {**await rooms_view(c), "compare": cmp, "samples": sel["samples"], "version": sel["version"], "unit_id": c["u"]["id"], "chosen": sel["chosen"]}


def in_scope(c, rid):
    if (c["rooms"].get(rid) or {}).get("scope") != "in":
        raise AppError(400, "Choose an in-scope room")


async def assign(c, sel, user, rid, code, op_id):
    in_scope(c, rid)
    prev = sel["boards"].get(rid)
    sel["boards"][rid] = {"code": code, "at": now_iso(), "by": user["name"]}
    sel["board_hist"].append({"id": uid()[:8], "op_id": op_id, "room_id": rid, "room": c["rooms"][rid]["name"], "from": prev and prev["code"], "to": code, "actor": user["name"], "at": now_iso(), "prev": prev})


async def op_board_room(b, c, sel, user):
    bd = await get_board(b.value)
    if bd.get("hidden") and (sel["boards"].get(b.room_id) or {}).get("code") != b.value:
        raise AppError(400, "This board is hidden")
    await assign(c, sel, user, b.room_id, b.value, uid()[:8])
    return f"Mood board {bd['name']} → {c['rooms'][b.room_id]['name']}"


FLAT = "__flat__"


async def op_board_flat(b, c, sel, user):
    """Whole flat = flat-level board; in-scope rooms inherit it (REQ-423/424), earlier room customs are cleared (undoable)."""
    bd = await get_board(b.value)
    if bd.get("hidden"):
        raise AppError(400, "This board is hidden")
    rooms = [rid for rid, r in c["rooms"].items() if r["scope"] == "in"]
    if not rooms:
        raise AppError(400, "No rooms are in scope")
    op_id = uid()[:8]
    prev = sel["boards"].get(FLAT)
    sel["boards"][FLAT] = {"code": b.value, "at": now_iso(), "by": user["name"]}
    sel["board_hist"].append({"id": uid()[:8], "op_id": op_id, "room_id": FLAT, "room": "Whole flat", "from": prev and prev["code"], "to": b.value, "actor": user["name"], "at": now_iso(), "prev": prev})
    for rid in rooms:
        old = sel["boards"].pop(rid, None)
        if old:
            sel["board_hist"].append({"id": uid()[:8], "op_id": op_id, "room_id": rid, "room": c["rooms"][rid]["name"], "from": old["code"], "to": b.value, "actor": user["name"], "at": now_iso(), "prev": old, "inherit": True})
    return f"Mood board {bd['name']} → whole flat"


async def op_board_undo(b, c, sel, user):
    last = next((h for h in reversed(sel["board_hist"]) if not h.get("undo") and not h.get("undone")), None)
    if not last:
        raise AppError(400, "Nothing to undo")
    group = [h for h in sel["board_hist"] if h.get("op_id", h["id"]) == last.get("op_id", last["id"]) and not h.get("undo")]
    for h in reversed(group):
        if h["prev"]:
            sel["boards"][h["room_id"]] = h["prev"]
        else:
            sel["boards"].pop(h["room_id"], None)
        h["undone"] = True
        sel["board_hist"].append({"id": uid()[:8], "room_id": h["room_id"], "room": h["room"], "from": h["to"], "to": h["from"], "actor": user["name"], "at": now_iso(), "prev": None, "undo": True})
    return None


async def op_mood_words(b, c, sel, user):
    in_scope(c, b.room_id)
    sel["mood_words"][b.room_id] = (b.note or "").strip()[:200]


async def op_board_compare(b, c, sel, user):
    sel["board_compare"] = [x for x in sel["board_compare"] if x != b.value]
    if b.note == "on":
        if len(sel["board_compare"]) >= 3:
            raise AppError(400, "Compare up to 3 boards")
        sel["board_compare"].append(b.value)


async def op_sample_add(b, c, sel, user):
    s = await db.free_refs.find_one({"code": b.value, "kind": "swatch"}, {"_id": 0, "code": 1, "name": 1})
    if not s:
        raise AppError(404, "Swatch not found")
    if not any(x["code"] == s["code"] for x in sel["samples"]):
        sel["samples"].append({**s, "at": now_iso(), "by": user["name"]})
    return None


async def op_sample_remove(b, c, sel, user):
    sel["samples"] = [x for x in sel["samples"] if x["code"] != b.value]


async def op_remarks(b, c, sel, user):
    text = (b.note or "").replace("\r\n", "\n").strip("\n")
    if len(text.split("\n")) > 7:
        raise AppError(400, "Keep remarks to 7 lines")
    sel["remarks"] = text[:1400]


EXTRA_OPS.update({"board_room": op_board_room, "board_flat": op_board_flat, "board_undo": op_board_undo, "mood_words": op_mood_words,
                  "board_compare": op_board_compare, "sample_add": op_sample_add, "sample_remove": op_sample_remove, "remarks": op_remarks})
