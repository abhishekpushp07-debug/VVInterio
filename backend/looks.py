import asyncio
import copy
import logging
import time
from typing import Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from pymongo.errors import DuplicateKeyError, OperationFailure

import pricing
from core import AppError, current_user, db, now_iso, owner_only
from packages import eligible, new_package, open_draft, theme_label
from routes_calc import rate_book
from routes_studio import approver, editor
from designs import label_of
from sites import uid
from societies import area_map, society

router = APIRouter(prefix="/api", tags=["room styles & society looks"], dependencies=[Depends(current_user)])
PRICE_LABEL = "Indicative — GST extra — before site measurement"
PREPARING = "This look is being prepared"
WITH_YOU = "Designed with you"
AUTO = "Auto-prepare"
log = logging.getLogger("looks")
F = {"type": "fixed"}


def A(f=1):
    return {"type": "area", "factor": f}


def WL(f, h=None):
    return {"type": "wall", "factor": f, "height_ft": h}


def S(id_, name, fams, req=False, count=1, unit="piece", pps=1, rule=F, rate=None, kind="Supplied", components=None):
    return {"id": id_, "name": name, "families": fams, "required": req, "count": count, "unit": unit, "pieces_per_set": pps, "size_rule": rule,
            "rate_ref": rate, "kind": kind, "components": components or []}


CEIL = S("ceiling", "False ceiling", ["falseceiling"], rule=A(), rate="ceiling")
BED_Q = S("bed", "Bed (Queen)", ["bframe", "beds"], True, rate="wardrobe.room_items.bed_queen")
SIDES = S("side-tables", "Bedside tables", ["bedside"], unit="pair", rate="wardrobe.room_items.side_tables")
VANITY = [S("vanity", "Vanity", ["bathvanity"], True, rate="vanity"), S("mirror", "Mirror cabinet", ["bathmirror"], rate="wardrobe.accessories.mirror")]


def WARD(f, name="Wardrobe"):
    return S("wardrobe", name, ["wardrobes", "loftwardrobes"], True, rule=WL(f, 7), rate="wardrobe.shutter")


RECIPES = {
    "foyer": [S("shoe", "Shoe cabinet", ["shoe"], True, rule=WL(0.35, 3.5), rate="living.shoe"), S("bench", "Accent bench", ["benches"], kind="Optional")],
    "living": [S("sofa", "Sofa set", ["sofas"], True, unit="set", pps=2, rate="living.loose.sofa_3_2"), S("coffee", "Coffee table", ["coffee"], rate="living.loose.coffee_table"),
               S("tv", "TV & media wall", ["media"], True, rule=WL(0.6, 7), rate="tv_unit"), CEIL],
    "drawing": [S("console", "Console", ["consoles"], True), S("chairs", "Accent chairs", ["chair"], count=2),
                S("display", "Display cabinet", ["display"], rule=WL(0.4, 7), rate="living.crockery"), CEIL],
    "dining": [S("dining", "Dining set", ["dining"], True, unit="set", pps=7, rate="living.loose.dining_6"),
               S("crockery", "Crockery unit", ["crockery"], rule=WL(0.4, 7), rate="living.crockery"), CEIL],
    "kitchen": [S("kitchen", "Kitchen run", ["kitchenrun"], True, unit="set", rule=WL(1.6, 5), rate="kitchen.shutter", components=["Under-sink cabinet", "Hob cut-out panel", "Loft shutters"]),
                S("pantry", "Tall pantry", ["pantry"], kind="Optional", rate="kitchen.accessories.pantry")],
    "utility": [S("utility", "Utility cabinet", ["utilitycabinet"], True, rule=WL(0.5, 7), rate="wardrobe.shutter")],
    "master_bedroom": [S("bed", "Bed (King)", ["bframe", "beds"], True, rate="wardrobe.room_items.bed_king"), SIDES, WARD(1, "Full-wall wardrobe"),
                       S("dresser", "Dresser", ["dresser"], rate="wardrobe.room_items.dresser"), CEIL,
                       S("headboard", "Headboard panel", ["headboard"], rule=WL(0.6, 4), rate="living.panelling")],
    "bedroom": [BED_Q, SIDES, WARD(0.6), CEIL],
    "kids_bedroom": [S("bed", "Bed (Single)", ["bframe", "beds"], True, rate="wardrobe.room_items.bed_queen"), WARD(0.5),
                     S("desk", "Study desk", ["desk"], rate="wardrobe.room_items.study_table")],
    "parents_bedroom": [BED_Q, SIDES, WARD(0.6), CEIL],
    "guest_bedroom": [BED_Q, SIDES, WARD(0.5)],
    "study": [S("desk", "Study desk", ["desk"], True, rate="wardrobe.room_items.study_table"), S("chair", "Study chair", ["studychair"]),
              S("shelves", "Book & display unit", ["display"], rule=WL(0.5, 7), rate="living.crockery")],
    "puja": [S("mandir", "Mandir", ["mandir"], True, rate="living.puja.medium")],
    "master_washroom": VANITY, "common_washroom": VANITY, "powder_room": VANITY,
    "balcony": [S("balcony", "Balcony seating & deck", ["balcony"], True, unit="set", pps=3, rule=A(), rate="balcony")],
    "terrace": [S("seating", "Terrace seating & deck", ["balcony"], True, unit="set", pps=5, rule=A(0.6), rate="balcony"), S("bench", "Planter bench", ["benches"])],
    "walk_in_wardrobe": [WARD(2, "Walk-in wardrobe runs"), S("bench", "Dressing bench", ["benches"])],
    "servant_room": [S("bed", "Bed", ["beds"], True, rate="wardrobe.room_items.bed_queen"), S("wardrobe", "Wardrobe", ["wardrobes"], True, rule=WL(0.4, 7), rate="wardrobe.shutter")],
}


# ---------- sizing & pricing ----------
async def rates():
    rb, meta = await rate_book()
    return rb["data"], meta


def size_of(rule, size, count=1, unit="piece"):
    rule = rule or F
    L, W = (size or {}).get("L") or 10, (size or {}).get("W") or 10
    f = rule.get("factor", 1)
    if rule["type"] == "area":
        return {"rule": "per room area", "qty": pricing.q2(L * W * f), "unit": "sq ft", "basis": f"{L:g} × {W:g} ft room = {L * W:g} sq ft" + (f" × {f:g}" if f != 1 else "")}
    if rule["type"] == "wall":
        run, h = max(L, W) * f, rule.get("height_ft")
        return {"rule": "per wall length", "qty": pricing.q2(run * h if h else run), "unit": "sq ft" if h else "rft",
                "basis": f"longest wall {max(L, W):g} ft" + (f" × {f:g}" if f != 1 else "") + (f" × {h:g} ft high" if h else "")}
    return {"rule": "fixed", "qty": count, "unit": unit, "basis": f"{count} {unit}{'s' if count > 1 else ''}"}


def rule_of(s, area):
    rec = next((x for x in RECIPES.get(area, []) if x["id"] == s["id"]), None)
    return s.get("size_rule") or (rec or {}).get("size_rule"), s.get("rate_ref") or (rec or {}).get("rate_ref")


