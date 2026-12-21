"""DRM1 — "Upload your dream": what the customer brings (product pictures, vibe pictures, PDFs) becomes company library content at once
(WoA via woa_lib1.upsert with a STAFF decision; vibes as Vibe Board boards "From our meetings"; PDFs through the free PDF2 reader in its worker)
and, for this family, its choice in that room ("Your upload", planner vb1). Files go through the storage adapter (sha dedupe); never Base64. No prices."""
import asyncio
import hashlib
import re
import io
import os
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, UploadFile
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

import taxonomy as tx
from core import AppError, db, now_iso
from families import front
from routes_studio import roles_only

router = APIRouter(prefix="/api/drm1", tags=["DRM1 upload your dream"])
readers = roles_only(["Owner", "Consultant", "Front desk", "Designer", "Estimator"], "Only studio staff can see dream uploads")
IMG_MB, PDF_MB, MAX_N, UNDO_S = 15, 25, 40, 10
IMG = {"image/jpeg": "image/jpeg", "image/png": "image/png", "image/webp": "image/webp", "image/heic": "heic", "image/heif": "heic"}
SOURCE = "Meeting upload"
KINDS = ("product", "vibe", "pdf")


async def ctx(sid):
    import card1
    s, fid, uid = await card1.ctx(sid)
    return s, fid, uid


async def rooms_of(fid, uid):
    import roomplan
    try:
        _, rs, _ = await roomplan.rooms_of(fid, uid)
    except Exception:  # noqa: BLE001 — a flat without a plan still has Whole home
        rs = []
    return [{"id": r["id"], "name": r["name"]} for r in rs] + [{"id": "whole", "name": "Whole home"}]


def chips(room_name):
    """The room's fitting LIB1 categories (room-fit table); Whole home → every category."""
    import vb1
    keys = [k for k in tx.T if k != "other"]
    return keys if room_name == "Whole home" else [k for k in keys if vb1.fits(k, room_name)]


def guess(*texts):
    return tx.of(" ".join(os.path.splitext(t or "")[0].replace("-", " ").replace("_", " ") for t in texts))


def out(u):
    return {k: u.get(k) for k in ("id", "kind", "caption", "tags", "room_id", "room", "category", "category_label", "style_id", "asset_id", "file_name", "bytes",
                                  "status", "lib", "pdf", "by", "at", "planner")}


@router.get("/{sid}", summary="DRM1: this meeting's dream uploads, the rooms with their category chips (LIB1 room fit), all categories, styles and limits")
async def get_panel(sid: str, user=Depends(readers)):
    _, fid, uid = await ctx(sid)
    rs = await rooms_of(fid, uid)
    ups = [out(u) async for u in db.drm1_uploads.find({"family_id": fid, "unit_id": uid, "removed_at": None}, {"_id": 0}).sort("at", -1)]
    styles = [{"id": s["id"], "name": s["name"]} async for s in db.indesign_styles.find({}, {"_id": 0, "id": 1, "name": 1}).sort("id", 1)]
    return {"uploads": ups, "rooms": [{**r, "chips": chips(r["name"])} for r in rs], "categories": [{"key": k, "label": tx.label(k), "group": tx.group(k)} for k in tx.T],
            "styles": styles, "limits": {"image_mb": IMG_MB, "pdf_mb": PDF_MB, "per_home": MAX_N}, "count": len(ups),
            "can_edit": user["role"] != "Estimator"}


@router.get("/guess/category", summary="DRM1: free category preselection from a file name + caption (LIB1 taxonomy.of; no AI)")
async def get_guess(name: str = "", caption: str = "", user=Depends(readers)):
    return {"category": guess(caption, name) or guess(name)}


def _image(data, mime):
    """heic → jpg; returns (bytes, mime). Raises ValueError for a file that isn't a picture."""
    from PIL import Image
    if IMG[mime] == "heic":
        import pillow_heif
        pillow_heif.register_heif_opener()
        im = Image.open(io.BytesIO(data)).convert("RGB")
        b = io.BytesIO()
        im.save(b, "JPEG", quality=90)
        return b.getvalue(), "image/jpeg"
    Image.open(io.BytesIO(data)).verify()
    return data, mime


async def store_image(data, mime, name):
    import media
    import supa1
    data, mime = await run_in_threadpool(_image, data, mime)
    sha = hashlib.sha256(data).hexdigest()
    a = await media.reusable({"sha256": sha, "source": "drm1"})  # sha dedupe: one stored file per picture — never a fake:// / unreadable one
    if not a:
        a = await run_in_threadpool(media.make_asset, "drm1", f"drm1/{sha}", data, mime, {"label": "Dream upload", "file": name}, supa1.asset_put("drm1"), None, True)
        await db.assets.update_one({"id": a["id"]}, {"$set": a, "$unset": {"gone": 1}}, upsert=True)  # same stable id as a broken (fake:// / unreadable) copy → repaired in place
        _bg.add(t := asyncio.get_running_loop().create_task(variants_later(a["id"], data, mime)))
        t.add_done_callback(_bg.discard)
    return a


