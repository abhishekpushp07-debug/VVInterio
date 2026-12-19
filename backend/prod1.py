"""PROD1 — Product categories + products per space (REQ-1720..1736). VV module's own files: categories in `vv_categories`, products in `vv_items` kind "product".
A category belongs to a model's space (owner_kind model + space_id) or is shared by a tower / the project for a space name (owner_kind tower | project + space_key);
model categories show shared products of the same space + category name. Plugs into mod1.CHECK_HOOKS / PACK_HOOKS and vv1.UNDO_HOOKS (kind "products")."""
import asyncio
import hashlib
from datetime import datetime, timedelta, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, File, UploadFile
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

import mod1
import vv1
from core import AppError, db, now_iso
from pat1 import SRC, key, owner_of, read_image, space_of
from sim1 import LIVE
from sites import uid

router = APIRouter(prefix="/api/vv", tags=["PROD1 products"])
KIND, MIN, MAX = "product", 10, 100
ALIVE = {"kind": KIND, "deleted_at": None}
BEDS = ["Bed", "Wardrobe", "Side table", "Dresser", "Study table"]
SUGGEST = [(("living",), ["Sofa", "TV cabinet", "Centre table", "False ceiling", "Trophy cabinet", "Temple"]), (("dining",), ["Dining table", "Crockery unit"]),
           (("kitchen",), ["Modular kitchen", "Tall unit"]), (("study",), ["Study table", "Bookshelf"]), (("balcon",), ["Seating", "Planter", "Swing"]),
           (("bed", "guest", "child"), BEDS)]
FIELDS = ("name", "w", "d", "h", "material", "finish", "notes", "brand")
FRAC = {0: "", 1: "¼", 2: "½", 3: "¾"}


def suggestions(space_name):
    k = key(space_name)
    return next((c for needles, c in SUGGEST if any(n in k for n in needles)), [])


def ftin(cm):
    if not cm:
        return None
    q = round(cm / 2.54 * 4)
    return f"{q // 48}′{(q % 48) // 4}{FRAC[q % 4]}″"


def card(x, source="model", default=False):
    size = " × ".join(ftin(x.get(k)) or "–" for k in ("w", "d", "h")) if any(x.get(k) for k in ("w", "d", "h")) else ""
    return {"id": x["id"], "asset_id": x["asset_id"], "cat_id": x["cat_id"], **{k: x.get(k) or ("" if k not in ("w", "d", "h") else None) for k in FIELDS},
            "size_ft": size, "source": source, "label": SRC[source], "default": default, "order": x.get("order", 0), "hidden_units": x.get("hidden_units") or [],
            "archived_at": x.get("archived_at"), "from_pdf": x.get("from_pdf"),
            **({"only_units": x["only_units"], "label": f"Only {len(x['only_units'])} flat{'s' if len(x['only_units']) != 1 else ''}"} if x.get("only_units") else {})}


def cat_out(c):
    return {"id": c["id"], "name": c["name"], "order": c.get("order", 0), "allow_several": bool(c.get("allow_several")), "owner_kind": c["owner_kind"], "min": MIN, "max": MAX,
            **({"only_units": c["only_units"]} if c.get("only_units") else {})}


async def gather(m, archived=False):
    """The model's live categories, and its own + shared (tower, project) products by category / (kind, space key, category key)."""
    cats = [c async for c in db.vv_categories.find({"owner_kind": "model", "owner_id": m["id"], "deleted_at": None, "archived_at": None}, {"_id": 0}).sort("order", 1)]
    q = {**ALIVE, "archived_at": {"$ne": None} if archived else None}
    own, shared = {}, {}
    async for x in db.vv_items.find({**q, "owner_kind": "model", "owner_id": m["id"]}, {"_id": 0}).sort("order", 1):
        own.setdefault(x["cat_id"], []).append(x)
    async for x in db.vv_items.find({**q, "$or": [{"owner_kind": "tower", "owner_id": m["tower_id"]}, {"owner_kind": "project", "owner_id": m["site_id"]}]}, {"_id": 0}).sort("order", 1):
        shared.setdefault((x["owner_kind"], x["space_key"], x["cat_key"]), []).append(x)
    import copy1
    for d in (own, shared):  # COPY1: linked items show their source's current picture + details
        for k in d:
            d[k] = await copy1.resolve_links(d[k])
    return cats, own, shared


