"""MOD1 — Model flats + spaces (REQ-1630..1648). A model belongs to one Veena Vatika tower and points to a reference flat; flats store only model_id.
One resolver (pack) for everything later: flat's own → model → tower → project. Walkthroughs live in tours / tour_links (kind model / flat / tower / project)."""
import uuid
from datetime import datetime, timedelta, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Request, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

import vv1
from core import AppError, db, now_iso
from sim1 import LIVE
from sites import uid

router = APIRouter(prefix="/api/vv", tags=["MOD1 model flats"])
SUGGEST = ["Living room", "Dining", "Kitchen", "Master bedroom", "Bedroom 2", "Guest/Child room", "Study", "Balconies"]
MODES = {"auto_walk": ("Auto walk", "?view=walk&auto=1"), "gallery": ("Gallery", "?view=gallery"), "pano": ("360", "?view=pano"), "plan": ("Plan", "?view=plan")}
PLAN_EXT = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg", "webp": "image/webp", "pdf": "application/pdf"}
MODEL3D = {"glb": "model/gltf-binary", "gltf": "model/gltf+json"}  # FIX1: 3D plan only, stored as-is (no thumbnail)
MAX = 25 * 1024 * 1024
MAX3D = 50 * 1024 * 1024
STATUS_LABEL = {"draft": "In progress", "confirmed": "Ready"}  # FIX1: stored values unchanged; words shown to people


def _has(key):
    return lambda m: bool(m.get(key))


# Completeness checklist: Phase 3 / 4 add their rows here (pattern / product minimums). FIX1: only the essentials (`required`) gate
# "Mark ready" — at least one space + a walkthrough or gallery; every other row is advice shown as a plain "Still to add" line (`gap`, `target`).
CHECKS = [
    {"key": "spaces", "missing": "Add at least one space first", "gap": "Add at least one space", "target": "spaces", "required": True, "ok": lambda m: bool(m.get("spaces"))},
    {"key": "view", "missing": "Add a walkthrough or a gallery link first", "gap": None, "target": "walkthrough", "required": True,
     "ok": lambda m: bool((m.get("walkthrough") or {}).get("url") or m.get("gallery_url") or m.get("gallery_items"))},
    {"key": "walkthrough", "missing": "No walkthrough yet", "gap": "Add a walkthrough link", "target": "walkthrough", "required": False, "ok": lambda m: bool((m.get("walkthrough") or {}).get("url"))},
    {"key": "gallery", "missing": "No gallery link yet", "gap": "Add a gallery link", "target": "gallery", "required": False, "ok": lambda m: bool(m.get("gallery_url") or m.get("gallery_items"))},
    {"key": "plan2d", "missing": "No 2D plan yet", "gap": "Add a 2D plan", "target": "plan2d", "required": False, "ok": _has("plan2d")},
    {"key": "plan3d", "missing": "No 3D plan yet", "gap": "Add a 3D plan", "target": "plan3d", "required": False, "ok": _has("plan3d")},
]


CHECK_HOOKS = []  # async fn(model) → extra checklist rows (PAT1 patterns per space; Phase 4 products)
PACK_HOOKS = []  # async fn(unit, model, pack) → adds to a flat's resolved pack (PAT1 patterns per space)


async def checklist(m):
    rows = [{"key": c["key"], "ok": c["ok"](m), "missing": c["missing"], "gap": c["gap"], "target": c["target"], "required": c["required"]} for c in CHECKS]
    for h in CHECK_HOOKS:
        rows += await h(m)
    if m.get("status") == "confirmed":  # a confirmed model never un-confirms; failing rules show as "Needs attention"
        rows = [{**r, "missing": f"Needs attention · {r['missing']}", "attention": True} if r["required"] and not r["ok"] else r for r in rows]
    return rows


def gaps(rows):
    """FIX1 'Still to add' lines: every unticked row with a plain sentence (the 'view' essential is covered by the walkthrough / gallery lines)."""
    ok = {r["key"]: r["ok"] for r in rows}
    if not ok.get("view", True):
        rows = [{**r, "gap": "Add a walkthrough or gallery link", "required": True} if r["key"] == "walkthrough" else r for r in rows if r["key"] != "gallery"]
    return [{"key": r["key"], "text": r["gap"], "target": r.get("target"), "essential": r["required"]} for r in rows if not r["ok"] and r.get("gap")]