_bg = set()


async def variants_later(aid, data, mime):
    """Card / large / thumb after the response (the upload is already the family's choice and in WoA); the inventory row's card path follows."""
    import media
    import supa1
    try:
        full = await run_in_threadpool(media.make_asset, "drm1", "x", data, mime, {}, supa1.asset_put("drm1"))
        a = await db.assets.find_one({"id": aid}, {"_id": 0, "variants.original": 1, "sha256": 1})
        v = {**{k: x for k, x in full["variants"].items() if k != "original"}, "original": a["variants"]["original"]}
        await db.assets.update_one({"id": aid}, {"$set": {"variants": v}})
        await db.lib1_inventory.update_many({"id": a["sha256"], "path": a["variants"]["original"]["path"]}, {"$set": {"path": v["card"]["path"]}})
    except Exception:  # noqa: BLE001 — the original keeps serving
        import logging
        logging.getLogger("vv.drm1").exception("variants for %s", aid)


async def library_product(a, cat, room, caption, tags, link):
    """The company library row: LIB1 inventory (sha id) with a STAFF decision, then WoA at once (woa_lib1.upsert — a new aisle waits for 6)."""
    import lib1
    import woa_lib1
    import vb1
    kinds = vb1.space_kinds(room) or tx.rooms(cat)[:2]
    cur = await db.lib1_inventory.find_one({"id": a["sha256"]}, {"_id": 0}) or {}
    row = {"assets": list(dict.fromkeys((cur.get("assets") or []) + [a["id"]]))[:50], "n_assets": max(len(cur.get("assets") or []), 1), "w": a.get("width"), "h": a.get("height"),
           "path": a["variants"]["card"]["path"], "owned": True, "sources": sorted(set(cur.get("sources") or []) | {SOURCE}),
           "meta": cur.get("meta") or {"kind": "product", "category": cat, "conf": 1.0, "method": "metadata", "rooms": kinds, "title": caption, "tags": [], "material": []},
           "staff": {"kind": "product", "category": cat, "rooms": kinds, "title": caption, "conf": 1.0, "by": link["by"]}, "drm_tags": tags,
           "drm1": {**(cur.get("drm1") or {}), link["upload_id"]: link}}
    cur2 = lib1.current({**cur, **row})
    await db.lib1_inventory.update_one({"id": a["sha256"]}, {"$set": {**row, **cur2, "filed": lib1.filed(cur2)}, "$setOnInsert": {"id": a["sha256"], "created_at": now_iso()}}, upsert=True)
    await woa_lib1.upsert([a["sha256"]])
    live = bool(await db.woa_lib1.find_one({"inv_id": a["sha256"]}, {"_id": 1}))
    return {"inv_id": a["sha256"], "woa": "live" if live else "waiting for 6", "aisle": woa_lib1.family_of(cat)[0]}


async def library_vibe(a, room, caption, tags, style_id, link):
    """A VB1 library board, source Meeting upload → Vibe Board row "From our meetings" (newest first) + Vibe search."""
    import supa1
    import vb1
    code = f"DRM{link['upload_id'][:6].upper()}"
    lvl = (style_id or "").split("-")[0]
    b = {"id": f"drm1-{link['upload_id']}", "code": code, "name": caption, "collection": SOURCE, "source": SOURCE, "status": "approved", "type": "board",
         "images": [{"asset_id": a["id"]}], "hero_room": room, "style_id": style_id, "level": lvl if lvl in ("minimal", "modern", "royal") else "modern",
         "tags": tags, "mood_words": tags[:6], "furniture": [], "lighting": [], "decor": [], "drm1": link, "created_at": now_iso(),
         "test_only": bool(supa1.TEST.get()) or bool(re.search(r"uitest|tscheck", caption, re.I))}  # VB1 rule: test boards never in rows / search / usage
    await db.boards.update_one({"id": b["id"]}, {"$set": b}, upsert=True)
    vb1._cache.update(at=0, v=None)
    return {"board": code}


async def choose(s, fid, uid, room, u, row):
    """This family's choice: a card1 row (planner vb1) the SEL1 / VB1 planner reads as "Your upload"."""
    at = now_iso()
    doc = {"id": uuid.uuid4().hex[:12], "family_id": fid, "unit_id": uid, "room_id": None if room["id"] == "whole" else room["id"], "room": room["name"], "category_id": None,
           "img": None, "source": "Your upload", "at": at, "by": u["by"], "session_id": s["id"], "planner": "vb1", "planner_at": at, "drm1": u["id"], **row}
    await db.card1_selections.insert_one(dict(doc))
    return doc["id"]


def forget(fid, uid):
    import book1
    book1.CACHE.pop((fid, uid), None)


@router.post("/{sid}/upload", summary="DRM1: one dream upload (multipart): kind product | vibe | pdf, caption (≤120, required), tags, room, category (product), "
             "style (vibe) → company library at once + this family's choice; PDFs go to the free reader (worker)")