def priced_room(room, lroom):
    out = []
    area = lroom.get("area_type") or room.get("area_type")
    for s in room["slots"]:
        key = (s.get("included") or {}).get("item_key")
        rule, ref = rule_of(s, area)
        if not key or s.get("empty_extra") or not ref:
            continue
        z = size_of(rule, lroom.get("size"), s.get("count", 1), s.get("unit", "piece"))
        out.append({"room": lroom.get("display_name") or room["name"], "key": f"{room['room_id']}:{s['id']}", "name": s["name"], "qty": z["qty"], "unit": z["unit"],
                    "rate_ref": ref, "item_key": key})
    return out


def price_of(rb, rev, lrooms, city=None):
    priced = [p for room in rev["rooms"] if lrooms.get(room["room_id"], {}).get("in_scope_default", True) for p in priced_room(room, lrooms.get(room["room_id"], {}))]
    return pricing.look_price(rb, priced, rev["theme"], city)


def filled(rev, lrooms):
    scope = [r for r in rev["rooms"] if lrooms.get(r["room_id"], {}).get("in_scope_default", True)]
    return sum(1 for r in scope if any((s.get("included") or {}).get("item_key") for s in r["slots"])), len(scope)


def reasons_of(rev, lrooms):
    out = []
    for room in rev["rooms"]:
        lr = lrooms.get(room["room_id"], {})
        if not lr.get("in_scope_default", True) or room.get("designed_with_you"):
            continue
        name = lr.get("display_name") or room["name"]
        miss = [s["name"] for s in room["slots"] if s.get("required") and not (s.get("included") or {}).get("item_key")]
        if miss:
            out.append(f"{name} has no included default ({', '.join(miss)})")
        elif not any((s.get("included") or {}).get("item_key") for s in room["slots"]):
            out.append(f"{name} has no included default")
        if not room.get("scene_asset"):
            out.append(f"{name} has no scene image")
    return out


# ---------- InDesign styles & room recipes ----------
STYLES = {
    "minimal": [("M01", "Quiet linen, pale ash and rice-paper whites.", "Rooms that breathe — nothing extra, everything soft."),
                ("M03", "Honed travertine tones with oatmeal fabrics.", "Warm stone calm for families who like texture, not clutter."),
                ("M07", "Limestone greys, airy oak and open shelves.", "Light-filled and easy to keep — a clean everyday home."),
                ("M31", "Cloud-blue accents on chalk and birch.", "A cool, restful palette that keeps bedrooms serene."),
                ("M54", "Concrete-grey planes with warm timber edges.", "Urban minimal — honest materials, gentle lighting.")],
    "modern": [("M51", "Graphite lines, matte black and walnut.", "Crisp, confident rooms with one bold material in each."),
               ("M16", "Cinnamon oak with terracotta and cream.", "Warm modern for gatherings — rich wood, easy fabrics."),
               ("M35", "Blue-pottery glazes on ivory and teak.", "Crafted modern with a hand-made accent in every room."),
               ("M60", "Smoked walnut, bronze glass and taupe.", "Moody evenings and calm mornings — layered and modern."),
               ("M39", "Ink-and-ivory contrast with brushed steel.", "Graphic, tailored and timeless for busy city homes.")],
    "royal": [("M09", "Champagne veneers, soft gold and silk.", "Quiet luxury — light, polished and generous."),
              ("M48", "Sapphire velvets with polished brass and marble.", "A grand hall feel for entertaining in style."),
              ("M45", "Ruby accents on ivory marble and walnut.", "Rich, warm and festive — made for celebrations."),
              ("M57", "Bronze studio metals with smoked oak panels.", "Collected luxury with artful metal details."),
              ("M44", "Plum library panelling, leather and lamplight.", "Deep, cosy luxury for readers and hosts.")],
}


def palette_of(board):
    raw = (board or {}).get("roles") or []
    return [r.get("hex") for r in raw if isinstance(r, dict) and r.get("hex")][:5]


async def ensure_styles():
    for theme, rows in STYLES.items():
        for i, (code, story1, story2) in enumerate(rows, 1):
            b = await db.boards.find_one({"code": code}, {"_id": 0}) or {}
            await db.indesign_styles.update_one({"id": f"{theme}-{i}"}, {"$setOnInsert": {
                "id": f"{theme}-{i}", "theme": theme, "order": i, "name": b.get("name", code), "story": [story1, story2], "anchor": code,
                "palette": palette_of(b), "created_at": now_iso()}}, upsert=True)


async def styles_of(theme=None, live=False, original=False):
    """live=True → only Live designs (what families see, ID2 REQ-681); original=True → the 15 original styles (designs 01–05)."""
    q = {"theme": theme} if theme else {}
    if live:
        q["status"] = {"$ne": "Draft"}  # Live designs (an original style without a status yet still shows)
    if original:
        q["order"] = {"$lte": 5}
    return [s async for s in db.indesign_styles.find(q, {"_id": 0, "clip_text": 0, "scores": 0}).sort([("theme", 1), ("order", 1)])]


@router.get("/indesign-styles", summary="InDesign styles: 5 per category (Minimal, Modern, Luxe) with name, story, anchor mood board and palette")
async def indesign_styles():
    th = [t async for t in db.themes.find({}, {"_id": 0}).sort("order", 1)]
    st = await styles_of()
    eds = {b["code"]: {"code": b["code"], "name": b["name"], "level": b.get("level")} async for b in db.boards.find({"type": "editorial"}, {"_id": 0, "code": 1, "name": 1, "level": 1})}
    for s in st:
        s["editorial_board"] = eds.get(s.get("editorial"))
    return {"categories": [{"code": t["code"], "label": t["label"], "styles": [s for s in st if s["theme"] == t["code"]]} for t in th], "count": len(st)}


class StyleEdit(BaseModel):
    name: Optional[str] = None
    story: Optional[list] = None
    anchor: Optional[str] = None


@router.patch("/indesign-styles/{sid}", summary="Owner: rename a style, edit its 2-line story or change its anchor mood board (never a Garden-greens board)")
async def edit_style(sid: str, b: StyleEdit, user=Depends(owner_only("Only the owner can edit InDesign styles"))):
    upd = {k: v for k, v in b.model_dump().items() if v is not None}
    if "name" in upd and not upd["name"].strip():
        raise AppError(400, "Enter a style name", fields=["name"])
    if "story" in upd and (len(upd["story"]) != 2 or not all(str(x).strip() for x in upd["story"])):
        raise AppError(400, "Write the story in two lines", fields=["story"])
    if "anchor" in upd:
        bd = await db.boards.find_one({"code": upd["anchor"]}, {"_id": 0})
        if not bd:
            raise AppError(400, "Choose a mood board", fields=["anchor"])
        if "green" in (bd.get("collection") or "").lower():
            raise AppError(400, "Garden-greens boards cannot anchor an InDesign style", fields=["anchor"])
        upd["palette"] = palette_of(bd)
    r = await db.indesign_styles.update_one({"id": sid}, {"$set": upd})
    if not r.matched_count:
        raise AppError(404, "Style not found")
    return await db.indesign_styles.find_one({"id": sid}, {"_id": 0})