def assemble(m, cats, own, shared, archived=False):
    """space_id → [category with its ordered products (own, then From tower, From project; max 100), default marked]."""
    names = {s["id"]: key(s["name"]) for s in m.get("spaces") or []}
    defaults = m.get("product_defaults") or {}
    out = {}
    for c in cats:
        if c["space_id"] not in names:
            continue
        rows = [(x, "model") for x in own.get(c["id"], [])] + [(x, k) for k in ("tower", "project") for x in shared.get((k, names[c["space_id"]], c["cat_key"]), [])]
        rows = rows if archived else rows[:MAX]
        mark = defaults.get(c["id"]) if any(x["id"] == defaults.get(c["id"]) for x, _ in rows) else None
        items = [card(x, src, x["id"] == mark) for x, src in rows]
        if items and not mark and not archived:
            items[0]["first"] = items[0]["default"] = True  # no mark → the first in order is the default ("First product")
        out.setdefault(c["space_id"], []).append({**cat_out(c), "items": items, "count": len(items)})
    return out


async def model_sets(m):
    return assemble(m, *await gather(m))


# ---------- MOD1 + VV1 hooks ----------
async def check_rows(m):
    sets = await model_sets(m)
    short = [(s, c) for s in sorted(m.get("spaces") or [], key=lambda s: s["order"]) for c in sets.get(s["id"], []) if c["count"] < MIN]
    if not any(sets.values()):
        return []
    if not short:
        return [{"key": "products", "ok": True, "missing": f"Every category has {MIN} products", "required": False}]
    return [{"key": f"products:{c['id']}", "ok": False, "missing": f"{s['name']} · {c['name']}: {c['count']} of min {MIN}", "required": False,  # FIX1: advice
             "gap": f"{s['name']} · {c['name']}: add {MIN - c['count']} more product{'s' if MIN - c['count'] != 1 else ''}", "target": f"cat-{c['id']}"} for s, c in short]


async def pack_rows(u, m, out):
    if not m:
        return
    sets = await model_sets(m)
    for s in out["spaces"]["list"]:
        s["categories"] = [{"id": c["id"], "name": c["name"], "allow_several": c["allow_several"], "order": c["order"],
                            "products": [{k: v for k, v in p.items() if k not in ("hidden_units", "only_units")} for p in c["items"]
                                         if u["id"] not in p["hidden_units"] and u["id"] in (p.get("only_units") or [u["id"]])]}
                           for c in sets.get(s["id"], []) if u["id"] in (c.get("only_units") or [u["id"]])]  # COPY1: flat-level additions


async def undo_items(x, user):
    """vv1.undo for kind 'products': a bulk add is removed, an archive / removed category restored, a bulk edit set back."""
    ids, how = x.get("item_ids") or [], x.get("undo")
    if how == "bulk":
        for iid, prev in (x.get("prev") or {}).items():
            await db.vv_items.update_one({"id": iid, "deleted_at": None}, {"$set": prev})
        return {"products": len(x.get("prev") or {}), "message": f"Undone — {len(x.get('prev') or {})} products set back"}
    if how in ("archive", "remove_cat"):
        if x.get("cat_id"):
            await db.vv_categories.update_one({"id": x["cat_id"]}, {"$set": {"archived_at": None, "archived_by": None}})
        r = await db.vv_items.update_many({"id": {"$in": ids}, "deleted_at": None}, {"$set": {"archived_at": None, "archived_by": None}})
        return {"products": r.modified_count, "message": f"Undone — {'category and ' if x.get('cat_id') else ''}{vv1.plural(r.modified_count, 'product')} restored"}
    r = await db.vv_items.update_many({"id": {"$in": ids}, "deleted_at": None}, {"$set": {"deleted_at": now_iso(), "deleted_by": user["name"], "deleted_by_undo": x["id"]}})
    await db.pdf_candidates.update_many({"item_id": {"$in": ids}, "status": "added"}, {"$set": {"status": "candidate", "item_id": None}})  # PDF2: picture can be added again
    return {"products": r.modified_count, "message": f"Undone — {vv1.plural(r.modified_count, 'product')} removed"}