async def upload(sid: str, file: UploadFile = File(...), kind: str = Form(...), caption: str = Form(""), tags: str = Form(""), room_id: str = Form(...),
                 category: str = Form(""), style_id: str = Form(""), user=Depends(front)):
    s, fid, uid = await ctx(sid)
    name = (file.filename or "file")[:120]
    caption, tag_list = caption.strip(), [t.strip()[:30] for t in tags.split(",") if t.strip()][:12]
    if kind not in KINDS:
        raise AppError(400, "Choose Product picture, Vibe / mood picture or PDF", fields=["kind"])
    if not caption:
        raise AppError(400, f"Add a caption for {name}", fields=["caption"])
    if len(caption) > 120:
        raise AppError(400, "Keep the caption to 120 characters", fields=["caption"])
    rooms = {r["id"]: r for r in await rooms_of(fid, uid)}
    room = rooms.get(room_id)
    if not room:
        raise AppError(400, "Choose a room of this flat", fields=["room_id"])
    if kind == "product" and category not in tx.T:
        raise AppError(400, "Choose a category", fields=["category"])
    if kind == "vibe" and style_id and not await db.indesign_styles.find_one({"id": style_id}, {"_id": 1}):
        raise AppError(400, "Unknown style", fields=["style_id"])
    if await db.drm1_uploads.count_documents({"family_id": fid, "unit_id": uid, "removed_at": None}) >= MAX_N:
        raise AppError(400, f"Up to {MAX_N} dream uploads per home — remove one to add more")
    limit = (PDF_MB if kind == "pdf" else IMG_MB) * 1024 * 1024
    data = bytearray()
    while chunk := await file.read(1024 * 1024):
        data += chunk
        if len(data) > limit:
            raise AppError(413, f"{name} is too large", fields=["file"])
    mime = (file.content_type or "").lower()
    if kind == "pdf" and mime != "application/pdf" and not name.lower().endswith(".pdf"):
        raise AppError(400, f"{name} isn't a PDF", fields=["file"])
    if kind != "pdf" and mime not in IMG:
        raise AppError(400, f"{name}: a jpg, png, webp or heic picture", fields=["file"])
    up = {"id": uuid.uuid4().hex[:12], "family_id": fid, "unit_id": uid, "session_id": s["id"], "kind": kind, "caption": caption, "tags": tag_list, "room_id": room["id"],
          "room": room["name"], "category": category if kind == "product" else None, "category_label": tx.label(category) if kind == "product" else None,
          "style_id": style_id or None, "file_name": name, "bytes": len(data), "by": user["name"], "at": now_iso(), "removed_at": None, "planner": "vb1"}
    import note1
    safe = note1.mask(caption)  # no prices anywhere it travels (library, plan, book, TV); the upload keeps the caption as typed
    link = {"upload_id": up["id"], "family_id": fid, "unit_id": uid, "caption": safe, "by": user["name"], "at": up["at"]}
    try:
        if kind == "pdf":
            up.update(await start_pdf(up, bytes(data)))
        else:
            a = await store_image(bytes(data), mime, name)
            up.update(asset_id=a["id"], sha256=a["sha256"], status="saved")
            if kind == "product":
                up["lib"] = await library_product(a, category, room["name"], safe, tag_list, link)
                up["sel_id"] = await choose(s, fid, uid, room, up, {"key": f"drm1:{up['id']}", "kind": "product", "title": safe, "asset_id": a["id"],
                                                                     "category": tx.label(category), "look": None, "caption": safe})
            else:
                up["lib"] = await library_vibe(a, room["name"], safe, tag_list, style_id or None, link)
                up["sel_id"] = await choose(s, fid, uid, room, up, {"key": f"board:{up['lib']['board']}", "kind": "board", "title": safe, "asset_id": a["id"],
                                                                     "category": None, "look": True})
    except AppError:
        raise
    except (ValueError, OSError) as e:
        if "store" in str(e).lower() or "supabase" in str(e).lower():
            raise AppError(502, f"Couldn't upload {name} — try again", code="storage") from e
        raise AppError(400, f"Couldn't read {name} as a picture", fields=["file"]) from e
    except Exception as e:  # noqa: BLE001 — a storage / network fault: the family's choice is not half-made
        import logging
        logging.getLogger("vv.drm1").exception("upload %s", name)
        raise AppError(502, f"Couldn't upload {name} — try again", code="storage") from e
    await db.drm1_uploads.insert_one(dict(up))
    forget(fid, uid)
    return out(up)


