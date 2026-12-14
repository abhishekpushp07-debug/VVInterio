"""ID1 picture foundation API (/api/pictures): curation queue, coverage + provider usage, sourcing batches (preview), VV uploads, private inspiration vault with Pinterest embeds, Owner settings (pre-approval, AI render lane stub — zero calls)."""
import os
import random
import re
import subprocess
import sys
import uuid
from typing import List, Optional
from urllib.parse import parse_qs, urlparse

from fastapi import APIRouter, Depends, File, Form, UploadFile
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

import pictures_sources as S
import pictures_taxonomy as T
from core import AppError, current_user, db, now_iso
from routes_studio import roles_only

router = APIRouter(prefix="/api/pictures", tags=["pictures (ID1)"])
curator = roles_only(["Owner", "Designer"], "Only the Owner or a Designer can curate pictures")
owner = roles_only(["Owner"], "Only the Owner can change picture settings")
HERE = os.path.dirname(os.path.abspath(__file__))
KEPT = ["Candidate", "Approved", "Pre-approved"]
STRICT = {"tv_wall": 0.95, "ceiling": 0.95, "utility": 0.95, "study": 0.95}  # same as pictures_job.STRICT (easily confused classes)
HIDE = {"_id": 0, "emb": 0, "phash": 0}
DEFAULTS = {"pre_approval": False, "room_conf_min": 0.8, "not_room_max": 0.15, "sample_rate": 0.1, "target_per_cell": 6,
            "ai_lane": {"enabled": False, "budget_cap_inr": 0, "monthly_image_cap": 0}}
CONSENT = ["Client consent — portfolio & website", "Client consent — studio use only", "VV render — own work"]


def memory_room(need=2_300_000_000):
    """A classifier process needs ~2 GB; refuse a batch rather than push the container over its memory limit."""
    try:
        cap = int(open("/sys/fs/cgroup/memory.max").read().strip())
        anon = next(int(x.split()[1]) for x in open("/sys/fs/cgroup/memory.stat") if x.startswith("anon "))
        return anon + need < cap
    except (OSError, ValueError, StopIteration):
        return True


def clip_available():
    try:
        import pictures_clip
        return pictures_clip.available()
    except Exception:  # noqa: BLE001
        return False


async def get_settings():
    s = await db.picture_settings.find_one({"id": "settings"}, {"_id": 0}) or {}
    return {**DEFAULTS, **s, "ai_lane": {**DEFAULTS["ai_lane"], **(s.get("ai_lane") or {})}}


async def reset_stale_jobs():
    """Boot step: a sourcing job whose process is gone (restart) is marked interrupted so batches are not blocked; the cursor is kept (resumable)."""
    n = 0
    async for j in db.picture_jobs.find({"state": {"$in": ["running", "queued"]}}, {"id": 1, "pid": 1}):
        alive = False
        if j.get("pid"):
            try:
                os.kill(j["pid"], 0)
                alive = True
            except OSError:
                alive = False
        if not alive:
            await db.picture_jobs.update_one({"id": j["id"]}, {"$set": {"state": "interrupted", "finished_at": now_iso()}})
            n += 1
    return f"{n} interrupted picture jobs marked"


@router.get("/taxonomy", summary="Room classes (mapped from the 20 area types), styles, levels, licences")
async def taxonomy(user=Depends(curator)):
    return {"rooms": [{"id": r[0], "label": r[1], "area_types": r[2]} for r in T.ROOM_CLASSES], "styles": [{"id": s[0], "label": s[1], "levels": s[2]} for s in T.STYLES],
            "levels": T.LEVELS, "sources": list(S.LIMITS) + ["vv_upload", "vault"], "licences": S.LICENCE_LABEL, "consent": CONSENT}


@router.get("/models", summary="OPS1 REQ-705: are the local picture models (separate curation env) installed on this server?")
async def models_status(user=Depends(curator)):
    ok = clip_available()
    return {"installed": ok, "message": None if ok else "Picture models not installed on this server"}



