"""INSP1 I1.7/I1.8 — "Move to…" on board and picture cards (Owner / Designer), logged with Undo; "Wrong room? Tell the studio" reports from other staff.
A move changes only the card's room (boards: hero_room; pictures: room_class) or a picture's section label — never its file, credits, approval or placements."""
from typing import Literal, Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field

from core import AppError, current_user, db, now_iso
import cat1
from pictures_taxonomy import ROOM_LABEL
from routes_studio import roles_only
from packages import uid

router = APIRouter(prefix="/api/cards", tags=["INSP1 card moves + reports"])
mover = roles_only(["Owner", "Designer"], "Only the owner or a designer can move cards")
owner = roles_only(["Owner"], "Only the owner can see this list")
BOARD_ROOMS = ["Living room", "Master bedroom", "Kids room", "Dining", "Kitchen", "Study", "Bath", "Balcony", "Pooja", "Foyer"]


async def sections():
    return {x["_id"]: x["n"] async for x in db.items.aggregate([{"$group": {"_id": "$family_name", "n": {"$sum": 1}}}]) if x["_id"]}


def flush():
    import pres2
    pres2._cache.clear()  # the gallery and meetings read posters_all(): show the card under its new room now


async def card(kind, cid):
    if kind == "board":
        b = await db.boards.find_one({"code": cid}, {"_id": 0, "code": 1, "name": 1, "hero_room": 1, "mb23_status": 1})
        if not b:
            raise AppError(404, "Board not found")
        return b
    p = await db.pictures.find_one({"id": cid}, {"_id": 0, "id": 1, "title": 1, "room_class": 1, "section": 1, "status": 1})
    if not p:
        raise AppError(404, "Picture not found")
    return p


async def used_in(pid):
    """Where a picture is placed: credited on boards, in a board's photo pool, or filled into fitted-option rooms."""
    out = [{"where": "Board", "code": b["code"], "name": b.get("name"), "as": "credited photo" if any(c.get("picture_id") == pid for c in b.get("mb23_credits") or []) else "photo pool"}
           async for b in db.boards.find({"$or": [{"mb23_credits.picture_id": pid}, {"poster_pool": pid}]}, {"_id": 0, "code": 1, "name": 1, "mb23_credits": 1})]
    async for r in db.fit_rooms.find({"fill": {"$exists": True}}, {"_id": 0, "id": 1, "fill": 1}):
        if pid in str(r.get("fill")):
            out.append({"where": "Fitted options", "code": r["id"], "name": r["id"], "as": "option picture"})
    return out


class MoveIn(BaseModel):
    kind: Literal["board", "picture"]
    id: str
    room: Optional[str] = Field(None, description="Boards: a VV board room (Living room, Kids room …). Pictures: a picture room class id (living, kids …)")
    section: Optional[str] = Field(None, description="Pictures only: an item section (category) label")
    confirm: bool = Field(False, description="Move a picture that is used in designs or boards anyway (placements are not changed)")
    report_id: Optional[str] = None


async def apply_move(b, user):
    c = await card(b.kind, b.id)
    if b.kind == "board":
        if b.room not in BOARD_ROOMS or b.section:
            raise AppError(400, f"Pick a room: {', '.join(BOARD_ROOMS)}", fields=["room"])
        changes = {"hero_room": b.room}
    else:
        if b.room and b.room not in ROOM_LABEL:
            raise AppError(400, "Pick a room from the picture room list", fields=["room"])
        if b.section and b.section not in await sections():
            raise AppError(400, "Pick a section from the item categories", fields=["section"])
        changes = {k: v for k, v in (("room_class", b.room), ("section", b.section)) if v}
        if not changes:
            raise AppError(400, "Pick a room or a section", fields=["room"])
        used = await used_in(b.id)
        if used and not b.confirm:
            raise AppError(409, f"Move anyway? This picture is used in {len(used)} place(s) — see GET /api/cards/used/{b.id}; those placements will not change")
    old = {k: c.get(k) for k in changes}
    if old == changes:
        raise AppError(400, "The card is already there")
    await (db.boards if b.kind == "board" else db.pictures).update_one({"code" if b.kind == "board" else "id": b.id}, {"$set": changes})
    label = ", ".join(ROOM_LABEL.get(v, v) for v in changes.values())
    m = {"id": uid()[:12], "kind": b.kind, "card_id": b.id, "title": c.get("name") or c.get("title") or b.id, "old": old, "new": changes, "label": label,
         "by": user["name"], "by_id": user["id"], "at": now_iso(), "undone_at": None, "report_id": b.report_id}
    await db.card_moves.insert_one(dict(m))
    flush()
    return m