async def start_pdf(up, data):
    """The existing free reader: a pdf_jobs row (place drm1) for the PDF1/PDF2 worker (text, OCR with the memory guard, collage split, suggestions)."""
    import pdf1
    import supa1
    from storage import APP_NAME
    reason, pages = await run_in_threadpool(pdf1.inspect, data, up["file_name"])
    if reason:
        return {"status": "unreadable", "pdf": {"why": reason}}
    jid = f"pdf-{uuid.uuid4().hex[:12]}"
    try:
        st = await run_in_threadpool(supa1.put_bytes, f"drm1/pdf/{jid}/original.pdf", data, "application/pdf", "drm1")
    except Exception as e:  # noqa: BLE001
        raise AppError(502, f"Couldn't upload {up['file_name']} — try again") from e
    at = datetime.now(timezone.utc)
    j = {"id": jid, "place_kind": "drm1", "place_id": up["id"], "site_id": None, "tower_id": None, "name": up["file_name"], "title": up["caption"][:80], "size": len(data),
         "sha256": hashlib.sha256(data).hexdigest(), "pages": pages, "page": 0, "pdf_path": st["path"] if "path" in st else f"{APP_NAME}/drm1/pdf/{jid}/original.pdf",
         "status": "queued", "error": None, "counts": None, "created_by": up["by"], "created_at": at.isoformat(), "expires_at": (at + timedelta(days=pdf1.KEEP_DAYS)).isoformat(),
         "archived_at": None, "pdf2": {"target": "sort", "drm1": up["id"], "space_name": up["room"], "room_id": up["room_id"]}}
    await db.pdf_jobs.insert_one(dict(j))
    await pdf1.ensure()
    return {"status": "reading", "pdf": {"job_id": jid, "pages": pages}}


@router.get("/{sid}/uploads/{upload_id}/status", summary="DRM1: a PDF upload's reader progress (pages read / done / couldn't read)")
async def pdf_status(sid: str, upload_id: str, user=Depends(readers)):
    import pdf1
    _, fid, uid = await ctx(sid)
    u = await db.drm1_uploads.find_one({"id": upload_id, "family_id": fid, "unit_id": uid}, {"_id": 0})
    if not u:
        raise AppError(404, "Upload not found")
    j = (u.get("pdf") or {}).get("job_id") and await db.pdf_jobs.find_one({"id": u["pdf"]["job_id"]}, {"_id": 0})
    if not j:
        return {"status": u.get("status"), "message": "Couldn't read this PDF — add products by hand" if u.get("status") == "unreadable" else None}
    await pdf1.nudge({"id": j["id"]})
    st = {"done": "review", "failed": "unreadable"}.get(j["status"], "reading")
    if st != u.get("status") and u.get("status") in ("reading", "review", "unreadable"):
        await db.drm1_uploads.update_one({"id": upload_id}, {"$set": {"status": st}})
    blank = await unread(j["id"]) if st == "review" else 0
    n = await db.pdf_candidates.count_documents({"job_id": j["id"], "status": "candidate", "kind": "embedded"}) if st == "review" else 0
    msg = "Couldn't read this PDF — add products by hand" if st == "unreadable" or (st == "review" and not n) else \
        "Some pages couldn't be read — add products by hand" if blank else None
    return {"status": st, "page": j.get("page"), "pages": j.get("pages"), "products": n, "message": msg}


async def unread(jid):
    """Pages that gave nothing: no text layer (or OCR skipped by the memory guard) and no product found."""
    found = set(await db.pdf_candidates.distinct("page", {"job_id": jid, "kind": "embedded", "status": {"$ne": "filtered"}}))
    return sum(1 for p in await db.pdf2_pages.distinct("page", {"job_id": jid, "has_text": False}) if p not in found)


class RemoveIn(BaseModel):
    undo_id: Optional[str] = None


@router.post("/{sid}/uploads/{upload_id}/remove", summary="DRM1: remove an upload from this family (its choice goes; a published library item stays) — Undo for 10 s")
async def remove(sid: str, upload_id: str, user=Depends(front)):
    _, fid, uid = await ctx(sid)
    u = await db.drm1_uploads.find_one({"id": upload_id, "family_id": fid, "unit_id": uid, "removed_at": None}, {"_id": 0})
    if not u:
        raise AppError(404, "Upload not found")
    rows = [r async for r in db.card1_selections.find({"family_id": fid, "unit_id": uid, "drm1": upload_id}, {"_id": 0})]
    await db.card1_selections.delete_many({"family_id": fid, "unit_id": uid, "drm1": upload_id})
    at = now_iso()
    await db.drm1_uploads.update_one({"id": upload_id}, {"$set": {"removed_at": at, "removed_by": user["name"]}})
    undo = uuid.uuid4().hex[:12]
    await db.drm1_undo.insert_one({"id": undo, "upload_id": upload_id, "family_id": fid, "unit_id": uid, "rows": rows, "at": at, "by": user["name"]})
    forget(fid, uid)
    return {"removed": upload_id, "undo_id": undo, "library_kept": bool(u.get("lib"))}


class UndoIn(BaseModel):
    undo_id: str


@router.post("/{sid}/undo", summary="DRM1: undo a removal within 10 s (the family's choice comes back exactly)")
async def undo(sid: str, b: UndoIn, user=Depends(front)):
    _, fid, uid = await ctx(sid)
    a = await db.drm1_undo.find_one({"id": b.undo_id, "family_id": fid, "unit_id": uid, "done": None}, {"_id": 0})
    if not a:
        raise AppError(404, "Nothing to undo")
    if (datetime.now(timezone.utc) - datetime.fromisoformat(a["at"])).total_seconds() > UNDO_S:
        raise AppError(409, "Undo is only possible for 10 seconds")
    for r in a["rows"]:
        await db.card1_selections.replace_one({"id": r["id"]}, r, upsert=True)
    await db.drm1_uploads.update_one({"id": a["upload_id"]}, {"$set": {"removed_at": None}})
    await db.drm1_undo.update_one({"id": b.undo_id}, {"$set": {"done": now_iso()}})
    forget(fid, uid)
    return out(await db.drm1_uploads.find_one({"id": a["upload_id"]}, {"_id": 0}))



