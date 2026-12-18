"""PDF1 — catalogue PDFs on a Specific panel's place become review sets; picked pictures become normal SPEC1 items ("From <PDF> p. N").
The heavy work runs in pdf1_worker.py, a separate niced process, so the API event loop never renders a page."""
import hashlib
import os
import subprocess
import sys
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, File, Response, UploadFile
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


async def boot_resume():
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
    spawn()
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
    return Response(data, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{j["name"]}"'})


@router.get("/{kind}/{pid}", summary="PDF1: 'PDFs on this place' — every PDF uploaded here with its progress or review state")
async def place_pdfs(kind: str, pid: str, user=Depends(spec1.READ)):
    await spec1.place(kind, pid)
    return {"pdfs": [job_out(j) async for j in db.pdf_jobs.find({"place_kind": kind, "place_id": pid, "archived_at": None}, {"_id": 0}).sort("created_at", -1)]}
