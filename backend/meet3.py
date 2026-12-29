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
    import home3
    vs = [v async for v in db.pre5_versions.find({"family_id": fid}, {"_id": 0, "id": 1, "unit_id": 1, "n": 1, "at": 1, "by": 1, "counts": 1, "pdf_path": 1, "pdf_pages": 1, "pdfs": 1, "notes2": 1, "home": 1}).sort("n", -1)]
    for i, v in enumerate(vs):
        j = jobs.get(v["id"])
        older = next((o for o in vs[i + 1:] if o["unit_id"] == v["unit_id"]), None)
        hm = {"home": [{k: b.get(k) for k in ("key", "room", "title", "picture_asset", "colours", "note")} for b in v["home"]],
              "home_changes": home3.changes(v["home"], older["home"]) if older and older.get("home") is not None else None} if v.get("home") is not None else {}  # HOME H3 REQ-3085/3086
        revs = ([{"rev": 1, "at": v["at"], "pages": v.get("pdf_pages"), "original": True}] if v.get("pdf_path") else []) + \
               [{"rev": p["rev"], "at": p["at"], "by": p.get("by"), "pages": p.get("pages"), "design": p.get("design"), "missing": p.get("missing")} for p in v.get("pdfs") or []]
        out.append({"kind": "meeting", "id": v["id"], "unit_id": v["unit_id"], "label": f"Version {v['n']}", "n": v["n"], "at": v["at"], "by": v["by"], "counts": v.get("counts"),
                    "pdf": _state(v, j), "revisions": revs, "job": j and {k: j.get(k) for k in ("id", "state", "stage", "ref", "error", "started_at")},
                    **({"notes2": v["notes2"]} if v.get("notes2") and user["role"] in STAFF_NOTES else {}), **hm})  # NOTE2: the version's frozen notes (staff only)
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
        data, design, miss, failed, book = await build_pdf(v, jid)
        rev = (max([p["rev"] for p in v.get("pdfs") or []] or [1 if v.get("pdf_path") else 0])) + 1
        await db.meet3_pdf_jobs.update_one({"id": jid}, {"$set": {"stage": "store"}})
        put = await run_in_threadpool(supa1.put_bytes, f"meet3/{v['family_id']}/{v['id']}-r{rev}.pdf", data, "application/pdf", "pdf")
        rec = {"rev": rev, "path": put["path"], "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data), "pages": book.get("total"), "at": now_iso(), "by": user_name,
               "design": design, **({"missing": miss} if miss is not None else {}), **({"failed_stages": failed} if failed else {})}
        await db.pre5_versions.update_one({"id": v["id"]}, {"$push": {"pdfs": rec}, "$set": {"pdf_status": "ready"}})
        await db.meet3_pdf_jobs.update_one({"id": jid}, {"$set": {"state": "done", "stage": "done", "rev": rev, "finished_at": now_iso()}})
    except Exception as e:  # noqa: BLE001
        ref = uuid.uuid4().hex[:8].upper()
        log.exception("meet3 pdf %s failed ref=%s", jid, ref)
        await db.meet3_pdf_jobs.update_one({"id": jid}, {"$set": {"state": "failed", "ref": ref, "error": f"{type(e).__name__}", "failed_at": now_iso()}})


async def _stage(jid, stage):
    if jid:
        await db.meet3_pdf_jobs.update_one({"id": jid}, {"$set": {"stage": stage}})


async def build_pdf(v, jid=None):
    """PDFX REQ-3002: New design book → classic book (→ without pictures) → plain selection summary. → (data, design, missing, failed stages, book)"""
    import pre5
    book, data, design, miss, failed = None, None, "classic", None, []

    def stage_failed(stage, e):  # PDFX REQ-3002: every failed stage → its own Ref in the log / Studio → Error log
        ref = uuid.uuid4().hex[:8].upper()
        log.error("meet3 pdf %s: %s failed ref=%s — trying the next book", jid, stage, ref, exc_info=e)
        failed.append({"stage": stage, "ref": ref, "error": type(e).__name__})

    if not v.get("older"):
        try:
            import design3
            if await design3.is_on():  # BOOK3: the New design book (Studio switch)
                book = await design3.compose(v)
                await _stage(jid, "pdf")
                data, miss = await design3.pdf(book)
                design = "new"
        except Exception as e:  # noqa: BLE001
            stage_failed("new design book", e)
            book, data = None, None
    if data is None:
        try:
            book = await pre5.book_of(v)
            await _stage(jid, "pdf")
            try:
                data = await pre5.pdf_of(book)
            except Exception as e:  # noqa: BLE001 — the same classic book without pictures
                stage_failed("classic book with pictures", e)
                from book1_pdf import render
                data = await run_in_threadpool(render, book, {})
            design = "classic"
        except Exception as e:  # noqa: BLE001
            stage_failed("classic book", e)
            book, data = None, None
    if data is None:  # PDFX: the plain selection summary — from the frozen version alone
        import bookplain
        from families import display_name
        f = await db.projects.find_one({"id": v["family_id"]}, {"_id": 0})
        u = await db.units.find_one({"id": v["unit_id"]}, {"_id": 0, "code": 1, "number": 1}) or {}
        data = await run_in_threadpool(bookplain.render, v, display_name(((f or {}).get("family") or {}).get("name")), u.get("code") or u.get("number") or "")
        book, design = {"total": None}, "summary"
    return data, design, miss, failed, book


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