# ---------- P10–P12: the in-meeting review sheet (pdf2 data, LIB1 taxonomy) ----------
async def _job_of(sid, upload_id):
    _, fid, uid = await ctx(sid)
    u = await db.drm1_uploads.find_one({"id": upload_id, "family_id": fid, "unit_id": uid}, {"_id": 0})
    if not u or not (u.get("pdf") or {}).get("job_id"):
        raise AppError(404, "Upload not found")
    j = await db.pdf_jobs.find_one({"id": u["pdf"]["job_id"]}, {"_id": 0})
    if not j:
        raise AppError(404, "This PDF's review set is not open")
    return u, j, fid, uid


def _item(c, u):
    import pdf2
    import pdf3_vision
    s, ai, pick = c.get("pdf2") or {}, c.get("pdf2_ai") or {}, c.get("drm1_pick") or {}
    conf = pdf2.confidence(c)
    cat = pick.get("category") or tx.of(ai.get("category") or "") or tx.of(s.get("category") or "") or tx.of(s.get("name") or "")
    return {"id": c["id"], "page": c["page"], "thumb": f"/api/drm1/candidates/{c['id']}/thumb", "pbox": c.get("pbox"), "w": c.get("w"), "h": c.get("h"),
            "title": pick.get("title") or ai.get("name") or s.get("name") or "", "category": cat, "room_id": pick.get("room_id") or u["room_id"],
            "on": pick.get("on", True), "confidence": conf, "review": conf is not None and conf < pdf3_vision.LOW, "undo": bool(c.get("box_history")),
            "status": c["status"], "ai": bool(ai)}


@router.get("/{sid}/uploads/{upload_id}/review", summary="DRM1 P10: the PDF review sheet — page thumbnails with detected products (title, LIB1 category, room), Needs review, Read-with-AI estimate")
async def review(sid: str, upload_id: str, user=Depends(readers)):
    import paid_ai
    import pdf3_vision
    u, j, fid, uid = await _job_of(sid, upload_id)
    pages = {}
    async for c in db.pdf_candidates.find({"job_id": j["id"], "status": {"$ne": "filtered"}}, {"_id": 0}).sort([("page", 1), ("order", 1)]):
        g = pages.setdefault(c["page"], {"page": c["page"], "image": None, "items": []})
        if c["kind"] == "page":
            g["image"] = f"/api/drm1/candidates/{c['id']}/card"
        elif c["kind"] == "embedded":
            g["items"].append(_item(c, u))
    blank = await unread(j["id"])
    on = await paid_ai.is_on("pdf2")
    n = sum(len(g["items"]) for g in pages.values())
    return {"upload": out(u), "job": {"id": j["id"], "status": j["status"], "page": j.get("page"), "pages": j.get("pages")}, "pages": sorted(pages.values(), key=lambda g: g["page"]),
            "rooms": await rooms_of(fid, uid), "categories": [{"key": k, "label": tx.label(k)} for k in tx.T],
            "message": "Couldn't read this PDF — add products by hand" if j["status"] == "done" and not n else "Some pages couldn't be read — add products by hand" if blank else None,
            "ai": {"switch_on": on, "estimate": (await pdf3_vision.estimate(j)) if on and j["status"] == "done" else None, "state": (j.get("pdf2") or {}).get("ai")}}


class ItemIn(BaseModel):
    title: Optional[str] = None
    category: Optional[str] = None
    room_id: Optional[str] = None
    on: Optional[bool] = None


@router.patch("/{sid}/candidates/{cid}", summary="DRM1 P10: fix a detected product's title / category / room, or untick it")
async def pick(sid: str, cid: str, b: ItemIn, user=Depends(front)):
    c = await db.pdf_candidates.find_one({"id": cid}, {"_id": 0})
    if not c:
        raise AppError(404, "Picture not found")
    j = await db.pdf_jobs.find_one({"id": c["job_id"], "place_kind": "drm1"}, {"_id": 0, "place_id": 1})
    u, _, fid, uid = await _job_of(sid, j["place_id"]) if j else (None, None, None, None)
    if not u:
        raise AppError(404, "Picture not found")
    if b.category is not None and b.category not in tx.T:
        raise AppError(400, "Choose a category", fields=["category"])
    if b.room_id is not None and b.room_id not in {r["id"] for r in await rooms_of(fid, uid)}:
        raise AppError(400, "Choose a room of this flat", fields=["room_id"])
    upd = {f"drm1_pick.{k}": v for k, v in b.model_dump(exclude_none=True).items()}
    if "drm1_pick.title" in upd:
        upd["drm1_pick.title"] = upd["drm1_pick.title"].strip()[:120]
    await db.pdf_candidates.update_one({"id": cid}, {"$set": upd})
    return _item(await db.pdf_candidates.find_one({"id": cid}, {"_id": 0}), u)


