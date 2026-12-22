import asyncio
import copy
import hashlib
import json
import time
import uuid
from typing import Optional

from fastapi import APIRouter, Depends
from pymongo.errors import DuplicateKeyError
from pydantic import BaseModel, Field

from core import AppError, current_user, db, ist_label, now_iso
from routes_studio import approver, editor
from sites import find_unit, get_rev, unit_out

router = APIRouter(prefix="/api", tags=["theme packages & projects"], dependencies=[Depends(current_user)])
PROJECT_EDITORS = ("Owner", "Consultant", "Designer")


async def project_editor(user=Depends(current_user)):
    if user["role"] not in PROJECT_EDITORS:
        raise AppError(403, "Only the owner, a consultant or a designer can change projects")
    return user
UNITS = {"piece": 1, "pair": 2, "set": 1}
LOCKED = "Active package revisions cannot be edited — create a new draft revision"


def uid():
    return uuid.uuid4().hex[:12]


async def theme_label(code):
    t = await db.themes.find_one({"code": code}, {"label": 1})
    return t["label"] if t else code.title()


# ---------- eligibility ----------
async def specs(keys):
    return {s["key"]: s async for s in db.design_specs.find({"key": {"$in": list(keys)}}, {"_id": 0})}


def compatible(slot, spec):
    c = slot.get("constraints") or {}
    why = []
    if c.get("width_mm"):
        w = (spec or {}).get("width_mm")
        if not w or w > c["width_mm"] or w < c["width_mm"] - c.get("tolerance_mm", 300):
            why.append("width")
    if c.get("hand") and (spec or {}).get("hand", "either") not in (c["hand"], "either"):
        why.append("hand")
    if c.get("materials") and (spec or {}).get("material") not in c["materials"]:
        why.append("material")
    return why


async def eligible(slot, theme):
    q = {"family": {"$in": slot["families"]}, "approved_themes": theme, "status": {"$ne": "draft"}, "category_retired": {"$ne": True}}
    items = [i async for i in db.items.find(q, {"_id": 0, "key": 1, "title": 1, "hero_asset": 1, "finish": 1, "family_name": 1, "variants": 1}).sort("key", 1)]
    sp = await specs(i["key"] for i in items)
    ok, rejected = [], {"width": 0, "hand": 0, "material": 0}
    for i in items:
        why = compatible(slot, sp.get(i["key"]))
        for w in why:
            rejected[w] += 1
        if not why:
            ok.append({**i, "spec": sp.get(i["key"])})
    return ok, rejected


async def item_brief(key):
    if not key:
        return None
    i = await db.items.find_one({"key": key}, {"_id": 0, "key": 1, "title": 1, "hero_asset": 1, "finish": 1, "family_name": 1, "approved_themes": 1, "variants": 1})
    if i:
        i["spec"] = (await specs([key])).get(key)
    return i


# ---------- packages ----------
async def get_prev(rid):
    r = await db.package_revs.find_one({"id": rid}, {"_id": 0})
    if not r:
        raise AppError(404, "Package revision not found")
    return r


def draft_only(r):
    if r["status"] != "draft":
        raise AppError(409, LOCKED)


async def enrich(r):
    r = copy.deepcopy(r)
    for room in r["rooms"]:
        for s in room["slots"]:
            s["included_item"] = await item_brief((s.get("included") or {}).get("item_key"))
            ok, _ = await eligible(s, r["theme"])
            s["eligible_count"] = len(ok)
            s["count_label"] = count_label(s)
    r["theme_label"] = await theme_label(r["theme"])
    return r


def count_label(s):
    n, u = s.get("count", 1), s.get("unit", "piece")
    pieces = n * UNITS.get(u, 1) * (s.get("pieces_per_set", 1) if u == "set" else 1)
    if u == "pair":
        return f"{n} pair{'s' if n > 1 else ''} ({pieces} pieces)"
    if u == "set":
        return f"{n} set{'s' if n > 1 else ''} ({pieces} piece{'s' if pieces != 1 else ''})"
    return f"{n} piece{'s' if n > 1 else ''}"


def pieces(s):
    n, u = s.get("count", 1), s.get("unit", "piece")
    return n * UNITS.get(u, 1) * (s.get("pieces_per_set", 1) if u == "set" else 1)


@router.get("/packages", summary="Packages / looks (one per flat type × category × InDesign style); style 1 first")
async def packages(layout: Optional[str] = None, theme: Optional[str] = None, style_no: Optional[int] = None):
    q = {**({"style_no": style_no} if style_no else {})}
    if layout:
        lay = await db.layouts.find_one({"key": layout}, {"id": 1})
        q["layout_id"] = lay["id"] if lay else "-"
    if theme:
        q["theme"] = theme
    return {"packages": [p async for p in db.packages.find(q, {"_id": 0}).sort([("style_no", 1), ("created_at", 1)])]}


