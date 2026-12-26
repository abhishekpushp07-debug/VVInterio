"""IND3 — InDesigns made for a flat (REQ-2870..2882). VV `vv_items` kind "indesign": a model's own (owner_kind model) or shared by its tower /
the project; name, category (Minimal / Modern / Luxe), story, one hero + room pictures tagged to space names. Max 20 per flat (own + shared).
Mirrors PAT1 (upload, order, replace, hide per flat, archive / restore, Undo via vv1 history) and plugs into MOD1 (mod1.PACK_HOOKS → pack["indesigns"])."""
import hashlib
from datetime import datetime, timedelta, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, UploadFile
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

import mod1
import vv1
from core import AppError, current_user, db, now_iso
from pat1 import key, owner_of, read_image
from sim1 import LIVE
from sites import uid

router = APIRouter(prefix="/api/vv", tags=["IND3 InDesigns for a flat"])
KIND, MAX, SPACE = "indesign", 20, "__indesign"
ALIVE = {"kind": KIND, "deleted_at": None}
CATS = ("Minimal", "Modern", "Luxe")
LIMIT = f"{MAX} InDesigns is the limit for a flat — hide or archive one first"
SRC = {"model": "This flat", "tower": "From tower", "project": "From project"}


def card(x, source="model"):
    return {"id": x["id"], "title": x.get("title") or "", "category": x.get("category"), "story": x.get("story") or "", "asset_id": x["asset_id"],
            "rooms": x.get("rooms") or [], "source": source, "label": SRC[source], "order": x.get("order", 0), "hidden_units": x.get("hidden_units") or [],
            "only_units": x.get("only_units") or [], "archived_at": x.get("archived_at"), "linked": bool(x.get("link_of"))}


async def model_set(m, archived=False):
    """The model's own InDesigns, then its tower's and the project's shared ones (links show their source's current content)."""
    import copy1
    q = {**ALIVE, "archived_at": {"$ne": None} if archived else None}
    own = [x async for x in db.vv_items.find({**q, "owner_kind": "model", "owner_id": m["id"]}, {"_id": 0}).sort("order", 1)]
    sh = [x async for x in db.vv_items.find({**q, "$or": [{"owner_kind": "tower", "owner_id": m["tower_id"]}, {"owner_kind": "project", "owner_id": m["site_id"]}]},
                                            {"_id": 0}).sort([("owner_kind", -1), ("order", 1)])]
    return [card(x, x["owner_kind"]) for x in await copy1.resolve_links(own + sh)]


def sees(c, unit):
    return unit not in c["hidden_units"] and unit in (c["only_units"] or [unit])


async def pack_rows(u, m, out):
    if m:
        out["indesigns"] = [{k: v for k, v in c.items() if k not in ("hidden_units", "only_units", "archived_at")} for c in await model_set(m) if sees(c, u["id"])][:MAX]


mod1.PACK_HOOKS.append(pack_rows)


async def flats_of(mid):
    return sorted([u async for u in db.units.find({"model_id": mid, **LIVE}, {"_id": 0, "id": 1, "number": 1})], key=lambda u: (len(u["number"]), u["number"]))


@router.get("/models/{mid}/indesigns", summary="IND3: this flat's (model's) InDesigns — own + shared from the tower / project, '3 / 20', archived apart")
async def model_list(mid: str, user=Depends(vv1.viewer)):
    m = await mod1.model(mid)
    live = await model_set(m)
    return {"items": live, "archived": await model_set(m, True), "count": len(live), "max": MAX, "categories": CATS, "can_edit": user["role"] in ("Owner", "Designer"),
            "spaces": [{"key": key(s["name"]), "name": s["name"]} for s in sorted(m.get("spaces") or [], key=lambda s: s["order"])], "flats": await flats_of(mid)}


