"""PAT1 — Patterns per space (REQ-1660..1677). VV module's own collection `vv_items` (kind "pattern" now; Phase 4 adds kind "product").
An item belongs to a model's space (owner_kind model + space_id) or is shared by a tower / the project for a space name (owner_kind tower | project + space_key).
Plugs into MOD1 through mod1.CHECK_HOOKS (min 3 per space) and mod1.PACK_HOOKS (patterns in a flat's pack); Undo through vv1.undo."""
import asyncio
import hashlib
import io
from datetime import datetime, timedelta, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, File, UploadFile
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

import mod1
import vv1
from core import AppError, db, now_iso
from sim1 import LIVE
from sites import uid

router = APIRouter(prefix="/api/vv", tags=["PAT1 patterns"])
KIND, MIN, MAX = "pattern", 3, 10
OK_EXT = {"jpg": "image/jpeg", "jpeg": "image/jpeg", "png": "image/png", "webp": "image/webp"}
SRC = {"model": "Model", "tower": "From tower", "project": "From project"}
ALIVE = {"kind": KIND, "deleted_at": None}


def key(name):
    return " ".join((name or "").lower().split())


def card(x, source="model", default=False):
    return {"id": x["id"], "asset_id": x["asset_id"], "title": x.get("title") or "", "notes": x.get("notes") or "", "source": source, "label": SRC[source],
            "default": default, "order": x.get("order", 0), "hidden_units": x.get("hidden_units") or [], "archived_at": x.get("archived_at"),
            "from_pdf": x.get("from_pdf"), **({"only_units": x["only_units"], "label": f"Only {len(x['only_units'])} flat{'s' if len(x['only_units']) != 1 else ''}"} if x.get("only_units") else {})}


async def space_sets(m, archived=False):
    """space_id → ordered items: the model's own, then the tower's and the project's shared ones for that space name."""
    q = {**ALIVE, "archived_at": {"$ne": None} if archived else None}
    own, shared = {}, {}
    async for x in db.vv_items.find({**q, "owner_kind": "model", "owner_id": m["id"]}, {"_id": 0}).sort("order", 1):
        own.setdefault(x["space_id"], []).append(x)
    async for x in db.vv_items.find({**q, "$or": [{"owner_kind": "tower", "owner_id": m["tower_id"]}, {"owner_kind": "project", "owner_id": m["site_id"]}]}, {"_id": 0}).sort("order", 1):
        shared.setdefault((x["owner_kind"], x["space_key"]), []).append(x)
    import copy1
    for d in (own, shared):  # COPY1: linked items show their source's current picture + details
        for k in d:
            d[k] = await copy1.resolve_links(d[k])
    defaults = m.get("pattern_defaults") or {}
    out = {}
    for s in sorted(m.get("spaces") or [], key=lambda s: s["order"]):
        rows = ([(x, "model") for x in own.get(s["id"], [])] + [(x, k) for k in ("tower", "project") for x in shared.get((k, key(s["name"])), [])])[:None if archived else MAX]
        mark = defaults.get(s["id"]) if any(x["id"] == defaults.get(s["id"]) for x, _ in rows) else None
        out[s["id"]] = [card(x, src, x["id"] == mark) for x, src in rows]
        if out[s["id"]] and not mark and not archived:
            out[s["id"]][0]["first"] = True  # no mark → the first in order is the default ("First pattern")
            out[s["id"]][0]["default"] = True
    return out


# ---------- MOD1 hooks ----------
async def check_rows(m):
    sets = await space_sets(m)
    short = [s for s in sorted(m.get("spaces") or [], key=lambda s: s["order"]) if len(sets.get(s["id"], [])) < MIN]
    if not m.get("spaces"):
        return []
    if not short:
        return [{"key": "patterns", "ok": True, "missing": f"Every space has {MIN} patterns", "required": False}]
    return [{"key": f"patterns:{s['id']}", "ok": False, "missing": f"{s['name']}: {len(sets.get(s['id'], []))} of min {MIN} patterns", "required": False,  # FIX1: advice
             "gap": f"{s['name']}: add {MIN - len(sets.get(s['id'], []))} more pattern{'s' if MIN - len(sets.get(s['id'], [])) != 1 else ''}", "target": f"space-{s['id']}"}
            for s in short]


