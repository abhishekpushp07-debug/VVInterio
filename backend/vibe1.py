"""VIBE1 API — read-only over db.vibe_boards (written by vibe1_worker.py). VB1: coverage (Needs more rooms) and counts."""
import uuid
from typing import Literal, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from cardmove import mover, owner
from core import AppError, current_user, db, now_iso
from families import front

router = APIRouter(prefix="/api/vibe", tags=["VIBE1 home vibe boards"])


@router.get("/coverage", summary="VIBE1: Vibe coverage — counts by status and the 'Needs more rooms' list with the missing rooms named (these stay unpublished)")
async def coverage(user=Depends(front)):
    counts = {}
    async for r in db.vibe_boards.aggregate([{"$group": {"_id": "$status", "n": {"$sum": 1}}}]):
        counts[r["_id"]] = r["n"]
    proj = {"_id": 0, "id": 1, "source_code": 1, "title": 1, "level": 1, "source_room": 1, "rooms": 1, "missing_rooms": 1}
    needs = [x async for x in db.vibe_boards.find({"status": "needs_more_rooms"}, proj).sort("source_code", 1)]
    return {"counts": counts, "total": sum(counts.values()), "needs_more_rooms": needs}


def lvl_of(style_id):
    s = (style_id or "").split("-")[0]
    return {"luxe": "royal"}.get(s, s)


def card(v):
    from insp1 import board_family
    hexes = v.get("palette") or []  # insp1.board_family reads {hex, role}
    aid = (v.get("render") or {}).get("asset_id")
    return {"id": v["id"], "source_code": v["source_code"], "title": v["title"], "subtitle": v.get("subtitle"), "level": v.get("level"), "style": v.get("style"),
            "source_room": v["source_room"], "rooms": v["rooms"], "palette": hexes, "colour_family": board_family(hexes), "mood_words": v.get("mood_words") or [],
            "story": v.get("story"), "asset_id": aid, "thumb_url": f"/api/media/{aid}/card" if aid else None, "large_url": f"/api/media/{aid}/large" if aid else None,
            "w": (v.get("render") or {}).get("w"), "h": (v.get("render") or {}).get("h")}


APPROVED = {"status": "approved", "render.asset_id": {"$ne": None},  # only reviewed boards with a render are ever shown
            "poster_checked_at": {"$ne": None}, "$expr": {"$eq": ["$poster_checked_render", "$render.asset_id"]}}  # V2.9: and only when that exact render passed a whole-poster check


@router.get("/boards", summary="VIBE1 (REQ-1334): approved Home vibe boards with count and filters — level, style, room of origin, colour. Only eye-reviewed boards; no prices")
async def boards(level: Optional[str] = None, style: Optional[str] = None, room: Optional[str] = None, colour: Optional[str] = None, user=Depends(front)):
    allv = [card(v) async for v in db.vibe_boards.find(APPROVED, {"_id": 0}).sort("source_code", 1)]
    hit = [v for v in allv if (not level or v["level"] == level) and (not style or v["style"] == style) and (not room or v["source_room"] == room) and (not colour or v["colour_family"] == colour)]
    facets = {k: sorted({v[f] for v in allv if v[f]}) for k, f in (("levels", "level"), ("styles", "style"), ("rooms", "source_room"), ("colours", "colour_family"))}
    return {"count": len(hit), "total": len(allv), "items": hit, "facets": facets, "note": "More home vibes coming" if len(allv) < 12 else None}


@router.get("/boards/{vid}", summary="VIBE1: one approved Home vibe board — rooms in order with each photo's exact credit")
async def board(vid: str, user=Depends(front)):
    v = await db.vibe_boards.find_one({"id": vid, **APPROVED}, {"_id": 0})
    if not v:
        raise AppError(404, "This Home vibe board is not available")
    rows = [{"room": r["room"], "pictures": [{k: p.get(k) for k in ("picture_id", "asset_id", "source", "credit", "licence", "landing_url")} for p in r["pictures"]]} for r in v["rows"]]
    return {**card(v), "rows": rows, "materials": v.get("materials") or []}


@router.get("/best", summary="VIBE1 (REQ-1335): the approved Home vibe board that best matches an InDesign design's level, style and palette; vibe is null when none is approved (no fallback)")
async def best(style_id: str, user=Depends(front)):
    s = await db.indesign_styles.find_one({"id": style_id}, {"_id": 0, "palette": 1})
    if not s:
        raise AppError(404, "Design not found")
    cands = [v async for v in db.vibe_boards.find(APPROVED, {"_id": 0})]
    return {"vibe": pick(style_id, s.get("palette") or [], cands)}


def pick(style_id, pal, cands):
    import vibe1_compose as V
    lv = [v for v in cands if v.get("level") == lvl_of(style_id)]
    if not lv:
        return None
    return card(min(lv, key=lambda v: (style_id not in (v.get("styles") or []), V.pal_dist([c["hex"] for c in v.get("palette") or []], [{"hex": h, "share": 1} for h in pal]))))


@router.get("/best-all", summary="VIBE1: best-matching approved Home vibe board for every InDesign design at once (style_id → board or null)")
async def best_all(user=Depends(front)):
    cands = [v async for v in db.vibe_boards.find(APPROVED, {"_id": 0})]
    return {"best": {s["id"]: pick(s["id"], s.get("palette") or [], cands) async for s in db.indesign_styles.find({}, {"_id": 0, "id": 1, "palette": 1})}}