def style_status(st):
    if not st or not st.get("slots"):
        return "Missing", []
    miss = [s["name"] for s in st["slots"] if s.get("required") and not (s.get("included") or {}).get("item_key")]
    return ("Draft" if miss else "Ready"), miss


async def briefs(keys):
    return {i["key"]: i async for i in db.items.find({"key": {"$in": [k for k in keys if k]}}, {"_id": 0, "key": 1, "title": 1, "hero_asset": 1, "family_name": 1, "finish": 1})}


HERO_AREAS = ("living", "master_bedroom", "kitchen")


def hero_key(st):
    return (st["slots"][0].get("included") or {}).get("item_key") if st and st.get("slots") else None


async def duplicate_flags(recipes, styles):
    """Same-category styles sharing a Living / Master bedroom / Kitchen hero product while unused approved alternatives exist."""
    flags = []
    for area in HERO_AREAS:
        for theme in {s["theme"] for s in styles}:
            rs = [(s, recipes.get(f"{s['id']}:{area}")) for s in styles if s["theme"] == theme]
            used = {}
            for s, r in rs:
                if hero_key(r):
                    used.setdefault(hero_key(r), []).append(s["name"])
            dup = {k: v for k, v in used.items() if len(v) > 1}
            if dup:
                at = await db.area_types.find_one({"code": area}, {"_id": 0})
                ok, _ = await eligible(slot_q(rs[0][1]["slots"][0], at), theme)
                spare = [i["key"] for i in ok if i["key"] not in used]
                for k, names in dup.items():
                    flags.append({"theme": theme, "area_type": area, "item_key": k, "styles": names, "alternatives_exist": bool(spare),
                                  "message": f"{' and '.join(names)} share the same {at['name']} hero" + ("" if spare else " (no other approved design yet)")})
    return flags


@router.get("/room-recipes", summary="Room recipes: area type × 15 InDesign styles (300) with Ready / Draft / Missing and distinctness flags")
async def recipes_matrix():
    styles = await styles_of()
    areas = [a async for a in db.area_types.find({}, {"_id": 0}).sort("order", 1)]
    rec = {s["id"]: s async for s in db.room_styles.find({"style_id": {"$ne": None}}, {"_id": 0})}
    hero = await briefs({hero_key(s) for s in rec.values()})
    rows = []
    for a in areas:
        cells = []
        for s in styles:
            r = rec.get(f"{s['id']}:{a['code']}")
            status, miss = style_status(r)
            cells.append({"id": f"{s['id']}:{a['code']}", "style_id": s["id"], "theme": s["theme"], "status": status, "missing": miss, "slots": len((r or {}).get("slots", [])),
                          "version": (r or {}).get("version", 0), "hero_asset": (hero.get(hero_key(r)) or {}).get("hero_asset")})
        rows.append({"area_type": a["code"], "name": a["name"], "cells": cells})
    counts = {k: sum(c["status"] == k for r in rows for c in r["cells"]) for k in ("Ready", "Draft", "Missing")}
    flags = await duplicate_flags(rec, styles)
    return {"styles": styles, "rows": rows, "counts": counts, "distinctness": flags, "violations": sum(f["alternatives_exist"] for f in flags)}


async def get_style(rid):
    style_id, _, area = rid.partition(":")
    at = await db.area_types.find_one({"code": area}, {"_id": 0})
    sty = await db.indesign_styles.find_one({"id": style_id}, {"_id": 0})
    if not at or not sty:
        raise AppError(404, "Room recipe not found")
    st = await db.room_styles.find_one({"id": rid}, {"_id": 0}) or {"id": rid, "style_id": style_id, "theme": sty["theme"], "area_type": area, "version": 0, "slots": []}
    return st, at


@router.get("/room-recipes/{rid}", summary="Room recipe (e.g. modern-1:master_bedroom): slots with default design, count + unit, size rule, alternatives count")
async def style(rid: str):
    st, at = await get_style(rid)
    b = await briefs([(s.get("included") or {}).get("item_key") for s in st["slots"]])
    slots = []
    for s in st["slots"]:
        ok, _ = await eligible(slot_q(s, at), st["theme"])
        z = size_of(s.get("size_rule"), at["default_size"], s.get("count", 1), s.get("unit", "piece"))
        slots.append({**s, "included_item": b.get((s.get("included") or {}).get("item_key")), "alternatives": len(ok), "example_size": z})
    status, miss = style_status(st)
    sty = await db.indesign_styles.find_one({"id": st["style_id"]}, {"_id": 0})
    return {**st, "slots": slots, "area": at, "style": sty, "theme_label": await theme_label(st["theme"]), "status": status, "missing": miss}


def slot_q(s, at):
    return {"families": [f for f in s["families"] if f in at["families"]], "constraints": {}}


@router.get("/room-recipes/{rid}/options", summary="Designs offered for a recipe slot: approved for the category AND suited to the area type")
async def style_options(rid: str, families: str):
    st, at = await get_style(rid)
    fams = [f for f in families.split(",") if f]
    bad = [f for f in fams if f not in at["families"]]
    ok, _ = await eligible({"families": [f for f in fams if f in at["families"]], "constraints": {}}, st["theme"])
    return {"items": ok, "count": len(ok), "not_suited": bad, "suited_families": at["families"]}


class StyleSlotIn(BaseModel):
    id: Optional[str] = None
    name: str
    families: list
    required: bool = False
    included: Optional[dict] = None
    count: int = 1
    unit: str = "piece"
    pieces_per_set: int = 1
    size_rule: dict = Field(default_factory=lambda: dict(F))
    rate_ref: Optional[str] = None
    kind: str = "Supplied"
    components: list = Field(default_factory=list)


async def save_style(st, by):
    st["version"] = st.get("version", 0) + 1
    await db.room_styles.update_one({"id": st["id"]}, {"$set": {**st, "updated_by": by, "updated_at": now_iso()}}, upsert=True)


@router.post("/room-recipes/{rid}/slots", summary="Add or replace a recipe slot; default must be approved for the category and suited to the area; bumps the recipe version")
async def put_style_slot(rid: str, b: StyleSlotIn, user=Depends(editor)):
    st, at = await get_style(rid)
    s = b.model_dump()
    if not s["name"].strip() or not s["families"]:
        raise AppError(400, "Enter a slot name and at least one catalogue family", fields=["name"])
    bad = [f for f in s["families"] if f not in at["families"]]
    if bad:
        raise AppError(400, f"Not suited to {at['name']}: {', '.join(bad)}", fields=["families"])
    if s["unit"] not in ("piece", "pair", "set") or s["count"] < 1:
        raise AppError(400, "Choose a count of 1 or more and a unit: piece, pair or set", fields=["count"])
    if s["size_rule"].get("type") not in ("fixed", "area", "wall"):
        raise AppError(400, "Choose a size rule: fixed, per room area or per wall length", fields=["size_rule"])
    key = (s.get("included") or {}).get("item_key")
    if key:
        ok, _ = await eligible(slot_q(s, at), st["theme"])
        if key not in {i["key"] for i in ok}:
            raise AppError(400, "Choose a design approved for this category and suited to this area", fields=["included"])
    s["id"] = s["id"] or uid()[:6]
    st["slots"] = [s if x["id"] == s["id"] else x for x in st["slots"]] if any(x["id"] == s["id"] for x in st["slots"]) else st["slots"] + [s]
    await save_style(st, user["name"])
    return await style(rid)