@router.get("/shared/{kind}/{oid}/indesigns", summary="IND3: shared InDesigns of a tower or the project (shown on every flat below it)")
async def shared_list(kind: str, oid: str, user=Depends(vv1.viewer)):
    site_id, tower_id, _ = await owner_of(kind, oid)
    rows = [x async for x in db.vv_items.find({**ALIVE, "owner_kind": kind, "owner_id": oid}, {"_id": 0}).sort("order", 1)]
    names = {}
    async for m in db.models.find({"site_id": site_id, "deleted_at": None, **({"tower_id": tower_id} if tower_id else {})}, {"_id": 0, "spaces": 1}):
        for s in m.get("spaces") or []:
            names.setdefault(key(s["name"]), s["name"])
    live = [card(x, kind) for x in rows if not x.get("archived_at")]
    return {"items": live, "archived": [card(x, kind) for x in rows if x.get("archived_at")], "count": len(live), "max": MAX, "categories": CATS,
            "can_edit": user["role"] in ("Owner", "Designer"), "spaces": [{"key": k, "name": n} for k, n in names.items()], "flats": []}


async def room_left(owner_kind, oid, m=None):
    """How many more InDesigns fit: a model counts its own + shared; a tower / project counts its own and every model below it."""
    if owner_kind == "model":
        return MAX - len(await model_set(m))
    own = await db.vv_items.count_documents({**ALIVE, "owner_kind": owner_kind, "owner_id": oid, "archived_at": None})
    q = {"deleted_at": None, **({"tower_id": oid} if owner_kind == "tower" else {"site_id": oid})}
    worst = 0
    async for mm in db.models.find(q, {"_id": 0, "id": 1, "tower_id": 1, "site_id": 1}):
        worst = max(worst, len(await model_set(mm)))
    return MAX - max(own, worst)


async def put(f):
    data = await f.read(mod1.MAX + 1)
    if len(data) > mod1.MAX:
        raise AppError(400, f"{f.filename}: too large (max 25 MB)")
    a, why = await run_in_threadpool(read_image, (f.filename or "picture")[:120], data, "ind3", "InDesign")
    if why:
        raise AppError(400, f"{f.filename}: {why}")
    await db.assets.update_one({"id": a["id"]}, {"$setOnInsert": a}, upsert=True)
    return a["id"], hashlib.sha256(data).hexdigest(), (f.filename or "")[:120]


async def room_pics(files, spaces, names):
    out, seen = [], set()
    for f, sk in zip(files, spaces):
        aid, sha, _ = await put(f)
        if sha in seen:
            continue  # exact duplicate in the same upload
        seen.add(sha)
        out.append({"asset_id": aid, "sha": sha, "space_key": key(sk), "space": names.get(key(sk), sk)})
    return out


async def add(owner_kind, oid, site_id, tower_id, name, category, story, hero, rooms, room_spaces, names, user, m=None):
    if not (name or "").strip():
        raise AppError(400, "Give the InDesign a name", fields=["name"])
    if category and category not in CATS:
        raise AppError(400, "Category is Minimal, Modern or Luxe", fields=["category"])
    if len(room_spaces) != len(rooms):
        raise AppError(400, "Tag each room picture to a space", fields=["room_spaces"])
    if await room_left(owner_kind, oid, m) <= 0:
        raise AppError(409, LIMIT, code="indesign_limit")
    aid, sha, file = await put(hero)
    if await db.vv_items.find_one({**ALIVE, "owner_kind": owner_kind, "owner_id": oid, "sha": sha, "archived_at": None}, {"_id": 1}):
        raise AppError(409, "This hero picture is already an InDesign here — exact duplicate skipped", code="duplicate")
    n0 = await db.vv_items.count_documents({**ALIVE, "owner_kind": owner_kind, "owner_id": oid})
    d = {"id": uid(), "kind": KIND, "owner_kind": owner_kind, "owner_id": oid, "space_id": None, "space_key": SPACE, "site_id": site_id, "tower_id": tower_id,
         "asset_id": aid, "sha": sha, "file": file, "title": name.strip()[:120], "category": category or None, "story": (story or "").strip()[:600],
         "rooms": await room_pics(rooms, room_spaces, names), "order": n0, "hidden_units": [], "archived_at": None, "deleted_at": None,
         "created_by": user["name"], "created_at": now_iso()}
    await db.vv_items.insert_one(dict(d))
    d["undo_id"] = uid()
    await vv1.log(site_id, "indesigns", f"InDesign added: {d['title']}", user, tower_id, id=d["undo_id"], item_ids=[d["id"]], **({"model_id": oid} if owner_kind == "model" else {}),
                  undo_until=(datetime.now(timezone.utc) + timedelta(days=vv1.UNDO_DAYS)).isoformat())
    return d