class BoxIn(BaseModel):
    box: list[float]


async def _cand(sid, cid):
    c = await db.pdf_candidates.find_one({"id": cid}, {"_id": 0})
    j = c and await db.pdf_jobs.find_one({"id": c["job_id"], "place_kind": "drm1"}, {"_id": 0})
    if not j:
        raise AppError(404, "Picture not found")
    u, *_ = await _job_of(sid, j["place_id"])
    return c, j, u


@router.post("/{sid}/candidates/{cid}/box", summary="DRM1 P10: drag to fix a product's box on its page (pdf2 power-up rules) — Undo keeps the old one")
async def box(sid: str, cid: str, b: BoxIn, user=Depends(front)):
    c, j, u = await _cand(sid, cid)
    if c["status"] == "added" or c["kind"] != "embedded":
        raise AppError(409, "This picture is already added")
    if len(b.box) != 4:
        raise AppError(400, "The box must sit inside the page")
    x0, y0, x1, y1 = b.box
    if not (0 <= x0 < x1 <= 1 and 0 <= y0 < y1 <= 1) or x1 - x0 < 0.02 or y1 - y0 < 0.02:
        raise AppError(400, "The box must sit inside the page")
    render = await db.pdf_candidates.find_one({"job_id": j["id"], "page": c["page"], "kind": "page"}, {"_id": 0, "paths": 1, "w": 1, "h": 1})
    if not render:
        raise AppError(409, "This page has no page image to cut from")
    was = {k: c.get(k) for k in ("paths", "crop", "pbox", "w", "h")}
    bx = [round(v, 4) for v in b.box]
    await db.pdf_candidates.update_one({"id": cid}, {"$set": {"paths": render["paths"], "crop": {"x": bx[0], "y": bx[1], "w": bx[2] - bx[0], "h": bx[3] - bx[1]}, "pbox": bx,
                                                              "w": int((bx[2] - bx[0]) * (render.get("w") or 1240)), "h": int((bx[3] - bx[1]) * (render.get("h") or 1754))},
                                                     "$push": {"box_history": {"$each": [was], "$slice": -10}}})
    return _item(await db.pdf_candidates.find_one({"id": cid}, {"_id": 0}), u)


@router.post("/{sid}/candidates/{cid}/box/undo", summary="DRM1 P10: Undo the last box change")
async def box_undo(sid: str, cid: str, user=Depends(front)):
    c, j, u = await _cand(sid, cid)
    hist = c.get("box_history") or []
    if not hist:
        raise AppError(409, "Nothing to undo")
    await db.pdf_candidates.update_one({"id": cid}, {"$set": hist[-1], "$pop": {"box_history": 1}})
    return _item(await db.pdf_candidates.find_one({"id": cid}, {"_id": 0}), u)


@router.get("/candidates/{cid}/{variant}", summary="DRM1: a detected product's picture (thumb / card, crop applied) or its page image")
async def cand_image(cid: str, variant: str, user=Depends(readers)):
    import pdf1
    from fastapi import Response
    from storage import get_object
    if variant not in ("thumb", "card"):
        raise AppError(404, "Image size not found")
    c = await db.pdf_candidates.find_one({"id": cid}, {"_id": 0})
    if not c or not await db.pdf_jobs.find_one({"id": c["job_id"], "place_kind": "drm1"}, {"_id": 1}):
        raise AppError(404, "Picture not found")
    data, mime = await run_in_threadpool(get_object, c["paths"]["card" if c.get("crop") else variant])
    if c.get("crop"):
        data, mime = await run_in_threadpool(pdf1.cropped, data, c["crop"]), "image/jpeg"
    return Response(data, media_type=mime, headers={"Cache-Control": "private, max-age=60"})


class AddIn(BaseModel):
    ids: list[str] = Field(..., max_length=200)