@router.delete("/room-recipes/{rid}/slots/{slot_id}", summary="Remove a recipe slot (bumps the recipe version)")
async def del_style_slot(rid: str, slot_id: str, user=Depends(editor)):
    st, _ = await get_style(rid)
    st["slots"] = [x for x in st["slots"] if x["id"] != slot_id]
    await save_style(st, user["name"])
    return await style(rid)


# ---------- generating looks ----------
def gen_slot(s, size):
    return {"id": s["id"], "name": s["name"], "families": s["families"], "required": s.get("required", False), "included": copy.deepcopy(s.get("included")),
            "count": s.get("count", 1), "unit": s.get("unit", "piece"), "pieces_per_set": s.get("pieces_per_set", 1), "constraints": {}, "empty_extra": False,
            "components": s.get("components", []), "kind": s.get("kind", "Supplied"), "size_rule": s.get("size_rule"), "rate_ref": s.get("rate_ref"),
            "size": size_of(s.get("size_rule"), size, s.get("count", 1), s.get("unit", "piece")), "style_slot": s["id"], "overridden": False}


def dress(room, heroes):
    first = next(((s.get("included") or {}).get("item_key") for s in room["slots"] if (s.get("included") or {}).get("item_key")), None)
    hero = (heroes.get(first) or {}).get("hero_asset") if first else None
    room["scene_asset"] = room.get("scene_asset") or hero
    room["angles"] = room.get("angles") or ([{"asset_id": hero, "label": "Hero", "camera_match": True}] if hero else [])
    n = len(room["slots"])
    room["hotspots"] = [{"id": f"h{i + 1}", "x": round(0.18 + 0.64 * i / max(1, n - 1), 4) if n > 1 else 0.5, "y": 0.62, "label": s["name"], "slot_id": s["id"], "kind": s["kind"]}
                        for i, s in enumerate(room["slots"])]
    return room


def gen_room(lroom, st, label, area_name, heroes, old=None):
    new = [gen_slot(s, lroom.get("size")) for s in (st or {}).get("slots", [])]
    if old:
        kept = {s["style_slot"]: s for s in old["slots"] if s.get("overridden") and s.get("style_slot")}
        new = [kept.get(s["id"], s) for s in new] + [s for s in old["slots"] if not s.get("style_slot")]
    room = {"room_id": lroom["id"], "name": lroom["name"], "area_type": lroom.get("area_type"), "style": {"id": st["id"], "version": st["version"]} if st else None,
            "scene_asset": old.get("scene_asset") if old and old.get("scene_asset") and kept_scene(old, new) else None, "angles": [],
            "rationale": f"{label} · {area_name}", "hotspots": [], "slots": new}
    if not new:
        room["designed_with_you"] = True  # HOT1 REQ-768: no recipe (or an empty one) for this area type → designed in the meeting, never blocks the look
    return dress(room, heroes)


def kept_scene(old, new):
    return any(s.get("overridden") for s in new)


async def gen_context(sty):
    recipes = {s["area_type"]: s async for s in db.room_styles.find({"style_id": sty["id"]}, {"_id": 0})}
    heroes = await briefs({(s.get("included") or {}).get("item_key") for st in recipes.values() for s in st["slots"]})
    return recipes, heroes, f"{await theme_label(sty['theme'])} · {sty['name']}", await area_map()


async def ensure_draft(p, by):
    return await open_draft(p["id"], by)


async def generate_look(lay, lr, sty, by, ctx=None, new_revision=False):
    recipes, heroes, label, areas = ctx or await gen_context(sty)
    p = await db.packages.find_one({"layout_id": lay["id"], "theme": sty["theme"], "style_no": sty["order"]}, {"_id": 0})
    base = {"theme": sty["theme"], "style_id": sty["id"], "style": sty["name"]}
    if p and not new_revision:
        why = []
        if not p.get("active_rev"):
            d = await db.package_revs.find_one({"package_id": p["id"], "rev": p["draft_rev"]}, {"_id": 0})
            why = reasons_of(d, {x["id"]: x for x in lr["rooms"]}) if d else ["Being prepared by another instance"]  # two replicas booting together
        return {**base, "result": "skipped", "package_id": p["id"], "message": "A look already exists for this flat type and style", "incomplete": bool(why), "reasons": why}
    if p:
        r = await ensure_draft(p, by)
        old, result = {x["room_id"]: x for x in r["rooms"]}, "new draft revision"
    else:
        pid = await new_package(lay, lr, sty["theme"], by, sty["order"])
        r = await db.package_revs.find_one({"package_id": pid, "rev": 1}, {"_id": 0})
        old, result = {}, "created"
    rooms = [gen_room(x, recipes.get(x.get("area_type")), label, areas.get(x.get("area_type"), {}).get("name", x["name"]), heroes, old.get(x["id"]))
             for x in sorted(lr["rooms"], key=lambda x: x["tour_order"])]
    await db.package_revs.update_one({"id": r["id"], "status": "draft"}, {"$set": {"rooms": rooms, "generated_from": "room recipes", "style_id": sty["id"], "updated_at": now_iso()}})
    r["rooms"] = rooms
    why = reasons_of(r, {x["id"]: x for x in lr["rooms"]})
    return {**base, "result": result, "package_id": r["package_id"], "rev": r["rev"], "incomplete": bool(why), "reasons": why}


async def flat_type_of(fid):
    lay = await db.layouts.find_one({"$or": [{"id": fid}, {"key": fid}]}, {"_id": 0})
    if not lay:
        raise AppError(404, "Flat type not found")
    lr = await db.layout_revs.find_one({"layout_id": lay["id"], "rev": lay["current_rev"]}, {"_id": 0})
    return lay, lr


class GenIn(BaseModel):
    new_revision: bool = False


@router.post("/flat-types/{fid}/looks", summary="Create all 15 InDesign looks (5 styles × Minimal / Modern / Luxe) as drafts from room recipes, sized from room dimensions; existing looks skipped")
async def create_looks(fid: str, b: GenIn = GenIn(), user=Depends(editor)):
    t0 = time.perf_counter()
    lay, lr = await flat_type_of(fid)

    async def one(s):
        try:
            return await generate_look(lay, lr, s, user["name"], new_revision=b.new_revision)
        except (DuplicateKeyError, AppError):  # HOT1 background preparer created this look first → report it as skipped
            return await generate_look(lay, lr, s, user["name"])
    out = [await one(s) for s in await styles_of(live=True)]
    return {"flat_type": lay.get("code", lay["key"]), "looks": out, "created": sum(x["result"] == "created" for x in out),
            "skipped": sum(x["result"] == "skipped" for x in out), "seconds": round(time.perf_counter() - t0, 2)}


