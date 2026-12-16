import re
import uuid
from typing import Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field

from core import MB_VISIBLE, AppError, current_user, db, fold, ist_label, now_iso

router = APIRouter(prefix="/api", tags=["library"], dependencies=[Depends(current_user)])
INTERNAL_READERS = ("Owner", "Designer", "Estimator")


async def strip_internal(it, user):
    if it.get("field_values") and user["role"] not in INTERNAL_READERS:
        cat = await db.categories.find_one({"id": it.get("category_id")}, {"_id": 0, "fields": 1}) or {}
        hidden = {f["id"] for f in cat.get("fields", []) if f.get("internal")}
        it["field_values"] = {k: v for k, v in it["field_values"].items() if k not in hidden}
    return it
THEMES = {"minimal", "modern", "royal", "unassigned"}
CARD_FIELDS = {"_id": 0, "id": 1, "key": 1, "title": 1, "family": 1, "family_name": 1, "source_room": 1, "form": 1,
               "finish": 1, "theme": 1, "status": 1, "hero_asset": 1, "image_count": 1, "collection": 1,
               "approved_themes": 1, "hidden_public": 1, "images.focal": 1}


@router.get("/library/families", summary="Family navigator with item counts")
async def families():
    counts = {r["_id"]: r["n"] async for r in db.items.aggregate([{"$match": {"status": {"$ne": "draft"}, "category_retired": {"$ne": True}}}, {"$group": {"_id": "$family", "n": {"$sum": 1}}}])}
    rows = [f async for f in db.families.find({}, {"_id": 0, "key": 1, "name": 1, "parent": 1, "origin": 1, "order": 1,
                                                   "aliases": 1, "source_count": 1, "collections": 1}).sort("order", 1)]
    for f in rows:
        f["count"] = counts.get(f["key"], 0)
    return {"families": rows, "total": sum(counts.values())}


@router.get("/library/rooms", summary="Source rooms with counts")
async def rooms(family: Optional[str] = None):
    match = {"family": family, "status": {"$ne": "draft"}} if family else {"status": {"$ne": "draft"}}
    rows = [{"room": r["_id"], "count": r["n"]} async for r in db.items.aggregate(
        [{"$match": match}, {"$unwind": "$rooms"}, {"$group": {"_id": "$rooms", "n": {"$sum": 1}}}, {"$sort": {"_id": 1}}])]
    return {"rooms": rows}