async def model(mid):
    m = await db.models.find_one({"id": mid, "deleted_at": None}, {"_id": 0})
    if not m:
        raise AppError(404, "Model not found")
    return m


async def users_of(mid):
    return [u async for u in db.units.find({"model_id": mid, **LIVE}, {"_id": 0, "id": 1, "number": 1})]


def walk_out(w):
    if not w or not w.get("url"):
        return None
    root = w["url"].split("#")[0].split("?")[0]
    return {**w, **vv1.views(w["url"]), "open": root + MODES.get(w.get("default_mode") or "auto_walk", MODES["auto_walk"])[1]}


def plan_out(p, mid=None, kind=None):
    if not p:
        return None
    return {**{k: p.get(k) for k in ("name", "ext", "asset_id", "content_type", "size", "at", "by")}, "file": f"/vv/models/{mid}/plans/{kind}/file" if mid else p.get("file")}


async def model_out(m, user=None, full=True):
    used = await users_of(m["id"])
    ref = await db.units.find_one({"id": m["ref_unit_id"]}, {"_id": 0, "number": 1})
    out = {"id": m["id"], "name": m["name"], "tower_id": m["tower_id"], "site_id": m["site_id"], "ref_unit_id": m["ref_unit_id"], "ref_code": (ref or {}).get("number"),
           "status": m["status"], "status_label": STATUS_LABEL.get(m["status"], m["status"]), "archived": bool(m.get("archived")), "flat_type": m.get("flat_type"),
           "used_by": len(used), "spaces": len(m.get("spaces") or [])}
    rows = await checklist(m)
    out["gaps"] = len(gaps(rows))
    if not full:
        return out
    t = await vv1.tower(m["tower_id"])
    return {**out, "spaces": sorted(m.get("spaces") or [], key=lambda s: s["order"]), "used": sorted((u["number"] for u in used), key=lambda c: (len(c), c)),
            "walkthrough": walk_out(m.get("walkthrough")), "gallery_url": m.get("gallery_url"), "plan2d": plan_out(m.get("plan2d"), m["id"], "2d"),
            "plan3d": plan_out(m.get("plan3d"), m["id"], "3d"), "checklist": rows, "gaps_list": gaps(rows), "can_revert": (user or {}).get("role") == "Owner", "tower": {"id": t["id"], "name": t["name"]}, "suggestions": SUGGEST,
            "modes": [{"key": k, "label": v[0]} for k, v in MODES.items()], "can_edit": bool(user and user["role"] in ("Owner", "Designer")),
            "changes": [c for c in await vv1.changes(m["site_id"], m["tower_id"]) if m["name"] in c["text"] or m["id"] in c.get("text", "") or c.get("model_id") == m["id"]][:15]}


async def touch(m, upd, user, text):
    await db.models.update_one({"id": m["id"]}, {"$set": {**upd, "updated_at": now_iso(), "updated_by": user["name"]}})
    await vv1.log(m["site_id"], "model", text, user, m["tower_id"], model_id=m["id"])


# ---------- create / list ----------
class CreateIn(BaseModel):
    ref_unit_id: str
    name: Optional[str] = Field(None, max_length=60)


@router.post("/towers/{tid}/models", summary="MOD1: Create model flat — from a reference flat of this tower; Draft 'Model <code>' that the reference flat uses")
async def create(tid: str, b: CreateIn, user=Depends(vv1.editor)):
    t = await vv1.tower(tid)
    u = await db.units.find_one({"id": b.ref_unit_id, "tower_id": tid, **LIVE}, {"_id": 0})
    if not u:
        raise AppError(400, "Choose a flat of this tower", fields=["ref_unit_id"])
    m = {"id": uid(), "site_id": t["site_id"], "tower_id": tid, "ref_unit_id": u["id"], "name": (b.name or "").strip() or f"Model {u['number']}", "flat_type": u.get("flat_type"),
         "spaces": [], "walkthrough": None, "gallery_url": None, "plan2d": None, "plan3d": None, "status": "draft", "archived": False, "deleted_at": None,
         "test_only": bool(t.get("test_only")), "created_by": user["name"], "created_at": now_iso()}
    await db.models.insert_one(dict(m))
    await db.units.update_one({"id": u["id"]}, {"$set": {"model_id": m["id"]}})
    await vv1.log(t["site_id"], "model", f"Created {m['name']} from flat {u['number']}", user, tid, model_id=m["id"])
    return await model_out(m, user)


