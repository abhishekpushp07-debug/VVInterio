"""PDF1 — catalogue PDFs on a Specific panel's place become review sets; picked pictures become normal SPEC1 items ("From <PDF> p. N").
The heavy work runs in pdf1_worker.py, a separate niced process, so the API event loop never renders a page."""
import asyncio
import hashlib
import io
import os
import subprocess
import sys
import uuid
from urllib.parse import quote
from datetime import datetime, timedelta, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Response, UploadFile
from PIL import Image
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

import spec1
from core import AppError, db, now_iso
from storage import APP_NAME, get_object, put_object

router = APIRouter(prefix="/api/spec-pdf", tags=["PDF1 catalogue PDFs"])
HERE = os.path.dirname(os.path.abspath(__file__))
TMP = "/tmp/pdf1"
MAX_MB, MAX_PAGES, KEEP_DAYS, STALE_S = 200, 300, 30, 120
_proc = None


def inspect(data, name):
    """A plain reason a file can't be processed, or (None, pages)."""
    import pymupdf as fitz
    if b"%PDF" not in bytes(data[:1024]):
        return f"{name} is not a PDF", 0
    try:
        doc = fitz.open(stream=bytes(data), filetype="pdf")
    except Exception:
        return f"{name} is damaged and can't be read as a PDF", 0
    try:
        if doc.needs_pass or doc.is_encrypted:
            return f"{name} is password-protected — remove the password (print it to a new PDF) and upload again", 0
        n = doc.page_count
        if n == 0:
            return f"{name} has no pages", 0
        if n > MAX_PAGES:
            return f"{name} has {n} pages — the limit is {MAX_PAGES}; split it and upload the parts", 0
        doc.load_page(0).get_pixmap(dpi=10)  # a broken file can open (repair) yet fail to draw
        return None, n
    except Exception:
        return f"{name} is damaged and can't be read as a PDF", 0
    finally:
        doc.close()


def spawn():
    """Start the worker process unless this API process already has one running; it exits when no job is queued."""
    global _proc
    if _proc and _proc.poll() is None:
        return
    os.makedirs(TMP, exist_ok=True)
    _proc = subprocess.Popen(["nice", "-n", "10", sys.executable, os.path.join(HERE, "pdf1_worker.py")], cwd=HERE, start_new_session=True,
                             stdout=open(os.path.join(TMP, "worker.log"), "a"), stderr=subprocess.STDOUT)


async def ensure():
    """spawn(), then watch a little: if the worker was just exiting when this job was queued, start a new one as soon as it has gone."""
    spawn()
    asyncio.get_running_loop().create_task(_follow())


async def _follow():
    for _ in range(40):
        await asyncio.sleep(0.5)
        if not (_proc and _proc.poll() is None):
            if await db.pdf_jobs.find_one({"status": "queued", "archived_at": None}, {"_id": 1}):
                spawn()
            return


async def purge_expired():
    """After 30 days a review set closes: its unpicked candidates go (added pictures and the original PDF stay)."""
    ids = [j["id"] async for j in db.pdf_jobs.find({"expires_at": {"$lt": now_iso()}, "purged_at": None}, {"id": 1})]
    if ids:
        await db.pdf_candidates.delete_many({"job_id": {"$in": ids}, "status": {"$ne": "added"}})
        await db.pdf_jobs.update_many({"id": {"$in": ids}}, {"$set": {"purged_at": now_iso()}})
    return len(ids)


async def nudge(q):
    """A job still queued 10 s after upload means no worker took it (one had just exited) — start one."""
    old = (datetime.now(timezone.utc) - timedelta(seconds=10)).isoformat()
    if await db.pdf_jobs.find_one({**q, "status": "queued", "created_at": {"$lt": old}, "archived_at": None}, {"_id": 1}):
        spawn()


async def boot_resume():
    await purge_expired()
    async for c in db.pdf_candidates.find({"status": "adding"}, {"_id": 0, "id": 1, "was": 1}):  # an Add cut off by a restart
        await db.pdf_candidates.update_one({"id": c["id"], "status": "adding"}, {"$set": {"status": c.get("was") or "candidate"}})
    stale = (datetime.now(timezone.utc) - timedelta(seconds=STALE_S)).isoformat()
    n = await db.pdf_jobs.count_documents({"$or": [{"status": "queued"}, {"status": "running", "heartbeat": {"$lt": stale}}], "archived_at": None})
    if n:
        spawn()
    return f"PDF1: {n} job(s) resumed"


def job_out(j):
    exp = j.get("expires_at") and j["expires_at"] < now_iso()
    return {k: j.get(k) for k in ("id", "place_kind", "place_id", "name", "title", "size", "pages", "page", "status", "error", "counts", "created_at", "finished_at", "expires_at")} | {
        "expired": bool(exp), "progress": f"Page {j.get('page') or 0} of {j.get('pages')}", "download": f"/api/spec-pdf/jobs/{j['id']}/original"}