@router.get("", summary="Curation queue / library: filter by status, room, style, source, confidence")
async def list_pictures(status: str = "Candidate", room: Optional[str] = None, style: Optional[str] = None, source: Optional[str] = None, min_conf: float = 0,
                        sample: bool = False, unsure: bool = False, reason: Optional[str] = None, sort: str = "rank", limit: int = 60, offset: int = 0, user=Depends(curator)):
    q = {} if status == "All" else {"status": status}
    if room:
        q["room_class"] = room
    if style:
        q["$or"] = [{"style": style}, {"style_tags": style}]
    if source:
        q["source"] = source
    if min_conf:
        q["room_conf"] = {"$gte": min_conf}
    if sample:
        q["sample_review"] = True
    if unsure:
        q["unsure"] = True
    if reason:
        q["reject_reasons"] = reason
    order = {"rank": [("rank", 1), ("room_conf", -1), ("id", 1)], "confidence": [("room_conf", -1), ("id", 1)], "low": [("room_conf", 1), ("id", 1)],
             "newest": [("created_at", -1), ("id", 1)], "fit": [("indian_fit", -1), ("id", 1)]}.get(sort, [("rank", 1), ("id", 1)])
    rows = await db.pictures.find(q, HIDE).sort(order).skip(offset).limit(min(limit, 200)).to_list(200)
    return {"total": await db.pictures.count_documents(q), "items": rows}


@router.get("/stats", summary="Coverage dashboard: room class × style (approved / candidates / needed), totals by provider and status, provider usage vs limits")
async def stats(user=Depends(curator)):
    cfg = await get_settings()
    cells = {}
    async for x in db.pictures.aggregate([{"$match": {"status": {"$in": KEPT}}}, {"$group": {"_id": {"r": "$room_class", "s": "$style", "st": "$status", "vv": {"$eq": ["$source", "vv_upload"]}}, "n": {"$sum": 1}}}]):
        k = f"{x['_id']['r']}|{x['_id'].get('s')}"
        c = cells.setdefault(k, {"approved": 0, "candidates": 0, "vv": 0})
        c["candidates" if x["_id"]["st"] == "Candidate" else "approved"] += x["n"]
        if x["_id"]["vv"]:
            c["vv"] += x["n"]
    for c in cells.values():
        c["needed"] = max(0, cfg["target_per_cell"] - c["approved"])
    by = {}
    async for x in db.pictures.aggregate([{"$group": {"_id": {"src": "$source", "st": "$status"}, "n": {"$sum": 1}}}]):
        by.setdefault(x["_id"]["src"], {})[x["_id"]["st"]] = x["n"]
    rooms = {x["_id"]: x["n"] async for x in db.pictures.aggregate([{"$match": {"status": {"$in": KEPT}}}, {"$group": {"_id": "$room_class", "n": {"$sum": 1}}}])}
    reasons = {x["_id"]: x["n"] async for x in db.pictures.aggregate([{"$match": {"status": "Rejected"}}, {"$unwind": "$reject_reasons"}, {"$group": {"_id": "$reject_reasons", "n": {"$sum": 1}}}])}
    usage = {u["provider"]: u for u in await db.picture_usage.find({}, {"_id": 0, "window_start_ts": 0}).to_list(20)}
    en = S.enabled()
    providers = [{"id": p, "enabled": en[p], "per": lim["per"], "limit": (usage.get(p) or {}).get("limit") or lim["limit"], "reserve": lim["reserve"],
                  "window_count": (usage.get(p) or {}).get("window_count", 0), "remaining": (usage.get(p) or {}).get("remaining"),
                  "total_calls": (usage.get(p) or {}).get("total_calls", 0), "pings": (usage.get(p) or {}).get("calls_ping", 0), "last_call_at": (usage.get(p) or {}).get("last_call_at"),
                  "stored": p in S.STORED, "note": "Dormant until PEXELS_API_KEY is added" if p == "pexels" and not en[p] else None} for p, lim in S.LIMITS.items()]
    classified = await db.pictures.count_documents({"status": {"$in": KEPT}, "room_class": {"$exists": True}})
    jobs = await db.picture_jobs.find({}, {"_id": 0, "cursor": 0}).sort("started_at", -1).limit(8).to_list(8)
    audits = await db.picture_reviews.find({"id": {"$regex": "^auto_audit"}}, {"_id": 0, "id": 1, "n": 1, "wrong": 1, "at": 1}).sort("at", 1).to_list(20)
    last = audits[-1] if audits else None
    auto = {"approved": await db.pictures.count_documents({"auto_approved": True, "status": "Pre-approved", "test_only": {"$ne": True}}),
            "unsure": await db.pictures.count_documents({"status": "Candidate", "unsure": True, "test_only": {"$ne": True}}),
            "reported": await db.pictures.count_documents({"reported": True, "test_only": {"$ne": True}}), "audits": audits, "precision": round(1 - last["wrong"] / last["n"], 3) if last else None}
    return {"auto": auto, "cells": cells, "by_source": by, "rooms": rooms, "reasons": reasons, "providers": providers, "classified": classified, "target": 2000,
            "pending_pings": await db.pictures.count_documents({"ping_pending": True}), "jobs": jobs, "classifier": clip_available(),
            "ai_lane": cfg["ai_lane"], "pre_approval": cfg["pre_approval"], "target_per_cell": cfg["target_per_cell"],
            "ai_calls_id1": await db.ai_calls.count_documents({"kind": {"$regex": "^picture"}})}