async def pack_rows(u, m, out):
    if not m:
        return
    sets = await space_sets(m)
    for s in out["spaces"]["list"]:
        s["patterns"] = [{k: v for k, v in c.items() if k not in ("hidden_units", "only_units")} for c in sets.get(s["id"], [])
                         if u["id"] not in c["hidden_units"] and u["id"] in (c.get("only_units") or [u["id"]])]  # COPY1: flat-level additions


mod1.CHECK_HOOKS.append(check_rows)
mod1.PACK_HOOKS.append(pack_rows)


# ---------- reading ----------
def space_of(m, sid):
    s = next((x for x in m.get("spaces") or [] if x["id"] == sid), None)
    if not s:
        raise AppError(404, "Space not found")
    return s


@router.get("/models/{mid}/patterns", summary="PAT1: patterns of every space of a model ('2 / 10'), default marked, archived ones apart")
async def model_patterns(mid: str, user=Depends(vv1.viewer)):
    m = await mod1.model(mid)
    live, arch = await space_sets(m), await space_sets(m, archived=True)
    units = sorted([u async for u in db.units.find({"model_id": mid, **LIVE}, {"_id": 0, "id": 1, "number": 1})], key=lambda u: (len(u["number"]), u["number"]))
    return {"spaces": [{"id": s["id"], "name": s["name"], "size": {k: s.get(k) for k in ("size_l", "size_w", "unit")}, "items": live.get(s["id"], []), "archived": arch.get(s["id"], []),
                        "count": len(live.get(s["id"], [])), "min": MIN, "max": MAX} for s in sorted(m.get("spaces") or [], key=lambda s: s["order"])],
            "flats": units, "can_edit": user["role"] in ("Owner", "Designer"), "status": m["status"]}


async def owner_of(kind, oid):
    if kind == "tower":
        t = await vv1.tower(oid)
        return t["site_id"], oid, t["name"]
    if kind == "project":
        s = await vv1.project(oid)
        return s["id"], None, s["name"]
    raise AppError(404, "Unknown owner")


@router.get("/shared/{kind}/{oid}/patterns", summary="PAT1: shared patterns of a tower or the project, by space name")
async def shared_patterns(kind: str, oid: str, user=Depends(vv1.viewer)):
    site_id, tower_id, _ = await owner_of(kind, oid)
    q = {"site_id": site_id, "deleted_at": None, **({"tower_id": tower_id} if tower_id else {})}
    names = {key(n): n for n in mod1.SUGGEST}
    async for m in db.models.find(q, {"_id": 0, "spaces": 1}):
        for s in m.get("spaces") or []:
            names.setdefault(key(s["name"]), s["name"])
    rows = {}
    async for x in db.vv_items.find({**ALIVE, "owner_kind": kind, "owner_id": oid}, {"_id": 0}).sort("order", 1):
        rows.setdefault(x["space_key"], []).append(x)
    return {"spaces": [{"key": k, "name": names.get(k, k), "items": [card(x, kind) for x in rows.get(k, []) if not x.get("archived_at")],
                        "archived": [card(x, kind) for x in rows.get(k, []) if x.get("archived_at")], "count": sum(not x.get("archived_at") for x in rows.get(k, [])), "max": MAX}
                       for k in list(names) + [k for k in rows if k not in names]], "can_edit": user["role"] in ("Owner", "Designer")}