mod1.CHECK_HOOKS.append(check_rows)
mod1.PACK_HOOKS.append(pack_rows)
vv1.UNDO_HOOKS["products"] = undo_items


def mk(x):
    """Log extra so the model page's Recent changes lists (and can undo) model-owned changes."""
    return {"model_id": x["owner_id"]} if x.get("owner_kind") == "model" else {}


def until():
    return (datetime.now(timezone.utc) + timedelta(days=vv1.UNDO_DAYS)).isoformat()


# ---------- reading ----------
def spaces_of(m):
    return sorted(m.get("spaces") or [], key=lambda s: s["order"])


@router.get("/models/{mid}/products", summary="PROD1: categories of every space of a model with counts ('11 / 100') and suggestions — products load per space")
async def model_products(mid: str, user=Depends(vv1.viewer)):
    m = await mod1.model(mid)
    sets = await model_sets(m)
    return {"spaces": [{"id": s["id"], "name": s["name"], "suggestions": suggestions(s["name"]),
                        "categories": [{k: v for k, v in c.items() if k != "items"} for c in sets.get(s["id"], [])]} for s in spaces_of(m)],
            "can_edit": user["role"] in ("Owner", "Designer"), "status": m["status"]}


@router.get("/models/{mid}/spaces/{sid}/products", summary="PROD1: one space's categories with their products (default marked, source labelled) and archived ones")
async def space_products(mid: str, sid: str, user=Depends(vv1.viewer)):
    m = await mod1.model(mid)
    s = space_of(m, sid)
    cats, own, shared = await gather(m)
    live = assemble(m, cats, own, shared).get(sid, [])
    arch = {c["id"]: c["items"] for c in assemble(m, cats, *(await gather(m, archived=True))[1:], archived=True).get(sid, [])}
    units = sorted([u async for u in db.units.find({"model_id": mid, **LIVE}, {"_id": 0, "id": 1, "number": 1})], key=lambda u: (len(u["number"]), u["number"]))
    return {"space": {"id": s["id"], "name": s["name"], "suggestions": suggestions(s["name"])}, "categories": [{**c, "archived": arch.get(c["id"], [])} for c in live],
            "flats": units, "can_edit": user["role"] in ("Owner", "Designer")}


@router.get("/shared/{kind}/{oid}/products", summary="PROD1: shared categories + products of a tower or the project, by space name")
async def shared_products(kind: str, oid: str, user=Depends(vv1.viewer)):
    site_id, tower_id, _ = await owner_of(kind, oid)
    q = {"site_id": site_id, "deleted_at": None, **({"tower_id": tower_id} if tower_id else {})}
    names = {key(n): n for n in mod1.SUGGEST}
    async for m in db.models.find(q, {"_id": 0, "spaces": 1}):
        for s in m.get("spaces") or []:
            names.setdefault(key(s["name"]), s["name"])
    cats = {}
    async for c in db.vv_categories.find({"owner_kind": kind, "owner_id": oid, "deleted_at": None, "archived_at": None}, {"_id": 0}).sort("order", 1):
        cats.setdefault(c["space_key"], []).append(c)
    items = {}
    async for x in db.vv_items.find({**ALIVE, "owner_kind": kind, "owner_id": oid}, {"_id": 0}).sort("order", 1):
        items.setdefault(x["cat_id"], []).append(x)
    def one(c):
        rows = items.get(c["id"], [])
        live = [card(x, kind) for x in rows if not x.get("archived_at")]
        return {**cat_out(c), "items": live, "count": len(live), "archived": [card(x, kind) for x in rows if x.get("archived_at")]}
    return {"spaces": [{"key": k, "name": names.get(k, k), "suggestions": suggestions(names.get(k, k)), "categories": [one(c) for c in cats.get(k, [])]}
                       for k in list(names) + [k for k in cats if k not in names]], "can_edit": user["role"] in ("Owner", "Designer")}


# ---------- categories ----------
class NamesIn(BaseModel):
    names: List[str] = Field(min_length=1, max_length=30)
    space: Optional[str] = Field(None, max_length=80)  # shared only: the space name