class PackageIn(BaseModel):
    layout_key: str
    theme: str


async def new_package(lay, r, theme, user_name, style_no=1):
    if await db.packages.find_one({"layout_id": lay["id"], "theme": theme, "style_no": style_no}, {"_id": 1}):
        raise AppError(409, "A package already exists for this layout and theme" if style_no == 1 else "A look already exists for this flat type and style")
    st = await db.indesign_styles.find_one({"theme": theme, "order": style_no}, {"_id": 0, "id": 1})
    pid = uid()
    await db.packages.insert_one({"id": pid, "layout_id": lay["id"], "layout_key": lay["key"], "theme": theme, "style_no": style_no, "style_id": st and st["id"],
                                  "active_rev": None, "draft_rev": 1, "created_at": now_iso()})
    rooms = [{"room_id": x["id"], "name": x["name"], "scene_asset": None, "angles": [], "rationale": "", "hotspots": [], "slots": []} for x in sorted(r["rooms"], key=lambda x: x["tour_order"])]
    await db.package_revs.insert_one({"id": uid(), "package_id": pid, "layout_id": lay["id"], "theme": theme, "rev": 1, "status": "draft",
                                      "applies_to_layout_revs": [r["rev"]], "rooms": rooms, "created_by": user_name, "created_at": now_iso()})
    return pid


@router.post("/packages", summary="Create the package for a layout × theme (refused if one exists)")
async def create_package(b: PackageIn, user=Depends(editor)):
    if not await db.themes.find_one({"code": b.theme}, {"_id": 1}):
        raise AppError(400, "Choose a theme", fields=["theme"])
    lay, r = await get_rev(b.layout_key)
    return await package(await new_package(lay, r, b.theme, user["name"]))


@router.get("/packages/{pid}", summary="Package with revisions and the working revision (draft, else active) enriched")
async def package(pid: str, rev: Optional[int] = None):
    p = await db.packages.find_one({"id": pid}, {"_id": 0})
    if not p:
        raise AppError(404, "Package not found")
    revs = [{"id": x["id"], "rev": x["rev"], "status": x["status"], "activated_by": x.get("activated_by"), "created_label": ist_label(x["created_at"])}
            async for x in db.package_revs.find({"package_id": pid}, {"_id": 0, "rooms": 0}).sort("rev", 1)]
    n = rev or p.get("draft_rev") or p.get("active_rev")
    r = await db.package_revs.find_one({"package_id": pid, "rev": n}, {"_id": 0})
    return {**p, "theme_label": await theme_label(p["theme"]), "revisions": revs, "revision": await enrich(r)}


@router.post("/packages/{pid}/revisions", summary="Start a new draft revision from the active one")
async def new_draft(pid: str, user=Depends(editor)):
    if not await db.packages.find_one({"id": pid}, {"_id": 1}):
        raise AppError(404, "Package not found")
    await open_draft(pid, user["name"])
    return await package(pid)


async def open_draft(pid, by):
    """Atomic: claim packages.draft_rev with a conditional update, then insert; losers wait for / reuse the winner's draft."""
    for _ in range(40):
        p = await db.packages.find_one({"id": pid}, {"_id": 0})
        if p.get("draft_rev"):
            d = await db.package_revs.find_one({"package_id": pid, "rev": p["draft_rev"]}, {"_id": 0})
            if d and d["status"] == "draft":
                return d
            if not d:
                await asyncio.sleep(0.05)
                continue
        a = await db.package_revs.find_one({"package_id": pid, "rev": p["active_rev"]}, {"_id": 0})
        n = (await db.package_revs.find_one({"package_id": pid}, {"rev": 1}, sort=[("rev", -1)]))["rev"] + 1
        if (await db.packages.update_one({"id": pid, "draft_rev": p.get("draft_rev")}, {"$set": {"draft_rev": n}})).modified_count:
            d = {**a, "id": uid(), "rev": n, "status": "draft", "created_by": by, "created_at": now_iso(), "activated_by": None, "activated_at": None, "based_on": a["rev"]}
            try:
                await db.package_revs.insert_one(dict(d))
                return d
            except DuplicateKeyError:
                pass
        await asyncio.sleep(0.05)
    raise AppError(409, "Another change is opening a draft for this look — try again")


class RoomPatch(BaseModel):
    scene_asset: Optional[str] = None
    rationale: Optional[str] = None
    angles: Optional[list] = None
    hotspots: Optional[list] = None


def room_of(r, room_id):
    room = next((x for x in r["rooms"] if x["room_id"] == room_id), None)
    if not room:
        raise AppError(404, "Room not found in this package")
    return room