@router.get("/towers/{tid}/models", summary="MOD1: the tower's models with 'Used by N flats' (archived too, flagged)")
async def list_models(tid: str, user=Depends(vv1.viewer)):
    await vv1.tower(tid)
    return {"models": [await model_out(m, full=False) async for m in db.models.find({"tower_id": tid, "deleted_at": None}, {"_id": 0}).sort("created_at", 1)]}


@router.get("/models/{mid}", summary="MOD1: a model — Spaces · Walkthrough · Gallery · Plans, completeness checklist, used by")
async def get_model(mid: str, user=Depends(vv1.viewer)):
    return await model_out(await model(mid), user)


class EditIn(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=60)
    flat_type: Optional[str] = Field(None, max_length=20)


@router.patch("/models/{mid}", summary="MOD1: rename a model / set its flat type")
async def edit(mid: str, b: EditIn, user=Depends(vv1.editor)):
    m = await model(mid)
    upd = {k: v.strip() for k, v in b.model_dump(exclude_none=True).items()}
    if upd:
        await touch(m, upd, user, f"{m['name']}: " + ", ".join(f"{k.replace('_', ' ')} → {v or '—'}" for k, v in upd.items()))
    return await model_out(await model(mid), user)


# ---------- spaces ----------
class SpaceIn(BaseModel):
    id: Optional[str] = None
    name: str = Field(min_length=1, max_length=40)
    size_l: Optional[float] = Field(None, gt=0, le=500)
    size_w: Optional[float] = Field(None, gt=0, le=500)
    unit: str = Field("ft", pattern="^(ft|m)$")


class SpacesIn(BaseModel):
    spaces: List[SpaceIn] = Field(max_length=40)


@router.put("/models/{mid}/spaces", summary="MOD1: save the spaces in order (add, rename, reorder, remove, sizes ft or m) — one call")
async def spaces(mid: str, b: SpacesIn, user=Depends(vv1.editor)):
    m = await model(mid)
    names = [s.name.strip().lower() for s in b.spaces]
    if len(set(names)) != len(names):
        raise AppError(400, "Two spaces have the same name", fields=["spaces"])
    rows = [{"id": s.id or uuid.uuid4().hex[:10], "name": s.name.strip(), "order": i, "size_l": s.size_l, "size_w": s.size_w, "unit": s.unit} for i, s in enumerate(b.spaces)]
    await touch(m, {"spaces": rows}, user, f"{m['name']}: spaces → {', '.join(r['name'] for r in rows) or 'none'}")
    return await model_out(await model(mid), user)


# ---------- walkthrough / gallery / plans ----------
class WalkIn(BaseModel):
    url: str = Field(min_length=1, max_length=600)
    default_mode: str = Field("auto_walk", pattern="^(auto_walk|gallery|pano|plan)$")


@router.put("/models/{mid}/walkthrough", summary="MOD1: the model's walkthrough link + default mode (tour_links kind model); Auto walk / Gallery previews")
async def walkthrough(mid: str, b: WalkIn, request: Request, user=Depends(vv1.editor)):
    m = await model(mid)
    t = await vv1.tower(m["tower_id"])
    w = await vv1.save_walk("model", mid, m["site_id"], f"{t['name']} · {m['name']}", b.url, user, m["tower_id"])
    await db.models.update_one({"id": mid}, {"$set": {"walkthrough": {"url": w["url"], "ok": w["ok"], "message": w["message"], "default_mode": b.default_mode, "tour_id": w["tour_id"]}}})
    import gal2
    await gal2.kick(await model(mid), request, url=w["url"] or None)  # GAL2: the photos import by themselves
    return await model_out(await model(mid), user)


class GalleryIn(BaseModel):
    url: str = Field("", max_length=600)