@router.post("/{kind}/{pid}", summary="PDF1: upload a catalogue PDF (≤ 200 MB, ≤ 300 pages) to a project / tower / flat — kept in Object Storage, processed in the background")
async def upload_pdf(kind: str, pid: str, file: UploadFile = File(...), user=Depends(spec1.WRITE)):
    p = await spec1.place(kind, pid)
    if p["personal"] and kind != "flat":
        raise AppError(400, "Beautiful personal homes don't share pictures — add them on each home")
    name = file.filename or "catalogue.pdf"
    jid = f"pdf-{uuid.uuid4().hex[:12]}"
    data = bytearray()
    while chunk := await file.read(1024 * 1024):
        data += chunk
        if len(data) > MAX_MB * 1024 * 1024:
            raise AppError(400, f"{name} is larger than {MAX_MB} MB — split it and upload the parts")
    reason, pages = await run_in_threadpool(inspect, data, name)
    if reason:
        raise AppError(400, reason)
    path = f"{APP_NAME}/spec1/pdf/{jid}/original.pdf"
    try:
        await run_in_threadpool(put_object, path, bytes(data), "application/pdf")
    except Exception:
        raise AppError(502, "The file store is not answering — try the upload again shortly")
    at = datetime.now(timezone.utc)
    j = {"id": jid, "place_kind": kind, "place_id": pid, "site_id": p["site_id"], "tower_id": p["tower_id"], "name": name, "title": os.path.splitext(name)[0][:80] or "PDF",
         "size": len(data), "sha256": hashlib.sha256(data).hexdigest(), "pages": pages, "page": 0, "pdf_path": path, "status": "queued", "error": None, "counts": None,
         "created_by": user.get("email"), "created_at": at.isoformat(), "expires_at": (at + timedelta(days=KEEP_DAYS)).isoformat(), "archived_at": None}
    await db.pdf_jobs.insert_one(dict(j))
    await ensure()
    return job_out(j)


async def job(jid):
    j = await db.pdf_jobs.find_one({"id": jid, "archived_at": None}, {"_id": 0})
    if not j:
        raise AppError(404, "PDF not found")
    return j


@router.get("/jobs/{jid}/original", summary="PDF1: download the original PDF, byte for byte")
async def original(jid: str, user=Depends(spec1.READ)):
    j = await job(jid)
    data, _ = await run_in_threadpool(get_object, j["pdf_path"])
    ascii_name = j["name"].encode("ascii", "ignore").decode().replace('"', "").replace("\\", "") or "catalogue.pdf"
    return Response(data, media_type="application/pdf", headers={"Content-Disposition": f"attachment; filename=\"{ascii_name}\"; filename*=UTF-8''{quote(j['name'], safe='')}"})


def cand_out(c):
    return {k: c.get(k) for k in ("id", "page", "kind", "w", "h", "status", "reason", "crop", "item_id")} | {"thumb": f"/api/spec-pdf/candidates/{c['id']}/thumb"}


@router.get("/jobs/{jid}", summary="PDF1: one PDF's job — progress while it runs; when done, the review set by page (candidates and 'Filtered out')")
async def job_page(jid: str, user=Depends(spec1.WRITE)):
    j = await job(jid)
    await nudge({"id": jid})
    res = {"job": job_out(j), "pages": []}
    if j["status"] != "done" or job_out(j)["expired"]:
        return res
    by = {}
    async for c in db.pdf_candidates.find({"job_id": jid}, {"_id": 0}).sort([("page", 1), ("kind", 1), ("order", 1)]):  # photos first, the whole-page image last
        g = by.setdefault(c["page"], {"page": c["page"], "candidates": [], "filtered": []})
        g["filtered" if c["status"] == "filtered" else "candidates"].append(cand_out(c))
    res["pages"] = list(by.values())
    return res


@router.get("/{kind}/{pid}", summary="PDF1: 'PDFs on this place' — every PDF uploaded here with its progress or review state")
async def place_pdfs(kind: str, pid: str, user=Depends(spec1.READ)):
    await spec1.place(kind, pid)
    await nudge({"place_kind": kind, "place_id": pid})
    return {"pdfs": [job_out(j) async for j in db.pdf_jobs.find({"place_kind": kind, "place_id": pid, "archived_at": None}, {"_id": 0}).sort("created_at", -1)]}


async def cand(cid):
    c = await db.pdf_candidates.find_one({"id": cid}, {"_id": 0})
    if not c:
        raise AppError(404, "Picture not found")
    return c


def cropped(data, crop, fmt="JPEG"):
    img = Image.open(io.BytesIO(data))
    img.load()
    w, h = img.size
    box = (round(crop["x"] * w), round(crop["y"] * h), round((crop["x"] + crop["w"]) * w), round((crop["y"] + crop["h"]) * h))
    img = img.crop(box)
    if fmt == "JPEG" and img.mode not in ("RGB", "L"):
        img = img.convert("RGB")
    b = io.BytesIO()
    img.save(b, fmt, quality=92) if fmt == "JPEG" else img.save(b, fmt)
    return b.getvalue()