async def add_cats(base, names, user, site_id, tower_id, label):
    have = {c["cat_key"] async for c in db.vv_categories.find({**base, "deleted_at": None, "archived_at": None}, {"_id": 0, "cat_key": 1})}
    n0 = await db.vv_categories.count_documents({**base, "deleted_at": None})
    docs, seen = [], set(have)
    for n in (" ".join(x.split())[:60] for x in names):
        if n and key(n) not in seen:
            seen.add(key(n))
            docs.append({"id": uid(), **base, "site_id": site_id, "tower_id": tower_id, "name": n, "cat_key": key(n), "order": n0 + len(docs), "allow_several": False,
                         "archived_at": None, "deleted_at": None, "created_by": user["name"], "created_at": now_iso()})
    if docs:
        await db.vv_categories.insert_many([dict(d) for d in docs])
        await vv1.log(site_id, "category", f"{label}: {', '.join(d['name'] for d in docs)} added", user, tower_id, **mk(base))
    return len(docs)


@router.post("/models/{mid}/spaces/{sid}/categories", summary="PROD1: add product categories to a space (suggestion toggles + 'Add another'); existing names skipped")
async def add_model_cats(mid: str, sid: str, b: NamesIn, user=Depends(vv1.editor)):
    m = await mod1.model(mid)
    s = space_of(m, sid)
    await add_cats({"owner_kind": "model", "owner_id": mid, "space_id": sid, "space_key": key(s["name"])}, b.names, user, m["site_id"], m["tower_id"], f"{m['name']} · {s['name']}")
    return await space_products(mid, sid, user)


@router.post("/shared/{kind}/{oid}/categories", summary="PROD1: add shared categories for a space name on a tower or the project")
async def add_shared_cats(kind: str, oid: str, b: NamesIn, user=Depends(vv1.editor)):
    site_id, tower_id, name = await owner_of(kind, oid)
    if not key(b.space):
        raise AppError(400, "Choose a space")
    await add_cats({"owner_kind": kind, "owner_id": oid, "space_id": None, "space_key": key(b.space)}, b.names, user, site_id, tower_id, f"{name} · {b.space.strip()}")
    return await shared_products(kind, oid, user)


async def category(cid):
    c = await db.vv_categories.find_one({"id": cid, "deleted_at": None, "archived_at": None}, {"_id": 0})
    if not c:
        raise AppError(404, "Category not found")
    return c


class CatIn(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=60)
    allow_several: Optional[bool] = None


@router.patch("/categories/{cid}", summary="PROD1: rename a category or set 'Allow several' (e.g. Wardrobe ×2, used by Phase 7's heart rules)")
async def edit_cat(cid: str, b: CatIn, user=Depends(vv1.editor)):
    c = await category(cid)
    upd = {}
    if b.name is not None and b.name.strip() != c["name"]:
        n = " ".join(b.name.split())
        if await db.vv_categories.find_one({"owner_kind": c["owner_kind"], "owner_id": c["owner_id"], "space_id": c["space_id"], "space_key": c["space_key"], "cat_key": key(n),
                                            "deleted_at": None, "archived_at": None, "id": {"$ne": cid}}):
            raise AppError(409, f"{n} is already a category here")
        upd.update(name=n, cat_key=key(n))
        await db.vv_items.update_many({"cat_id": cid}, {"$set": {"cat_key": key(n)}})
    if b.allow_several is not None:
        upd["allow_several"] = b.allow_several
    if upd:
        await db.vv_categories.update_one({"id": cid}, {"$set": {**upd, "updated_at": now_iso(), "updated_by": user["name"]}})
        what = f"renamed {c['name']} → {upd['name']}" if "name" in upd else f"{c['name']}: Allow several {'on' if upd['allow_several'] else 'off'}"
        await vv1.log(c["site_id"], "category", f"Category {what}", user, c.get("tower_id"), **mk(c))
    return cat_out({**c, **upd})


class OrderIn(BaseModel):
    ids: List[str] = Field(min_length=1, max_length=MAX)


@router.put("/categories/order", summary="PROD1: save the order of a space's categories (all ids of one space)")
async def order_cats(b: OrderIn, user=Depends(vv1.editor)):
    first = await category(b.ids[0])
    for i, cid in enumerate(b.ids):
        await db.vv_categories.update_one({"id": cid, "owner_kind": first["owner_kind"], "owner_id": first["owner_id"], "space_key": first["space_key"]}, {"$set": {"order": i}})
    await vv1.log(first["site_id"], "category", "Categories reordered", user, first.get("tower_id"), **mk(first))
    return {"ids": b.ids}