@router.put("/models/{mid}/gallery", summary="MOD1: the model's gallery link (blank clears)")
async def gallery(mid: str, b: GalleryIn, request: Request, user=Depends(vv1.editor)):
    m = await model(mid)
    if b.url.strip():
        vv1.check_link(b.url)
    await touch(m, {"gallery_url": b.url.strip() or None}, user, f"{m['name']}: gallery link {'saved' if b.url.strip() else 'cleared'}")
    if b.url.strip():
        import gal2
        await gal2.kick(await model(mid), request, url=b.url.strip())  # GAL2: the photos import by themselves
    return await model_out(await model(mid), user)


def model_file(name, data, ct, key):
    """Blocking: a GLB / GLTF 3D model stored as-is (FIX1); no thumbnail asset."""
    import supa1
    if name.lower().endswith(".glb") and data[:4] != b"glTF":
        raise ValueError("not a GLB")
    return supa1.put_bytes(f"mod1/{key}/{uuid.uuid4().hex[:8]}.{name.rsplit('.', 1)[-1].lower()}", data, ct, f"mod1:{key}")["path"], None


def plan_files(name, data, ct, key):
    """Blocking: the original in Object Storage + an image asset with thumbnails (a PDF's first page is drawn for the thumbnail)."""
    from media import make_asset
    import supa1
    ext = name.rsplit(".", 1)[-1].lower()
    path = supa1.put_bytes(f"mod1/{key}/{uuid.uuid4().hex[:8]}.{ext}", data, ct, f"mod1:{key}")["path"]  # SUPA1: Supabase (Emergent fallback)
    img, mime = data, ct
    if ext == "pdf":
        import pymupdf
        doc = pymupdf.open(stream=data, filetype="pdf")
        img, mime = doc[0].get_pixmap(dpi=110).tobytes("png"), "image/png"
    return path, make_asset("mod1", f"mod1/{key}", img, mime, {"label": "Model plan", "file": name}, put=supa1.asset_put(f"mod1:{key}"))


@router.post("/models/{mid}/plans/{kind}", summary="MOD1: upload the 2D or 3D plan (image or PDF, max 25 MB) to Object Storage with thumbnails")
async def upload_plan(mid: str, kind: str, file: UploadFile = File(...), user=Depends(vv1.editor)):
    if kind not in ("2d", "3d"):
        raise AppError(404, "Unknown plan")
    m = await model(mid)
    name = (file.filename or "plan").strip()[:120]
    ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
    glb = kind == "3d" and ext in MODEL3D
    if ext not in PLAN_EXT and not glb:
        raise AppError(400, "Use an image (PNG, JPG, WEBP) or a PDF" + (", or a GLB / GLTF 3D model" if kind == "3d" else ""))
    cap = MAX3D if glb else MAX
    data = await file.read(cap + 1)
    if len(data) > cap:
        raise AppError(413, f"Too large (max {cap // (1024 * 1024)} MB)")
    if not data:
        raise AppError(400, "The file is empty")
    ct = MODEL3D[ext] if glb else PLAN_EXT[ext]
    try:
        path, a = await run_in_threadpool(model_file if glb else plan_files, name, data, ct, f"{mid}/{kind}")
    except Exception:  # noqa: BLE001
        raise AppError(400, "This file couldn't be read")
    if a:
        await db.assets.update_one({"id": a["id"]}, {"$setOnInsert": a}, upsert=True)
    doc = {"name": name, "ext": ext, "path": path, "asset_id": a["id"] if a else None, "content_type": ct, "size": len(data), "at": now_iso(), "by": user["name"]}
    await touch(m, {f"plan{kind}": doc}, user, f"{m['name']}: {kind.upper()} plan {name}")
    return await model_out(await model(mid), user)


@router.delete("/models/{mid}/plans/{kind}", summary="MOD1: remove the 2D / 3D plan from the model (the stored file is kept)")
async def remove_plan(mid: str, kind: str, user=Depends(vv1.editor)):
    m = await model(mid)
    await touch(m, {f"plan{kind}": None}, user, f"{m['name']}: {kind.upper()} plan removed")
    return await model_out(await model(mid), user)


