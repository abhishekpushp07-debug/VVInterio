"""IND4 — "Home ♥": custom InDesign boards per space of a VV flat (model) (REQ-2900..2920). `vv_items` kind "board" (own per model space, like PAT1),
max 20 per space; upload pictures or a PDF through the shared PDF2 cutter (target "boards"); name / order / replace / move / hide / archive, each with Undo.
Meeting: InDesign → "Home ♥" (spaces vertical, boards horizontal) next to "World of Vibes"; a board heart is a look of its space (key hboard:<id>)."""
from datetime import datetime, timedelta, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, File, UploadFile
from pydantic import BaseModel, Field

import mod1
import vv1
from core import AppError, current_user, db, now_iso
from pat1 import key, space_of, store
from sim1 import LIVE
from sites import uid

router = APIRouter(prefix="/api/vv", tags=["IND4 Home ♥ custom InDesign boards"])
KIND, MAX = "board", 20
ALIVE = {"kind": KIND, "deleted_at": None}
LIMIT = "20 boards is the limit for a space"


def until():
    return (datetime.now(timezone.utc) + timedelta(days=vv1.UNDO_DAYS)).isoformat()


def card(x):
    return {"id": x["id"], "asset_id": x["asset_id"], "title": x.get("title") or "", "order": x.get("order", 0), "hidden_units": x.get("hidden_units") or [],
            "archived_at": x.get("archived_at"), "from_pdf": x.get("from_pdf"), "space_id": x.get("space_id"), "key": f"hboard:{x['id']}",
            **({"only_units": x["only_units"]} if x.get("only_units") else {})}


async def space_sets(m, archived=False):
    """space_id → the space's own boards in order (COPY1 links show their source's current picture)."""
    import copy1
    out = {}
    async for x in db.vv_items.find({**ALIVE, "archived_at": {"$ne": None} if archived else None, "owner_kind": "model", "owner_id": m["id"]}, {"_id": 0}).sort("order", 1):
        out.setdefault(x["space_id"], []).append(x)
    return {k: [card(x) for x in await copy1.resolve_links(v)] for k, v in out.items()}


def sees(c, unit):
    return unit not in c["hidden_units"] and unit in (c.get("only_units") or [unit])


async def pack_rows(u, m, out):
    if not m:
        return
    sets = await space_sets(m)
    for s in out["spaces"]["list"]:
        s["boards"] = [{k: v for k, v in c.items() if k not in ("hidden_units", "only_units", "archived_at")} for c in sets.get(s["id"], []) if sees(c, u["id"])]


mod1.PACK_HOOKS.append(pack_rows)


@router.get("/models/{mid}/boards", summary="IND4: 'Upload custom InDesigns' — every space of the flat with its boards ('n / 20'), archived apart")
async def model_boards(mid: str, user=Depends(vv1.viewer)):
    m = await mod1.model(mid)
    live, arch = await space_sets(m), await space_sets(m, archived=True)
    units = sorted([u async for u in db.units.find({"model_id": mid, **LIVE}, {"_id": 0, "id": 1, "number": 1})], key=lambda u: (len(u["number"]), u["number"]))
    return {"spaces": [{"id": s["id"], "name": s["name"], "items": live.get(s["id"], []), "archived": arch.get(s["id"], []), "count": len(live.get(s["id"], [])), "max": MAX}
                       for s in sorted(m.get("spaces") or [], key=lambda s: s["order"])],
            "flats": units, "max": MAX, "can_edit": user["role"] in ("Owner", "Designer")}