@router.delete("/categories/{cid}", summary="PROD1: remove a category — archives it and its products (Undo / Recent changes for 30 days)")
async def remove_cat(cid: str, user=Depends(vv1.editor)):
    c = await category(cid)
    ids = [x["id"] async for x in db.vv_items.find({**ALIVE, "cat_id": cid, "archived_at": None}, {"_id": 0, "id": 1})]
    at = now_iso()
    await db.vv_items.update_many({"id": {"$in": ids}}, {"$set": {"archived_at": at, "archived_by": user["name"]}})
    await db.vv_categories.update_one({"id": cid}, {"$set": {"archived_at": at, "archived_by": user["name"]}})
    await vv1.log(c["site_id"], "products", f"Removed {c['name']} and its {vv1.plural(len(ids), 'product')}", user, c.get("tower_id"), item_ids=ids, cat_id=cid, undo="remove_cat", undo_until=until(), **mk(c))
    return {"removed": c["name"], "products": len(ids)}


# ---------- products ----------
async def view_items(c):
    """Live products a category shows (a model category includes shared ones; max 100)."""
    if c["owner_kind"] != "model":
        return [x async for x in db.vv_items.find({**ALIVE, "cat_id": c["id"], "archived_at": None}, {"_id": 0, "id": 1, "sha": 1})]
    m = await mod1.model(c["owner_id"])
    sets = await model_sets(m)
    ids = [p["id"] for x in sets.get(c["space_id"], []) if x["id"] == c["id"] for p in x["items"]]
    return [x async for x in db.vv_items.find({"id": {"$in": ids}}, {"_id": 0, "id": 1, "sha": 1})]


async def store(data_list):
    return await asyncio.gather(*(run_in_threadpool(read_image, n, d, "prod1", "Product") if len(d) <= mod1.MAX else asyncio.sleep(0, (None, "Too large (max 25 MB)"))
                                  for n, d in data_list))


async def add_pictures(c, pics, user, label=None):
    """(name, bytes, extra fields) → products of category c: duplicates 'Already in <Category>', max 100 incl. shared (also used by PDF2)."""
    have = await view_items(c)
    seen = {x.get("sha") for x in have}
    refused, fresh = [], []
    slots = [None] * len(pics)
    for i, (n, d, extra) in enumerate(pics):
        h = hashlib.sha256(d).hexdigest()
        if h in seen:
            refused.append({"name": n, "reason": f"Already in {c['name']}", "slot": i})
            continue
        seen.add(h)
        fresh.append((i, n, d, h, extra))
    room = max(0, MAX - len(have))
    refused += [{"name": n, "reason": f"{c['name']} already has {MAX} products", "slot": i} for i, n, _, _, _ in fresh[room:]]
    fresh = fresh[:room]
    res = await store([(n, d) for _, n, d, _, _ in fresh])
    n0 = await db.vv_items.count_documents({**ALIVE, "cat_id": c["id"]})
    docs = []
    for (i, n, _, h, extra), (a, why) in zip(fresh, res):
        if why:
            refused.append({"name": n, "reason": why, "slot": i})
            continue
        slots[i] = uid()
        await db.assets.update_one({"id": a["id"]}, {"$setOnInsert": a}, upsert=True)
        docs.append({"id": slots[i], "kind": KIND, "owner_kind": c["owner_kind"], "owner_id": c["owner_id"], "space_id": c["space_id"], "space_key": c["space_key"], "cat_id": c["id"],
                     "cat_key": c["cat_key"], "site_id": c["site_id"], "tower_id": c.get("tower_id"), "asset_id": a["id"], "sha": h, "file": n, "name": "", "w": None, "d": None,
                     "h": None, "material": "", "finish": "", "notes": "", "brand": "", **extra, "order": n0 + len(docs), "hidden_units": [], "archived_at": None,
                     "deleted_at": None, "created_by": user["name"], "created_at": now_iso()})
    if docs:
        await db.vv_items.insert_many([dict(d) for d in docs])
        await vv1.log(c["site_id"], "products", f"{c['name']}: {len(docs)} product{'s' if len(docs) != 1 else ''} added{label or ''}", user, c.get("tower_id"),
                      item_ids=[d["id"] for d in docs], undo_until=until(), **mk(c))
    return {"added": len(docs), "refused": refused, "count": len(have) + len(docs), "slots": slots}