@router.get("/rooms", summary="Move to… choices: board rooms, picture room classes and item sections (with item counts)")
async def choices(user=Depends(current_user)):
    return {"board_rooms": BOARD_ROOMS, "picture_rooms": [{"id": k, "label": v} for k, v in ROOM_LABEL.items()], "sections": await sections(),
            "live": {"board_rooms": await cat1.live("rooms", BOARD_ROOMS), "picture_rooms": await cat1.live("rooms", list(ROOM_LABEL), ROOM_LABEL)}}  # CAT1: Owner's order and names


@router.get("/used/{pid}", summary="Where a picture is used (boards, photo pools, fitted options) — shown before a move")
async def where(pid: str, user=Depends(mover)):
    await card("picture", pid)
    return {"used_in": await used_in(pid)}


@router.post("/move", summary="Move a board or picture card to another room / section (Owner, Designer). Label only; logged; 409 + used_in for a placed picture unless confirm")
async def move(b: MoveIn, user=Depends(mover)):
    m = await apply_move(b, user)
    return {"move": m, "message": f"Moved to {m['label']}"}


@router.post("/moves/{mid}/undo", summary="Undo a move: restores the previous room / section (Owner, Designer)")
async def undo(mid: str, user=Depends(mover)):
    m = await db.card_moves.find_one({"id": mid}, {"_id": 0})
    if not m:
        raise AppError(404, "Move not found")
    if m.get("undone_at"):
        raise AppError(400, "Already undone")
    back = {k: v for k, v in m["old"].items() if v is not None}
    gone = {k: 1 for k, v in m["old"].items() if v is None}  # the field wasn't there before the move
    await (db.boards if m["kind"] == "board" else db.pictures).update_one({"code" if m["kind"] == "board" else "id": m["card_id"]},
                                                                          {k: v for k, v in (("$set", back), ("$unset", gone)) if v})
    await db.card_moves.update_one({"id": mid}, {"$set": {"undone_at": now_iso(), "undone_by": user["name"]}})
    flush()
    return {"ok": True, "message": f"Back to {', '.join(ROOM_LABEL.get(v, v) or '—' for v in m['old'].values())}"}


@router.get("/moves", summary="Recently moved (Owner): the last 100 moves, newest first, with Undo state; optional card filter")
async def moves(card_id: Optional[str] = None, limit: int = Query(100, ge=1, le=100), user=Depends(owner)):
    q = {"card_id": card_id} if card_id else {}
    return {"moves": [m async for m in db.card_moves.find(q, {"_id": 0}).sort("at", -1).limit(limit)]}


class ReportIn(BaseModel):
    kind: Literal["board", "picture"]
    id: str
    suggested_room: Optional[str] = None
    note: Optional[str] = Field(None, max_length=280)


@router.post("/report", summary="Wrong room? Tell the studio — any signed-in staff; optional suggested room; queued for the Owner")
async def report(b: ReportIn, user=Depends(current_user)):
    c = await card(b.kind, b.id)
    r = {"id": uid()[:12], "kind": b.kind, "card_id": b.id, "title": c.get("name") or c.get("title") or b.id, "room_now": c.get("hero_room") or c.get("room_class"),
         "suggested_room": b.suggested_room, "note": b.note, "by": user["name"], "by_id": user["id"], "at": now_iso(), "status": "open"}
    await db.card_reports.insert_one(dict(r))
    return {"report": r, "message": "Thanks — the studio will check it"}


@router.get("/reports", summary="Reported cards (Owner): open reports by default")
async def reports(status: Literal["open", "moved", "dismissed", "all"] = "open", user=Depends(owner)):
    return {"reports": [r async for r in db.card_reports.find({} if status == "all" else {"status": status}, {"_id": 0}).sort("at", -1).limit(200)]}


class CloseIn(BaseModel):
    action: Literal["move", "dismiss"]
    room: Optional[str] = None
    section: Optional[str] = None
    confirm: bool = False


@router.post("/reports/{rid}", summary="Owner closes a report: Move (applies the move, as /move) or Dismiss; records who and when")
async def close(rid: str, b: CloseIn, user=Depends(owner)):
    r = await db.card_reports.find_one({"id": rid}, {"_id": 0})
    if not r or r["status"] != "open":
        raise AppError(404, "Open report not found")
    m = None
    if b.action == "move":
        m = await apply_move(MoveIn(kind=r["kind"], id=r["card_id"], room=b.room or r.get("suggested_room"), section=b.section, confirm=b.confirm, report_id=rid), user)
    await db.card_reports.update_one({"id": rid}, {"$set": {"status": "moved" if m else "dismissed", "closed_by": user["name"], "closed_at": now_iso(), "move_id": m and m["id"]}})
    return {"ok": True, "move": m, "message": f"Moved to {m['label']}" if m else "Report dismissed"}