async def add_items(files, m, s, user, label=None):
    """Pictures (UploadFiles or PDF2's (name, bytes, extra)) → boards of space s, in order; exact duplicates in the space skipped; up to 20."""
    stored = await store(files)
    have = await db.vv_items.find({**ALIVE, "owner_kind": "model", "owner_id": m["id"], "space_id": s["id"], "archived_at": None}, {"_id": 0, "sha": 1}).to_list(100)
    shas = {h.get("sha") for h in have}
    refused, keep, slots = [], [], [None] * len(stored)
    for i, (n, a, why, x) in enumerate(stored):
        if why:
            refused.append({"name": n, "reason": why, "slot": i})
        elif x["sha"] in shas:
            refused.append({"name": n, "reason": f"Already in {s['name']}", "slot": i, "duplicate": True})
        else:
            shas.add(x["sha"])
            keep.append((i, n, a, x))
    room = max(0, MAX - len(have))
    over = keep[room:]
    keep = keep[:room]
    refused += [{"name": n, "reason": LIMIT, "slot": i, "limit": True} for i, n, _, _ in over]
    n0 = await db.vv_items.count_documents({**ALIVE, "owner_kind": "model", "owner_id": m["id"], "space_id": s["id"]})
    docs = []
    for j, (i, n, a, x) in enumerate(keep):
        await db.assets.update_one({"id": a["id"]}, {"$setOnInsert": a}, upsert=True)
        slots[i] = uid()
        docs.append({"id": slots[i], "kind": KIND, "owner_kind": "model", "owner_id": m["id"], "space_id": s["id"], "space_key": key(s["name"]), "site_id": m["site_id"],
                     "tower_id": m["tower_id"], "asset_id": a["id"], "file": n, "title": x.pop("title", "") or "", **x, "order": n0 + j, "hidden_units": [],
                     "archived_at": None, "deleted_at": None, "created_by": user["name"], "created_at": now_iso()})
    cid = None
    if docs:
        await db.vv_items.insert_many([dict(d) for d in docs])
        cid = uid()
        await vv1.log(m["site_id"], "boards", f"{m['name']} · {s['name']}: {len(docs)} board{'s' if len(docs) != 1 else ''} added{label or ''}", user, m["tower_id"], id=cid,
                      item_ids=[d["id"] for d in docs], model_id=m["id"], undo_until=until())
    msg = f"{LIMIT} — {len(over)} not added" if over else None
    return {"added": len(docs), "refused": refused, "slots": slots, "limit_message": msg, "undo_id": cid}


@router.post("/models/{mid}/spaces/{sid}/boards", summary="IND4: add pictures (JPG / PNG / WebP, many at once, ≤ 25 MB) as boards of a space — max 20; duplicates skipped")
async def upload(mid: str, sid: str, files: List[UploadFile] = File(...), user=Depends(vv1.editor)):
    m = await mod1.model(mid)
    out = await add_items(files, m, space_of(m, sid), user)
    return {**out, **await model_boards(mid, user)}


async def item(iid):
    x = await db.vv_items.find_one({"id": iid, **ALIVE}, {"_id": 0})
    if not x:
        raise AppError(404, "Board not found")
    return x


async def change(x, text, user, prev, **extra):
    """Each single-board change is logged with what it replaced, so History's Undo puts it back."""
    cid = uid()
    await vv1.log(x["site_id"], "boards", text, user, x.get("tower_id"), id=cid, item_ids=[x["id"]], model_id=x["owner_id"], undo="set", prev={x["id"]: prev},
                  undo_until=until(), **extra)
    return cid


class DetailsIn(BaseModel):
    title: str = Field(..., max_length=120)


@router.patch("/boards/{iid}", summary="IND4: name a board (Undo)")
async def details(iid: str, b: DetailsIn, user=Depends(vv1.editor)):
    x = await item(iid)
    t = " ".join(b.title.split())
    await db.vv_items.update_one({"id": iid}, {"$set": {"title": t, "updated_at": now_iso(), "updated_by": user["name"]}})
    cid = await change(x, f"Board named: {t or '(no name)'}", user, {"title": x.get("title") or ""})
    return {**card({**x, "title": t}), "undo_id": cid}


@router.post("/boards/{iid}/replace", summary="IND4: replace a board's picture — keeps its name, space and order (Undo)")
async def replace(iid: str, file: UploadFile = File(...), user=Depends(vv1.editor)):
    x = await item(iid)
    (n, a, why, extra), = await store([file])
    if why:
        raise AppError(400, why)
    await db.assets.update_one({"id": a["id"]}, {"$setOnInsert": a}, upsert=True)
    await db.vv_items.update_one({"id": iid}, {"$set": {"asset_id": a["id"], "file": n, "sha": extra["sha"], "updated_at": now_iso()}})
    cid = await change(x, f"Board picture replaced{': ' + x['title'] if x.get('title') else ''}", user, {k: x.get(k) for k in ("asset_id", "file", "sha")})
    return {**card({**x, "asset_id": a["id"]}), "undo_id": cid}


