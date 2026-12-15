import re
import uuid
from typing import Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from core import AppError, current_user, db, fold, ist_label, now_iso
from routes_studio import editor

router = APIRouter(prefix="/api", tags=["sites & layouts"], dependencies=[Depends(current_user)])
THEMES = ["minimal", "modern", "royal"]


def uid():
    return uuid.uuid4().hex[:12]


# ---------- sites, towers, floors, units ----------
@router.get("/sites", summary="Sites (developments, houses, offices); search matches name or any alias")
async def sites(q: str = ""):
    f = fold(q)
    out = []
    async for s in db.sites.find({"archived": {"$ne": True}}, {"_id": 0}).sort("name", 1):
        if f and not any(f in fold(n) for n in [s["name"], *s.get("aliases", [])]):
            continue
        s["unit_count"] = await db.units.count_documents({"site_id": s["id"]})
        out.append(s)
    return {"sites": out}


class SiteIn(BaseModel):
    kind: str
    name: str
    aliases: list = Field(default_factory=list)
    city: str = ""


@router.post("/sites", summary="Create a development, standalone house or office site")
async def create_site(b: SiteIn, user=Depends(editor)):
    if b.kind not in ("development", "house", "office"):
        raise AppError(400, "Choose development, house or office", fields=["kind"])
    if not b.name.strip():
        raise AppError(400, "Enter a site name", fields=["name"])
    s = {"id": uid(), "kind": b.kind, "name": b.name.strip(), "aliases": [a.strip() for a in b.aliases if a.strip()], "city": b.city,
         "test_only": False, "created_at": now_iso()}
    await db.sites.insert_one(dict(s))
    if b.kind != "development":
        await db.units.insert_one({"id": uid(), "site_id": s["id"], "tower_id": None, "floor_id": None, "number": None, "label": s["name"],
                                   "layout_id": None, "layout_rev": None, "mirrored": False, "altered": False, "verified": True})
    return s


@router.get("/sites/{sid}", summary="Site with towers, floors (in defined sequence) and coverage")
async def site(sid: str):
    s = await db.sites.find_one({"id": sid}, {"_id": 0})
    if not s:
        raise AppError(404, "Site not found")
    towers = [t async for t in db.towers.find({"site_id": sid}, {"_id": 0}).sort("code", 1)]
    for t in towers:
        live = set(await db.units.distinct("floor_id", {"tower_id": t["id"], "archived": {"$ne": True}}))
        t["floors"] = [f async for f in db.floors.find({"tower_id": t["id"]}, {"_id": 0}).sort("seq", 1) if not f.get("sim") or f["id"] in live]  # SIM1: an emptied simple-add floor is not shown
    total = await db.units.count_documents({"site_id": sid})
    mapped = await db.units.count_documents({"site_id": sid, "layout_id": {"$ne": None}})
    units = [u async for u in db.units.find({"site_id": sid, "tower_id": None}, {"_id": 0})]
    return {**s, "towers": towers, "coverage": {"total": total, "mapped": mapped, "unmapped": total - mapped}, "standalone_units": units}


async def find_unit(x, site_id=None):
    u = await db.units.find_one({"id": x}, {"_id": 0})
    if u:
        return u
    q = {"label": x, **({"site_id": site_id} if site_id else {})}
    hits = [h async for h in db.units.find(q, {"_id": 0})]
    if len(hits) > 1:
        order = {s["id"]: s.get("created_at", "") async for s in db.sites.find({"id": {"$in": [h["site_id"] for h in hits]}}, {"id": 1, "created_at": 1})}
        hits.sort(key=lambda h: order.get(h["site_id"], ""))
    return hits[0] if hits else None


async def default_site():
    s = await db.sites.find_one({"kind": "development"}, {"id": 1}, sort=[("created_at", 1)])
    return s["id"] if s else None


async def unit_out(u):
    lay = await db.layouts.find_one({"id": u.get("layout_id")}, {"_id": 0, "key": 1, "bhk": 1}) if u.get("layout_id") else None
    return {**u, "layout_key": lay["key"] if lay else None, "bhk": lay["bhk"] if lay else None,
            "packages_available": bool(lay) and (not (u.get("mirrored") or u.get("altered")) or u.get("verified")),
            "needs_verification": bool(u.get("mirrored") or u.get("altered")) and not u.get("verified")}


@router.get("/floors/{fid}/units", summary="Units on a floor (numbers are text: '0502' keeps its zero)")
async def floor_units(fid: str):
    return {"units": [await unit_out(u) async for u in db.units.find({"floor_id": fid}, {"_id": 0}).sort("number", 1)]}