async def save(r):
    if not (await db.package_revs.update_one({"id": r["id"], "status": "draft"}, {"$set": {"rooms": r["rooms"], "updated_at": now_iso()}})).matched_count:
        raise AppError(409, "Active revisions are immutable — open a new draft revision")


@router.patch("/package-revs/{rid}/rooms/{room_id}", summary="Room canvas: scene image, comparison angles, hotspots (each needs a text label), rationale")
async def patch_room(rid: str, room_id: str, b: RoomPatch, user=Depends(editor)):
    r = await get_prev(rid)
    draft_only(r)
    room = room_of(r, room_id)
    if b.hotspots is not None:
        for h in b.hotspots:
            if not str(h.get("label", "")).strip():
                raise AppError(400, "Every hotspot needs a text label", fields=["hotspots"])
            if h.get("kind") not in ("Supplied", "Optional", "Decorative"):
                raise AppError(400, "Mark each hotspot Supplied, Optional or Decorative", fields=["hotspots"])
            h.setdefault("id", uid()[:6])
            h["x"], h["y"] = round(float(h["x"]), 4), round(float(h["y"]), 4)
    for k, v in b.model_dump().items():
        if v is not None:
            room[k] = v
    await save(r)
    return (await enrich(r))["rooms"][r["rooms"].index(room)]


class SlotIn(BaseModel):
    id: Optional[str] = None
    name: str
    families: list
    required: bool = False
    included: Optional[dict] = None
    count: int = 1
    unit: str = "piece"
    pieces_per_set: int = 1
    constraints: dict = Field(default_factory=dict)
    empty_extra: bool = False
    components: list = Field(default_factory=list)
    kind: str = "Supplied"


async def check_slot(s, theme):
    if s["unit"] not in UNITS or s["count"] < 1:
        raise AppError(400, "Choose a count of 1 or more and a unit: piece, pair or set", fields=["count"])
    if s["kind"] not in ("Supplied", "Optional"):
        raise AppError(400, "Slots are Supplied or Optional — Decorative props belong on hotspots", fields=["kind"])
    key = (s.get("included") or {}).get("item_key")
    if key:
        ok, _ = await eligible(s, theme)
        if key not in {i["key"] for i in ok}:
            raise AppError(400, "That design is not approved for this theme or does not fit the slot", fields=["included"])
    if s["empty_extra"]:
        s["included"] = None


@router.post("/package-revs/{rid}/rooms/{room_id}/slots", summary="Add or replace a room slot (category, included default, count + unit, compatibility, components)")
async def put_slot(rid: str, room_id: str, b: SlotIn, user=Depends(editor)):
    r = await get_prev(rid)
    draft_only(r)
    room = room_of(r, room_id)
    s = b.model_dump()
    s["id"] = s["id"] or uid()[:6]
    await check_slot(s, r["theme"])
    old = next((x for x in room["slots"] if x["id"] == s["id"]), None)
    if old and old.get("style_slot"):
        s.update({k: old[k] for k in ("style_slot", "size_rule", "rate_ref", "size") if k in old})
        s["overridden"] = True
    room["slots"] = [x for x in room["slots"] if x["id"] != s["id"]] + [s]
    await save(r)
    return next(x for x in (await enrich(r))["rooms"][r["rooms"].index(room)]["slots"] if x["id"] == s["id"])


@router.delete("/package-revs/{rid}/rooms/{room_id}/slots/{slot_id}", summary="Remove a slot from a draft")
async def del_slot(rid: str, room_id: str, slot_id: str, user=Depends(editor)):
    r = await get_prev(rid)
    draft_only(r)
    room = room_of(r, room_id)
    room["slots"] = [x for x in room["slots"] if x["id"] != slot_id]
    await save(r)
    return {"deleted": slot_id}


@router.get("/package-revs/{rid}/rooms/{room_id}/slots/{slot_id}/eligible", summary="Compatible replacements (theme-approved, width / hand / material) with counts")
async def slot_eligible(rid: str, room_id: str, slot_id: str):
    r = await get_prev(rid)
    s = next((x for x in room_of(r, room_id)["slots"] if x["id"] == slot_id), None)
    if not s:
        raise AppError(404, "Slot not found")
    ok, rej = await eligible(s, r["theme"])
    return {"slot": s, "eligible_count": len(ok), "excluded": rej, "items": ok}


def readiness_of(r, lay_rooms):
    out = []
    for room in r["rooms"]:
        miss = []
        if not room.get("scene_asset"):
            miss.append("Add a scene image")
        for s in room["slots"]:
            if s.get("required") and not (s.get("included") or {}).get("item_key"):
                miss.append(f"Required slot '{s['name']}' has no default")
        for h in room.get("hotspots", []):
            if not h.get("label"):
                miss.append("A hotspot has no text label")
        if not room["slots"]:
            miss.append("Add at least one slot")
        out.append({"room_id": room["room_id"], "name": lay_rooms.get(room["room_id"], room["name"]), "missing": miss, "ready": not miss})
    return out