@router.get("/by-board/{code}", summary="VIBE1 (REQ-1336): the approved Home vibe board of a room board, for 'See the whole home'; vibe is null when it has none")
async def by_board(code: str, user=Depends(front)):
    v = await db.vibe_boards.find_one({"source_code": code.split("-v")[0] if code.count("-") > 1 else code, **APPROVED}, {"_id": 0})
    return {"vibe": card(v) if v else None}


@router.get("/codes", summary="VIBE1: room-board codes that have an approved Home vibe board (to show 'See the whole home' only where one exists)")
async def codes(user=Depends(front)):
    return {"codes": [v["source_code"] async for v in db.vibe_boards.find(APPROVED, {"_id": 0, "source_code": 1})]}


class MoveIn(BaseModel):
    level: Literal["minimal", "modern", "royal"] = Field(..., description="The Home vibe section to move the board to")


@router.post("/boards/{vid}/move", summary="VIBE1: Move to… another Home vibe section (Owner, Designer). Label only; logged; Undo with /api/vibe/moves/{mid}/undo")
async def move(vid: str, b: MoveIn, user=Depends(mover)):
    v = await db.vibe_boards.find_one({"id": vid, **APPROVED}, {"_id": 0, "level": 1, "title": 1})
    if not v:
        raise AppError(404, "Home vibe board not found")
    if v["level"] == b.level:
        raise AppError(400, "The board is already there")
    m = {"id": uuid.uuid4().hex[:12], "vibe_id": vid, "title": v["title"], "old": v["level"], "new": b.level, "by": user["name"], "at": now_iso(), "undone_at": None}
    await db.vibe_boards.update_one({"id": vid}, {"$set": {"level": b.level}})
    await db.vibe_moves.insert_one(dict(m))
    return {"move": m, "message": f"Moved to {b.level.title()}"}


@router.post("/moves/{mid}/undo", summary="VIBE1: Undo a Home vibe move (Owner, Designer)")
async def undo(mid: str, user=Depends(mover)):
    m = await db.vibe_moves.find_one({"id": mid}, {"_id": 0})
    if not m or m.get("undone_at"):
        raise AppError(404 if not m else 400, "Move not found" if not m else "Already undone")
    res = await db.vibe_boards.update_one({"id": m["vibe_id"], "level": m["new"]}, {"$set": {"level": m["old"]}})
    if not res.matched_count:
        raise AppError(409, "The board was moved again since — undo the newer move first")
    await db.vibe_moves.update_one({"id": mid}, {"$set": {"undone_at": now_iso(), "undone_by": user["name"]}})
    return {"ok": True, "message": f"Back to {m['old'].title()}"}


class ReportIn(BaseModel):
    note: Optional[str] = Field(None, max_length=280)


@router.post("/boards/{vid}/report", summary="VIBE1: Report a Home vibe board (any signed-in staff) — queued for the Owner")
async def report(vid: str, b: ReportIn, user=Depends(current_user)):
    v = await db.vibe_boards.find_one({"id": vid, **APPROVED}, {"_id": 0, "title": 1})
    if not v:
        raise AppError(404, "Home vibe board not found")
    r = {"id": uuid.uuid4().hex[:12], "vibe_id": vid, "title": v["title"], "note": b.note, "by": user["name"], "at": now_iso(), "status": "open"}
    await db.vibe_reports.insert_one(dict(r))
    return {"report": r, "message": "Thanks — the studio will check it"}


@router.get("/reports", summary="VIBE1: reported Home vibe boards (Owner)")
async def reports(user=Depends(owner)):
    return {"reports": [r async for r in db.vibe_reports.find({}, {"_id": 0}).sort("at", -1).limit(200)]}


PACK_FIELDS = {"_id": 0, "review": 0, "sig": 0}


@router.get("/pack", summary="VIBE1 (add-only pack): every approved Home vibe board with its render asset and exact credits, for production import (Owner)")
async def pack(user=Depends(owner)):
    items = [v async for v in db.vibe_boards.find(APPROVED, PACK_FIELDS).sort("id", 1)]
    return {"pack": "vibe1", "version": 1, "count": len(items), "boards": items}


class PackBoard(BaseModel, extra="allow"):
    id: str = Field(..., pattern=r"^VB-[A-Za-z0-9-]+$")
    source_code: str
    status: Literal["approved"]
    render: dict
    rows: list


class PackIn(BaseModel):
    boards: list[PackBoard]


@router.post("/pack/import", summary="VIBE1: import a Home vibe pack ADD-ONLY — boards whose id already exists are left exactly as they are (Owner)")
async def pack_import(b: PackIn, user=Depends(owner)):
    added = 0
    for pb in b.boards:
        v = pb.model_dump()
        if not await db.vibe_boards.find_one({"id": v["id"]}, {"_id": 1}):
            await db.vibe_boards.insert_one({**{k: x for k, x in v.items() if k != "_id"}, "imported_at": now_iso(), "imported_by": user["name"]})
            added += 1
    return {"added": added, "kept": len(b.boards) - added}