@router.post("/societies/{sid}/looks", summary="Create InDesign looks for every flat type of the project; reports created, skipped and incomplete")
async def create_society_looks(sid: str, user=Depends(editor)):
    t0 = time.perf_counter()
    await society(sid)
    sts = await styles_of(live=True)
    ctx = {s["id"]: await gen_context(s) for s in sts}
    res = []
    from mas1 import used_type_ids
    async for lay in db.layouts.find({"id": {"$in": list(await used_type_ids(sid))}, "variant_of": None}, {"_id": 0}).sort("key", 1):  # MAS1: incl. master types used here
        lr = await db.layout_revs.find_one({"layout_id": lay["id"], "rev": lay["current_rev"]}, {"_id": 0})
        for s in sts:
            res.append({"flat_type": lay.get("code", lay["key"]), **await generate_look(lay, lr, s, user["name"], ctx[s["id"]])})
    return {"created": sum(r["result"] == "created" for r in res), "skipped": sum(r["result"] == "skipped" for r in res),
            "incomplete": sum(bool(r.get("incomplete")) for r in res), "looks": [r for r in res if r["result"] != "skipped" or r.get("incomplete")],
            "seconds": round(time.perf_counter() - t0, 2)}


@router.get("/flat-types/{fid}/readiness", summary="InDesign readiness for one flat type: per style status, reasons, and same-category duplicate hero products")
async def ft_readiness(fid: str, theme: Optional[str] = None):
    lay, lr = await flat_type_of(fid)
    lrooms = {x["id"]: x for x in lr["rooms"]}
    out, heroes = [], {}
    for s in await styles_of(theme, live=True):
        p = await db.packages.find_one({"layout_id": lay["id"], "theme": s["theme"], "style_no": s["order"]}, {"_id": 0})
        r = await db.package_revs.find_one({"package_id": p["id"], "rev": p.get("draft_rev") or p.get("active_rev")}, {"_id": 0}) if p else None
        row = {"style_id": s["id"], "style": s["name"], "theme": s["theme"], "package_id": p and p["id"], "status": "Active" if p and p.get("active_rev") else "Draft" if p else "Missing",
               "reasons": reasons_of(r, lrooms) if r else ["No look yet"]}
        for room in (r or {}).get("rooms", []):
            a = lrooms.get(room["room_id"], {}).get("area_type")
            if a in HERO_AREAS and room["slots"]:
                k = (room["slots"][0].get("included") or {}).get("item_key")
                if k:
                    heroes.setdefault((s["theme"], a, k), set()).add(s["name"])
        out.append(row)
    dups = [{"theme": t, "area_type": a, "item_key": k, "styles": sorted(v)} for (t, a, k), v in heroes.items() if len(v) > 1]
    return {"flat_type": lay.get("code", lay["key"]), "styles": out, "duplicates": dups}


# ---------- recipe propagation ----------
def sig(s):
    return ((s.get("included") or {}).get("item_key"), s.get("count", 1), s.get("unit"), s.get("name"), s.get("required", False))


def differs(room, st):
    """Content compare (not version): the look's non-overridden recipe slots vs the recipe's current slots."""
    mine = {s["style_slot"]: sig(s) for s in room["slots"] if s.get("style_slot")}
    want = {s["id"]: sig(s) for s in st["slots"]}
    return any(k not in mine or (mine[k] != v and not next(x for x in room["slots"] if x.get("style_slot") == k).get("overridden")) for k, v in want.items()) or bool(set(mine) - set(want))
async def style_looks(st):
    """REL2: batched — one query each for packages, their revisions, layouts and sites (was one per package)."""
    out = []
    pkgs = [p async for p in db.packages.find({"style_id": st["style_id"]}, {"_id": 0, "id": 1, "layout_id": 1, "draft_rev": 1, "active_rev": 1})]
    want = [{"package_id": p["id"], "rev": p.get("draft_rev") or p.get("active_rev")} for p in pkgs]
    revs = {(r["package_id"], r["rev"]): r async for r in db.package_revs.find({"$or": want}, {"_id": 0, "package_id": 1, "rev": 1, "status": 1, "rooms": 1})} if want else {}
    lays = {x["id"]: x async for x in db.layouts.find({"id": {"$in": [p["layout_id"] for p in pkgs]}}, {"_id": 0, "id": 1, "key": 1, "code": 1, "site_id": 1})}
    sites = {x["id"]: x async for x in db.sites.find({"id": {"$in": list({x.get("site_id") for x in lays.values()})}}, {"_id": 0, "id": 1, "name": 1})}
    for p in pkgs:
        r = revs.get((p["id"], p.get("draft_rev") or p.get("active_rev")))
        rooms = [x for x in (r or {}).get("rooms", []) if (x.get("style") or {}).get("id") == st["id"]]
        if not rooms:
            continue
        lay = lays.get(p["layout_id"])
        if not lay:  # QA1: the flat type was deleted (trash) — its old looks are not "using" this recipe any more
            continue
        s = sites.get(lay.get("site_id"))
        out.append({"package_id": p["id"], "flat_type": lay.get("code", lay["key"]), "layout_key": lay["key"], "society": (s or {}).get("name"), "rev": r["rev"], "status": r["status"],
                    "rooms": [x["room_id"] for x in rooms], "update_available": any(differs(x, st) for x in rooms),
                    "overrides_kept": sum(1 for x in rooms for sl in x["slots"] if sl.get("overridden"))})
    return out


@router.get("/room-recipes/{rid}/looks", summary="Looks that use this room recipe; 'Update available' when the recipe changed since the look was built")
async def looks_using(rid: str):
    st, _ = await get_style(rid)
    ls = await style_looks(st)
    return {"recipe": rid, "version": st["version"], "looks": ls, "updates_available": sum(x["update_available"] for x in ls)}


class ApplyIn(BaseModel):
    package_ids: list


@router.post("/room-recipes/{rid}/apply", summary="Apply the recipe update to selected looks as new draft revisions (per-flat-type overrides kept; active revisions untouched)")
async def apply_style(rid: str, b: ApplyIn, user=Depends(editor)):
    st, at = await get_style(rid)
    if not b.package_ids:
        raise AppError(400, "Choose at least one look", fields=["package_ids"])
    heroes = await briefs({(s.get("included") or {}).get("item_key") for s in st["slots"]})
    sty = await db.indesign_styles.find_one({"id": st["style_id"]}, {"_id": 0})
    label, out = f"{await theme_label(st['theme'])} · {sty['name']}", []
    for pid in b.package_ids:
        p = await db.packages.find_one({"id": pid, "style_id": st["style_id"]}, {"_id": 0})
        if not p:
            raise AppError(404, "Look not found for this style")
        r = await ensure_draft(p, user["name"])
        lay = await db.layouts.find_one({"id": p["layout_id"]}, {"_id": 0})
        lr = await db.layout_revs.find_one({"layout_id": lay["id"], "rev": lay["current_rev"]}, {"_id": 0})
        lrooms = {x["id"]: x for x in lr["rooms"]}
        n = 0
        for i, room in enumerate(r["rooms"]):
            if (room.get("style") or {}).get("id") == st["id"] and room["room_id"] in lrooms:
                r["rooms"][i] = gen_room(lrooms[room["room_id"]], st, label, at["name"], heroes, room)
                n += 1
        await db.package_revs.update_one({"id": r["id"], "status": "draft"}, {"$set": {"rooms": r["rooms"], "updated_at": now_iso()}})
        out.append({"package_id": pid, "flat_type": lay.get("code", lay["key"]), "draft_rev": r["rev"], "rooms_updated": n})
    return {"applied": out}