@router.get("/layouts/{key}/readiness", summary="Readiness per room for all three themes")
async def readiness(key: str):
    lay, lr = await get_rev(key)
    names = {x["id"]: x["display_name"] for x in lr["rooms"]}
    out = []
    async for t in db.themes.find({}, {"_id": 0}).sort("order", 1):
        p = await db.packages.find_one({"layout_id": lay["id"], "theme": t["code"], "style_no": 1}, {"_id": 0})
        if not p:
            out.append({"theme": t["code"], "label": t["label"], "package_id": None, "rooms": [], "summary": "No package yet"})
            continue
        r = await db.package_revs.find_one({"package_id": p["id"], "rev": p.get("draft_rev") or p["active_rev"]}, {"_id": 0})
        rooms = readiness_of(r, names)
        out.append({"theme": t["code"], "label": t["label"], "package_id": p["id"], "rev": r["rev"], "rooms": rooms,
                    "summary": "Ready" if all(x["ready"] for x in rooms) else f"{sum(not x['ready'] for x in rooms)} rooms need work"})
    return {"layout": lay["key"], "themes": out}


@router.post("/package-revs/{rid}/activate", summary="Publisher / Owner: activate a draft (immutable; blocked while required slots lack defaults)")
async def activate(rid: str, user=Depends(approver)):
    r = await get_prev(rid)
    if r["status"] != "draft":
        raise AppError(409, "This revision was already activated")
    act_rev = await db.package_revs.find_one({"package_id": r["package_id"], "status": "active", "id": {"$ne": rid}}, {"_id": 0, "rooms": 1})
    if act_rev and act_rev["rooms"] == r["rooms"]:
        raise AppError(400, "Nothing has changed since the active revision — edit the draft before activating")
    blocked = [f"{room['name']}: {s['name']}" for room in r["rooms"] for s in room["slots"] if s.get("required") and not (s.get("included") or {}).get("item_key")]
    if blocked:
        raise AppError(400, "Release blocked — required slots have no default: " + "; ".join(blocked), fields=blocked)
    if not (await db.package_revs.update_one({"id": rid, "status": "draft"}, {"$set": {"status": "active", "activated_by": user["name"], "activated_at": now_iso()}})).modified_count:
        raise AppError(409, "This revision was already activated")
    await db.package_revs.update_many({"package_id": r["package_id"], "status": "active", "id": {"$ne": rid}}, {"$set": {"status": "superseded"}})
    await db.packages.update_one({"id": r["package_id"]}, {"$set": {"active_rev": r["rev"], "draft_rev": None}})
    return await package(r["package_id"], r["rev"])


@router.get("/packages/{pid}/compare", summary="Compare two revisions: changed defaults and media highlighted")
async def compare(pid: str, a: int, b: int):
    ra = await db.package_revs.find_one({"package_id": pid, "rev": a}, {"_id": 0})
    rb = await db.package_revs.find_one({"package_id": pid, "rev": b}, {"_id": 0})
    if not ra or not rb:
        raise AppError(404, "Package revision not found")
    changes = []
    for room_b in rb["rooms"]:
        room_a = next((x for x in ra["rooms"] if x["room_id"] == room_b["room_id"]), {"slots": [], "scene_asset": None})
        if room_a.get("scene_asset") != room_b.get("scene_asset"):
            changes.append({"room_id": room_b["room_id"], "type": "media", "what": "Scene image", "before": room_a.get("scene_asset"), "after": room_b.get("scene_asset")})
        sa = {s["id"]: s for s in room_a["slots"]}
        for s in room_b["slots"]:
            old = sa.pop(s["id"], None)
            ka, kb = ((old or {}).get("included") or {}).get("item_key"), (s.get("included") or {}).get("item_key")
            if not old:
                changes.append({"room_id": room_b["room_id"], "slot_id": s["id"], "type": "slot_added", "what": s["name"], "before": None, "after": kb})
            elif ka != kb:
                changes.append({"room_id": room_b["room_id"], "slot_id": s["id"], "type": "default", "what": s["name"], "before": ka, "after": kb,
                                "before_item": await item_brief(ka), "after_item": await item_brief(kb)})
        for s in sa.values():
            changes.append({"room_id": room_b["room_id"], "slot_id": s["id"], "type": "slot_removed", "what": s["name"], "before": (s.get("included") or {}).get("item_key"), "after": None})
    return {"a": a, "b": b, "changes": changes}


class CopyIn(BaseModel):
    theme: str
    confirm: bool = False