class DecideIn(BaseModel):
    ids: List[str] = Field(min_length=1, max_length=500)
    action: str
    room_class: Optional[str] = None
    style: Optional[str] = None
    angle: Optional[str] = None
    reason: Optional[str] = Field(default=None, max_length=120)


def kick_pings():
    subprocess.Popen([sys.executable, os.path.join(HERE, "pictures_job.py"), "pings"], cwd=HERE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)


@router.post("/decide", summary="Approve / reject / change room class / tag style / set angle — one or many (keyboard queue + bulk)")
async def decide(b: DecideIn, user=Depends(curator)):
    by = {"decided_by": user["name"], "decided_at": now_iso()}
    q = {"id": {"$in": b.ids}}
    if b.action == "approve":
        q["status"] = {"$in": ["Candidate", "Pre-approved", "Rejected"]}
        q["reject_reasons"] = {"$nin": ["licence not allowed", "duplicate", "low resolution"]}
        q["$or"] = [{"source": {"$in": ["unsplash", "pexels"]}}, {"asset_id": {"$exists": True}}]
        upd = {"$set": {"status": "Approved", "sample_review": False, **by}, "$unset": {"reject_reasons": ""}}
    elif b.action == "reject":
        upd = {"$set": {"status": "Rejected", "reject_reasons": [b.reason or "designer rejected"], "ping_pending": False, **by}}
    elif b.action == "restore":
        q["reject_reasons"] = {"$nin": ["licence not allowed", "duplicate", "low resolution"]}
        q["$or"] = [{"source": {"$in": ["unsplash", "pexels"]}}, {"asset_id": {"$exists": True}}]
        upd = {"$set": {"status": "Candidate", **by}, "$unset": {"reject_reasons": ""}}
    elif b.action == "undo_auto":  # undo of a decision on an auto-approved picture: back to Pre-approved
        q.update({"auto_approved": True, "reported": {"$ne": True}})
        q["reject_reasons"] = {"$nin": ["licence not allowed", "duplicate", "low resolution"]}
        upd = {"$set": {"status": "Pre-approved", "decided_by": "Auto-approved by studio"}, "$unset": {"reject_reasons": ""}}
    elif b.action == "room":
        if b.room_class not in T.ROOM_IDS:
            raise AppError(400, "Unknown room class")
        upd = {"$set": {"room_class": b.room_class, "room_set_by": user["name"], **by}}
    elif b.action == "style":
        if b.style not in T.STYLE_IDS:
            raise AppError(400, "Unknown style")
        upd = {"$set": {"style": b.style, "level_fit": next(s[2] for s in T.STYLES if s[0] == b.style), **by}, "$addToSet": {"style_tags": b.style}}
    elif b.action == "angle":
        if b.angle not in ("hero", "wide", "detail", "evening"):
            raise AppError(400, "Angle is hero, wide, detail or evening")
        upd = {"$set": {"angle": b.angle, **by}}
    else:
        raise AppError(400, "Action is approve, reject, restore, room, style or angle")
    r = await db.pictures.update_many(q, upd)
    if b.action == "approve":
        n = await db.pictures.update_many({"id": {"$in": b.ids}, "source": "unsplash", "status": "Approved", "pinged_at": {"$exists": False}}, {"$set": {"ping_pending": True}})
        if n.modified_count:
            kick_pings()
    if b.action in ("approve", "restore") and r.modified_count < len(b.ids) and len(b.ids) == 1:
        raise AppError(409, "This picture cannot be approved (licence not allowed, duplicate or too small)")
    return {"updated": r.modified_count}


@router.get("/settings", summary="Picture settings (pre-approval, thresholds, AI render lane)")
async def settings_get(user=Depends(curator)):
    return await get_settings()


