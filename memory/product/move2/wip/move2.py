"""MOVE2 M1 — "Where is this used" for a picture, a room board or a Specific item (read only; any staff).
Lists room boards, vibe boards, designs, Specific places (with how many flats see them), family hearts and books."""
from typing import Literal

from fastapi import APIRouter, Depends

from core import AppError, current_user, db
import cardmove
import spec1

router = APIRouter(prefix="/api/move2", tags=["MOVE2 tidy-up tools"])


async def hearts_and_books(ids):
    """Families that hearted any of these ids (Inspiration hearts or a loved design picture) and families whose chosen design shows one."""
    ids = [i for i in ids if i]
    pipe = [{"$match": {"sels": {"$exists": True}, "archived": {"$ne": True}}},
            {"$project": {"id": 1, "s": {"$objectToArray": "$sels"}}}, {"$unwind": "$s"},
            {"$project": {"id": 1, "h": {"$objectToArray": {"$ifNull": ["$s.v.insp_hearts", {}]}}, "r": {"$objectToArray": {"$ifNull": ["$s.v.pic_reactions", {}]}},
                          "style": "$s.v.chosen.style_id"}},
            {"$project": {"id": 1, "style": 1,
                          "hit": {"$or": [{"$gt": [{"$size": {"$filter": {"input": "$h", "cond": {"$or": [{"$in": ["$$this.v.id", ids]},
                                                                                                          {"$in": [{"$arrayElemAt": [{"$split": ["$$this.k", ":"]}, -1]}, ids]}]}}}}, 0]},
                                          {"$gt": [{"$size": {"$filter": {"input": "$r", "cond": {"$and": [{"$in": ["$$this.v.picture_id", ids]}, {"$eq": ["$$this.v.value", "love"]}]}}}}, 0]}]}}},
            {"$match": {"$or": [{"hit": True}, {"style": {"$ne": None}}]}}]
    hearted, chose = set(), {}
    async for x in db.projects.aggregate(pipe):
        if x.get("hit"):
            hearted.add(x["id"])
        if x.get("style"):
            chose.setdefault(x["style"], set()).add(x["id"])
    return hearted, chose


async def designs_with(ids):
    out = []
    async for s in db.indesign_styles.find({}, {"_id": 0, "id": 1, "name": 1, "code": 1, "hero": 1, "rooms": 1, "status": 1}):
        rooms = [r for r, v in (s.get("rooms") or {}).items() if set(v or []) & set(ids)]
        if s.get("hero") in ids or rooms:
            out.append({"where": "Design", "code": s.get("code") or s["id"], "id": s["id"], "name": s.get("name"),
                        "as": "hero" if s.get("hero") in ids else "room picture", "rooms": rooms})
    return out


async def vibe_with(pids=(), codes=()):
    q = [{"rows.pictures.picture_id": {"$in": list(pids)}}] if pids else []
    q += [{"source_code": {"$in": list(codes)}}] if codes else []
    if not q:
        return []
    return [{"where": "Vibe board", "code": v["id"], "name": v.get("title"), "as": "source board" if v.get("source_code") in codes else "row picture", "status": v.get("status")}
            async for v in db.vibe_boards.find({"$or": q, "status": "approved"}, {"_id": 0, "id": 1, "title": 1, "source_code": 1, "status": 1})]


async def places_of(items):
    names = {}
    for k, coll in (("flat", "units"), ("tower", "towers"), ("project", "sites")):
        ids = [i["place_id"] for i in items if i["place_kind"] == k]
        if ids:
            async for p in db[coll].find({"id": {"$in": ids}}, {"_id": 0, "id": 1, "name": 1, "number": 1, "unit_no": 1}):
                names[p["id"]] = p.get("name") or p.get("number") or p.get("unit_no") or p["id"]
    return [{"where": "Specific", "code": i["id"], "name": f"{i['place_kind'].title()} {names.get(i['place_id'], i['place_id'])}", "as": i.get("name") or "Specific item",
             "flats": await spec1.shown_count(i)} for i in items]


@router.get("/where/{kind}/{iid}", summary="MOVE2 M1: where a picture, room board or Specific item is used (any staff; read only)")
async def where(kind: Literal["picture", "board", "specific"], iid: str, user=Depends(current_user)):
    if kind == "picture":
        p = await db.pictures.find_one({"id": iid}, {"_id": 0, "id": 1, "title": 1, "asset_id": 1, "sha256": 1})
        if not p:
            raise AppError(404, "Picture not found")
        title, ids = p.get("title"), [iid]
        rb = [u for u in await cardmove.used_in(iid)]
        same = {"archived_at": None, "$or": [{"asset_id": p["asset_id"]}] + ([{"sha256": p["sha256"]}] if p.get("sha256") else [])} if p.get("asset_id") else None
        spec = [i async for i in db.spec_items.find(same, {"_id": 0})] if same else []
        vb = await vibe_with(pids=[iid])
    elif kind == "board":
        b = await db.boards.find_one({"code": iid}, {"_id": 0, "code": 1, "name": 1, "id": 1})
        if not b:
            raise AppError(404, "Board not found")
        title, ids, rb, spec = b.get("name"), [iid, b.get("id")], [], []
        vb = await vibe_with(codes=[iid])
    else:
        it = await db.spec_items.find_one({"id": iid}, {"_id": 0})
        if not it:
            raise AppError(404, "Specific item not found")
        title, ids, rb, vb = it.get("name"), [iid], [], []
        spec = [it]
    designs = await designs_with(ids) if kind == "picture" else []
    hearted, chose = await hearts_and_books(ids)
    books = set(hearted) | {f for d in designs for f in chose.get(d["id"], ())}
    uses = rb + vb + designs + await places_of(spec)
    counts = {"room_boards": len(rb), "vibe_boards": len(vb), "designs": len(designs), "specific": len(spec),
              "specific_flats": sum(u.get("flats") or 0 for u in uses if u["where"] == "Specific"), "hearts": len(hearted), "books": len(books)}
    return {"kind": kind, "id": iid, "title": title, "uses": uses, "counts": counts,
            "used": bool(rb or vb or designs or spec or hearted)}
