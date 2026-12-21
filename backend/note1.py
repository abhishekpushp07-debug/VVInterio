"""NOTE1 — numbered Notes per space (each room of the flat, SEL1/VB1 room order, + Whole home) and numbered Remarks, in the Summary.
Stored separately in db.sum_notes {family_id, unit_id, key: <room id> | "whole" | "remarks", points: [str], rev, by, at}; every save is audited
(db.sum_notes_audit) and can be undone for 10 s. An older family's p7 Remarks text (projects.sels.<unit>.remarks) is shown as point 1 of Remarks
until the first save and is NEVER written or deleted. Meeting staff edit; the Estimator reads. No prices; never on the TV."""
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

import uuid

from core import AppError, db, now_iso
from families import front
from routes_studio import roles_only

router = APIRouter(prefix="/api/note1", tags=["NOTE1 notes per space + remarks"])
readers = roles_only(["Owner", "Consultant", "Front desk", "Designer", "Estimator"], "Only studio staff can read notes")
UNDO_S = 10
MAX_POINTS, MAX_LEN = 60, 600


async def ctx(sid):
    import card1
    _, fid, unit = await card1.ctx(sid)
    if not unit:
        raise AppError(400, "This meeting has no flat yet")
    return fid, unit


async def rooms_of(fid, unit):
    import roomplan
    try:
        rs = (await roomplan.plan(fid, unit))["rooms"]
    except Exception:  # noqa: BLE001 — a flat without a room plan still gets Whole home + Remarks
        rs = []
    return [{"id": r["id"], "name": r["name"]} for r in rs]


async def legacy_remarks(fid, unit):
    p = await db.projects.find_one({"id": fid}, {"_id": 0, f"sels.{unit}.remarks": 1}) or {}
    return (((p.get("sels") or {}).get(unit) or {}).get("remarks") or "").strip()


def out(doc):
    return {"points": doc.get("points") or [], "rev": doc.get("rev") or 0, "by": doc.get("by"), "at": doc.get("at")} if doc else {"points": [], "rev": 0, "by": None, "at": None}


@router.get("/{sid}", summary="NOTE1: this meeting's rooms (room-plan order) + Whole home with their numbered notes, and the numbered Remarks")
async def get_notes(sid: str, user=Depends(readers)):
    fid, unit = await ctx(sid)
    docs = {d["key"]: d async for d in db.sum_notes.find({"family_id": fid, "unit_id": unit}, {"_id": 0})}
    rooms = await rooms_of(fid, unit) + [{"id": "whole", "name": "Whole home"}]
    rem = out(docs.get("remarks"))
    legacy = await legacy_remarks(fid, unit)
    if not docs.get("remarks") and legacy:
        rem = {**rem, "points": [legacy], "legacy": True}  # shown as point 1; the old field stays exactly as it is
    return {"rooms": [{**r, **out(docs.get(r["id"]))} for r in rooms], "remarks": rem, "can_edit": user["role"] != "Estimator",
            "has_legacy_remarks": bool(legacy)}


class NotesIn(BaseModel):
    points: List[str] = Field(default_factory=list, max_length=MAX_POINTS)
    base_rev: Optional[int] = Field(None, description="the rev the editor started from; a different current rev → 'changed by X' (last save wins)")


def clean(points):
    out_ = [p.strip()[:MAX_LEN] for p in points if p and p.strip()]
    return out_[:MAX_POINTS]


@router.put("/{sid}/{key}", summary="NOTE1: save one room's notes (key = room id | whole) or the Remarks (key = remarks); 10 s Undo")
async def save_notes(sid: str, key: str, b: NotesIn, user=Depends(front)):
    fid, unit = await ctx(sid)
    if key not in ("whole", "remarks") and key not in {r["id"] for r in await rooms_of(fid, unit)}:
        raise AppError(404, "No such room in this flat")
    q = {"family_id": fid, "unit_id": unit, "key": key}
    prev = await db.sum_notes.find_one(q, {"_id": 0})
    notice = None
    if prev and b.base_rev is not None and b.base_rev != prev.get("rev") and prev.get("by") != user["name"]:
        notice = f"Changed by {prev.get('by')} at {prev.get('at', '')[11:16]} — your save replaced it"
    at = now_iso()
    doc = {**q, "points": clean(b.points), "rev": (prev or {}).get("rev", 0) + 1, "by": user["name"], "at": at, "session_id": sid}
    await db.sum_notes.update_one(q, {"$set": doc}, upsert=True)
    undo = uuid.uuid4().hex[:12]
    await db.sum_notes_audit.insert_one({"id": undo, **q, "before": prev, "after": doc, "by": user["name"], "at": at})
    return {**out(doc), "undo_id": undo, "notice": notice}


class UndoIn(BaseModel):
    undo_id: str


@router.post("/{sid}/undo", summary="NOTE1: undo a save within 10 s (restores exactly what was there before)")
async def undo(sid: str, b: UndoIn, user=Depends(front)):
    fid, unit = await ctx(sid)
    a = await db.sum_notes_audit.find_one({"id": b.undo_id, "family_id": fid, "unit_id": unit}, {"_id": 0})
    if not a or a.get("undone"):
        raise AppError(404, "Nothing to undo")
    if (datetime.now(timezone.utc) - datetime.fromisoformat(a["at"])).total_seconds() > UNDO_S:
        raise AppError(409, "Undo is only possible for 10 seconds")
    q = {"family_id": fid, "unit_id": unit, "key": a["key"]}
    if a["before"]:
        await db.sum_notes.replace_one(q, a["before"], upsert=True)
    else:
        await db.sum_notes.delete_one(q)
    await db.sum_notes_audit.update_one({"id": b.undo_id}, {"$set": {"undone": True, "undone_by": user["name"], "undone_at": now_iso()}})
    return out(a["before"])


async def for_book(fid, unit):
    """{room id | 'whole': [points]}, remarks [points] (the legacy p7 text as point 1 until the first Remarks save)."""
    docs = {d["key"]: d.get("points") or [] async for d in db.sum_notes.find({"family_id": fid, "unit_id": unit}, {"_id": 0, "key": 1, "points": 1})}
    rem = docs.pop("remarks", None)
    if rem is None:
        legacy = await legacy_remarks(fid, unit)
        rem = [legacy] if legacy else []
    return docs, rem