def _check(name, fn):
    try:
        ok, detail = fn()
        return {"name": name, "ok": ok, "detail": detail}
    except Exception as e:  # noqa: BLE001
        return {"name": name, "ok": False, "detail": f"{type(e).__name__}: {str(e)[:160]}"}


@router.get("/health", summary="PDFX REQ-3005 (Owner): Book health — fonts, PDF engine, storage write/read and a test book build, in plain words")
async def book_health(user=Depends(owner_only("Book health is for the Owner only"))):
    import time
    import bookfonts

    def fonts():
        import book1_pdf  # noqa: F401 — registering happens on import
        import bookplain  # noqa: F401
        import design3_pdf  # noqa: F401
        bad = [f"{n} ({s['error']})" for n, s in bookfonts.STATUS.items() if s["fallback"]]
        return (not bad, "All book fonts load from the app's own fonts folder" if not bad else "Using a fallback font for: " + ", ".join(bad))

    def engine():
        import io
        import PIL
        import reportlab
        from reportlab.pdfgen import canvas
        buf = io.BytesIO()
        c = canvas.Canvas(buf)
        c.drawString(72, 72, "ok")
        c.save()
        return (buf.getvalue()[:4] == b"%PDF", f"ReportLab {reportlab.Version} · Pillow {PIL.__version__}")

    out = [_check("Fonts", fonts), _check("PDF engine", engine)]

    def storage():  # the same write path the books use (put_bytes), a fresh test file each time, deleted afterwards when on Supabase
        import supa1
        from storage import get_object
        body = f"book health {uuid.uuid4().hex}".encode()
        put = supa1.put_bytes(f"{supa1.TEST_PREFIX}book-health-{uuid.uuid4().hex[:10]}.txt", body, "text/plain", "pdf")
        back, _ = get_object(put["path"])
        return (back == body, "Saved and read back a test file" if back == body else "The test file came back different")
    out.append(await run_in_threadpool(_check, "Storage", storage))

    def home_sample():  # HOME H3: a Home design line prints in the plain summary (the last fallback) with its colours' names
        import bookplain
        snap = {"spaces": [{"name": "Living room", "size": "", "looks": [], "pattern": {"state": "missing"}, "categories": [], "extras": [],
                            "homes": [{"title": "Sample Home design", "colours": ["#2D7F7A"]}]}], "whole": [], "missing": []}
        data = bookplain.render({"n": 0, "at": now_iso(), "snapshot": snap}, "Health", "")
        return (data[:4] == b"%PDF", "A sample Home design prints in the selection summary")
    out.append(await run_in_threadpool(_check, "Home design sample", home_sample))

    v = await db.pre5_versions.find_one({}, {"_id": 0}, sort=[("at", -1)]) or {
        "id": "health", "family_id": "health", "unit_id": None, "n": 0, "at": now_iso(), "lst": [], "rich": None, "notes2": [],
        "snapshot": {"spaces": [{"name": "Living room", "size": "12′ × 10′", "looks": [], "pattern": {"state": "missing"}, "categories": [], "extras": []}], "whole": [], "missing": []}}
    t0 = time.monotonic()
    try:
        data, design, _, failed, _ = await build_pdf(v)
        label = {"new": "New design book", "classic": "Classic book", "summary": "Plain selection summary"}[design]
        ok = data[:4] == b"%PDF" and not failed
        detail = f"{label} made in {time.monotonic() - t0:.1f} s ({len(data) // 1024} KB) from the latest confirmed version" + \
            ("" if not failed else " — earlier stages failed: " + ", ".join(f"{f['stage']} (Ref {f['ref']})" for f in failed))
        out.append({"name": "Test book", "ok": ok, "detail": detail})
    except Exception as e:  # noqa: BLE001
        out.append({"name": "Test book", "ok": False, "detail": f"{type(e).__name__}: {str(e)[:160]}"})
    return {"ok": all(c["ok"] for c in out), "checks": out, "at": now_iso()}