@router.post("/package-revs/{rid}/copy-to", summary="Copy room structure to another theme's draft; options not approved for that theme are not copied")
async def copy_to(rid: str, b: CopyIn, user=Depends(editor)):
    src = await get_prev(rid)
    if b.theme == src["theme"]:
        raise AppError(400, "Choose a different theme", fields=["theme"])
    if not b.confirm:
        dropped, empty_required, n = [], [], 0
        for room in src["rooms"]:
            for s in room["slots"]:
                n += 1
                key = (s.get("included") or {}).get("item_key")
                if key and key not in {i["key"] for i in (await eligible(s, b.theme))[0]}:
                    dropped.append(f"{room['name']}: {s['name']} ({key})")
                    if s.get("required"):
                        empty_required.append(f"{room['name']}: {s['name']}")
        return {"preview": True, "slots_to_copy": n, "options_not_copied": dropped, "required_left_empty": empty_required,
                "message": f"This replaces every slot in the {b.theme} draft — confirm to copy"}
    p = await db.packages.find_one({"layout_id": src["layout_id"], "theme": b.theme, "style_no": 1}, {"_id": 0})
    if not p:
        lay = await db.layouts.find_one({"id": src["layout_id"]}, {"_id": 0})
        _, lr = await get_rev(lay["key"])
        await new_package(lay, lr, b.theme, user["name"])
        p = await db.packages.find_one({"layout_id": src["layout_id"], "theme": b.theme, "style_no": 1}, {"_id": 0})
    if not p.get("draft_rev"):
        await new_draft(p["id"], user)
        p = await db.packages.find_one({"id": p["id"]}, {"_id": 0})
    tgt = await db.package_revs.find_one({"package_id": p["id"], "rev": p["draft_rev"], "status": "draft"}, {"_id": 0})
    if not tgt:
        raise AppError(409, "The target look has no open draft — open a new draft revision first")
    dropped, copied = [], 0
    for room in src["rooms"]:
        troom = next((x for x in tgt["rooms"] if x["room_id"] == room["room_id"]), None)
        if not troom:
            continue
        slots = []
        for s in room["slots"]:
            s = copy.deepcopy(s)
            key = (s.get("included") or {}).get("item_key")
            if key:
                ok, _ = await eligible(s, b.theme)
                if key not in {i["key"] for i in ok}:
                    dropped.append(f"{room['name']}: {s['name']} ({key})")
                    s["included"] = None
            slots.append(s)
            copied += 1
        troom["slots"] = slots
    await save(tgt)
    return {"package_id": p["id"], "rev": tgt["rev"], "slots_copied": copied, "options_not_copied": dropped}


# ---------- resolution ----------
async def resolve(lr, prev, theme, scope=None, overrides=None):
    t0 = time.perf_counter()
    label = await theme_label(theme)
    applies = lr["rev"] in prev.get("applies_to_layout_revs", [lr["rev"]])
    keys = {(s.get("included") or {}).get("item_key") for room in prev["rooms"] for s in room["slots"]}
    keys |= {o.get("item_key") for o in (overrides or {}).values()}
    briefs = {k: await item_brief(k) for k in keys if k}
    names = {x["id"]: x for x in lr["rooms"]}
    rooms = []
    for room in prev["rooms"]:
        lroom = names.get(room["room_id"], {})
        in_scope = (scope or {}).get(room["room_id"], lroom.get("in_scope_default", True))
        lines = []
        for s in room["slots"]:
            key = f"{room['room_id']}:{s['id']}"
            inc = (s.get("included") or {}).get("item_key") if applies else None
            o = (overrides or {}).get(key)
            base = {"key": key, "slot_id": s["id"], "slot": s["name"], "kind": s.get("kind", "Supplied"), "count_label": count_label(s), "unit": s.get("unit", "piece")}
            if not in_scope:
                lines.append({**base, "status": "Out of scope", "item": None, "supplied_pieces": 0})
                continue
            if o and o["action"] == "replace":
                st, item, sup = "Replaced", briefs.get(o["item_key"]), pieces(s)
            elif o and o["action"] == "omit":
                st, item, sup = "Omitted", briefs.get(inc), 0
            elif o and o["action"] == "retain":
                st, item, sup = "Retained", briefs.get(inc), 0
            elif s.get("empty_extra") and not inc:
                st, item, sup = "Empty extra — not charged", None, 0
            elif not inc:
                st, item, sup = "No default" if applies else "Not applicable to this layout revision", None, 0
            else:
                st, item, sup = f"Included · {label}", briefs.get(inc), pieces(s)
            comps = [{"name": c, "parent": key, "parent_title": (item or {}).get("title")} for c in s.get("components", [])]
            lines.append({**base, "status": st, "item": item, "default_item_key": inc, "supplied_pieces": sup, "components": comps,
                          "override": o, "retained_pieces": pieces(s) if st == "Retained" else 0})
        rooms.append({"room_id": room["room_id"], "name": lroom.get("display_name") or room["name"], "original_name": room["name"], "in_scope": in_scope,
                      "scene_asset": room.get("scene_asset"), "rationale": room.get("rationale", ""),
                      "decorative": [h["label"] for h in room.get("hotspots", []) if h.get("kind") == "Decorative"], "lines": lines})
    return {"theme": theme, "theme_label": label, "layout_rev": lr["rev"], "package_rev": prev["rev"], "applies": applies,
            "reason": None if applies else f"Package revision {prev['rev']} does not apply to layout revision {lr['rev']} — no new defaults",
            "rooms": rooms, "ms": round((time.perf_counter() - t0) * 1000, 1)}