# ---------- upload ----------
def read_image(name, data, source="pat1", label="Pattern"):
    """Blocking: refuse HEIC / non-pictures, then Object Storage original + thumbnails."""
    from PIL import Image
    from media import make_asset
    ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
    if ext in ("heic", "heif") or data[4:12] in (b"ftypheic", b"ftypheix", b"ftypmif1", b"ftyphevc"):
        return None, "Save it as JPG"
    try:
        im = Image.open(io.BytesIO(data))
        fmt = (im.format or "").lower()
    except Exception:  # noqa: BLE001
        return None, "Not a picture"
    mime = {"jpeg": "image/jpeg", "png": "image/png", "webp": "image/webp"}.get(fmt)
    if not mime:
        return None, "Save it as JPG" if fmt in ("heif", "heic") else "Not a picture"
    import supa1
    return make_asset(source, f"{source}/{uid()}", data, mime, {"label": label, "file": name}, put=supa1.asset_put(source)), None


async def store(files):
    """UploadFiles, or (name, bytes, extra fields) from PDF2."""
    datas = [f if isinstance(f, tuple) else ((f.filename or "picture").strip()[:120], await f.read(mod1.MAX + 1), {}) for f in files]
    res = await asyncio.gather(*(run_in_threadpool(read_image, n, d) if len(d) <= mod1.MAX else asyncio.sleep(0, (None, "Too large (max 25 MB)")) for n, d, _ in datas))
    return [(n, a, why, {**x, "sha": hashlib.sha256(d).hexdigest()}) for (n, d, x), (a, why) in zip(datas, res)]


async def add_items(files, base, room, user, site_id, tower_id, label):
    stored = await store(files)
    refused = [{"name": n, "reason": why, "slot": i} for i, (n, _, why, _) in enumerate(stored) if why]
    good = [(i, n, a, x) for i, (n, a, why, x) in enumerate(stored) if not why]
    keep = good[:max(0, room)]
    refused += [{"name": n, "reason": f"{label} already has {MAX} patterns", "slot": i} for i, n, _, _ in good[len(keep):]]
    slots = [None] * len(stored)
    n0 = await db.vv_items.count_documents({**base, "deleted_at": None})
    docs = []
    for i, (k, n, a, x) in enumerate(keep):
        await db.assets.update_one({"id": a["id"]}, {"$setOnInsert": a}, upsert=True)
        slots[k] = uid()
        docs.append({"id": slots[k], **base, "kind": KIND, "site_id": site_id, "tower_id": tower_id, "asset_id": a["id"], "file": n, "title": "", "notes": "", **x,
                     "order": n0 + i, "hidden_units": [], "archived_at": None, "deleted_at": None, "created_by": user["name"], "created_at": now_iso()})
    if docs:
        await db.vv_items.insert_many([dict(d) for d in docs])
        await vv1.log(site_id, "patterns", f"{label}: {len(docs)} pattern{'s' if len(docs) != 1 else ''} added", user, tower_id, item_ids=[d["id"] for d in docs],
                      **({"model_id": base["owner_id"]} if base["owner_kind"] == "model" else {}),
                      undo_until=(datetime.now(timezone.utc) + timedelta(days=vv1.UNDO_DAYS)).isoformat())
    return {"added": len(docs), "refused": refused, "slots": slots}


@router.post("/models/{mid}/spaces/{sid}/patterns", summary="PAT1: add pictures (JPG / PNG / WebP, many at once) as patterns of a space — max 10 incl. shared; HEIC → 'Save it as JPG'")
async def upload(mid: str, sid: str, files: List[UploadFile] = File(...), user=Depends(vv1.editor)):
    m = await mod1.model(mid)
    s = space_of(m, sid)
    have = len((await space_sets(m)).get(sid, []))
    out = await add_items(files, {"owner_kind": "model", "owner_id": mid, "space_id": sid, "space_key": key(s["name"])}, MAX - have, user, m["site_id"], m["tower_id"],
                          f"{s['name']}")
    return {**out, **await model_patterns(mid, user)}