@router.post("/models/{mid}/indesigns", summary="IND3 (Owner, Designer): add an InDesign — name, category, story, hero + room pictures tagged to spaces; max 20 per flat")
async def upload(mid: str, name: str = Form(...), category: Optional[str] = Form(None), story: Optional[str] = Form(None), hero: UploadFile = File(...),
                 rooms: List[UploadFile] = File(default=[]), room_spaces: List[str] = Form(default=[]), user=Depends(vv1.editor)):
    m = await mod1.model(mid)
    names = {key(s["name"]): s["name"] for s in m.get("spaces") or []}
    if any(key(s) not in names for s in room_spaces):
        raise AppError(400, "Tag room pictures to this flat's spaces", fields=["room_spaces"])
    d = await add("model", mid, m["site_id"], m["tower_id"], name, category, story, hero, rooms, room_spaces, names, user, m)
    return {"added": card(d), "undo_id": d["undo_id"], **await model_list(mid, user)}


@router.post("/shared/{kind}/{oid}/indesigns", summary="IND3 (Owner, Designer): add a shared InDesign on a tower / the project")
async def upload_shared(kind: str, oid: str, name: str = Form(...), category: Optional[str] = Form(None), story: Optional[str] = Form(None), hero: UploadFile = File(...),
                        rooms: List[UploadFile] = File(default=[]), room_spaces: List[str] = Form(default=[]), user=Depends(vv1.editor)):
    site_id, tower_id, _ = await owner_of(kind, oid)
    names = {key(s): s for s in room_spaces}
    d = await add(kind, oid, site_id, tower_id, name, category, story, hero, rooms, room_spaces, names, user)
    return {"added": card(d, kind), "undo_id": d["undo_id"], **await shared_list(kind, oid, user)}


async def item(iid):
    x = await db.vv_items.find_one({"id": iid, **ALIVE}, {"_id": 0})
    if not x:
        raise AppError(404, "InDesign not found")
    return x


async def say(x, text, user, **extra):
    await vv1.log(x["site_id"], "indesign", text, user, x.get("tower_id"), item_ids=[x["id"]], **extra)


class DetailsIn(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=120)
    category: Optional[str] = None
    story: Optional[str] = Field(None, max_length=600)


@router.patch("/indesigns/{iid}", summary="IND3: rename / category / story")
async def details(iid: str, b: DetailsIn, user=Depends(vv1.editor)):
    x = await item(iid)
    upd = b.model_dump(exclude_unset=True)
    if upd.get("category") and upd["category"] not in CATS:
        raise AppError(400, "Category is Minimal, Modern or Luxe", fields=["category"])
    upd = {k: (v.strip() if isinstance(v, str) else v) for k, v in upd.items()}
    await db.vv_items.update_one({"id": iid}, {"$set": {**upd, "updated_at": now_iso(), "updated_by": user["name"]}})
    await say(x, f"InDesign saved: {upd.get('title') or x['title']}", user)
    return card({**x, **upd}, x["owner_kind"])


@router.post("/indesigns/{iid}/replace", summary="IND3: replace the hero picture (keeps name, story, rooms, order)")
async def replace(iid: str, file: UploadFile = File(...), user=Depends(vv1.editor)):
    x = await item(iid)
    aid, sha, f = await put(file)
    await db.vv_items.update_one({"id": iid}, {"$set": {"asset_id": aid, "sha": sha, "file": f, "replaced_from": x["asset_id"], "updated_at": now_iso()}})
    await say(x, f"InDesign hero replaced: {x['title']}", user)
    return card({**x, "asset_id": aid}, x["owner_kind"])