@router.get("/package-revs/{rid}/preview", summary="Zero-click preview: every room's included default for an example unit")
async def preview(rid: str, unit: str = "B-502"):
    r = await get_prev(rid)
    u = await find_unit(unit)
    if not u or not u.get("layout_id"):
        raise AppError(404, "Example unit not found or not mapped")
    lay = await db.layouts.find_one({"id": u["layout_id"]}, {"key": 1})
    _, lr = await get_rev(lay["key"], u["layout_rev"])
    return {"unit": unit, **await resolve(lr, r, r["theme"])}


# ---------- projects ----------
class ProjectIn(BaseModel):
    name: str
    unit: str
    theme: str
    style_no: int = 1


async def load_project(pid):
    p = await db.projects.find_one({"id": pid, "kind": {"$nin": ["family", "family_deleted"]}}, {"_id": 0})  # REL3: families (live or deleted) → 404, never a 500
    if not p:
        raise AppError(404, "Project not found")
    return p


async def project_view(p):
    lay = await db.layouts.find_one({"id": p["layout_id"]}, {"_id": 0, "key": 1, "bhk": 1})
    _, lr = await get_rev(lay["key"], p["layout_rev"])
    prev = await db.package_revs.find_one({"id": p["package_rev_id"]}, {"_id": 0})
    res = await resolve(lr, prev, p["theme"], p.get("scope"), p.get("overrides"))
    for c in p.get("changes", []):
        c["at_label"] = ist_label(c["at"])
    latest = await db.packages.find_one({"id": prev["package_id"]}, {"active_rev": 1})
    return {**{k: v for k, v in p.items() if k != "digests"}, "layout_key": lay["key"], "bhk": lay["bhk"], "resolution": res,
            "digests": [{"id": d["id"], "sha256": d["sha256"], "frozen_label": ist_label(d["frozen_at"]), "by": d["by"]} for d in p.get("digests", [])],
            "upgrade_available": latest and latest.get("active_rev") and latest["active_rev"] > prev["rev"], "latest_package_rev": latest.get("active_rev") if latest else None}


@router.post("/projects", summary="Create a project for a unit + theme (pins layout revision and active package revision)")
async def create_project(b: ProjectIn, user=Depends(project_editor)):
    if not b.name.strip():
        raise AppError(400, "Enter a project name", fields=["name"])
    u = await find_unit(b.unit)
    if not u:
        raise AppError(404, "Unit not found")
    uo = await unit_out(u)
    if uo["needs_verification"]:
        raise AppError(400, "This unit is marked mirrored or altered — verify it before using the layout's packages", fields=["unit"])
    if not u.get("layout_id"):
        raise AppError(400, "This unit has no layout yet — assign one first", fields=["unit"])
    pk = await db.packages.find_one({"layout_id": u["layout_id"], "theme": b.theme, "style_no": b.style_no}, {"_id": 0})
    if not pk or not pk.get("active_rev"):
        raise AppError(400, "No active package for this layout and theme yet", fields=["theme"])
    prev = await db.package_revs.find_one({"package_id": pk["id"], "rev": pk["active_rev"]}, {"_id": 0, "id": 1, "rev": 1})
    p = {"id": uid(), "name": b.name.strip(), "unit_id": u["id"], "unit_label": u["label"], "site_id": u["site_id"], "theme": b.theme,
         "layout_id": u["layout_id"], "layout_rev": u["layout_rev"], "package_rev_id": prev["id"], "package_rev": prev["rev"],
         "scope": {}, "overrides": {}, "changes": [], "flags": [], "digests": [], "created_by": user["name"], "created_at": now_iso()}
    await db.projects.insert_one(dict(p))
    return await project_view(p)


@router.get("/projects", summary="Projects")
async def projects():
    return {"projects": [{**{k: p.get(k) for k in ("id", "name", "unit_label", "theme", "layout_rev", "package_rev")}, "flags": len(p.get("flags", [])),
                          "created_label": ist_label(p["created_at"])} async for p in db.projects.find({"kind": {"$nin": ["family", "family_deleted"]}}, {"_id": 0}).sort("created_at", -1)]}  # REL3: a deleted family is not a package project