@router.post("/{sid}/uploads/{upload_id}/add", summary="DRM1 P12: 'Add N products' — each into the company library (WoA, staff decision) and this family's room plan; once only")
async def add(sid: str, upload_id: str, b: AddIn, user=Depends(front)):
    import pdf2
    s, fid, uid = await ctx(sid)
    u, j, _, _ = await _job_of(sid, upload_id)
    if j["status"] != "done":
        raise AppError(409, "Wait until the PDF is read")
    rooms = {r["id"]: r for r in await rooms_of(fid, uid)}
    added, refused = [], []
    for cid in dict.fromkeys(b.ids):
        c = await db.pdf_candidates.find_one_and_update({"id": cid, "job_id": j["id"], "kind": "embedded", "status": {"$nin": ["added", "adding"]}}, {"$set": {"status": "adding"}})
        if not c:
            refused.append({"id": cid, "reason": "Already added"})
            continue
        it = _item(c, u)
        if not it["category"]:
            await db.pdf_candidates.update_one({"id": cid}, {"$set": {"status": c["status"]}})
            refused.append({"id": cid, "reason": "Choose a category"})
            continue
        try:
            data = await pdf2.picture(c)
            a = await store_image(data, "image/jpeg", f"{u['file_name']} p{c['page']}")
            room = rooms.get(it["room_id"]) or rooms[u["room_id"]]
            import note1
            title = note1.mask(it["title"] or f"{tx.label(it['category'])} from {u['caption']}")[:120]
            link = {"upload_id": u["id"], "family_id": fid, "unit_id": uid, "caption": note1.mask(u["caption"]), "by": user["name"], "at": now_iso(), "pdf_page": c["page"], "candidate": cid}
            lib = await library_product(a, it["category"], room["name"], title, u.get("tags") or [], link)
            if it["review"]:
                await db.lib1_inventory.update_one({"id": a["sha256"]}, {"$set": {"needs_review": True}})
            sel = await choose(s, fid, uid, room, {**u, "by": user["name"]}, {"key": f"drm1:{u['id']}:{cid}", "kind": "product", "title": title, "asset_id": a["id"],
                                                                             "category": tx.label(it["category"]), "look": None,
                                                                             "caption": f"From your PDF “{note1.mask(u['caption'])}” · p.{c['page']}", "pdf_page": c["page"]})
            await db.pdf_candidates.update_one({"id": cid}, {"$set": {"status": "added", "drm1_sel": sel, "drm1_inv": a["sha256"]}})
            added.append({"id": cid, "title": title, "room": room["name"], "category": tx.label(it["category"]), "woa": lib["woa"], "needs_review": it["review"]})
        except Exception:  # noqa: BLE001
            await db.pdf_candidates.update_one({"id": cid}, {"$set": {"status": c["status"]}})
            raise
    if added:
        await db.drm1_uploads.update_one({"id": u["id"]}, {"$set": {"status": "added"}, "$inc": {"products_added": len(added)}})
        forget(fid, uid)
    return {"added": added, "refused": refused}


@router.post("/{sid}/uploads/{upload_id}/ai", summary="DRM1 P11: Read with AI — only on tap, behind the pdf2 switch, stops before $0.50 (existing pipeline: Flash, then Opus below 60 %)")
async def ai_run(sid: str, upload_id: str, user=Depends(front)):
    import paid_ai
    import pdf2
    import pdf2_ai
    import pdf3_vision
    u, j, _, _ = await _job_of(sid, upload_id)
    if j["status"] != "done":
        raise AppError(409, "Wait until the PDF is read")
    if not await paid_ai.is_on("pdf2"):
        raise AppError(423, "AI is switched off by the Owner", code="paused")
    if not os.environ.get("EMERGENT_LLM_KEY"):
        raise AppError(503, "The AI key is missing — ask support to check the Universal Key", code="no_key")
    if await pdf2_ai.spent_on(j["id"]) >= pdf2_ai.CAP - 0.005:
        raise AppError(409, f"Stopped at ${pdf2_ai.CAP:.2f} for this PDF")
    pdf2._tasks[j["id"]] = asyncio.get_running_loop().create_task(pdf3_vision.run(j["id"], user))
    return {"state": {"status": "running"}}


@router.get("/{sid}/uploads/{upload_id}/pages", summary="DRM1 P16: the PDF's pages as pictures for the in-app viewer (no new tab) and the TV mirror")
async def pages(sid: str, upload_id: str, user=Depends(readers)):
    from storage import get_object
    u, j, _, _ = await _job_of(sid, upload_id)

    async def one(c):
        if not c.get("drm1_asset"):
            data, mime = await run_in_threadpool(get_object, c["paths"]["card"])
            a = await store_image(data, mime if mime in IMG else "image/jpeg", f"{u['file_name']} p{c['page']}")
            await db.pdf_candidates.update_one({"id": c["id"]}, {"$set": {"drm1_asset": a["id"]}})
            c["drm1_asset"] = a["id"]
        return {"page": c["page"], "asset_id": c["drm1_asset"], "title": f"{u['caption']} · p.{c['page']}"}
    cs = [c async for c in db.pdf_candidates.find({"job_id": j["id"], "kind": "page"}, {"_id": 0}).sort("page", 1)]
    return {"pages": await asyncio.gather(*[one(c) for c in cs])}


# ---------- P14: Studio "From meetings" (Owner / Designer): re-categorise, move room, retitle, hide — each with Undo ----------
editors = roles_only(["Owner", "Designer"], "Only the owner or a designer can change meeting uploads in the library")