class AiLaneIn(BaseModel):
    enabled: bool = False
    budget_cap_inr: int = Field(default=0, ge=0, le=1_000_000)
    monthly_image_cap: int = Field(default=0, ge=0, le=10_000)


class SettingsIn(BaseModel):
    pre_approval: Optional[bool] = None
    room_conf_min: Optional[float] = Field(default=None, ge=0.5, le=1)
    not_room_max: Optional[float] = Field(default=None, ge=0, le=0.5)
    sample_rate: Optional[float] = Field(default=None, ge=0, le=1)
    target_per_cell: Optional[int] = Field(default=None, ge=1, le=100)
    ai_lane: Optional[AiLaneIn] = None


@router.patch("/settings", summary="Owner: Studio pre-approval switch + thresholds, coverage target, AI render lane switch + budget cap")
async def settings_patch(b: SettingsIn, user=Depends(owner)):
    upd = {k: v for k, v in b.model_dump(exclude_none=True).items()}
    await db.picture_settings.update_one({"id": "settings"}, {"$set": {"id": "settings", **upd, "updated_by": user["name"], "updated_at": now_iso()}}, upsert=True)
    return await get_settings()


class ApplyIn(BaseModel):
    batch_id: Optional[str] = None


@router.post("/preapprove/apply", summary="Owner: Auto-approval v2 over classified candidates (optionally one batch) — all of model A, model B, search room and metadata must agree; others become Unsure")
async def preapprove_apply(b: ApplyIn = ApplyIn(), user=Depends(owner)):
    import pictures_auto as AU
    cfg = await get_settings()
    if not cfg["pre_approval"]:
        raise AppError(409, "Studio auto-approval is off")
    n = u = 0
    q = {"status": "Candidate", "siglip": {"$exists": True}, **({"batch_id": b.batch_id} if b.batch_id else {})}
    async for d in db.pictures.find(q, {"_id": 0, "emb": 0}):
        ok, why = AU.decide(d)
        if ok:
            await db.pictures.update_one({"id": d["id"]}, {"$set": {"status": "Pre-approved", "auto_approved": True, "decided_by": "Auto-approved by studio", "decided_at": now_iso(),
                                                               "auto_rule": "v2", "unsure": False, "sample_review": random.random() < cfg["sample_rate"], "ping_pending": d["source"] == "unsplash"}})
            n += 1
        else:
            await db.pictures.update_one({"id": d["id"]}, {"$set": {"unsure": True, "unsure_reasons": why}})
            u += 1
    if n:
        kick_pings()
    if not b.batch_id:
        import pictures_auto
        pictures_auto.dedupe()
    return {"pre_approved": n, "unsure": u}


@router.post("/ai-lane/render", summary="AI render lane (stub): Owner switch + budget cap; makes zero AI calls in ID1")
async def ai_render(user=Depends(curator)):
    cfg = await get_settings()
    if not cfg["ai_lane"]["enabled"]:
        raise AppError(423, "AI render lane is off (Owner pause) — no AI call was made")
    raise AppError(409, "AI render lane is built as a stub in ID1 — no AI call was made")


class BatchIn(BaseModel):
    style: Optional[str] = None
    room: Optional[str] = None
    cap: int = Field(default=30, ge=1, le=60)
    providers: Optional[List[str]] = None


@router.post("/batch", summary="Run a sourcing batch (style × room, capped) — preview curation server only (local OpenCLIP)")
async def batch(b: BatchIn, user=Depends(curator)):
    if b.style and b.style not in T.STYLE_IDS or b.room and b.room not in T.ROOM_IDS:
        raise AppError(400, "Unknown style or room class")
    if b.providers and any(p not in S.LIMITS for p in b.providers):
        raise AppError(400, "Unknown provider")
    if not clip_available():
        raise AppError(409, "Picture models not installed on this server")
    if await db.picture_jobs.count_documents({"state": {"$in": ["running", "queued"]}, "id": {"$ne": "sourcing"}}):
        raise AppError(409, "A sourcing batch is already running")
    if not memory_room():
        raise AppError(409, "The curation server is busy with the bulk sourcing job — try the batch again in a few minutes")
    bid = f"b_{uuid.uuid4().hex[:8]}"
    await db.picture_jobs.insert_one({"id": bid, "state": "queued", "style": b.style, "room": b.room, "cap": b.cap, "by": user["name"], "started_at": now_iso(), "new": 0, "calls": 0})
    import pictures_clip
    args = [pictures_clip.CURATION_PY, os.path.join(HERE, "pictures_job.py"), "batch", "--id", bid, "--cap", str(b.cap)]  # OPS1: models run in the separate curation env
    args += (["--style", b.style] if b.style else []) + (["--room", b.room] if b.room else []) + (["--providers", ",".join(b.providers)] if b.providers else [])
    subprocess.Popen(args, cwd=HERE, stdout=open(f"/tmp/{bid}.log", "w"), stderr=subprocess.STDOUT, start_new_session=True)
    return {"id": bid, "state": "queued"}


