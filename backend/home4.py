"""HOME H4: the paired TV follows the presenter's Home design (REQ-3069/3094/3095; the TV shows the site only — no ♥, notes or staff controls)."""
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from typing import Optional

import home1
from core import AppError, db, now_iso

router = APIRouter(prefix="/api", tags=["HOME4 Home on the TV"])


class TvStateIn(BaseModel):
    link: str = Field(min_length=8, max_length=2000)
    space: Optional[str] = Field(default=None, max_length=120)
    title: Optional[str] = Field(default=None, max_length=160)


async def _home(sid):
    s = await db.present_sessions.find_one({"id": sid}, {"_id": 0, "unit_id": 1, "ended_at": 1})
    if not s:
        raise AppError(404, "Meeting not found")
    return s, await home1.resolve(await home1.session_model(sid))


def same_site(link, h):
    try:
        url, origin = home1.clean_link(link)
    except AppError:
        return None
    return url if h and origin == h["origin"] else None


@router.put("/home4/{sid}/tv-state", summary="HOME4: the design the presenter's Home site is on (from its VV Connect `state`); the paired TV opens the same link")
async def tv_state(sid: str, b: TvStateIn, user=Depends(home1.viewer)):
    s, h = await _home(sid)
    if s.get("ended_at"):
        raise AppError(409, "This meeting has ended")
    link = same_site(b.link, h)
    if not link:
        raise AppError(400, "That design isn't on this meeting's Home site")
    await db.present_sessions.update_one({"id": sid}, {"$set": {"home_tv": {"link": link, "space": b.space, "title": b.title, "at": now_iso()}}, "$inc": {"seq": 1}})
    return {"ok": True}


async def tv_home(s):
    """What the TV shows on Home: the site address + the presenter's latest design link (same origin only). None = no Home here."""
    if not s.get("unit_id"):
        return None
    h = await home1.resolve(await home1.session_model(s["id"]))
    if not h:
        return None
    hs = s.get("home_tv") or {}
    link = same_site(hs.get("link") or "", h)
    return {"url": h["url"], "origin": h["origin"], "connected": h["connected"], "link": link, "at": link and hs.get("at")}
