import uuid
from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from core import AppError, current_user, db, now_iso
from routes_studio import roles_only
from slots import BLOCK, branch, hm, settings

router = APIRouter(prefix="/api", tags=["branches, availability & visit settings"])
STAFF = roles_only(["Owner", "Consultant", "Front desk"], "Only the owner, consultants or front desk can manage visits")
OWNER = roles_only(["Owner"], "Only the owner can change visit settings")


# ---------- staff: settings, branches, availability ----------
@router.get("/visit-settings", summary="Visit settings: durations (min), hold minutes, horizon, slot step")
async def get_settings(user=Depends(current_user)):
    return await settings()


class DurIn(BaseModel):
    showroom: int = Field(ge=15, le=240)
    site: int = Field(ge=15, le=240)
    video: int = Field(ge=15, le=240)


@router.put("/visit-settings", summary="Owner: change visit durations (multiples of 15 min)")
async def put_settings(b: DurIn, user=Depends(OWNER)):
    d = b.model_dump()
    if any(v % BLOCK for v in d.values()):
        raise AppError(400, "Durations must be in steps of 15 minutes", fields=[k for k, v in d.items() if v % BLOCK])
    await db.visit_settings.update_one({"id": "default"}, {"$set": {"durations": d, "updated_at": now_iso(), "updated_by": user["name"]}})
    return await settings()


@router.get("/branches", summary="Branches with business hours (Mon…Sun), holidays and meeting rooms")
async def branches(user=Depends(current_user)):
    return {"branches": [b async for b in db.branches.find({}, {"_id": 0}).sort("created_at", 1)]}


class Hours(BaseModel):
    open: str = Field(pattern=r"^\d{2}:\d{2}$")
    close: str = Field(pattern=r"^\d{2}:\d{2}$")


class Holiday(BaseModel):
    date: str
    label: str = Field(default="Holiday", max_length=60)


class Room(BaseModel):
    id: Optional[str] = None
    name: str = Field(min_length=1, max_length=60)


class BranchIn(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    address: str = Field(default="", max_length=300)
    city: str = Field(default="", max_length=60)
    map_url: str = Field(default="", max_length=300)
    hours: list[Optional[Hours]] = Field(min_length=7, max_length=7)
    holidays: list[Holiday] = Field(default_factory=list)
    rooms: list[Room] = Field(default_factory=list)
    active: bool = True


def clean_branch(b: BranchIn):
    if b.map_url and not b.map_url.startswith("https://"):
        raise AppError(400, "Map links must start with https://", fields=["map_url"])
    for h in b.hours:
        if h and hm(h.open) >= hm(h.close):
            raise AppError(400, "Closing time must be after opening time", fields=["hours"])
    for h in b.holidays:
        try:
            date.fromisoformat(h.date)
        except ValueError:
            raise AppError(400, "Holiday dates must be YYYY-MM-DD", fields=["holidays"])
    return {**b.model_dump(exclude={"rooms"}), "rooms": [{"id": r.id or "room-" + uuid.uuid4().hex[:8], "name": r.name.strip()} for r in b.rooms]}


@router.post("/branches", summary="Owner: add a branch")
async def add_branch(b: BranchIn, user=Depends(OWNER)):
    doc = {"id": "branch-" + uuid.uuid4().hex[:8], "test": False, "created_at": now_iso(), **clean_branch(b)}
    await db.branches.insert_one(dict(doc))
    return await branches(user)


@router.put("/branches/{bid}", summary="Owner: update branch name, address, hours, holidays, rooms")
async def put_branch(bid: str, b: BranchIn, user=Depends(OWNER)):
    r = await db.branches.update_one({"id": bid}, {"$set": {**clean_branch(b), "updated_at": now_iso()}})
    if not r.matched_count:
        raise AppError(404, "Branch not found")
    return await branches(user)


@router.get("/availability", summary="Consultant weekly availability (Mon…Sun) and leave per branch")
async def availability(user=Depends(STAFF)):
    users = {u["id"]: u for u in [x async for x in db.users.find({"role": {"$in": ["Consultant", "Owner"]}, "active": True}, {"_id": 0, "id": 1, "name": 1, "role": 1})]}
    rows = {a["user_id"]: a async for a in db.availability.find({}, {"_id": 0})}
    return {"people": [{"user_id": uid, "name": u["name"], "role": u["role"], **(rows.get(uid) or {"branch_id": None, "weekly": [None] * 7, "leave": []})} for uid, u in users.items()]}


class Window(BaseModel):
    from_: str = Field(alias="from", pattern=r"^\d{2}:\d{2}$")
    to: str = Field(pattern=r"^\d{2}:\d{2}$")


class Leave(BaseModel):
    from_: str = Field(alias="from")
    to: str
    note: str = Field(default="", max_length=80)


class AvailIn(BaseModel):
    branch_id: str
    weekly: list[Optional[Window]] = Field(min_length=7, max_length=7)
    leave: list[Leave] = Field(default_factory=list)


@router.put("/availability/{uid}", summary="Owner (or the consultant for themself): weekly hours + leave")
async def put_avail(uid: str, b: AvailIn, user=Depends(STAFF)):
    if user["role"] != "Owner" and user["id"] != uid:
        raise AppError(403, "You can only change your own availability")
    await branch(b.branch_id)
    for w in b.weekly:
        if w and hm(w.from_) >= hm(w.to):
            raise AppError(400, "End time must be after start time", fields=["weekly"])
    for lv in b.leave:
        try:
            if date.fromisoformat(lv.from_) > date.fromisoformat(lv.to):
                raise AppError(400, "Leave must end on or after it starts", fields=["leave"])
        except ValueError:
            raise AppError(400, "Leave dates must be YYYY-MM-DD", fields=["leave"])
    doc = {"user_id": uid, "branch_id": b.branch_id, "weekly": [w and {"from": w.from_, "to": w.to} for w in b.weekly],
           "leave": [{"from": lv.from_, "to": lv.to, "note": lv.note} for lv in b.leave], "updated_at": now_iso(), "updated_by": user["name"]}
    await db.availability.update_one({"user_id": uid}, {"$set": doc, "$setOnInsert": {"id": f"avail-{uid}"}}, upsert=True)
    return await availability(user)