@router.get("/jobs/{job_id}", summary="Sourcing job / batch progress")
async def job(job_id: str, user=Depends(curator)):
    j = await db.picture_jobs.find_one({"id": job_id}, {"_id": 0, "cursor": 0})
    if not j:
        raise AppError(404, "No such job")
    j["kept"] = await db.pictures.count_documents({"batch_id": job_id, "status": {"$in": KEPT}})
    j["rejected"] = await db.pictures.count_documents({"batch_id": job_id, "status": "Rejected"})
    return j


@router.post("/jobs/{job_id}/stop", summary="Stop a sourcing job at the next step (resumable)")
async def job_stop(job_id: str, user=Depends(curator)):
    r = await db.picture_jobs.update_one({"id": job_id}, {"$set": {"stop": True}})
    if not r.matched_count:
        raise AppError(404, "No such job")
    return {"stopping": True}


# ---------- VV own project photos / renders (lane C, ranked first) ----------
def _store_upload(data, mime, room, kind):
    import pictures_quality as Q
    from media import make_asset
    img = Q.load(data)
    m = Q.metrics(img)
    asset = make_asset("pictures/vv", f"pictures/vv/{uuid.uuid4().hex}", data, mime, {"picture": {"kind": kind, "room_class": room}})
    return asset, m, img.size


@router.post("/upload", summary="Owner / Designer: bulk-upload VV project photos and renders tagged by room, design, society/flat and consent — ranked first")
async def upload(files: List[UploadFile] = File(...), room_class: str = Form(...), style: Optional[str] = Form(None), kind: str = Form("photo"), consent: str = Form(...),
                 site_id: Optional[str] = Form(None), flat: Optional[str] = Form(None), user=Depends(curator)):
    import pictures_quality as Q
    if room_class not in T.ROOM_IDS or (style and style not in T.STYLE_IDS):
        raise AppError(400, "Choose a room class (and a known style)")
    if kind not in ("photo", "render") or consent not in CONSENT or (kind == "photo" and consent == CONSENT[2]) or (kind == "render" and consent != CONSENT[2]):
        raise AppError(400, "Client photos need client consent; renders are VV own work")
    if len(files) > 30:
        raise AppError(400, "Up to 30 files at a time")
    site = await db.sites.find_one({"id": site_id}, {"_id": 0, "id": 1, "name": 1}) if site_id else None
    if site_id and not site:
        raise AppError(404, "Unknown society")
    out = []
    for f in files:
        data = await f.read()
        if f.content_type not in ("image/jpeg", "image/png", "image/webp") or len(data) > 25_000_000:
            raise AppError(400, f"{f.filename}: JPEG, PNG or WebP up to 25 MB")
        try:
            asset, m, (w, h) = await run_in_threadpool(_store_upload, data, f.content_type, room_class, kind)
        except Exception as e:  # noqa: BLE001
            raise AppError(400, f"{f.filename}: not a readable image ({type(e).__name__})")
        asset.update({"audience": "Private", "rights": "Own photo", "classification": "vv own"})
        await db.assets.replace_one({"id": asset["id"]}, asset, upsert=True)
        doc = {"id": uuid.uuid4().hex[:12], "source": "vv_upload", "source_id": asset["id"], "asset_id": asset["id"], "title": f.filename[:120], "width": w, "height": h,
               "stored": {"w": w, "h": h}, "room_class": room_class, "room_conf": 1.0, "style": style, "style_tags": [style] if style else [], "level_fit": next((s[2] for s in T.STYLES if s[0] == style), []),
               "kind": kind, "consent": consent, "site": site, "flat": (flat or "")[:40] or None, "palette": m["palette"], "focal": m["focal"], "phash": m["phash"],
               "size_class": Q.size_class(w, h), "angle": "wide", "licence": {"code": "vv-own", "label": S.LICENCE_LABEL["vv-own"], "url": None},
               "credit": {"name": "VV Interio", "url": None, "text": "VV Interio · " + ("own render" if kind == "render" else "finished project")}, "status": "Approved", "rank": 0,
               "decided_by": user["name"], "decided_at": now_iso(), "created_at": now_iso(), "by": user["name"]}
        await db.pictures.insert_one(dict(doc))
        doc.pop("phash")
        out.append(doc)
    return {"uploaded": len(out), "items": out}