@router.get("/models/{mid}/plans/{kind}/file", summary="MOD1: open the stored plan file (original image or PDF)")
async def plan_file(mid: str, kind: str, user=Depends(vv1.viewer)):
    from storage import get_object
    p = (await model(mid)).get(f"plan{kind}")
    if not p:
        raise AppError(404, "No plan")
    data, ct = await run_in_threadpool(get_object, p["path"])
    return Response(data, media_type=p["content_type"] or ct, headers={"Content-Disposition": f'inline; filename="{p["name"]}"'})


# ---------- status ----------
@router.post("/models/{mid}/confirm", summary="MOD1/FIX1: Mark ready — needs the essentials (a space + walkthrough or gallery); other gaps stay as advice")
async def confirm(mid: str, user=Depends(vv1.editor)):
    m = await model(mid)
    miss = [c for c in await checklist(m) if c["required"] and not c["ok"]]
    if miss:
        raise AppError(409, miss[0]["missing"], code="incomplete")
    await touch(m, {"status": "confirmed", "confirmed_at": now_iso(), "confirmed_by": user["name"]}, user, f"Marked {m['name']} ready")
    return await model_out(await model(mid), user)


@router.post("/models/{mid}/unconfirm", summary="FIX1: Owner moves a Ready model back to In progress")
async def unconfirm(mid: str, user=Depends(vv1.editor)):
    if user["role"] != "Owner":
        raise AppError(403, "Only the Owner can move a model back to In progress")
    m = await model(mid)
    await touch(m, {"status": "draft"}, user, f"{m['name']} back to In progress")
    return await model_out(await model(mid), user)


class ArchiveIn(BaseModel):
    archived: bool = True


@router.post("/models/{mid}/archive", summary="MOD1: archive (hidden from dropdowns; flats keep it) or bring back")
async def archive(mid: str, b: ArchiveIn, user=Depends(vv1.editor)):
    m = await model(mid)
    await touch(m, {"archived": b.archived}, user, f"{'Archived' if b.archived else 'Restored'} {m['name']}")
    return await model_out(await model(mid), user)


@router.delete("/models/{mid}", summary="MOD1: delete an unused model; refused 'Used by N flats — remove it from them first' (Archive instead)")
async def delete(mid: str, user=Depends(vv1.editor)):
    m = await model(mid)
    n = len([u for u in await users_of(mid) if u["id"] != m["ref_unit_id"]])  # FIX1: its own source flat doesn't count
    if n:
        raise AppError(409, f"Used by {n} flat{'s' if n != 1 else ''} — remove it from them first", code="in_use")
    fams = await db.projects.count_documents({"kind": "family", "flats.unit_id": m["ref_unit_id"], "deleted_at": None})
    if fams:
        raise AppError(409, f"Used by {fams} famil{'ies' if fams != 1 else 'y'} — archive instead", code="in_use")
    await touch(m, {"deleted_at": now_iso()}, user, f"Deleted {m['name']}")
    await db.units.update_one({"id": m["ref_unit_id"], "model_id": mid}, {"$set": {"model_id": None}})
    return {"deleted": m["name"]}


# ---------- apply ----------
class ApplyIn(BaseModel):
    ids: List[str] = Field(min_length=1, max_length=500)
    model_id: Optional[str] = None


@router.post("/towers/{tid}/apply-model", summary="MOD1: set the model of one or many flats (only model_id is stored — no files or items copied); Undo 30 days")
async def apply(tid: str, b: ApplyIn, user=Depends(vv1.editor)):
    t = await vv1.tower(tid)
    m = None
    if b.model_id:
        m = await model(b.model_id)
        if m["tower_id"] != tid or m.get("archived"):
            raise AppError(400, "Choose a model of this tower")
    prev = {u["id"]: u.get("model_id") async for u in db.units.find({"id": {"$in": b.ids}, "tower_id": tid, **LIVE}, {"_id": 0, "id": 1, "model_id": 1})}
    r = await db.units.update_many({"id": {"$in": list(prev)}}, {"$set": {"model_id": m["id"] if m else None}})
    text = f"{t['name']}: {len(prev)} flat{'s' if len(prev) != 1 else ''} → {m['name'] if m else 'No model'}"
    await vv1.log(t["site_id"], "apply", text, user, tid, model_id=m["id"] if m else None, prev=prev,
                  undo_until=(datetime.now(timezone.utc) + timedelta(days=vv1.UNDO_DAYS)).isoformat())
    return {"updated": r.matched_count, "model": m["name"] if m else None}