@router.get("/units/search", summary="Find a flat by number within a society (default: the first society); several blocks → choose a block first")
async def unit_search(number: str, site_id: Optional[str] = None, tower: Optional[str] = None):
    n = re.sub(r"\D", "", number)
    if not n:
        raise AppError(400, "Enter a unit number", fields=["number"])
    q = {"number": n.zfill(4), "site_id": site_id or await default_site()}
    hits = [u async for u in db.units.find(q, {"_id": 0})]
    order = {s["id"]: s.get("created_at", "") async for s in db.sites.find({}, {"id": 1, "created_at": 1})}
    hits.sort(key=lambda h: order.get(h["site_id"], ""))
    if tower:
        t_ids = [t["id"] async for t in db.towers.find({"code": tower.upper()}, {"id": 1})]
        hits = [u for u in hits if u["tower_id"] in t_ids]
    towers = sorted({u["label"].split("-")[0] for u in hits})
    if len(towers) > 1:
        return {"needs_tower": True, "message": f"Unit {n} exists in towers {', '.join(towers)} — choose a tower", "towers": towers, "units": []}
    return {"needs_tower": False, "units": [await unit_out(u) for u in hits]}


@router.get("/units/{uid_}", summary="Unit detail")
async def unit(uid_: str):
    u = await find_unit(uid_)
    if not u:
        raise AppError(404, "Unit not found")
    return await unit_out(u)


class AssignIn(BaseModel):
    layout_key: Optional[str] = None
    rev: Optional[int] = None
    confirm: bool = False


@router.post("/units/{uid_}/assign", summary="Assign a unit to a layout revision; returns before/after first, confirm to apply")
async def assign(uid_: str, b: AssignIn, user=Depends(editor)):
    u = await find_unit(uid_)
    if not u:
        raise AppError(404, "Unit not found")
    lay = await db.layouts.find_one({"key": b.layout_key}, {"_id": 0}) if b.layout_key else None
    if b.layout_key and not lay:
        raise AppError(404, "Layout not found")
    rev = b.rev or (lay["current_rev"] if lay else None)
    before = {"layout": (await db.layouts.find_one({"id": u.get("layout_id")}, {"key": 1}) or {}).get("key"), "rev": u.get("layout_rev")}
    after = {"layout": b.layout_key, "rev": rev}
    projects = [p async for p in db.projects.find({"unit_id": u["id"]}, {"_id": 0, "id": 1, "name": 1, "overrides": 1})]
    unmapped = sum(len(p.get("overrides", {})) for p in projects)
    if not b.confirm:
        return {"applied": False, "before": before, "after": after, "projects_affected": [p["name"] for p in projects],
                "unmapped_choices": unmapped, "message": "Review the change and confirm" + (" — affected project choices need review" if unmapped else "")}
    await db.units.update_one({"id": u["id"]}, {"$set": {"layout_id": lay["id"] if lay else None, "layout_rev": rev, "mapping_changed_at": now_iso()}})
    for p in projects:
        await db.projects.update_one({"id": p["id"]}, {"$push": {"flags": {"type": "mapping_changed", "message": f"Unit mapping changed from {before['layout']} rev {before['rev']} to {after['layout']} rev {after['rev']} — review", "at": now_iso()}}})
    return {"applied": True, "before": before, "after": after, "projects_flagged": len(projects)}


class UnitFlagIn(BaseModel):
    mirrored: Optional[bool] = None
    altered: Optional[bool] = None
    verified: Optional[bool] = None


@router.patch("/units/{uid_}", summary="Mark a unit mirrored / altered, or verify it for package use")
async def unit_flags(uid_: str, b: UnitFlagIn, user=Depends(editor)):
    u = await find_unit(uid_)
    if not u:
        raise AppError(404, "Unit not found")
    upd = {k: v for k, v in b.model_dump().items() if v is not None}
    if b.mirrored or b.altered:
        upd["verified"] = bool(b.verified)
    if b.verified:
        upd.update({"verified_by": user["name"], "verified_at": now_iso()})
    await db.units.update_one({"id": u["id"]}, {"$set": upd})
    return await unit(u["id"])


# ---------- layouts ----------
async def coverage(lay_id, rev):
    return await db.units.count_documents({"layout_id": lay_id, "layout_rev": rev})