@router.get("/studio/items", summary="DRM1 P14: Studio 'From meetings' — WoA products and Vibe Board boards that came from meeting uploads, newest first")
async def studio_items(kind: str = "product", user=Depends(editors)):
    if kind == "vibe":
        rows = [{"id": b["id"], "kind": "vibe", "title": b.get("name"), "room": b.get("hero_room"), "style_id": b.get("style_id"), "hidden": b.get("status") == "hidden",
                 "asset_id": ((b.get("images") or [{}])[0]).get("asset_id"), "code": b["code"], "from": (b.get("drm1") or {}).get("caption"), "at": b.get("created_at"),
                 "by": (b.get("drm1") or {}).get("by")}
                async for b in db.boards.find({"collection": SOURCE, "test_only": {"$ne": True}}, {"_id": 0}).sort("created_at", -1).limit(300)]
        return {"items": rows}
    rows = []
    async for r in db.lib1_inventory.find({"sources": SOURCE}, {"_id": 0, "clip": 0, "meta": 0}).sort("created_at", -1).limit(300):
        links = list((r.get("drm1") or {}).values())
        rows.append({"id": r["id"], "kind": "product", "title": r.get("title"), "category": r.get("category"), "category_label": tx.label(r.get("category")) if r.get("category") else None,
                     "room": ((r.get("staff") or {}).get("rooms") or r.get("rooms") or [None])[0], "hidden": bool(r.get("hidden")), "asset_id": (r.get("assets") or [None])[0],
                     "needs_review": bool(r.get("needs_review")), "from": links[0].get("caption") if links else None, "by": links[0].get("by") if links else None,
                     "at": r.get("created_at"), "woa": bool(await db.woa_lib1.find_one({"inv_id": r["id"]}, {"_id": 1}))})
    return {"items": rows}


class StudioIn(BaseModel):
    kind: str = "product"
    category: Optional[str] = None
    room: Optional[str] = Field(None, max_length=60)
    title: Optional[str] = Field(None, max_length=120)
    hidden: Optional[bool] = None


async def _apply_product(iid, st, hidden):
    import lib1
    import woa_lib1
    r = await db.lib1_inventory.find_one({"id": iid}, {"_id": 0, "clip": 0})
    cur = lib1.current({**r, "staff": st})
    await db.lib1_inventory.update_one({"id": iid}, {"$set": {"staff": st, **cur, "filed": lib1.filed(cur), "hidden": hidden}})
    await db.woa_lib1.delete_many({"inv_id": iid})
    await db.woa_lib1_waiting.delete_many({"inv_id": iid})
    if not hidden:
        await woa_lib1.upsert([iid])
    woa_lib1.forget()


@router.post("/studio/items/{iid}", summary="DRM1 P14: change one meeting item in the library (category / room / title / hide) — returns an Undo id")
async def studio_set(iid: str, b: StudioIn, user=Depends(editors)):
    import vb1
    undo_id = uuid.uuid4().hex[:12]
    if b.kind == "vibe":
        x = await db.boards.find_one({"id": iid, "collection": SOURCE}, {"_id": 0, "name": 1, "hero_room": 1, "status": 1})
        if not x:
            raise AppError(404, "Item not found")
        upd = {k: v for k, v in {"name": b.title and b.title.strip(), "hero_room": b.room, "status": None if b.hidden is None else ("hidden" if b.hidden else "approved")}.items() if v}
        await db.boards.update_one({"id": iid}, {"$set": upd})
        vb1._cache.update(at=0, v=None)
        await db.drm1_studio_undo.insert_one({"id": undo_id, "kind": "vibe", "item": iid, "before": x, "by": user["name"], "at": now_iso()})
        return {"undo_id": undo_id}
    if b.category is not None and b.category not in tx.T:
        raise AppError(400, "Unknown category", fields=["category"])
    r = await db.lib1_inventory.find_one({"id": iid, "sources": SOURCE}, {"_id": 0, "staff": 1, "hidden": 1})
    if not r:
        raise AppError(404, "Item not found")
    import vb1 as _v
    st = {**(r.get("staff") or {}), "conf": 1.0, "by": user["name"]}
    if b.category:
        st.update(category=b.category, kind="product")
    if b.room:
        st["rooms"] = _v.space_kinds(b.room) or [b.room.lower()]
    if b.title:
        st["title"] = b.title.strip()
    hidden = bool(r.get("hidden")) if b.hidden is None else b.hidden
    await db.drm1_studio_undo.insert_one({"id": undo_id, "kind": "product", "item": iid, "before": {"staff": r.get("staff"), "hidden": bool(r.get("hidden"))}, "by": user["name"], "at": now_iso()})
    await _apply_product(iid, st, hidden)
    return {"undo_id": undo_id}


class StudioUndoIn(BaseModel):
    undo_id: str


@router.post("/studio/changes/undo", summary="DRM1 P14: undo one Studio change exactly")
async def studio_undo(b: StudioUndoIn, user=Depends(editors)):
    import vb1
    a = await db.drm1_studio_undo.find_one({"id": b.undo_id, "done": None}, {"_id": 0})
    if not a:
        raise AppError(404, "Nothing to undo")
    if a["kind"] == "vibe":
        await db.boards.update_one({"id": a["item"]}, {"$set": a["before"]})
        vb1._cache.update(at=0, v=None)
    else:
        await _apply_product(a["item"], a["before"]["staff"], a["before"]["hidden"])
    await db.drm1_studio_undo.update_one({"id": b.undo_id}, {"$set": {"done": now_iso()}})
    return {"undone": a["item"]}