# ---------- private inspiration vault (Google / Livspace / Pinterest / any link) ----------
class VaultIn(BaseModel):
    url: str = Field(min_length=8, max_length=2000)
    note: str = Field(default="", max_length=300)
    room_class: Optional[str] = None
    style: Optional[str] = None


def vault_kind(url):
    u = urlparse(url)
    host = (u.hostname or "").lower()
    if u.scheme not in ("http", "https") or not host:
        raise AppError(400, "Paste a full http(s) link")
    if "pinterest." in host or host == "pin.it":
        parts = [p for p in u.path.split("/") if p]
        if parts[:1] == ["pin"] and len(parts) >= 2:
            return "pinterest_pin", {}
        return ("pinterest_board", {}) if len(parts) >= 2 else ("pinterest_profile", {})
    if "google." in host and ("imgres" in u.path or "tbm=isch" in u.query or "udm=2" in u.query):
        qs = parse_qs(u.query)
        return "google_images", {"image_url": (qs.get("imgurl") or [None])[0], "source_page": (qs.get("imgrefurl") or [None])[0]}
    if "livspace." in host:
        return "livspace", {}
    if re.search(r"\.(jpe?g|png|webp)(\?|$)", u.path.lower()):
        return "image_link", {"image_url": url}
    return "web_page", {}


@router.get("/vault", summary="Private inspiration vault — staff only, never public, never in PDFs")
async def vault_list(user=Depends(curator)):
    return {"items": await db.picture_vault.find({"archived": {"$ne": True}}, {"_id": 0}).sort("created_at", -1).to_list(500)}


@router.post("/vault", summary="Save any link (Google Images, Livspace, Pinterest, anywhere) as a private reference — nothing is downloaded")
async def vault_add(b: VaultIn, user=Depends(curator)):
    kind, extra = vault_kind(b.url.strip())
    if await db.picture_vault.find_one({"url": b.url.strip(), "archived": {"$ne": True}}, {"_id": 1}):
        raise AppError(409, "This link is already in the vault")
    doc = {"id": uuid.uuid4().hex[:12], "url": b.url.strip(), "kind": kind, **extra, "note": b.note, "room_class": b.room_class if b.room_class in T.ROOM_IDS else None,
           "style": b.style if b.style in T.STYLE_IDS else None, "private": True, "status": "Reference only", "by": user["name"], "created_at": now_iso()}
    await db.picture_vault.insert_one(dict(doc))
    return doc


class EvidenceIn(BaseModel):
    licence_code: str
    licence_url: str = Field(min_length=8, max_length=500)
    source_page_url: str = Field(min_length=8, max_length=1000)
    image_url: Optional[str] = Field(default=None, max_length=2000)
    creator: str = Field(min_length=2, max_length=160)
    evidence_note: str = Field(min_length=10, max_length=500)
    checked: bool = False


