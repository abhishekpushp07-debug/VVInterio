"""Cycle 10.3 slice 2 · Offers (F-66): Owner CRUD with start / end, eligible societies + levels; live countdown; expired offers vanish."""
import uuid
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from core import AppError, current_user, db, ist_label, now_iso
from routes_studio import roles_only

router = APIRouter(prefix="/api", tags=["offers"])
OWNER = roles_only(["Owner"], "Only the owner can manage offers")
LEVELS = ("minimal", "modern", "royal")


class OfferIn(BaseModel):
    title: str = Field(min_length=3, max_length=80)
    terms: str = Field(default="", max_length=600)
    start: str = Field(description="ISO date-time (UTC or with offset)")
    end: str
    societies: list[str] = Field(default_factory=list, description="site ids; empty = all societies")
    levels: list[str] = Field(default_factory=list, description="minimal / modern / royal; empty = all")
    active: bool = True


def clean(b: OfferIn):
    try:
        s, e = datetime.fromisoformat(b.start), datetime.fromisoformat(b.end)
    except ValueError:
        raise AppError(400, "Pick a start and an end time", fields=["start", "end"])
    if not s.tzinfo or not e.tzinfo:
        raise AppError(400, "Times need a time zone", fields=["start"])
    if e <= s:
        raise AppError(400, "The offer must end after it starts", fields=["end"])
    if set(b.levels) - set(LEVELS):
        raise AppError(400, "Levels are minimal, modern or royal", fields=["levels"])
    return {**b.model_dump(), "start": s.astimezone(timezone.utc).isoformat(), "end": e.astimezone(timezone.utc).isoformat()}


def view(o):
    return {**o, "start_label": ist_label(o["start"]), "end_label": ist_label(o["end"]),
            "state": "Expired" if o["end"] <= now_iso() else "Scheduled" if o["start"] > now_iso() else "Live" if o.get("active") else "Off"}


@router.get("/offers", summary="All offers with state (Live / Scheduled / Expired / Off)")
async def offers(user=Depends(current_user)):
    return {"offers": [view(o) async for o in db.offers.find({"archived": {"$ne": True}}, {"_id": 0}).sort("end", -1)]}


@router.post("/offers", summary="Owner: create an offer")
async def add(b: OfferIn, user=Depends(OWNER)):
    await db.offers.insert_one({"id": uuid.uuid4().hex, **clean(b), "created_at": now_iso(), "created_by": user["name"]})
    return await offers(user)


@router.put("/offers/{oid}", summary="Owner: edit an offer")
async def put(oid: str, b: OfferIn, user=Depends(OWNER)):
    if not (await db.offers.update_one({"id": oid}, {"$set": {**clean(b), "updated_at": now_iso()}})).matched_count:
        raise AppError(404, "Offer not found")
    return await offers(user)


@router.delete("/offers/{oid}", summary="Owner: delete an offer")
async def delete(oid: str, user=Depends(OWNER)):
    await db.offers.delete_one({"id": oid})
    return await offers(user)


async def live_for(fam: dict) -> Optional[dict]:
    """Best live offer for a family: matches one of its societies (or all) and its chosen level (or all); soonest-ending first."""
    sites = set()
    for fl in fam.get("flats", []):
        u = await db.units.find_one({"id": fl.get("unit_id")}, {"_id": 0, "site_id": 1})
        if u:
            sites.add(u["site_id"])
    lv = None
    try:
        from selection import chosen_rev, context
        rev = await chosen_rev((await context(fam["id"], None))["sel"])
        lv = ((rev or {}).get("theme") or "").lower() or None
    except Exception:
        lv = None
    now = now_iso()
    async for o in db.offers.find({"archived": {"$ne": True}, "active": True, "start": {"$lte": now}, "end": {"$gt": now}}, {"_id": 0}).sort("end", 1):
        if o.get("demo") and not fam.get("demo"):
            continue
        if (not o["societies"] or sites & set(o["societies"])) and (not o["levels"] or (lv and lv in o["levels"])):
            return {"id": o["id"], "title": o["title"], "terms": o["terms"], "end": o["end"], "end_label": ist_label(o["end"])}
    return None


@router.get("/families/{fid}/offer", summary="Live offer for this family (or null) — countdown target `end`")
async def family_offer(fid: str, user=Depends(current_user)):
    f = await db.projects.find_one({"id": fid, "kind": "family"}, {"_id": 0})
    if not f:
        raise AppError(404, "Family not found")
    return {"offer": await live_for(f)}