@router.get("/layouts", summary="Flat types (layouts) of one society grouped by BHK; default = the first society")
async def layouts(site_id: Optional[str] = None):
    out = {}
    async for lay in db.layouts.find({"variant_of": None, "site_id": site_id or await default_site(), "archived": {"$ne": True}}, {"_id": 0}).sort("key", 1):
        lay["coverage"] = await coverage(lay["id"], lay["current_rev"])
        out.setdefault(lay["bhk"], []).append(lay)
    return {"groups": [{"bhk": k, "layouts": v} for k, v in sorted(out.items())]}


async def get_rev(key, rev=None):
    lay = await db.layouts.find_one({"$or": [{"key": key}, {"id": key}]}, {"_id": 0})
    if not lay:
        raise AppError(404, "Layout not found")
    r = await db.layout_revs.find_one({"layout_id": lay["id"], "rev": rev or lay["current_rev"]}, {"_id": 0})
    if not r:
        raise AppError(404, "Layout revision not found")
    return lay, r


@router.get("/layouts/{key}", summary="Layout with a revision: plan source/orientation, rooms, walls, measurements, coverage")
async def layout(key: str, rev: Optional[int] = None):
    lay, r = await get_rev(key, rev)
    revs = [{"rev": x["rev"], "status": x["status"], "coverage": await coverage(lay["id"], x["rev"])}
            async for x in db.layout_revs.find({"layout_id": lay["id"]}, {"_id": 0, "rev": 1, "status": 1}).sort("rev", 1)]
    r["rooms"] = sorted(r["rooms"], key=lambda x: x["tour_order"])
    variants = [{"key": v["key"], "name": v["name"]} async for v in db.layouts.find({"variant_of": lay["id"]}, {"_id": 0, "key": 1, "name": 1})]
    parent = await db.layouts.find_one({"id": lay.get("variant_of")}, {"_id": 0, "key": 1}) if lay.get("variant_of") else None
    return {**lay, "revision": r, "revisions": revs, "coverage": await coverage(lay["id"], r["rev"]), "variants": variants, "parent_key": parent["key"] if parent else None,
            "provisional_banner": "Provisional plan — not measured" if r["status"] == "Provisional" else None}


async def save_rev(r, **extra):
    await db.layout_revs.update_one({"id": r["id"]}, {"$set": {"rooms": r["rooms"], "walls": r["walls"], "measurements": r["measurements"], **extra, "updated_at": now_iso()}})
    import fit
    fit.build_soon(r["layout_id"])  # FIT1 REQ-803: a room size changed → fitted options rebuild in the background (skipped when the rooms are unchanged)


class RoomIn(BaseModel):
    display_name: Optional[str] = None
    pin: Optional[dict] = None
    outline: Optional[list] = None
    in_scope_default: Optional[bool] = None
    area_type: Optional[str] = None
    L: Optional[float] = None
    W: Optional[float] = None


def norm(p):
    x, y = float(p["x"]), float(p["y"])
    if not (0 <= x <= 1 and 0 <= y <= 1):
        raise AppError(400, "Pin positions are stored as 0–1 fractions of the plan", fields=["pin"])
    return {"x": round(x, 4), "y": round(y, 4)}


@router.patch("/layouts/{key}/revisions/{rev}/rooms/{room_id}", summary="Rename a room for the household, place its pin/outline (0–1 plan coordinates)")
async def edit_room(key: str, rev: int, room_id: str, b: RoomIn, user=Depends(editor)):
    lay, r = await get_rev(key, rev)
    room = next((x for x in r["rooms"] if x["id"] == room_id), None)
    if not room:
        raise AppError(404, "Room not found")
    if b.display_name is not None:
        room["display_name"] = b.display_name.strip() or room["name"]
    if b.pin is not None:
        room["pin"] = norm(b.pin)
    if b.outline is not None:
        room["outline"] = [norm(p) for p in b.outline]
    if b.in_scope_default is not None:
        room["in_scope_default"] = b.in_scope_default
    if b.area_type is not None:
        if not await db.area_types.find_one({"code": b.area_type}, {"_id": 1}):
            raise AppError(400, "Choose an area type from the list", fields=["area_type"])
        room["area_type"] = b.area_type
    if b.L is not None or b.W is not None:
        L, W = b.L if b.L is not None else room.get("size", {}).get("L"), b.W if b.W is not None else room.get("size", {}).get("W")
        if not L or not W or not (2 <= L <= 60 and 2 <= W <= 60):
            raise AppError(400, "Enter room length and width between 2 and 60 ft", fields=["size"])
        room["size"] = {"L": round(L, 1), "W": round(W, 1), "unit": "ft"}
    await save_rev(r)
    return room