class MoveIn(BaseModel):
    space_id: str


@router.post("/boards/{iid}/move", summary="IND4: move a board to another space of the flat (last in that space; refused when it already has 20) (Undo)")
async def move(iid: str, b: MoveIn, user=Depends(vv1.editor)):
    x = await item(iid)
    m = await mod1.model(x["owner_id"])
    s = space_of(m, b.space_id)
    if s["id"] == x["space_id"]:
        raise AppError(400, "The board is already in this space")
    if await db.vv_items.count_documents({**ALIVE, "owner_kind": "model", "owner_id": m["id"], "space_id": s["id"], "archived_at": None}) >= MAX:
        raise AppError(409, f"{LIMIT} — {s['name']} is full", code="board_limit")
    n = await db.vv_items.count_documents({**ALIVE, "owner_kind": "model", "owner_id": m["id"], "space_id": s["id"]})
    await db.vv_items.update_one({"id": iid}, {"$set": {"space_id": s["id"], "space_key": key(s["name"]), "order": n}})
    cid = await change(x, f"Board moved to {s['name']}", user, {k: x.get(k) for k in ("space_id", "space_key", "order")})
    return {**card({**x, "space_id": s["id"]}), "undo_id": cid}


class ArchiveIn(BaseModel):
    archived: bool = True


@router.post("/boards/{iid}/archive", summary="IND4: archive a board (Undo / restore for 30 days) or restore it (keeps the 20 limit)")
async def archive(iid: str, b: ArchiveIn, user=Depends(vv1.editor)):
    x = await item(iid)
    if not b.archived and await db.vv_items.count_documents({**ALIVE, "owner_kind": "model", "owner_id": x["owner_id"], "space_id": x["space_id"], "archived_at": None}) >= MAX:
        raise AppError(409, f"{LIMIT} — archive another one first", code="board_limit")
    await db.vv_items.update_one({"id": iid}, {"$set": {"archived_at": now_iso() if b.archived else None, "archived_by": user["name"] if b.archived else None}})
    cid = await change(x, f"Board {'archived' if b.archived else 'restored'}{': ' + x['title'] if x.get('title') else ''}", user, {"archived_at": x.get("archived_at")})
    return {"id": iid, "archived": b.archived, "undo_id": cid}


class HideIn(BaseModel):
    unit_ids: List[str] = Field(min_length=1, max_length=500)
    hidden: bool = True


@router.post("/boards/{iid}/hide", summary="IND4: hide a board from chosen flats (their meeting leaves it out) or show it again (Undo)")
async def hide(iid: str, b: HideIn, user=Depends(vv1.editor)):
    x = await item(iid)
    op = {"$addToSet": {"hidden_units": {"$each": b.unit_ids}}} if b.hidden else {"$pull": {"hidden_units": {"$in": b.unit_ids}}}
    await db.vv_items.update_one({"id": iid}, op)
    codes = sorted([u["number"] async for u in db.units.find({"id": {"$in": b.unit_ids}}, {"_id": 0, "number": 1})])
    cid = await change(x, f"Board {'hidden from' if b.hidden else 'shown again on'} {', '.join(codes)}", user, {"hidden_units": x.get("hidden_units") or []})
    return {**card(await item(iid)), "undo_id": cid}


class OrderIn(BaseModel):
    ids: List[str] = Field(min_length=1, max_length=MAX)