# ---------- activation ----------
async def activate_rev(r, by):
    act = await db.package_revs.find_one({"package_id": r["package_id"], "status": "active", "id": {"$ne": r["id"]}}, {"_id": 0, "rooms": 1})
    if act and act["rooms"] == r["rooms"]:
        return "Nothing has changed since the active revision"
    if not (await db.package_revs.update_one({"id": r["id"], "status": "draft"}, {"$set": {"status": "active", "activated_by": by, "activated_at": now_iso()}})).modified_count:
        return "This revision was already activated"
    await db.package_revs.update_many({"package_id": r["package_id"], "status": "active", "id": {"$ne": r["id"]}}, {"$set": {"status": "superseded"}})
    await db.packages.update_one({"id": r["package_id"]}, {"$set": {"active_rev": r["rev"], "draft_rev": None}})
    return None


# ---------- HOT1: every flat type gets its looks automatically (add-only, idempotent, safe on 2 servers) ----------
async def prepare_flat_type(lay, by=AUTO, sts=None, ctx=None):
    """Create + activate the missing looks (Live design × flat type) only; existing packages are never touched."""
    lr = await db.layout_revs.find_one({"layout_id": lay["id"], "rev": lay.get("current_rev")}, {"_id": 0})
    out = {"created": 0, "activated": 0, "held": []}
    if not lr or not lr.get("rooms"):
        return out
    have = {(p["theme"], p["style_no"]) async for p in db.packages.find({"layout_id": lay["id"]}, {"_id": 0, "theme": 1, "style_no": 1})}
    ctx = {} if ctx is None else ctx
    for st in sts or await styles_of(live=True):
        if (st["theme"], st["order"]) in have:
            continue
        if st["id"] not in ctx:
            ctx[st["id"]] = await gen_context(st)
        try:
            res = await generate_look(lay, lr, st, by, ctx[st["id"]])
        except (DuplicateKeyError, AppError):  # the other server made it first
            continue
        if res["result"] != "created":
            continue
        out["created"] += 1
        if res["incomplete"]:
            out["held"].append({"style": st["name"], "reasons": res["reasons"]})
            continue
        r = await db.package_revs.find_one({"package_id": res["package_id"], "rev": res["rev"]}, {"_id": 0})
        if r and not await activate_rev(r, by):  # the flat type / rev may vanish mid-prepare
            out["activated"] += 1
    return out


async def missing_looks(layout_id, sts=None):
    have = {(p["theme"], p["style_no"]) async for p in db.packages.find({"layout_id": layout_id}, {"_id": 0, "theme": 1, "style_no": 1})}
    return any((s["theme"], s["order"]) not in have for s in sts or await styles_of(live=True))


async def ensure_ready(layout_id, by=AUTO):
    """Meeting open / family linked: prepare that flat type only, at once (cheap no-op when already prepared)."""
    if not layout_id:
        return None
    sts = await styles_of(live=True)
    if not await missing_looks(layout_id, sts):
        return None
    lay = await db.layouts.find_one({"id": layout_id}, {"_id": 0})
    return lay and await prepare_flat_type(lay, by, sts)


_tasks = set()
_busy = {}


async def ready_soon(layout_id):
    """SIM2: open the meeting at once; missing designs are prepared in the background and fill in."""
    if layout_id and not (_busy.get(layout_id) and not _busy[layout_id].done()) and await missing_looks(layout_id, await styles_of(live=True)):
        prepare_soon(layout_id)
    return bool(layout_id and _busy.get(layout_id) and not _busy[layout_id].done())


def prepare_soon(layout_id, by=AUTO):
    """Flat type created / new plan revision / variant: prepare in the background without slowing the screen."""
    async def go():
        try:
            await ensure_ready(layout_id, by)
        except Exception:
            log.exception("Auto-prepare looks failed for %s", layout_id)
        import fit as _fit
        _fit.build_soon(layout_id)  # rank "Made for your flat" once the designs are committed
        from mas1 import drop_orphans
        await drop_orphans(layout_id)
    import fit
    fit.build_soon(layout_id)  # FIT1 REQ-803: fitted options rebuild in the background too (free)
    t = asyncio.create_task(go())
    _tasks.add(t)
    t.add_done_callback(_tasks.discard)
    if layout_id:
        _busy[layout_id] = t
        t.add_done_callback(lambda _t: _busy.get(layout_id) is _t and _busy.pop(layout_id, None))


async def ensure_index():
    try:
        await db.packages.create_index([("layout_id", 1), ("theme", 1), ("style_no", 1)], unique=True, name="one_look_per_flat_type_style")
        return "unique index ok"
    except OperationFailure as e:  # existing duplicates: keep running (find-before-insert still guards)
        log.warning("packages unique index not created: %s", e)
        return f"unique index skipped ({str(e)[:80]})"


async def prepare_all(by=AUTO):
    t0 = time.perf_counter()
    note = await ensure_index()
    sts = await styles_of(live=True)
    ctx, made, act, held, n = {}, 0, 0, 0, 0
    async for lay in db.layouts.find({}, {"_id": 0}):
        if not await missing_looks(lay["id"], sts):
            continue
        n += 1
        try:
            r = await prepare_flat_type(lay, by, sts, ctx)
        except Exception:
            log.exception("Auto-prepare looks failed for %s", lay["id"])
            continue
        made, act, held = made + r["created"], act + r["activated"], held + len(r["held"])
    return f"{note}; {n} flat types prepared: {made} looks created, {act} activated, {held} held · {round(time.perf_counter() - t0, 1)}s"


@router.post("/societies/{sid}/looks/activate", summary="Publisher / Owner: bulk-activate ready draft looks; the rest are listed with reasons")
async def bulk_activate(sid: str, user=Depends(approver)):
    await society(sid)
    done, held = [], []
    from mas1 import used_type_ids
    async for lay in db.layouts.find({"id": {"$in": list(await used_type_ids(sid))}, "variant_of": None}, {"_id": 0}).sort("key", 1):  # MAS1: incl. master types used here
        lr = await db.layout_revs.find_one({"layout_id": lay["id"], "rev": lay["current_rev"]}, {"_id": 0})
        lrooms = {x["id"]: x for x in lr["rooms"]}
        async for p in db.packages.find({"layout_id": lay["id"], "draft_rev": {"$ne": None}}, {"_id": 0}):
            r = await db.package_revs.find_one({"package_id": p["id"], "rev": p["draft_rev"]}, {"_id": 0})
            sty = await db.indesign_styles.find_one({"id": p.get("style_id")}, {"_id": 0, "name": 1}) or {}
            row = {"flat_type": lay.get("code", lay["key"]), "theme": p["theme"], "style": sty.get("name"), "style_id": p.get("style_id"), "package_id": p["id"], "rev": r["rev"]}
            why = reasons_of(r, lrooms) or ([x] if (x := await activate_rev(r, user["name"])) else [])
            (held if why else done).append({**row, "reasons": why} if why else row)
    return {"activated": done, "not_ready": held, "message": f"{len(done)} looks activated; {len(held)} not ready"}