@router.post("/categories/{cid}/products", summary="PROD1: add pictures (many at once) as products of a category — max 100 incl. shared; same picture → 'Already in <Category>'")
async def upload(cid: str, files: List[UploadFile] = File(...), user=Depends(vv1.editor)):
    c = await category(cid)
    out = await add_pictures(c, [((f.filename or "picture").strip()[:120], await f.read(mod1.MAX + 1), {}) for f in files], user)
    return {"added": out["added"], "refused": [{k: v for k, v in r.items() if k != "slot"} for r in out["refused"]], "count": out["count"]}


async def item(iid):
    x = await db.vv_items.find_one({"id": iid, **ALIVE}, {"_id": 0})
    if not x:
        raise AppError(404, "Product not found")
    return x


class DetailsIn(BaseModel):
    name: Optional[str] = Field(None, max_length=120)
    w: Optional[float] = Field(None, ge=0, le=2000)
    d: Optional[float] = Field(None, ge=0, le=2000)
    h: Optional[float] = Field(None, ge=0, le=2000)
    material: Optional[str] = Field(None, max_length=80)
    finish: Optional[str] = Field(None, max_length=80)
    notes: Optional[str] = Field(None, max_length=1000)
    brand: Optional[str] = Field(None, max_length=120)


def clean(b):
    return {k: (v.strip() if isinstance(v, str) else (v or None)) for k, v in b.model_dump(exclude_unset=True).items()}


@router.patch("/products/{iid}", summary="PROD1: save a product's details — name, W × D × H cm (shown also in ft-in), material, finish, notes, brand / source")
async def details(iid: str, b: DetailsIn, user=Depends(vv1.editor)):
    x = await item(iid)
    upd = clean(b)
    await db.vv_items.update_one({"id": iid}, {"$set": {**upd, "updated_at": now_iso(), "updated_by": user["name"]}})
    await vv1.log(x["site_id"], "product", f"Product details saved{': ' + upd['name'] if upd.get('name') else ''}", user, x.get("tower_id"), item_ids=[iid], **mk(x))
    return card({**x, **upd}, x["owner_kind"])


class BulkIn(BaseModel):
    ids: List[str] = Field(min_length=1, max_length=MAX)
    set: DetailsIn


@router.post("/products/bulk", summary="PROD1: bulk edit — set material / finish / notes / size for selected products (Undo sets each back)")
async def bulk(b: BulkIn, user=Depends(vv1.editor)):
    upd = {k: v for k, v in clean(b.set).items() if k != "name"}
    if not upd:
        raise AppError(400, "Choose what to set")
    xs = [x async for x in db.vv_items.find({"id": {"$in": b.ids}, **ALIVE}, {"_id": 0})]
    if not xs:
        raise AppError(404, "Product not found")
    prev = {x["id"]: {k: x.get(k) for k in upd} for x in xs}
    await db.vv_items.update_many({"id": {"$in": list(prev)}}, {"$set": {**upd, "updated_at": now_iso(), "updated_by": user["name"]}})
    await vv1.log(xs[0]["site_id"], "products", f"Bulk edit of {vv1.plural(len(xs), 'product')}: {', '.join(upd)}", user, xs[0].get("tower_id"), item_ids=list(prev), prev=prev, undo="bulk",
                  undo_until=until(), **mk(xs[0]))
    return {"updated": len(xs)}