@router.post("/shared/{kind}/{oid}/patterns", summary="PAT1: add shared patterns for a space name on a tower or the project (shown on matching spaces 'From tower' / 'From project')")
async def upload_shared(kind: str, oid: str, space: str, files: List[UploadFile] = File(...), user=Depends(vv1.editor)):
    site_id, tower_id, _ = await owner_of(kind, oid)
    k = key(space)
    if not k:
        raise AppError(400, "Choose a space")
    have = await db.vv_items.count_documents({**ALIVE, "owner_kind": kind, "owner_id": oid, "space_key": k, "archived_at": None})
    out = await add_items(files, {"owner_kind": kind, "owner_id": oid, "space_id": None, "space_key": k}, MAX - have, user, site_id, tower_id, space.strip())
    return {**out, **await shared_patterns(kind, oid, user)}


# ---------- one pattern ----------
async def item(iid):
    x = await db.vv_items.find_one({"id": iid, **ALIVE}, {"_id": 0})
    if not x:
        raise AppError(404, "Pattern not found")
    return x


async def say(x, text, user, **extra):
    await vv1.log(x["site_id"], "pattern", text, user, x.get("tower_id"), item_ids=[x["id"]], **extra)


class DetailsIn(BaseModel):
    title: Optional[str] = Field(None, max_length=120)
    notes: Optional[str] = Field(None, max_length=1000)


@router.patch("/patterns/{iid}", summary="PAT1: save a pattern's title / notes")
async def details(iid: str, b: DetailsIn, user=Depends(vv1.editor)):
    x = await item(iid)
    upd = {k: v.strip() for k, v in b.model_dump(exclude_none=True).items()}
    await db.vv_items.update_one({"id": iid}, {"$set": {**upd, "updated_at": now_iso(), "updated_by": user["name"]}})
    await say(x, f"Pattern details saved{': ' + upd['title'] if upd.get('title') else ''}", user)
    return card({**x, **upd}, x["owner_kind"])


@router.post("/patterns/{iid}/replace", summary="PAT1: replace a pattern's picture — keeps its title, notes, order and default mark")
async def replace(iid: str, file: UploadFile = File(...), user=Depends(vv1.editor)):
    x = await item(iid)
    (n, a, why, _), = await store([file])
    if why:
        raise AppError(400, why)
    await db.assets.update_one({"id": a["id"]}, {"$setOnInsert": a}, upsert=True)
    await db.vv_items.update_one({"id": iid}, {"$set": {"asset_id": a["id"], "file": n, "replaced_from": x["asset_id"], "updated_at": now_iso(), "updated_by": user["name"]}})
    await say(x, f"Pattern picture replaced{' (' + x['title'] + ')' if x.get('title') else ''}", user)
    return card({**x, "asset_id": a["id"]}, x["owner_kind"])


class ArchiveIn(BaseModel):
    archived: bool = True


@router.post("/patterns/{iid}/archive", summary="PAT1: archive (Undo / restore for 30 days) or restore a pattern")
async def archive(iid: str, b: ArchiveIn, user=Depends(vv1.editor)):
    x = await item(iid)
    if not b.archived and x.get("archived_at") and x["archived_at"] < (datetime.now(timezone.utc) - timedelta(days=vv1.UNDO_DAYS)).isoformat():
        raise AppError(409, "Archived more than 30 days ago")
    await db.vv_items.update_one({"id": iid}, {"$set": {"archived_at": now_iso() if b.archived else None, "archived_by": user["name"] if b.archived else None}})
    extra = {"undo_until": (datetime.now(timezone.utc) + timedelta(days=vv1.UNDO_DAYS)).isoformat(), "undo": "archive"} if b.archived else {}
    await vv1.log(x["site_id"], "patterns" if b.archived else "pattern", f"Pattern {'archived' if b.archived else 'restored'}{' (' + x['title'] + ')' if x.get('title') else ''}",
                  user, x.get("tower_id"), item_ids=[iid], **extra)
    return {"id": iid, "archived": b.archived}


class HideIn(BaseModel):
    unit_ids: List[str] = Field(min_length=1, max_length=500)
    hidden: bool = True