@router.post("/vault/{vid}/import", summary="Verify licence & import — only with licence evidence from the source page (CC0 / PDM / CC BY / CC BY-SA / written permission); Pinterest never")
async def vault_import(vid: str, b: EvidenceIn, user=Depends(curator)):
    v = await db.picture_vault.find_one({"id": vid, "archived": {"$ne": True}}, {"_id": 0})
    if not v:
        raise AppError(404, "Not in the vault")
    if v["kind"].startswith("pinterest"):
        raise AppError(403, "Pinterest pins and boards are shown only through Pinterest's own embed — they are never imported")
    if v.get("imported_picture_id"):
        raise AppError(409, "Already imported")
    if b.licence_code not in S.ALLOWED | {"permission"}:
        raise AppError(400, "Only CC0, public domain, CC BY, CC BY-SA or written permission can be imported — never NC / ND or unknown")
    if not b.checked:
        raise AppError(400, "Confirm you checked the licence on the source page")
    for u in (b.licence_url, b.source_page_url, b.image_url or v.get("image_url") or ""):
        if u and not u.startswith(("http://", "https://")):
            raise AppError(400, "Links must start with http(s)://")
    img_url = b.image_url or v.get("image_url")
    if not img_url:
        raise AppError(400, "Add the direct image link from the source page")
    import pictures_quality as Q
    from media import make_asset
    try:
        data, mime = await run_in_threadpool(S.fetch_bytes, img_url)
        img = await run_in_threadpool(Q.load, data)
    except Exception as e:  # noqa: BLE001
        raise AppError(400, f"Could not read the image ({type(e).__name__})")
    w, h = img.size
    if max(w, h) < 1600:
        raise AppError(400, f"Too small to use ({w}×{h}); pictures need ≥1600 px on the long side")
    m = await run_in_threadpool(Q.metrics, img)
    mime = mime if mime in ("image/jpeg", "image/png", "image/webp") else "image/jpeg"
    lic = {"code": b.licence_code, "label": S.LICENCE_LABEL[b.licence_code], "url": b.licence_url}
    credit = {"name": b.creator, "url": b.source_page_url, "text": f"{b.creator} · {S.LICENCE_LABEL[b.licence_code]}"}
    asset = await run_in_threadpool(make_asset, "pictures/vault", f"pictures/vault/{vid}", data, mime, {"picture": {"licence": lic, "credit": credit, "landing_url": b.source_page_url}})
    asset.update({"audience": "Private", "rights": f"{lic['label']} (vault)", "classification": "in review"})
    await db.assets.replace_one({"id": asset["id"]}, asset, upsert=True)
    pid = uuid.uuid4().hex[:12]
    await db.pictures.insert_one({"id": pid, "source": "vault", "source_id": vid, "asset_id": asset["id"], "title": v.get("note") or "", "width": w, "height": h, "stored": {"w": w, "h": h},
                                  "room_class": v.get("room_class") or "living", "room_conf": 0.5, "style": v.get("style"), "style_tags": [], "palette": m["palette"], "focal": m["focal"], "phash": m["phash"],
                                  "size_class": Q.size_class(w, h), "licence": lic, "credit": credit, "landing_url": b.source_page_url, "evidence": {**b.model_dump(), "by": user["name"], "at": now_iso()},
                                  "status": "Candidate", "rank": 2, "created_at": now_iso()})
    await db.picture_vault.update_one({"id": vid}, {"$set": {"imported_picture_id": pid, "status": "Imported with licence evidence", "evidence": {**b.model_dump(), "by": user["name"], "at": now_iso()}}})
    return {"picture_id": pid, "asset_id": asset["id"]}


@router.delete("/vault/{vid}", summary="Archive a vault reference (never hard-deleted)")
async def vault_archive(vid: str, user=Depends(curator)):
    r = await db.picture_vault.update_one({"id": vid}, {"$set": {"archived": True, "archived_by": user["name"], "archived_at": now_iso()}})
    if not r.matched_count:
        raise AppError(404, "Not in the vault")
    return {"archived": True}


class ReportIn(BaseModel):
    reason: str = Field(default="wrong picture", max_length=120)


@router.post("/{pid}/report", summary="Staff safety net: 'Wrong picture' — hides it everywhere (back to the queue, never shown) and counts on the dashboard")
async def report(pid: str, b: ReportIn = ReportIn(), user=Depends(current_user)):
    if user["role"] not in ("Owner", "Designer", "Consultant", "Publisher"):
        raise AppError(403, "Only studio, design and sales staff can report a picture")
    r = await db.pictures.update_one({"id": pid, "status": {"$in": ["Approved", "Pre-approved"]}},
                                     {"$set": {"status": "Candidate", "reported": True, "unsure": True, "unsure_reasons": [f"reported: {b.reason}"], "auto_approved": False,
                                               "reported_by": user["name"], "reported_at": now_iso()}})
    if not r.matched_count:
        raise AppError(404, "No approved picture with this id")
    return {"hidden": True}


@router.get("/{pid}", summary="One picture with credit + licence (viewer)")
async def one(pid: str, user=Depends(curator)):
    d = await db.pictures.find_one({"id": pid}, HIDE)
    if not d:
        raise AppError(404, "No such picture")
    if d.get("dup_of"):
        d["dup_original"] = await db.pictures.find_one({"id": d["dup_of"]}, {"_id": 0, "id": 1, "source": 1, "display": 1, "asset_id": 1, "credit": 1, "status": 1})
    return d