@router.post("/products/{iid}/replace", summary="PROD1: replace a product's picture — keeps its details, order and default mark")
async def replace(iid: str, file: UploadFile = File(...), user=Depends(vv1.editor)):
    x = await item(iid)
    n, d = (file.filename or "picture").strip()[:120], await file.read(mod1.MAX + 1)
    (a, why), = await store([(n, d)])
    if why:
        raise AppError(400, why)
    await db.assets.update_one({"id": a["id"]}, {"$setOnInsert": a}, upsert=True)
    await db.vv_items.update_one({"id": iid}, {"$set": {"asset_id": a["id"], "sha": hashlib.sha256(d).hexdigest(), "file": n, "replaced_from": x["asset_id"], "updated_at": now_iso()}})
    await vv1.log(x["site_id"], "product", f"Product picture replaced{' (' + x['name'] + ')' if x.get('name') else ''}", user, x.get("tower_id"), item_ids=[iid], **mk(x))
    return card({**x, "asset_id": a["id"]}, x["owner_kind"])


class ArchiveIn(BaseModel):
    archived: bool = True


@router.post("/products/{iid}/archive", summary="PROD1: archive (Undo / restore for 30 days) or restore a product")
async def archive(iid: str, b: ArchiveIn, user=Depends(vv1.editor)):
    x = await item(iid)
    if not b.archived and x.get("archived_at") and x["archived_at"] < (datetime.now(timezone.utc) - timedelta(days=vv1.UNDO_DAYS)).isoformat():
        raise AppError(409, "Archived more than 30 days ago")
    if not b.archived and len(await view_items(await category(x["cat_id"]))) >= MAX:
        raise AppError(409, f"This category already has {MAX} products")
    await db.vv_items.update_one({"id": iid}, {"$set": {"archived_at": now_iso() if b.archived else None, "archived_by": user["name"] if b.archived else None}})
    extra = {"undo_until": until(), "undo": "archive"} if b.archived else {}
    await vv1.log(x["site_id"], "products" if b.archived else "product", f"Product {'archived' if b.archived else 'restored'}{' (' + x['name'] + ')' if x.get('name') else ''}",
                  user, x.get("tower_id"), item_ids=[iid], **extra, **mk(x))
    return {"id": iid, "archived": b.archived}


class HideIn(BaseModel):
    unit_ids: List[str] = Field(min_length=1, max_length=500)
    hidden: bool = True


@router.post("/products/{iid}/hide", summary="PROD1: hide a product from chosen flats (their packs leave it out) or show it again")
async def hide(iid: str, b: HideIn, user=Depends(vv1.editor)):
    x = await item(iid)
    op = {"$addToSet": {"hidden_units": {"$each": b.unit_ids}}} if b.hidden else {"$pull": {"hidden_units": {"$in": b.unit_ids}}}
    await db.vv_items.update_one({"id": iid}, op)
    codes = [u["number"] async for u in db.units.find({"id": {"$in": b.unit_ids}}, {"_id": 0, "number": 1})]
    await vv1.log(x["site_id"], "product", f"Product {'hidden from' if b.hidden else 'shown again on'} {', '.join(sorted(codes))}", user, x.get("tower_id"), item_ids=[iid], **mk(x))
    return card(await item(iid), x["owner_kind"])


@router.put("/categories/{cid}/products/order", summary="PROD1: save the order of a category's own products (shared ones follow)")
async def order_items(cid: str, b: OrderIn, user=Depends(vv1.editor)):
    c = await category(cid)
    for i, iid in enumerate(b.ids):
        await db.vv_items.update_one({"id": iid, "cat_id": cid}, {"$set": {"order": i}})
    await vv1.log(c["site_id"], "product", f"{c['name']}: products reordered", user, c.get("tower_id"), **mk(c))
    return {"ids": b.ids}


class DefaultIn(BaseModel):
    item_id: Optional[str] = None


@router.put("/categories/{cid}/default", summary="PROD1: mark the category's only 'In walkthrough' product (null → the first in order, 'First product')")
async def default(cid: str, b: DefaultIn, user=Depends(vv1.editor)):
    c = await category(cid)
    if c["owner_kind"] != "model":
        raise AppError(400, "Mark the walkthrough product on the model")
    if b.item_id and b.item_id not in [x["id"] for x in await view_items(c)]:
        raise AppError(400, "Choose a product of this category")
    await db.models.update_one({"id": c["owner_id"]}, {"$set": {f"product_defaults.{cid}": b.item_id}})
    await vv1.log(c["site_id"], "product", f"{c['name']}: In walkthrough product {'marked' if b.item_id else 'cleared'}", user, c.get("tower_id"), **mk(c))
    return {"cat_id": cid, "item_id": b.item_id}