@router.post("/patterns/{iid}/hide", summary="PAT1: hide a pattern from chosen flats (their packs leave it out) or show it again")
async def hide(iid: str, b: HideIn, user=Depends(vv1.editor)):
    x = await item(iid)
    op = {"$addToSet": {"hidden_units": {"$each": b.unit_ids}}} if b.hidden else {"$pull": {"hidden_units": {"$in": b.unit_ids}}}
    await db.vv_items.update_one({"id": iid}, op)
    codes = [u["number"] async for u in db.units.find({"id": {"$in": b.unit_ids}}, {"_id": 0, "number": 1})]
    await say(x, f"Pattern {'hidden from' if b.hidden else 'shown again on'} {', '.join(sorted(codes))}", user)
    return card(await item(iid), x["owner_kind"])


class OrderIn(BaseModel):
    ids: List[str] = Field(min_length=1, max_length=MAX)


@router.put("/models/{mid}/spaces/{sid}/order", summary="PAT1: save the order of a space's own patterns (shared ones follow)")
async def order(mid: str, sid: str, b: OrderIn, user=Depends(vv1.editor)):
    m = await mod1.model(mid)
    s = space_of(m, sid)
    for i, iid in enumerate(b.ids):
        await db.vv_items.update_one({"id": iid, "owner_kind": "model", "owner_id": mid, "space_id": sid}, {"$set": {"order": i}})
    await vv1.log(m["site_id"], "pattern", f"{m['name']} · {s['name']}: patterns reordered", user, m["tower_id"])
    return await model_patterns(mid, user)


@router.put("/shared/{kind}/{oid}/order", summary="PAT1: save the order of shared patterns for a space name")
async def order_shared(kind: str, oid: str, space: str, b: OrderIn, user=Depends(vv1.editor)):
    site_id, tower_id, name = await owner_of(kind, oid)
    for i, iid in enumerate(b.ids):
        await db.vv_items.update_one({"id": iid, "owner_kind": kind, "owner_id": oid, "space_key": key(space)}, {"$set": {"order": i}})
    await vv1.log(site_id, "pattern", f"{name} · {space}: shared patterns reordered", user, tower_id)
    return await shared_patterns(kind, oid, user)


class DefaultIn(BaseModel):
    item_id: Optional[str] = None


@router.put("/models/{mid}/spaces/{sid}/default", summary="PAT1: mark the space's only 'In walkthrough' pattern (null → the first in order)")
async def default(mid: str, sid: str, b: DefaultIn, user=Depends(vv1.editor)):
    m = await mod1.model(mid)
    s = space_of(m, sid)
    if b.item_id and b.item_id not in [c["id"] for c in (await space_sets(m)).get(sid, [])]:
        raise AppError(400, "Choose a pattern of this space")
    await db.models.update_one({"id": mid}, {"$set": {f"pattern_defaults.{sid}": b.item_id}})
    await vv1.log(m["site_id"], "pattern", f"{m['name']} · {s['name']}: In walkthrough pattern {'marked' if b.item_id else 'cleared'}", user, m["tower_id"])
    return await model_patterns(mid, user)


async def undo_items(x, user):
    """vv1.undo for kind 'patterns': a bulk add is removed (kept in storage); an archive is restored."""
    if x.get("undo") == "archive":
        r = await db.vv_items.update_many({"id": {"$in": x["item_ids"]}, "deleted_at": None}, {"$set": {"archived_at": None, "archived_by": None}})
    else:
        r = await db.vv_items.update_many({"id": {"$in": x["item_ids"]}, "deleted_at": None}, {"$set": {"deleted_at": now_iso(), "deleted_by": user["name"], "deleted_by_undo": x["id"]}})
        await db.pdf_candidates.update_many({"item_id": {"$in": x["item_ids"]}, "status": "added"}, {"$set": {"status": "candidate", "item_id": None}})  # PDF2: picture can be added again
    return r.modified_count