@router.put("/models/{mid}/spaces/{sid}/boards/order", summary="IND4: save the order of a space's boards (Undo)")
async def order(mid: str, sid: str, b: OrderIn, user=Depends(vv1.editor)):
    m = await mod1.model(mid)
    s = space_of(m, sid)
    before = {x["id"]: {"order": x.get("order", 0)} async for x in db.vv_items.find({**ALIVE, "owner_kind": "model", "owner_id": mid, "space_id": sid}, {"_id": 0, "id": 1, "order": 1})}
    for i, iid in enumerate(b.ids):
        await db.vv_items.update_one({"id": iid, **ALIVE, "owner_kind": "model", "owner_id": mid, "space_id": sid}, {"$set": {"order": i}})
    cid = uid()
    await vv1.log(m["site_id"], "boards", f"{m['name']} · {s['name']}: boards reordered", user, m["tower_id"], id=cid, item_ids=list(before), model_id=mid, undo="set", prev=before,
                  undo_until=until())
    return {**await model_boards(mid, user), "undo_id": cid}


async def undo_items(x, user):
    """vv1.undo for kind 'boards': an add is removed (files kept, PDF pictures can be added again); a single change is put back as it was."""
    if x.get("undo") == "set":
        for iid, prev in (x.get("prev") or {}).items():
            await db.vv_items.update_one({"id": iid}, {"$set": prev})
        return {"message": "Undone"}
    r = await db.vv_items.update_many({"id": {"$in": x["item_ids"]}, "deleted_at": None}, {"$set": {"deleted_at": now_iso(), "deleted_by": user["name"], "deleted_by_undo": x["id"]}})
    await db.pdf_candidates.update_many({"item_id": {"$in": x["item_ids"]}, "status": "added"}, {"$set": {"status": "candidate", "item_id": None}})
    return {"message": f"{r.modified_count} board{'s' if r.modified_count != 1 else ''} removed"}


vv1.UNDO_HOOKS["boards"] = undo_items


async def home_of(uid_):
    """Meeting 'Home ♥': the flat's spaces (model order) that have boards, each with its boards in order."""
    import present2
    p = uid_ and await present2.unit_pack(uid_)
    return [{"id": s["id"], "name": s["name"], "boards": s["boards"]} for s in ((p or {}).get("spaces") or {}).get("list", []) if s.get("boards")]


@router.get("/families/{fid}/home-boards", summary="IND4 (meeting): InDesign → 'Home ♥' — spaces with boards; empty → the tab is hidden")
async def family_boards(fid: str, unit_id: str, user=Depends(current_user)):
    if not await db.projects.find_one({"id": fid, "flats.unit_id": unit_id}, {"_id": 1}):
        raise AppError(404, "Flat not found for this family")
    return {"spaces": await home_of(unit_id)}


async def convert_ind3(user_name="IND4 migration"):
    """REQ-2919: IND3 room pictures on non-test flats → boards of their space (returns the count)."""
    n = 0
    async for x in db.vv_items.find({"kind": "indesign", "owner_kind": "model", "deleted_at": None}, {"_id": 0}):
        site = await db.sites.find_one({"id": x["site_id"]}, {"_id": 0, "test": 1, "name": 1})
        if (site or {}).get("test") or str((site or {}).get("name", "")).lower().startswith("uitest"):
            continue
        m = await db.models.find_one({"id": x["owner_id"]}, {"_id": 0})
        for r in x.get("rooms") or []:
            s = next((s for s in (m or {}).get("spaces") or [] if key(s["name"]) == r.get("space_key")), None)
            if not s or await db.vv_items.count_documents({**ALIVE, "owner_kind": "model", "owner_id": m["id"], "space_id": s["id"], "archived_at": None}) >= MAX:
                continue
            o = await db.vv_items.count_documents({**ALIVE, "owner_kind": "model", "owner_id": m["id"], "space_id": s["id"]})
            await db.vv_items.insert_one({"id": uid(), "kind": KIND, "owner_kind": "model", "owner_id": m["id"], "space_id": s["id"], "space_key": key(s["name"]), "site_id": m["site_id"],
                                          "tower_id": m["tower_id"], "asset_id": r["asset_id"], "sha": r.get("sha"), "file": "", "title": x.get("title") or "", "order": o,
                                          "hidden_units": [], "archived_at": None, "deleted_at": None, "created_by": user_name, "created_at": now_iso(), "from_ind3": x["id"]})
            n += 1
    return n