# ---------- matrix & flat view ----------
AREA_REF = {"living": "living", "drawing": "sofa", "master_bedroom": "bedroom", "bedroom": "bedroom", "kids_bedroom": "kids", "parents_bedroom": "bedroom", "guest_bedroom": "bedroom",
            "dining": "dining", "kitchen": "kitchen", "study": "study", "puja": "puja", "foyer": "foyer", "balcony": "balcony", "terrace": "balcony", "utility": "utility",
            "master_washroom": "bath", "common_washroom": "bath", "powder_room": "bath", "walk_in_wardrobe": "wardrobe", "servant_room": "bedroom"}


def money(t):
    return {"low": t["low"], "high": t["high"]}


def flat_rooms(lr, unit=None):
    ov = (unit or {}).get("area_overrides") or {}
    out = {}
    for x in lr["rooms"]:
        o = ov.get(x["id"])
        out[x["id"]] = {**x, "size": {**(x.get("size") or {}), "L": o["L"], "W": o["W"]}, "differs": True} if o else x
    return out


@router.get("/societies/{sid}/matrix", summary="Project InDesign matrix: one row per flat type; per category its 5 styles with readiness, rooms filled, cover and indicative price (GST extra)")
async def matrix(sid: str, block: Optional[str] = None):
    t0 = time.perf_counter()
    s = await society(sid)
    rb, meta = await rates()
    th = [t async for t in db.themes.find({}, {"_id": 0}).sort("order", 1)]
    sts = await styles_of(live=True)
    from designs import pic_map  # ID3.16: the matrix shows each design's hero picture, not product grids
    heroes = {d["id"]: d.get("hero") async for d in db.indesign_styles.find({"id": {"$in": [x["id"] for x in sts]}}, {"_id": 0, "id": 1, "hero": 1})}
    hp = await pic_map(list(heroes.values()))
    pic = {k: {f: hp[v].get(f) for f in ("id", "source", "asset_id", "display", "credit", "alt", "tone")} for k, v in heroes.items() if v in hp}
    towers = {t["id"]: t["code"] async for t in db.towers.find({"site_id": sid}, {"id": 1, "code": 1})}
    agg = {}
    async for c in db.units.aggregate([{"$match": {"site_id": sid, "layout_id": {"$ne": None}}}, {"$group": {"_id": {"l": "$layout_id", "t": "$tower_id"}, "n": {"$sum": 1}}}]):
        agg.setdefault(c["_id"]["l"], {})[towers.get(c["_id"].get("t"))] = c["n"]  # REL3: a flat without a tower no longer 500s the matrix
    from mas1 import used_type_ids
    lays = [x async for x in db.layouts.find({"id": {"$in": list(await used_type_ids(sid))}, "variant_of": None}, {"_id": 0}).sort("code", 1)]
    if block:
        lays = [x for x in lays if block.upper() in agg.get(x["id"], {})]
    ids = [x["id"] for x in lays]
    pk = {(p["layout_id"], p["theme"], p.get("style_no", 1)): p async for p in db.packages.find({"layout_id": {"$in": ids}}, {"_id": 0})}
    want = [(p["id"], p.get("active_rev") or p.get("draft_rev")) for p in pk.values()]
    revs = {}
    async for r in db.package_revs.find({"package_id": {"$in": [w[0] for w in want]}, "status": {"$in": ["active", "draft"]}}, {"_id": 0}):
        revs[(r["package_id"], r["rev"])] = r
    lrs = {r["layout_id"]: r async for r in db.layout_revs.find({"layout_id": {"$in": ids}}, {"_id": 0, "layout_id": 1, "rev": 1, "rooms": 1})
           if r["rev"] == next(x["current_rev"] for x in lays if x["id"] == r["layout_id"])}
    city = s.get("city", "").lower() or None
    rows = []
    for lay in lays:
        lrooms = {x["id"]: x for x in lrs[lay["id"]]["rooms"]}
        cats = []
        for t in th:
            cells = []
            for st in [x for x in sts if x["theme"] == t["code"]]:
                p = pk.get((lay["id"], t["code"], st["order"]))
                r = revs.get((p["id"], p.get("active_rev") or p.get("draft_rev"))) if p else None
                if not r:
                    cells.append({"style_id": st["id"], "style": st["name"], "readiness": "Missing", "package_id": None, "picture": pic.get(st["id"])})
                    continue
                f, n = filled(r, lrooms)
                hero = next((x.get("scene_asset") for x in r["rooms"] if lrooms.get(x["room_id"], {}).get("area_type") == "living" and x.get("scene_asset")), None) \
                    or next((x.get("scene_asset") for x in r["rooms"] if x.get("scene_asset")), None)
                cell = {"style_id": st["id"], "style": st["name"], "readiness": "Ready" if p.get("active_rev") else "Draft", "package_id": p["id"], "rev": r["rev"],
                        "rooms_filled": f, "rooms_in_scope": n, "cover_asset": hero, "palette": st.get("palette", []), "picture": pic.get(st["id"]), "label": label_of(st)}
                if p.get("active_rev"):
                    cell.update({"price": money(price_of(rb, r, lrooms, city)["total"]), "price_label": PRICE_LABEL})
                else:
                    cell["reasons"] = reasons_of(r, lrooms)
                cells.append(cell)
            cats.append({"theme": t["code"], "label": t["label"], "cells": cells})
        per = agg.get(lay["id"], {})
        rows.append({"flat_type_id": lay["id"], "key": lay["key"], "code": lay.get("code", lay["key"]), "name": lay["name"], "bhk": lay["bhk"], "carpet_sqft": lay.get("carpet_sqft"),
                     "flat_count": sum(per.values()), "blocks": sorted(k for k in per if k), "categories": cats})
    active = sum(c["readiness"] == "Ready" for r in rows for g in r["categories"] for c in g["cells"])
    return {"society": {"id": s["id"], "name": s["name"], "city": s.get("city")}, "categories": [{"code": t["code"], "label": t["label"]} for t in th], "rows": rows,
            "towers": sorted(towers.values()), "block": block, "coverage": {"active": active, "cells": len(rows) * len(sts)}, "rate_book_version": meta["current"],
            "price_label": PRICE_LABEL, "ms": round((time.perf_counter() - t0) * 1000)}