@router.get("/candidates/{cid}/{variant}", summary="PDF1: a candidate picture — thumb / card (crop applied unless raw=1) or the uncropped original")
async def cand_image(cid: str, variant: str, raw: int = 0, user=Depends(spec1.WRITE)):
    if variant not in ("thumb", "card", "original"):
        raise AppError(404, "Image size not found")
    c = await cand(cid)
    data, mime = await run_in_threadpool(get_object, c["paths"][variant if variant != "thumb" or raw or not c.get("crop") else "card"])
    if variant != "original" and c.get("crop") and not raw:
        data, mime = await run_in_threadpool(cropped, data, c["crop"]), "image/jpeg"
    return Response(data, media_type=mime, headers={"Cache-Control": "private, max-age=60"})


class CropIn(BaseModel):
    x: float = Field(ge=0, le=1)
    y: float = Field(ge=0, le=1)
    w: float = Field(ge=0.05, le=1)
    h: float = Field(ge=0.05, le=1)


@router.post("/candidates/{cid}/crop", summary="PDF1: crop a candidate (fractions of the picture); the crop becomes the picture, the uncropped original is kept. No body clears it")
async def crop(cid: str, b: Optional[CropIn] = None, user=Depends(spec1.WRITE)):
    c = await cand(cid)
    if b and (b.x + b.w > 1.0001 or b.y + b.h > 1.0001):
        raise AppError(400, "The crop goes outside the picture")
    v = b.model_dump() if b else None
    await db.pdf_candidates.update_one({"id": cid}, {"$set": {"crop": v}})
    return cand_out({**c, "crop": v})


class AddIn(BaseModel):
    ids: List[str] = Field(min_length=1, max_length=1000)
    category_id: str = ""
    room_id: str = ""
    level: str = "any"
    caption: str = Field("", max_length=200)


@router.post("/jobs/{jid}/add", summary="PDF1: 'Add N pictures' — the chosen candidates become Specific pictures on the PDF's place, each labelled with the PDF name and page")
async def add(jid: str, b: AddIn, user=Depends(spec1.WRITE)):
    j = await job(jid)
    if j["status"] != "done" or job_out(j)["expired"]:
        raise AppError(409, "This PDF's review set is not open")
    p = await spec1.place(j["place_kind"], j["place_id"])
    category_id, room_id = await spec1.check_tags(b.category_id, b.room_id)
    level = spec1.level_of(b.level)
    cs = {c["id"]: c async for c in db.pdf_candidates.find({"id": {"$in": b.ids}, "job_id": jid}, {"_id": 0})}
    if len(cs) != len(set(b.ids)):
        raise AppError(404, "Some of the chosen pictures are not in this PDF — nothing was added")
    ids, mine = list(dict.fromkeys(b.ids)), []
    for cid in ids:  # claim each candidate first, so a double tap can't add it twice
        if (await db.pdf_candidates.update_one({"id": cid, "status": {"$nin": ["added", "adding"]}}, {"$set": {"status": "adding", "was": cs[cid]["status"]}})).modified_count:
            mine.append(cid)
    if len(mine) != len(ids):
        await release(mine, cs)
        raise AppError(409, "Some of the chosen pictures were already added — nothing was added")
    items = []
    try:
        for cid in ids:
            c = cs[cid]
            data, mime = await run_in_threadpool(get_object, c["paths"]["original"])
            if c.get("crop"):
                data, mime = await run_in_threadpool(cropped, data, c["crop"]), "image/jpeg"
            it = await spec1.create_item(p, user, data, mime, f"{j['title']} p{c['page']}", category_id, room_id, level, b.caption, {"pdf_job": jid, "pdf_name": j["title"], "page": c["page"], "candidate": cid})
            await db.pdf_candidates.update_one({"id": cid}, {"$set": {"status": "added", "item_id": it["id"], "added_at": now_iso()}})
            items.append(it)
    finally:
        await release([cid for cid in ids if cid not in {i["origin"]["candidate"] for i in items}], cs)
    return {"items": items}


async def release(ids, cs):
    for cid in ids:
        await db.pdf_candidates.update_one({"id": cid, "status": "adding"}, {"$set": {"status": cs[cid]["status"]}})


@router.post("/jobs/{jid}/retry", summary="PDF1: run a stopped PDF again (the stored original is reused — no new upload)")
async def retry(jid: str, user=Depends(spec1.WRITE)):
    j = await job(jid)
    if j["status"] != "failed":
        raise AppError(409, "Only a stopped PDF can be run again")
    if job_out(j)["expired"]:
        raise AppError(410, f"This PDF's {KEEP_DAYS}-day review time is over — upload it again to review it")
    s = {"status": "queued", "error": None, "page": 0, "counts": None, "finished_at": None}
    await db.pdf_jobs.update_one({"id": jid}, {"$set": s})
    await ensure()
    return job_out({**j, **s})