async def undo_apply(x, user):
    back = 0
    for fid, old in (x.get("prev") or {}).items():
        r = await db.units.update_one({"id": fid, "model_id": x.get("model_id"), **LIVE}, {"$set": {"model_id": old}})
        back += r.modified_count
    return back


# ---------- flat's own values + the resolved pack ----------
class OwnIn(BaseModel):
    walkthrough_url: Optional[str] = Field(None, max_length=600)
    gallery_url: Optional[str] = Field(None, max_length=600)


@router.put("/flats/{fid}/own", summary="MOD1: a flat's own walkthrough (tour_links kind flat) / gallery link, used before its model's")
async def own(fid: str, b: OwnIn, user=Depends(vv1.editor)):
    u = await vv1.flat(fid)
    t = await vv1.tower(u["tower_id"])
    if b.walkthrough_url:
        await vv1.save_walk("flat", fid, u["site_id"], f"{t['name']} · {u['number']}", b.walkthrough_url, user, t["id"])
    if b.gallery_url is not None:
        await db.units.update_one({"id": fid}, {"$set": {"vv_gallery_url": b.gallery_url.strip() or None}})
        await vv1.log(u["site_id"], "edit", f"{t['name']}: {u['number']} own gallery {'saved' if b.gallery_url.strip() else 'cleared'}", user, t["id"])
    return await pack(fid, user)


async def plan_at(scope, key, val, kind):
    p = await db.plan_files.find_one({"scope": scope, key: val, "kind": kind, "deleted_at": None}, {"_id": 0, "name": 1, "asset_id": 1})
    return {"name": p["name"], "asset_id": p["asset_id"]} if p else None


@router.get("/flats/{fid}/pack", summary="MOD1: a flat's resolved pack — walkthrough, gallery, plans, spaces: flat's own → model → tower → project (each says where it came from)")
async def pack(fid: str, user=Depends(vv1.viewer)):
    u = await vv1.flat(fid)
    m = await db.models.find_one({"id": u.get("model_id"), "deleted_at": None}, {"_id": 0}) if u.get("model_id") else None
    w = None
    for kind, tid, src in (("flat", fid, "flat"), ("model", m and m["id"], "model"), ("tower", u["tower_id"], "tower"), ("project", u["site_id"], "project")):
        if tid and (got := await vv1.walk(kind, tid)):
            mode = ((m or {}).get("walkthrough") or {}).get("default_mode") if kind == "model" else None
            w = {**walk_out({**got, "default_mode": mode or "auto_walk"}), "source": src}
            break
    g = ({"url": u["vv_gallery_url"], "source": "flat"} if u.get("vv_gallery_url") else {"url": m["gallery_url"], "source": "model"} if m and m.get("gallery_url")
         else {"url": w["gallery"], "source": w["source"]} if w else None)
    plans = {}
    for kind in ("2d", "3d"):
        p = await plan_at("unit", "unit_id", fid, kind)
        p = {**p, "source": "flat"} if p else ({**plan_out(m[f"plan{kind}"], m["id"], kind), "source": "model"} if m and m.get(f"plan{kind}") else None)
        p = p or ((await plan_at("tower", "tower_id", u["tower_id"], kind)) and {**await plan_at("tower", "tower_id", u["tower_id"], kind), "source": "tower"})
        p = p or ((await plan_at("project", "site_id", u["site_id"], kind)) and {**await plan_at("project", "site_id", u["site_id"], kind), "source": "project"})
        plans[kind] = p
    sp = ({"list": u["vv_spaces"], "source": "flat"} if u.get("vv_spaces") else {"list": sorted(m.get("spaces") or [], key=lambda s: s["order"]), "source": "model"} if m else {"list": [], "source": None})
    out = {"flat": {"id": fid, "code": u["number"], "tower_id": u["tower_id"]}, "model": {"id": m["id"], "name": m["name"], "status": m["status"], "archived": bool(m.get("archived"))} if m else None,
            "walkthrough": w, "gallery": g, "plans": plans, "spaces": sp}
    for h in PACK_HOOKS:
        await h(u, m, out)
    return out