@router.get("/library/items", summary="Library grid (paged); filters: family, theme, room, q")
async def items(family: Optional[str] = None, theme: str = "all", room: Optional[str] = None, q: Optional[str] = None,
                page: int = Query(1, ge=1), page_size: int = Query(24, ge=1, le=60)):
    query = {"status": {"$ne": "draft"}, "category_retired": {"$ne": True}}
    if family:
        query["family"] = family
    theme = theme.lower()
    if theme != "all":
        if theme not in THEMES:
            raise AppError(400, "Unknown theme filter")
        if theme == "unassigned":
            query["$or"] = [{"approved_themes": {"$exists": False}}, {"approved_themes": {"$size": 0}}]
        else:
            query["approved_themes"] = theme
    if room:
        query["rooms"] = room
    if q and q.strip():
        query["search_text"] = {"$regex": re.escape(fold(q))}
    total = await db.items.count_documents(query)
    cur = db.items.find(query, CARD_FIELDS).sort([("family_order", 1), ("family", 1), ("_id", 1)]).skip((page - 1) * page_size).limit(page_size)
    return {"items": [i async for i in cur], "total": total, "page": page, "page_size": page_size,
            "pages": max(1, -(-total // page_size))}


@router.get("/library/items/{key:path}", summary="Item detail by original key, e.g. sofas:1")
async def item(key: str, user=Depends(current_user)):
    it = await db.items.find_one({"key": key}, {"_id": 0, "search_text": 0})
    if not it:
        raise AppError(404, "Design not found")
    await strip_internal(it, user)
    fam = await db.families.find_one({"key": it["family"]}, {"_id": 0, "name": 1, "aliases": 1, "parent": 1})
    it["family_info"] = fam
    return it


@router.get("/library/checklist", summary="Planning checklist (14 groups / 50 questions)")
async def checklist():
    groups = [g async for g in db.checklist.find({}, {"_id": 0}).sort("order", 1)]
    return {"groups": groups, "questions": sum(len(g["lines"]) for g in groups)}


@router.get("/library/proposed-families", summary="72 proposed families")
async def proposed():
    return {"families": [p async for p in db.proposed_families.find({}, {"_id": 0}).sort("code", 1)]}


@router.get("/library/boards", summary="Mood boards; optional collection filter")
async def boards(collection: Optional[str] = None):
    q = {**MB_VISIBLE, **({"collection": collection} if collection else {})}
    rows = [b async for b in db.boards.find(q, {"_id": 0}).sort("code", 1)]
    cols = await db.boards.distinct("collection")
    return {"boards": rows, "collections": cols, "total": len(rows)}


@router.get("/library/guides", summary="Room guides with linked proposed families")
async def guides():
    prop = {p["code"]: p async for p in db.proposed_families.find({}, {"_id": 0, "code": 1, "name": 1, "state": 1, "theme_briefs": 1})}
    rows = []
    async for g in db.guides.find({}, {"_id": 0}).sort("order", 1):
        g["linked"] = [prop.get(c, {"code": c, "name": None, "state": "Not imported yet"}) for c in g["proposed_families"]]
        rows.append(g)
    return {"guides": rows}


@router.get("/free/refs", summary="Free starter library: room references (kind=room) or swatches (kind=swatch)")
async def free_refs(kind: str = "room"):
    rows = [r async for r in db.free_refs.find({"kind": kind}, {"_id": 0}).sort("code", 1)]
    return {"refs": rows, "total": len(rows)}


@router.get("/free/refs/{code}", summary="One free reference")
async def free_ref(code: str):
    r = await db.free_refs.find_one({"code": code.upper()}, {"_id": 0})
    if not r:
        raise AppError(404, "Reference not found")
    return r


@router.get("/free/models", summary="16 CC0 3D models (files not supplied)")
async def models():
    return {"models": [m async for m in db.free_models.find({}, {"_id": 0}).sort("code", 1)]}


class IdeaIn(BaseModel):
    code: str = Field(max_length=10)
    note: str = Field(default="", max_length=2000)


@router.get("/ideas", summary="My ideas (current staff member)")
async def my_ideas(user=Depends(current_user)):
    rows = [i async for i in db.ideas.find({"user_id": user["id"]}, {"_id": 0}).sort("created_at", -1)]
    refs = {r["code"]: r async for r in db.free_refs.find({"code": {"$in": [i["code"] for i in rows]}},
                                                           {"_id": 0, "code": 1, "name": 1, "asset_id": 1, "kind": 1})}
    for i in rows:
        i["ref"] = refs.get(i["code"])
        i["created_label"] = ist_label(i["created_at"])
    return {"ideas": rows}


@router.post("/ideas", summary="Save an idea note on a free reference")
async def save_idea(body: IdeaIn, user=Depends(current_user)):
    if not body.note.strip():
        raise AppError(400, "Write a note before saving the idea", fields=["note"])
    if not await db.free_refs.find_one({"code": body.code.upper()}):
        raise AppError(404, "Reference not found")
    doc = {"id": uuid.uuid4().hex, "user_id": user["id"], "code": body.code.upper(), "note": body.note.strip(), "created_at": now_iso()}
    await db.ideas.insert_one(dict(doc))
    doc.pop("user_id")
    return doc


@router.delete("/ideas/{idea_id}", summary="Remove one of my ideas")
async def delete_idea(idea_id: str, user=Depends(current_user)):
    r = await db.ideas.delete_one({"id": idea_id, "user_id": user["id"]})
    if not r.deleted_count:
        raise AppError(404, "Idea not found")
    return {"ok": True}