class TourIn(BaseModel):
    order: list


@router.put("/layouts/{key}/revisions/{rev}/tour", summary="Reorder the room tour (drawing coordinates unchanged)")
async def tour(key: str, rev: int, b: TourIn, user=Depends(editor)):
    lay, r = await get_rev(key, rev)
    ids = {x["id"] for x in r["rooms"]}
    if set(b.order) != ids:
        raise AppError(400, "The tour must list every room exactly once", fields=["order"])
    for x in r["rooms"]:
        x["tour_order"] = b.order.index(x["id"]) + 1
    await save_rev(r)
    return await layout(key, rev)


class WallIn(BaseModel):
    label: str
    rooms: list


@router.post("/layouts/{key}/revisions/{rev}/walls", summary="Create a physical wall shared by one or two rooms")
async def add_wall(key: str, rev: int, b: WallIn, user=Depends(editor)):
    lay, r = await get_rev(key, rev)
    ids = {x["id"] for x in r["rooms"]}
    if not b.rooms or not set(b.rooms) <= ids:
        raise AppError(400, "Choose the rooms that share this wall", fields=["rooms"])
    w = {"id": f"W{len(r['walls']) + 1:02d}", "label": b.label.strip() or "Wall", "rooms": b.rooms, "variances": []}
    r["walls"].append(w)
    await save_rev(r)
    return w


class VarianceIn(BaseModel):
    mm: int
    note: str = ""


@router.post("/layouts/{key}/revisions/{rev}/walls/{wid}/variances", summary="Record a site difference on a wall")
async def variance(key: str, rev: int, wid: str, b: VarianceIn, user=Depends(editor)):
    lay, r = await get_rev(key, rev)
    w = next((x for x in r["walls"] if x["id"] == wid), None)
    if not w:
        raise AppError(404, "Wall not found")
    w["variances"].append({"mm": b.mm, "note": b.note, "author": user["name"], "at": now_iso()})
    await save_rev(r)
    return w


class MeasureIn(BaseModel):
    target: str
    label: str = "Width"
    value: float
    unit: str = "mm"
    status: str = "Estimated"


@router.post("/layouts/{key}/revisions/{rev}/measurements", summary="Add a measurement (always saved as Estimated)")
async def measure(key: str, rev: int, b: MeasureIn, user=Depends(editor)):
    lay, r = await get_rev(key, rev)
    if b.unit not in ("mm", "cm", "m", "ft", "in"):
        raise AppError(400, "Choose a unit: mm, cm, m, ft or in", fields=["unit"])
    m = {"id": uid(), "target": b.target, "label": b.label, "value": b.value, "unit": b.unit, "status": "Estimated", "author": user["name"],
         "at": now_iso(), "note": "Saved as Estimated — use Confirm as measured" if b.status == "Measured" else ""}
    r["measurements"].append(m)
    await save_rev(r)
    return m


@router.post("/layouts/{key}/revisions/{rev}/measurements/{mid}/confirm", summary="Confirm as measured (explicit action, records who)")
async def confirm_measure(key: str, rev: int, mid: str, user=Depends(editor)):
    lay, r = await get_rev(key, rev)
    m = next((x for x in r["measurements"] if x["id"] == mid), None)
    if not m:
        raise AppError(404, "Measurement not found")
    m.update({"status": "Measured", "confirmed_by": user["name"], "confirmed_at": now_iso(), "note": ""})
    await save_rev(r)
    return m


class PlanIn(BaseModel):
    asset_id: Optional[str] = None
    orientation: str = "North up"
    provisional: bool = True


@router.post("/layouts/{key}/revisions", summary="New plan revision (optionally an uploaded plan image); copies rooms with their IDs")
async def new_rev(key: str, b: PlanIn, user=Depends(editor)):
    lay, r = await get_rev(key)
    n = max([x["rev"] async for x in db.layout_revs.find({"layout_id": lay["id"]}, {"rev": 1})]) + 1
    doc = {**r, "id": uid(), "rev": n, "status": "Provisional" if b.provisional else "Measured", "created_at": now_iso(), "created_by": user["name"],
           "plan": {"source": "Uploaded plan" if b.asset_id else "Generated plan", "asset_id": b.asset_id, "orientation": b.orientation}}
    await db.layout_revs.insert_one(dict(doc))
    await db.layouts.update_one({"id": lay["id"]}, {"$set": {"current_rev": n}})
    from looks import prepare_soon
    prepare_soon(lay["id"])  # HOT1 REQ-765 (add-only: existing looks untouched)
    async for u in db.units.find({"layout_id": lay["id"]}, {"id": 1}):
        await db.projects.update_many({"unit_id": u["id"]}, {"$push": {"flags": {"type": "mapping_changed", "message": f"Layout {lay['key']} has a new revision {n} — review (project stays on its pinned revision)", "at": now_iso()}}})
    return await layout(key, n)