@router.get("/projects/{pid}", summary="Project with effective choice per slot (Included / Replaced / Omitted / Retained / Out of scope)")
async def project(pid: str):
    return await project_view(await load_project(pid))


class ScopeIn(BaseModel):
    room_id: str
    in_scope: bool


async def log(p, user, what, before, after, key=None):
    return {"key": key, "what": what, "before": before, "after": after, "actor": user["name"], "at": now_iso()}


@router.post("/projects/{pid}/scope", summary="Mark a room in or out of scope")
async def scope(pid: str, b: ScopeIn, user=Depends(project_editor)):
    p = await load_project(pid)
    v = await project_view(p)
    room = next((x for x in v["resolution"]["rooms"] if x["room_id"] == b.room_id), None)
    if not room:
        raise AppError(404, "Room not found")
    c = await log(p, user, f"{room['name']} scope", "In scope" if room["in_scope"] else "Out of scope", "In scope" if b.in_scope else "Out of scope", b.room_id)
    await db.projects.update_one({"id": pid}, {"$set": {f"scope.{b.room_id}": b.in_scope}, "$push": {"changes": c}})
    return await project(pid)


class OverrideIn(BaseModel):
    line_key: str
    action: str
    item_key: Optional[str] = None


@router.post("/projects/{pid}/overrides", summary="Replace (compatible only) / omit / retain / reset one line; before/after logged")
async def override(pid: str, b: OverrideIn, user=Depends(project_editor)):
    p = await load_project(pid)
    prev = await db.package_revs.find_one({"id": p["package_rev_id"]}, {"_id": 0})
    room_id, _, slot_id = b.line_key.partition(":")
    room = next((x for x in prev["rooms"] if x["room_id"] == room_id), None)
    s = next((x for x in (room or {}).get("slots", []) if x["id"] == slot_id), None)
    if not s:
        raise AppError(404, "Line not found")
    if b.action not in ("replace", "omit", "retain", "reset"):
        raise AppError(400, "Choose replace, omit, retain or reset", fields=["action"])
    if b.action == "replace":
        ok, _ = await eligible(s, p["theme"])
        if b.item_key not in {i["key"] for i in ok}:
            raise AppError(400, "Choose a compatible design approved for this theme", fields=["item_key"])
    if b.action == "omit" and s.get("required"):
        raise AppError(400, "This slot is required for the room and cannot be omitted", fields=["action"])
    v = await project_view(p)
    line = next(x for r in v["resolution"]["rooms"] for x in r["lines"] if x["key"] == b.line_key)
    after_status = {"replace": "Replaced", "omit": "Omitted", "retain": "Retained", "reset": "Included"}[b.action]
    new_key = b.item_key or line.get("default_item_key")
    c = await log(p, user, line["slot"], {"status": line["status"], "item": (line.get("item") or {}).get("key"), "title": (line.get("item") or {}).get("title")},
                  {"status": after_status, "item": new_key, "title": (await item_brief(new_key) or {}).get("title")}, b.line_key)
    upd = {"$unset": {f"overrides.{b.line_key}": ""}} if b.action == "reset" else {"$set": {f"overrides.{b.line_key}": {"action": b.action, "item_key": b.item_key, "by": user["name"], "at": now_iso()}}}
    await db.projects.update_one({"id": pid}, {**upd, "$push": {"changes": c}})
    return await project(pid)


def supply_lines(v):
    return [{"line_key": x["key"], "item_key": x["item"]["key"], "title": x["item"]["title"], "family": x["item"].get("family_name"), "pieces": x["supplied_pieces"],
             "status": x["status"]} for r in v["resolution"]["rooms"] for x in r["lines"] if x["supplied_pieces"] and x.get("item")]


@router.get("/projects/{pid}/retained", summary="Retained (client-owned) pieces — zero new supply")
async def retained(pid: str):
    v = await project(pid)
    return {"retained": [{"line_key": x["key"], "room": r["name"], "slot": x["slot"], "item": x.get("item"), "pieces": x["retained_pieces"], "new_supply": 0}
                         for r in v["resolution"]["rooms"] for x in r["lines"] if x["status"] == "Retained"]}


@router.get("/projects/{pid}/estimator-lines", summary="Estimator lines for supplied pieces + per-slot status counts")
async def estimator(pid: str):
    v = await project(pid)
    counts = {}
    for r in v["resolution"]["rooms"]:
        for x in r["lines"]:
            c = counts.setdefault(x["slot"], {"included": 0, "replaced": 0, "retained": 0, "omitted": 0, "supplied_pieces": 0})
            st = x["status"].split(" ")[0].lower()
            if st in c:
                c[st] += 1
            c["supplied_pieces"] += x["supplied_pieces"]
    return {"lines": supply_lines(v), "counts": counts}


