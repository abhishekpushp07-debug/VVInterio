"""Cycle 10a — Rights page (REQ-545): Owner marks supplied catalogue images Public / private in bulk with confirmation + audit.
Public-eligible rule (used by the public website next slice): AI images generated for VV (approved editorial board images,
approved concepts) are eligible by rule; supplied catalogue images only when explicitly marked Public here."""
import re
import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field

from core import AppError, db, now_iso
from routes_studio import roles_only

router = APIRouter(prefix="/api/rights")
owner = roles_only(["Owner"], "Only the owner can change image rights")
SUPPLIED = ["wholeflat", "ceiling", "upload"]
AUD = {"Public", "Private"}


async def public_eligible(asset_id):
    a = await db.assets.find_one({"id": asset_id}, {"_id": 0, "source": 1, "audience": 1, "meta": 1})
    if not a:
        return False
    if a["source"] == "editorial":
        return bool(await db.boards.find_one({"type": "editorial", "images": {"$elemMatch": {"asset_id": asset_id, "approved": True}}}, {"_id": 1}))
    if a["source"] == "concept":
        return bool(await db.concepts.find_one({"status": "approved", "images.asset_id": asset_id}, {"_id": 1}))
    return a["source"] in SUPPLIED and a.get("audience") == "Public"


def item_match(family=None, room=None, theme=None, q=None):
    m = {"source": {"$ne": "concept"}, "images.0": {"$exists": True}}
    if family:
        m["family"] = family
    if room:
        m["rooms"] = room
    if theme:
        m["approved_themes"] = theme
    if q and q.strip():
        m["search_text"] = {"$regex": re.escape(q.strip().lower())}
    return m


def pipeline(m, audience=None):
    p = [{"$match": m}, {"$project": {"_id": 0, "key": 1, "title": 1, "family": 1, "family_name": 1, "rooms": 1, "approved_themes": 1, "images": 1}},
         {"$unwind": "$images"}, {"$lookup": {"from": "assets", "localField": "images.asset_id", "foreignField": "id", "as": "a"}}, {"$unwind": "$a"},
         {"$match": {"a.source": {"$in": SUPPLIED}, **({"a.audience": "Public"} if audience == "Public" else {"a.audience": {"$ne": "Public"}} if audience == "Private" else {})}}]
    return p


@router.get("/images", summary="Owner: supplied catalogue images with filters (family, room, theme, audience, q); paged")
async def images(family: Optional[str] = None, room: Optional[str] = None, theme: Optional[str] = None, audience: Optional[str] = None, q: Optional[str] = None,
                 page: int = Query(1, ge=1), page_size: int = Query(48, ge=1, le=96), user=Depends(owner)):
    if audience and audience not in AUD:
        raise AppError(400, "Audience is Public or Private")
    p = pipeline(item_match(family, room, theme, q), audience)
    p += [{"$sort": {"key": 1}}, {"$group": {"_id": "$a.id", "x": {"$first": "$$ROOT"}}}, {"$replaceRoot": {"newRoot": "$x"}}, {"$sort": {"family": 1, "key": 1, "a.id": 1}}]
    facet = [{"$facet": {"rows": [{"$skip": (page - 1) * page_size}, {"$limit": page_size}], "total": [{"$count": "n"}],
                         "pub": [{"$match": {"a.audience": "Public"}}, {"$count": "n"}]}}]
    r = (await db.items.aggregate(p + facet).to_list(1))[0]
    rows = [{"asset_id": x["a"]["id"], "item_key": x["key"], "title": x["title"], "family": x.get("family_name") or x["family"], "rooms": x.get("rooms") or [],
             "themes": x.get("approved_themes") or [], "role": x["images"].get("role"), "audience": x["a"].get("audience") or "Private", "source": x["a"]["source"]} for x in r["rows"]]
    total = (r["total"] or [{"n": 0}])[0]["n"]
    return {"items": rows, "total": total, "public": (r["pub"] or [{"n": 0}])[0]["n"], "page": page, "pages": max(1, -(-total // page_size))}


@router.get("/summary", summary="Owner: rule summary — AI images eligible by rule, supplied images Public vs private")
async def summary(user=Depends(owner)):
    ed = await db.boards.aggregate([{"$match": {"type": "editorial"}}, {"$unwind": "$images"}, {"$match": {"images.approved": True}}, {"$count": "n"}]).to_list(1)
    return {"ai_editorial_eligible": (ed or [{"n": 0}])[0]["n"], "ai_concepts_eligible": await db.concepts.count_documents({"status": "approved"}),
            "supplied_public": await db.assets.count_documents({"source": {"$in": SUPPLIED}, "audience": "Public"}),
            "supplied_private": await db.assets.count_documents({"source": {"$in": SUPPLIED}, "audience": {"$ne": "Public"}}),
            "rule": "AI images generated for VV Interio (approved editorial board images, approved concepts) are Public-eligible by rule; supplied catalogue images stay private until marked Public here."}


class BulkIn(BaseModel):
    audience: str
    confirm_count: Optional[int] = Field(default=None, ge=1)
    preview: bool = False
    asset_ids: Optional[List[str]] = Field(default=None, max_length=5000)
    filter: Optional[dict] = None


@router.post("/bulk", summary="Owner: bulk Mark Public / Make private; confirm_count must equal the number of images changed; one audit row per image")
async def bulk(b: BulkIn, user=Depends(owner)):
    if b.audience not in AUD:
        raise AppError(400, "Choose Mark Public or Make private")
    if b.asset_ids:
        rows = [x async for x in db.items.aggregate(pipeline({**item_match(), "images.asset_id": {"$in": list(set(b.asset_ids))}}))]
        rows = [x for x in rows if x["a"]["id"] in set(b.asset_ids)]
        if len({x["a"]["id"] for x in rows}) != len(set(b.asset_ids)):
            raise AppError(400, "Only supplied catalogue images can be changed here")
    elif b.filter is not None:
        f = {k: b.filter.get(k) for k in ("family", "room", "theme", "q")}
        rows = [x async for x in db.items.aggregate(pipeline(item_match(**f)))]
    else:
        raise AppError(400, "Choose images or a filter")
    seen, todo = set(), []
    for x in rows:
        if x["a"]["id"] not in seen and (x["a"].get("audience") == "Public") != (b.audience == "Public"):
            seen.add(x["a"]["id"])
            todo.append(x)
    if b.preview:
        return {"would_change": len(todo), "audience": b.audience}
    if b.confirm_count != len(todo):
        raise AppError(409, f"Confirm {len(todo)} images — the selection changed", code="count_mismatch")
    batch, now = uuid.uuid4().hex[:12], now_iso()
    for x in todo:
        await db.assets.update_one({"id": x["a"]["id"]}, {"$set": {"audience": b.audience, "rights_by": user["name"], "rights_at": now}})
    if todo:
        await db.rights_audit.insert_many([{"id": uuid.uuid4().hex, "batch": batch, "asset_id": x["a"]["id"], "item_key": x["key"], "from": x["a"].get("audience") or "Private",
                                            "to": b.audience, "by": user["name"], "at": now} for x in todo])
    from public_site import invalidate
    invalidate()
    return {"changed": len(todo), "batch": batch, "audience": b.audience}


@router.get("/audit", summary="Owner: recent rights changes (one row per image)")
async def audit(limit: int = Query(50, ge=1, le=500), user=Depends(owner)):
    return {"rows": [r async for r in db.rights_audit.find({}, {"_id": 0}).sort("at", -1).limit(limit)]}
