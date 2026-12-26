"""MEET3: the "PDF in meeting" Owner switch, and the family profile's Confirmed selections — every frozen version (meeting versions + Selection
reviews) with Create PDF as a background job from the FROZEN snapshot (today's builder and its fallbacks), Download in-app, Make again (r2…,
old revisions kept), failure with a Ref + Retry. Old versions' stored PDFs are never touched."""
import asyncio
import hashlib
import logging
import uuid

from fastapi import APIRouter, Depends
from fastapi.responses import Response
from pydantic import BaseModel
from starlette.concurrency import run_in_threadpool

from core import AppError, current_user, db, now_iso, owner_only

log = logging.getLogger("vv.meet3")
router = APIRouter(prefix="/api/meet3", tags=["MEET3"])
owner = owner_only("Only the owner can change this switch")
MAKERS = ("Owner", "Consultant", "Designer")
_tasks = set()


async def pdf_in_meeting() -> bool:
    return bool((await db.settings.find_one({"id": "meet3"}, {"_id": 0, "pdf_in_meeting": 1}) or {}).get("pdf_in_meeting"))


@router.get("/settings", summary="MEET3: is 'PDF in meeting' on (default OFF)")
async def get_settings(user=Depends(current_user)):
    return {"pdf_in_meeting": await pdf_in_meeting()}


class SetIn(BaseModel):
    pdf_in_meeting: bool


@router.patch("/settings", summary="MEET3 (Owner): turn 'PDF in meeting' on / off")
async def set_settings(b: SetIn, user=Depends(owner)):
    await db.settings.update_one({"id": "meet3"}, {"$set": {"pdf_in_meeting": b.pdf_in_meeting, "by": user["name"], "at": now_iso()}}, upsert=True)
    return {"pdf_in_meeting": b.pdf_in_meeting}


def _state(v, job):
    if job and job["state"] == "running":
        return "making"
    if job and job["state"] == "failed":
        return "failed"
    return "ready" if v.get("pdf_path") or v.get("pdfs") else "to_make"


STAFF_NOTES = ("Owner", "Consultant", "Front desk", "Designer", "Estimator")


@router.get("/families/{fid}/confirmed", summary="MEET3: the family's confirmed selections (meeting versions + Selection reviews) with their PDF state")
async def confirmed(fid: str, user=Depends(current_user)):
    out = []
    jobs = {j["version_id"]: j async for j in db.meet3_pdf_jobs.find({"family_id": fid}, {"_id": 0}).sort("started_at", 1)}
    async for v in db.pre5_versions.find({"family_id": fid}, {"_id": 0, "id": 1, "unit_id": 1, "n": 1, "at": 1, "by": 1, "counts": 1, "pdf_path": 1, "pdf_pages": 1, "pdfs": 1, "notes2": 1}).sort("n", -1):
        j = jobs.get(v["id"])
        revs = ([{"rev": 1, "at": v["at"], "pages": v.get("pdf_pages"), "original": True}] if v.get("pdf_path") else []) + \
               [{"rev": p["rev"], "at": p["at"], "by": p.get("by"), "pages": p.get("pages"), "design": p.get("design"), "missing": p.get("missing")} for p in v.get("pdfs") or []]
        out.append({"kind": "meeting", "id": v["id"], "unit_id": v["unit_id"], "label": f"Version {v['n']}", "n": v["n"], "at": v["at"], "by": v["by"], "counts": v.get("counts"),
                    "pdf": _state(v, j), "revisions": revs, "job": j and {k: j.get(k) for k in ("id", "state", "stage", "ref", "error", "started_at")},
                    **({"notes2": v["notes2"]} if v.get("notes2") and user["role"] in STAFF_NOTES else {})})  # NOTE2: the version's frozen notes (staff only)
    async for s in db.selections.find({"family_id": fid}, {"_id": 0, "unit_id": 1, "versions": 1}):
        for x in reversed(s.get("versions") or []):
            out.append({"kind": "selection", "id": x["ref"], "unit_id": s.get("unit_id"), "label": f"Selection {x['ref']}", "n": x.get("v"), "at": x["at"], "by": x.get("by"),
                        "pdf": "ready" if x.get("pdf_path") else "to_make", "revisions": [{"rev": 1, "at": x["at"], "original": True}] if x.get("pdf_path") else [], "job": None})
    return {"rows": out, "to_make": sum(r["pdf"] in ("to_make", "failed") for r in out), "can_make": user["role"] in MAKERS}


@router.get("/to-make", summary="MEET3: families with a confirmed version still waiting for its PDF (Families list chip)")
async def to_make(user=Depends(current_user)):
    rows = await db.pre5_versions.aggregate([{"$match": {"pdf_path": None, "pdfs": {"$size": 0}}}, {"$group": {"_id": "$family_id", "n": {"$sum": 1}}}]).to_list(5000)
    return {r["_id"]: r["n"] for r in rows}