@router.post("/indesigns/{iid}/rooms", summary="IND3: add room pictures (each tagged to a space); exact duplicates skipped")
async def add_rooms(iid: str, files: List[UploadFile] = File(...), spaces: List[str] = Form(...), user=Depends(vv1.editor)):
    x = await item(iid)
    if len(spaces) != len(files):
        raise AppError(400, "Tag each room picture to a space", fields=["spaces"])
    have = {r["sha"] for r in x.get("rooms") or []}
    new = [r for r in await room_pics(files, spaces, {key(s): s for s in spaces}) if r["sha"] not in have]
    await db.vv_items.update_one({"id": iid}, {"$push": {"rooms": {"$each": new}}})
    await say(x, f"InDesign {x['title']}: {len(new)} room picture(s) added", user)
    return card(await item(iid), x["owner_kind"])


@router.delete("/indesigns/{iid}/rooms/{n}", summary="IND3: remove one room picture (the file stays in storage)")
async def remove_room(iid: str, n: int, user=Depends(vv1.editor)):
    x = await item(iid)
    rs = list(x.get("rooms") or [])
    if not 0 <= n < len(rs):
        raise AppError(404, "No such room picture")
    gone = rs.pop(n)
    await db.vv_items.update_one({"id": iid}, {"$set": {"rooms": rs}})
    await say(x, f"InDesign {x['title']}: room picture removed ({gone.get('space')})", user)
    return card({**x, "rooms": rs}, x["owner_kind"])


class ArchiveIn(BaseModel):
    archived: bool = True


@router.post("/indesigns/{iid}/archive", summary="IND3: archive (Undo for 30 days in History) or restore — restore keeps the 20 limit")
async def archive(iid: str, b: ArchiveIn, user=Depends(vv1.editor)):
    x = await item(iid)
    if not b.archived:
        m = await db.models.find_one({"id": x["owner_id"]}, {"_id": 0}) if x["owner_kind"] == "model" else None
        if await room_left(x["owner_kind"], x["owner_id"], m) <= 0:
            raise AppError(409, LIMIT, code="indesign_limit")
    await db.vv_items.update_one({"id": iid}, {"$set": {"archived_at": now_iso() if b.archived else None, "archived_by": user["name"] if b.archived else None}})
    cid = uid()
    extra = {"undo_until": (datetime.now(timezone.utc) + timedelta(days=vv1.UNDO_DAYS)).isoformat(), "undo": "archive"} if b.archived else {}
    await vv1.log(x["site_id"], "indesigns" if b.archived else "indesign", f"InDesign {'archived' if b.archived else 'restored'}: {x['title']}", user, x.get("tower_id"),
                  id=cid, item_ids=[iid], **extra)
    return {"id": iid, "archived": b.archived, "undo_id": cid if b.archived else None}


class HideIn(BaseModel):
    unit_ids: List[str] = Field(min_length=1, max_length=500)
    hidden: bool = True


@router.post("/indesigns/{iid}/hide", summary="IND3: hide from chosen flats (their meetings leave it out) or show again")
async def hide(iid: str, b: HideIn, user=Depends(vv1.editor)):
    x = await item(iid)
    await db.vv_items.update_one({"id": iid}, {"$addToSet": {"hidden_units": {"$each": b.unit_ids}}} if b.hidden else {"$pull": {"hidden_units": {"$in": b.unit_ids}}})
    codes = sorted([u["number"] async for u in db.units.find({"id": {"$in": b.unit_ids}}, {"_id": 0, "number": 1})])
    await say(x, f"InDesign {x['title']} {'hidden from' if b.hidden else 'shown again on'} {', '.join(codes)}", user)
    return card(await item(iid), x["owner_kind"])


class OrderIn(BaseModel):
    ids: List[str] = Field(min_length=1, max_length=MAX)


async def reorder(owner_kind, oid, ids):
    for i, iid in enumerate(ids):
        await db.vv_items.update_one({"id": iid, **ALIVE, "owner_kind": owner_kind, "owner_id": oid}, {"$set": {"order": i}})