class VariantIn(BaseModel):
    project_name: str = ""


@router.post("/layouts/{key}/variants", summary="Create a project-specific layout variant (parent unchanged)")
async def variant(key: str, b: VariantIn, user=Depends(editor)):
    lay, r = await get_rev(key)
    nid = uid()
    n = await db.layouts.count_documents({"variant_of": lay["id"]}) + 1
    while await db.layouts.find_one({"key": f"{lay['key']}-V{n}"}, {"_id": 1}):
        n += 1
    vkey = f"{lay['key']}-V{n}"
    await db.layouts.insert_one({**lay, "id": nid, "key": vkey, "name": f"{lay['name']} — variant for {b.project_name or 'project'}", "variant_of": lay["id"],
                                 "current_rev": 1, "created_at": now_iso()})
    await db.layout_revs.insert_one({**r, "id": uid(), "layout_id": nid, "rev": 1, "parent": {"layout": lay["key"], "rev": r["rev"]}, "created_at": now_iso()})
    from looks import prepare_soon
    prepare_soon(nid)  # HOT1 REQ-765
    return await layout(vkey)


# ---------- themes ----------
@router.get("/themes", summary="Themes: stable code with editable label, note, cover, hidden-draft flag")
async def themes():
    return {"themes": [t async for t in db.themes.find({}, {"_id": 0}).sort("order", 1)]}


class ThemeIn(BaseModel):
    label: Optional[str] = None
    note: Optional[str] = None
    cover_asset: Optional[str] = None
    hidden_draft: Optional[bool] = None


@router.patch("/themes/{code}", summary="Edit a theme label / note / cover (code never changes)")
async def edit_theme(code: str, b: ThemeIn, user=Depends(editor)):
    upd = {k: v for k, v in b.model_dump().items() if v is not None}
    if "label" in upd and not upd["label"].strip():
        raise AppError(400, "Enter a theme label", fields=["label"])
    r = await db.themes.update_one({"code": code}, {"$set": upd})
    if not r.matched_count:
        raise AppError(404, "Theme not found")
    return await db.themes.find_one({"code": code}, {"_id": 0})


@router.get("/layout-grid", summary="Flat type × theme grid of one society (Aranya: 25 × 3 = 75 cells) with room coverage and next action")
async def grid(site_id: Optional[str] = None):
    th = [t async for t in db.themes.find({}, {"_id": 0}).sort("order", 1)]
    pk = {(p["layout_id"], p["theme"]): p async for p in db.packages.find({"style_no": 1}, {"_id": 0})}
    rows = []
    async for lay in db.layouts.find({"variant_of": None, "site_id": site_id or await default_site(), "archived": {"$ne": True}}, {"_id": 0}).sort("key", 1):
        r = await db.layout_revs.find_one({"layout_id": lay["id"], "rev": lay["current_rev"]}, {"rooms.id": 1})
        n = len(r["rooms"])
        cells = []
        for t in th:
            p = pk.get((lay["id"], t["code"]))
            rev = await db.package_revs.find_one({"package_id": p["id"], "rev": p.get("active_rev") or p.get("draft_rev")}, {"rooms.room_id": 1, "rooms.scene_asset": 1}) if p else None
            covered = sum(1 for x in (rev or {}).get("rooms", []) if x.get("scene_asset"))
            cells.append({"theme": t["code"], "label": t["label"], "package_id": p["id"] if p else None, "status": "Active" if p and p.get("active_rev") else "Draft" if p else "No package",
                          "rooms": n, "rooms_with_views": covered, "missing_views": n - covered,
                          "action": "Open package" if p and covered == n else "Add missing views" if p else "Create package"})
        rows.append({"layout": lay["key"], "layout_id": lay["id"], "bhk": lay["bhk"], "cells": cells})
    return {"rows": rows, "cell_count": sum(len(x["cells"]) for x in rows)}


def label_time(x):
    return ist_label(x) if x else ""