async def style_columns(lay, lr, s, theme, unit=None, area=None):
    rb, meta = await rates()
    ats = await area_map()
    lrooms = flat_rooms(lr, unit)
    order = [lrooms[x["id"]] for x in sorted(lr["rooms"], key=lambda x: x["tour_order"]) if not area or x.get("area_type") == area]
    label = await theme_label(theme)
    city = s.get("city", "").lower() or None
    cols = []
    for st in await styles_of(theme, live=True):
        p = await db.packages.find_one({"layout_id": lay["id"], "theme": theme, "style_no": st["order"]}, {"_id": 0})
        base = {"style_id": st["id"], "name": st["name"], "code": st.get("code"), "number": st.get("number"), "label": label_of(st), "story": st.get("story", []), "anchor": st.get("anchor"), "palette": st.get("palette", []), "editorial": st.get("editorial")}
        if not p or not p.get("active_rev"):
            cols.append({**base, "prepared": False, "message": PREPARING})
            continue
        r = await db.package_revs.find_one({"package_id": p["id"], "rev": p["active_rev"]}, {"_id": 0})
        by = {x["room_id"]: x for x in r["rooms"]}
        b = await briefs({(sl.get("included") or {}).get("item_key") for x in r["rooms"] for sl in x["slots"]})
        rec = {x["area_type"]: x async for x in db.room_styles.find({"style_id": st["id"]}, {"_id": 0, "area_type": 1, "cover_asset": 1})}
        rooms = []
        for lx in order:
            room = by.get(lx["id"])
            if not room:
                continue
            items = []
            for sl in room["slots"]:
                k = (sl.get("included") or {}).get("item_key")
                if k:
                    rule, _ = rule_of(sl, lx.get("area_type"))
                    items.append({"slot": sl["name"], "key": k, "title": (b.get(k) or {}).get("title"), "hero_asset": (b.get(k) or {}).get("hero_asset"),
                                  "size": size_of(rule, lx.get("size"), sl.get("count", 1), sl.get("unit", "piece"))})
            render = (rec.get(lx.get("area_type")) or {}).get("cover_asset")  # IND2 REQ-2133: render, else the board collage — never a fit reference picture
            cover = {"kind": "render", "asset_id": render} if render else {"kind": "board", "products": [i["hero_asset"] for i in items if i["hero_asset"]][:4], "palette": st.get("palette", [])}
            pr = pricing.look_price(rb, priced_room(room, lx), theme, city)
            rooms.append({"room_id": lx["id"], "cover": cover, "items": items, "price": money(pr["total"]) if pr["lines"] else None,
                          **({"designed_with_you": True, "note": WITH_YOU} if room.get("designed_with_you") else {})})
        scope = {x["id"] for x in order}
        total = pricing.look_price(rb, [q for room in r["rooms"] if room["room_id"] in scope and lrooms.get(room["room_id"], {}).get("in_scope_default", True)
                                        for q in priced_room(room, lrooms[room["room_id"]])], theme, city) if area else price_of(rb, r, lrooms, city)
        cols.append({**base, "prepared": True, "package_id": p["id"], "rev": r["rev"], "rooms": rooms, "price": money(total["total"])})
    return {"theme": theme, "theme_label": label, "rooms": [{"room_id": x["id"], "name": x.get("display_name") or x["name"], "area_type": x.get("area_type"),
                                                           "area_name": ats.get(x.get("area_type"), {}).get("name"), "size": x.get("size"), "differs": bool(x.get("differs"))} for x in order],
            "styles": cols, "price_label": PRICE_LABEL, "rate_book_version": meta["current"]}


@router.get("/societies/{sid}/flats/{label}", summary="Flat view: category tab (Minimal / Modern / Luxe) → its 5 InDesign styles side by side, room by room, with covers and prices")
async def flat_view(sid: str, label: str, theme: str = "minimal", area: Optional[str] = None):
    s = await society(sid)
    u = await db.units.find_one({"site_id": sid, "label": label.upper()}, {"_id": 0})
    if not u:
        raise AppError(404, "Flat not found in this project")
    t = await db.towers.find_one({"id": u["tower_id"]}, {"_id": 0, "code": 1, "name": 1})
    flat = {"id": u["id"], "label": u["label"], "number": u["number"], "tower": t, "floor": u.get("floor"), "status": u.get("status", "Available")}
    cats = [{"code": x["code"], "label": x["label"]} async for x in db.themes.find({}, {"_id": 0}).sort("order", 1)]
    if not u.get("layout_id"):
        return {"society": {"id": s["id"], "name": s["name"]}, "flat": flat, "categories": cats, "flat_type": None, "message": "This flat has no flat type yet"}
    lay = await db.layouts.find_one({"id": u["layout_id"]}, {"_id": 0})
    lr = await db.layout_revs.find_one({"layout_id": lay["id"], "rev": u.get("layout_rev") or lay["current_rev"]}, {"_id": 0})
    ft = {k: lay.get(k) for k in ("id", "key", "name", "bhk", "carpet_sqft", "super_sqft", "facing", "ceiling_ft")} | {"code": lay.get("code", lay["key"])}
    return {"society": {"id": s["id"], "name": s["name"], "city": s.get("city")}, "flat": flat, "flat_type": ft, "categories": cats, **await style_columns(lay, lr, s, theme, u, area)}


@router.get("/flat-types/{fid}/compare", summary="Compare one area across the 5 styles of a category for a flat type")
async def compare_area(fid: str, area: str, theme: str = "minimal"):
    lay, lr = await flat_type_of(fid)
    s = await db.sites.find_one({"id": lay.get("site_id")}, {"_id": 0}) or {}
    return {"flat_type": {"id": lay["id"], "code": lay.get("code", lay["key"]), "name": lay["name"]}, "area": area, **await style_columns(lay, lr, s, theme, None, area)}


@router.get("/packages/{pid}/indicative-price", summary="Indicative price of a look: every priced line (qty from room size × rate-book rate) through the calculator engine")
async def look_price(pid: str, rev: Optional[int] = None, unit: Optional[str] = None):
    p = await db.packages.find_one({"id": pid}, {"_id": 0})
    if not p:
        raise AppError(404, "Package not found")
    r = await db.package_revs.find_one({"package_id": pid, "rev": rev or p.get("active_rev") or p.get("draft_rev")}, {"_id": 0})
    lay = await db.layouts.find_one({"id": p["layout_id"]}, {"_id": 0})
    lr = await db.layout_revs.find_one({"layout_id": lay["id"], "rev": lay["current_rev"]}, {"_id": 0})
    s = await db.sites.find_one({"id": lay.get("site_id")}, {"_id": 0}) or {}
    u = await db.units.find_one({"id": unit}, {"_id": 0}) if unit else None
    rb, meta = await rates()
    pr = price_of(rb, r, flat_rooms(lr, u), s.get("city", "").lower() or None)
    return {**pr, "rev": r["rev"], "theme": p["theme"], "style_id": p.get("style_id"), "rate_book_version": meta["current"], "price_label": PRICE_LABEL,
            "formula": "Σ(qty × rate) → city factor → round to nearest ₹1,000 (no contingency, GST extra)"}