async def _make(jid, v, user_name):
    import pre5
    import supa1
    try:
        await db.meet3_pdf_jobs.update_one({"id": jid}, {"$set": {"stage": "book"}})
        book, data, design, miss = None, None, "classic", None
        if not v.get("older"):
            import design3
            if await design3.is_on():  # BOOK3: the New design book (Studio switch); any failure → the classic book below, logged with a Ref
                try:
                    book = await design3.compose(v)
                    await db.meet3_pdf_jobs.update_one({"id": jid}, {"$set": {"stage": "pdf"}})
                    data, miss = await design3.pdf(book)
                    design = "new"
                except Exception:  # noqa: BLE001
                    log.exception("meet3 pdf %s: new design book failed · Ref %s — made as the classic book", jid, uuid.uuid4().hex[:8].upper())
                    book, data = None, None
        if data is None:
            book = await pre5.book_of(v)
            await db.meet3_pdf_jobs.update_one({"id": jid}, {"$set": {"stage": "pdf"}})
            try:
                data = await pre5.pdf_of(book)
            except Exception:  # noqa: BLE001 — today's fallback: the same book without pictures
                from book1_pdf import render
                data = await run_in_threadpool(render, book, {})
        rev = (max([p["rev"] for p in v.get("pdfs") or []] or [1 if v.get("pdf_path") else 0])) + 1
        await db.meet3_pdf_jobs.update_one({"id": jid}, {"$set": {"stage": "store"}})
        put = await run_in_threadpool(supa1.put_bytes, f"meet3/{v['family_id']}/{v['id']}-r{rev}.pdf", data, "application/pdf", "pdf")
        rec = {"rev": rev, "path": put["path"], "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data), "pages": book.get("total"), "at": now_iso(), "by": user_name,
               "design": design, **({"missing": miss} if miss is not None else {})}
        await db.pre5_versions.update_one({"id": v["id"]}, {"$push": {"pdfs": rec}, "$set": {"pdf_status": "ready"}})
        await db.meet3_pdf_jobs.update_one({"id": jid}, {"$set": {"state": "done", "stage": "done", "rev": rev, "finished_at": now_iso()}})
    except Exception as e:  # noqa: BLE001
        ref = uuid.uuid4().hex[:8].upper()
        log.exception("meet3 pdf %s failed · Ref %s", jid, ref)
        await db.meet3_pdf_jobs.update_one({"id": jid}, {"$set": {"state": "failed", "ref": ref, "error": f"{type(e).__name__}", "failed_at": now_iso()}})


@router.post("/families/{fid}/versions/{vid}/pdf", summary="MEET3 (Owner, Consultant, Designer): Create / Make again the PDF of a confirmed version — background job")
async def create_pdf(fid: str, vid: str, user=Depends(current_user)):
    if user["role"] not in MAKERS:
        raise AppError(403, "Only the owner, a consultant or a designer can make the PDF")
    v = await db.pre5_versions.find_one({"id": vid, "family_id": fid}, {"_id": 0})
    if not v:
        raise AppError(404, "No such confirmed version")
    if await db.meet3_pdf_jobs.find_one({"version_id": vid, "state": "running"}, {"_id": 1}):
        raise AppError(409, "This PDF is being made — a moment")
    jid = uuid.uuid4().hex[:12]
    await db.meet3_pdf_jobs.insert_one({"id": jid, "family_id": fid, "version_id": vid, "state": "running", "stage": "queued", "started_at": now_iso(), "by": user["name"]})
    t = asyncio.get_running_loop().create_task(_make(jid, v, user["name"]))
    _tasks.add(t)
    t.add_done_callback(_tasks.discard)
    return {"job": jid, "state": "running"}


@router.get("/families/{fid}/versions/{vid}/pdf/{rev}", summary="MEET3: download one PDF revision (in-app; rev 1 of an old version = its original bytes)")
async def get_pdf(fid: str, vid: str, rev: int, user=Depends(current_user)):
    from storage import get_object
    v = await db.pre5_versions.find_one({"id": vid, "family_id": fid}, {"_id": 0, "n": 1, "pdf_path": 1, "pdfs": 1})
    if not v:
        raise AppError(404, "No such confirmed version")
    path = v["pdf_path"] if rev == 1 and v.get("pdf_path") else next((p["path"] for p in v.get("pdfs") or [] if p["rev"] == rev), None)
    if not path:
        raise AppError(404, "No such PDF revision")
    data, _ = await run_in_threadpool(get_object, path)
    return Response(data, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="Selections v{v["n"]} r{rev}.pdf"'})
