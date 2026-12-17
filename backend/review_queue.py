"""POL1 P1.3: the Owner's Needs-review queue for picture cards (ASSET1 A1.12 flags). It edits card metadata only, on fit_cards:
never placements (slots, option pictures, boards, posters, designs), meetings or Present. Every fill / confirm records who and when; undo restores."""
from typing import Any, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from asset1 import TAGS, _blank
from core import AppError, db, now_iso, owner_only

router = APIRouter(prefix="/api/asset1/review", tags=["POL1 picture-card review"])
owner = owner_only("Only the owner can review picture cards")
LISTS, NUMBERS = ("materials", "colours"), ("quality", "india_fit")
LIVE = {"archived": {"$ne": True}}


def gaps(c):
    return [f for f in TAGS if _blank(c.get(f)) or f in (c.get("needs_review") or [])]


async def vocab():
    out = {}
    for f in ("materials", "colours", "level", "style", "camera_angle"):
        out[f] = sorted(v for v in await db.fit_cards.distinct(f) if isinstance(v, str) and v)
    return out


def field_row(c, f, voc):
    v = c.get(f)
    return {"field": f, "label": f.replace("_", " ").capitalize(), "value": v, "blank": _blank(v), "flagged": f in (c.get("needs_review") or []),
            "type": "list" if f in LISTS else "number" if f in NUMBERS else "choice", "options": voc.get(f)}


async def pictures(ids):
    out = {}
    async for p in db.pictures.find({"id": {"$in": list(ids)}}, {"_id": 0, "id": 1, "display": 1, "asset_id": 1, "title": 1, "source": 1, "credit": 1, "status": 1}):
        out[p["id"]] = p
    return out


def item(c, p, voc):
    d = (p or {}).get("display") or {}
    return {"id": c["id"], "kind": c.get("kind"), "room": c.get("room"), "level": c.get("level"), "title": (p or {}).get("title") or ("VV Interio original" if c.get("kind") == "vv" else ""),
            "thumb": d.get("card") or d.get("src") or (f"/api/fit/vv/{c['id']}.jpg" if c.get("kind") == "vv" else None), "asset_id": (p or {}).get("asset_id"),
            "source": (p or {}).get("source") or c.get("source"), "credit": ((p or {}).get("credit") or {}).get("name") if isinstance((p or {}).get("credit"), dict) else None,
            "fields": [field_row(c, f, voc) for f in gaps(c)], "reviewed": c.get("field_reviews") or {}}


@router.get("", summary="POL1: picture cards with a blank or flagged field (Owner): picture + each such field, with the vocabulary to fill it")
async def queue(user=Depends(owner)):
    cards = [c async for c in db.fit_cards.find(LIVE, {"_id": 0}) if gaps(c)]
    pics, voc = await pictures(c["id"] for c in cards), await vocab()
    recent = [r async for r in db.card_reviews.find(LIVE, {"_id": 0}).sort("at", -1).limit(12)]
    return {"count": len(cards), "items": [item(c, pics.get(c["id"]), voc) for c in cards], "recent": recent}


class ReviewIn(BaseModel):
    field: str
    value: Optional[Any] = None
    confirm: bool = False


def clean(f, v, voc):
    if f in LISTS:
        vs = list(dict.fromkeys(str(x).strip() for x in (v or []) if str(x).strip()))
        bad = [x for x in vs if x not in voc[f]]
        if not vs or bad:
            raise AppError(400, f"Pick one or more {f} from the list" + (f" ({', '.join(bad)} is not on it)" if bad else ""), fields=["value"])
        return vs
    if f in NUMBERS:
        try:
            n = float(v)
        except (TypeError, ValueError):
            n = -1
        if not 0 <= n <= 1:
            raise AppError(400, "Give a number from 0 to 1", fields=["value"])
        return round(n, 3)
    if v not in voc[f]:
        raise AppError(400, f"Pick a {f.replace('_', ' ')} from the list", fields=["value"])
    return v


@router.post("/{cid}", summary="POL1: fill or confirm one field of a picture card (Owner). Saves who + when, clears that flag; metadata only, placements never change")
async def review(cid: str, b: ReviewIn, user=Depends(owner)):
    if b.field not in TAGS:
        raise AppError(400, "Unknown field", fields=["field"])
    c = await db.fit_cards.find_one({"id": cid, **LIVE}, {"_id": 0})
    if not c:
        raise AppError(404, "Picture card not found")
    old = c.get(b.field)
    if b.confirm:
        if _blank(old):
            raise AppError(400, "This field is blank: fill it instead", fields=["value"])
        new = old
    else:
        new = clean(b.field, b.value, await vocab())
    at = now_iso()
    log = {"card_id": cid, "field": b.field, "action": "confirm" if b.confirm else "fill", "old": old, "new": new, "was_flagged": b.field in (c.get("needs_review") or []),
           "by": user["name"], "at": at}
    await db.fit_cards.update_one({"id": cid}, {"$set": {b.field: new, f"field_reviews.{b.field}": {"by": user["name"], "at": at, "action": log["action"]}},
                                                "$pull": {"needs_review": b.field}})
    await db.card_reviews.insert_one(dict(log))
    c = await db.fit_cards.find_one({"id": cid}, {"_id": 0})
    left = gaps(c)
    return {"id": cid, "field": b.field, "saved": log["action"], "by": user["name"], "at": at, "left": left, "done": not left,
            "item": None if not left else item(c, (await pictures([cid])).get(cid), await vocab())}


@router.post("/{cid}/undo", summary="POL1: undo the latest review of this card, or of one field (?field=) (Owner): the old value and its flag come back")
async def undo(cid: str, field: Optional[str] = None, user=Depends(owner)):
    r = await db.card_reviews.find_one({"card_id": cid, "undone_at": None, **({"field": field} if field else {})}, {"_id": 0}, sort=[("at", -1)])
    if not r:
        raise AppError(404, "Nothing to undo on this card")
    f = r["field"]
    await db.card_reviews.update_one({"card_id": cid, "at": r["at"], "field": f}, {"$set": {"undone_at": now_iso(), "undone_by": user["name"]}})
    prev = await db.card_reviews.find_one({"card_id": cid, "field": f, "undone_at": None}, {"_id": 0}, sort=[("at", -1)])
    ops = {"$set": {f: r["old"], **({f"field_reviews.{f}": {"by": prev["by"], "at": prev["at"], "action": prev["action"]}} if prev else {})}}
    if not prev:
        ops["$unset"] = {f"field_reviews.{f}": ""}
    if r["was_flagged"]:
        ops["$addToSet"] = {"needs_review": f}
    await db.fit_cards.update_one({"id": cid}, ops)
    c = await db.fit_cards.find_one({"id": cid}, {"_id": 0})
    return {"id": cid, "field": f, "restored": r["old"], "left": gaps(c)}