@router.put("/models/{mid}/indesigns/order", summary="IND3: order of this flat's own InDesigns (shared ones follow)")
async def order(mid: str, b: OrderIn, user=Depends(vv1.editor)):
    m = await mod1.model(mid)
    await reorder("model", mid, b.ids)
    await vv1.log(m["site_id"], "indesign", f"{m['name']}: InDesigns reordered", user, m["tower_id"])
    return await model_list(mid, user)


@router.put("/shared/{kind}/{oid}/indesigns/order", summary="IND3: order of a tower's / the project's shared InDesigns")
async def order_shared(kind: str, oid: str, b: OrderIn, user=Depends(vv1.editor)):
    site_id, tower_id, name = await owner_of(kind, oid)
    await reorder(kind, oid, b.ids)
    await vv1.log(site_id, "indesign", f"{name}: shared InDesigns reordered", user, tower_id)
    return await shared_list(kind, oid, user)


async def undo_items(x, user):
    """vv1.undo for kind 'indesigns': an add is removed (files kept), an archive is restored."""
    if x.get("undo") == "archive":
        r = await db.vv_items.update_many({"id": {"$in": x["item_ids"]}, "deleted_at": None}, {"$set": {"archived_at": None, "archived_by": None}})
    else:
        r = await db.vv_items.update_many({"id": {"$in": x["item_ids"]}, "deleted_at": None}, {"$set": {"deleted_at": now_iso(), "deleted_by": user["name"], "deleted_by_undo": x["id"]}})
    return {"message": f"{r.modified_count} InDesign{'s' if r.modified_count != 1 else ''} {'restored' if x.get('undo') == 'archive' else 'removed'}"}


vv1.UNDO_HOOKS["indesigns"] = undo_items


async def is_on():
    """IND4 step 0: IND3's UI ("InDesigns for this flat", "Made for your flat") is switched OFF while IND4 replaces it."""
    return bool((await db.settings.find_one({"id": "ind3"}, {"_id": 0, "on": 1}) or {}).get("on"))


@router.get("/ind3/settings", summary="IND3: is the per-flat InDesigns UI on (default OFF — replaced by IND4)")
async def ind3_settings(user=Depends(current_user)):
    return {"on": await is_on()}


async def made_for(uid_, fam_rooms):
    """Meeting: this flat's uploaded InDesigns in order, each like a style — hero, story, a tour of the family's rooms (pictures matched by room name)."""
    import present2
    if not await is_on():
        return []
    p = uid_ and await present2.unit_pack(uid_)
    rows = (p or {}).get("indesigns") or []
    by = {key(r.get("name")): r for r in fam_rooms}
    out = []
    for x in rows:
        tour = []
        for i, r in enumerate(x["rooms"]):
            fr = by.get(r["space_key"]) or next((v for k, v in by.items() if k and (k in r["space_key"] or r["space_key"] in k)), None)
            tour.append({"n": i, "asset_id": r["asset_id"], "room": r.get("space") or (fr or {}).get("name"), "room_id": (fr or {}).get("room_id"), "key": f"design:ind3-{x['id']}-r{i}"})
        out.append({"id": x["id"], "key": f"design:ind3-{x['id']}", "name": x["title"], "category": x.get("category"), "story": x.get("story"), "hero": {"asset_id": x["asset_id"]},
                    "rooms": sorted(tour, key=lambda t: t["room_id"] is None), "source": x["label"]})
    return out


@router.get("/families/{fid}/made", summary="IND3 (meeting): the flat's 'Made for your flat' InDesigns for the InDesign chapter (Vibe Board tab)")
async def family_made(fid: str, unit_id: str, user=Depends(current_user)):
    f = await db.projects.find_one({"id": fid, "flats.unit_id": unit_id}, {"_id": 0, "id": 1})
    if not f:
        raise AppError(404, "Flat not found for this family")
    return {"made": await made_for(unit_id, [])}