@router.post("/projects/{pid}/digest", summary="Freeze a review digest (stored canonical JSON + sha256)")
async def freeze(pid: str, user=Depends(project_editor)):
    v = await project(pid)
    content = {"project": v["name"], "unit": v["unit_label"], "theme": v["theme"], "layout": v["layout_key"], "layout_rev": v["layout_rev"], "package_rev": v["package_rev"],
               "rooms": [{"room_id": r["room_id"], "name": r["name"], "in_scope": r["in_scope"],
                          "lines": [{"key": x["key"], "slot": x["slot"], "status": x["status"], "item": (x.get("item") or {}).get("key"), "title": (x.get("item") or {}).get("title"),
                                     "count": x["count_label"], "supplied_pieces": x["supplied_pieces"]} for x in r["lines"]]} for r in v["resolution"]["rooms"]]}
    text = json.dumps(content, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    d = {"id": uid(), "content": text, "sha256": hashlib.sha256(text.encode()).hexdigest(), "frozen_at": now_iso(), "by": user["name"]}
    await db.projects.update_one({"id": pid}, {"$push": {"digests": d}})
    return await digest(pid, d["id"])


@router.get("/projects/{pid}/digests/{did}", summary="Read a frozen digest (identical bytes + hash every time)")
async def digest(pid: str, did: str):
    p = await load_project(pid)
    d = next((x for x in p.get("digests", []) if x["id"] == did), None)
    if not d:
        raise AppError(404, "Digest not found")
    return {"id": d["id"], "sha256": d["sha256"], "content": d["content"], "frozen_label": ist_label(d["frozen_at"]), "by": d["by"]}


class UpgradeIn(BaseModel):
    rev: int
    confirm: list = Field(default_factory=list)


@router.post("/projects/{pid}/upgrade", summary="Upgrade to a later package revision: lists conflicts; apply only when every conflict is confirmed")
async def upgrade(pid: str, b: UpgradeIn, user=Depends(project_editor)):
    p = await load_project(pid)
    cur = await db.package_revs.find_one({"id": p["package_rev_id"]}, {"_id": 0})
    tgt = await db.package_revs.find_one({"package_id": cur["package_id"], "rev": b.rev, "status": {"$in": ["active", "superseded"]}}, {"_id": 0})
    if not tgt or b.rev <= cur["rev"]:
        raise AppError(400, "Choose a later released revision", fields=["rev"])
    conflicts = []
    tslots = {f"{room['room_id']}:{s['id']}": s for room in tgt["rooms"] for s in room["slots"]}
    cslots = {f"{room['room_id']}:{s['id']}": s for room in cur["rooms"] for s in room["slots"]}
    for k, s in cslots.items():
        t = tslots.get(k)
        o = p.get("overrides", {}).get(k)
        if not t:
            conflicts.append({"key": k, "slot": s["name"], "type": "slot_removed", "message": f"{s['name']} no longer exists in revision {b.rev}"})
        elif (s.get("included") or {}).get("item_key") != (t.get("included") or {}).get("item_key"):
            conflicts.append({"key": k, "slot": s["name"], "type": "default_changed", "before": (s.get("included") or {}).get("item_key"),
                              "after": (t.get("included") or {}).get("item_key"), "has_override": bool(o),
                              "message": f"{s['name']} default changes" + (" — your override stays" if o else "")})
        if o and o["action"] == "replace" and t:
            ok, _ = await eligible(t, p["theme"])
            if o["item_key"] not in {i["key"] for i in ok}:
                conflicts.append({"key": k, "slot": s["name"], "type": "override_incompatible", "message": f"Replacement for {s['name']} does not fit revision {b.rev}"})
    pending = [c for c in conflicts if c["key"] not in b.confirm]
    if pending:
        return {"applied": False, "conflicts": conflicts, "pending": len(pending), "message": "Confirm every conflict before upgrading"}
    drop = {c["key"] for c in conflicts if c["type"] in ("slot_removed", "override_incompatible")}
    ov = {k: v for k, v in p.get("overrides", {}).items() if k not in drop}
    c = await log(p, user, "Package revision", cur["rev"], b.rev)
    await db.projects.update_one({"id": pid}, {"$set": {"package_rev_id": tgt["id"], "package_rev": b.rev, "overrides": ov}, "$push": {"changes": c}})
    return {"applied": True, "conflicts": conflicts, "project": await project(pid)}


@router.post("/projects/{pid}/flags/clear", summary="Mark mapping-change flags reviewed")
async def clear_flags(pid: str, user=Depends(project_editor)):
    await load_project(pid)
    await db.projects.update_one({"id": pid}, {"$set": {"flags": []}})
    return await project(pid)
