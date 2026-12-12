from collections import Counter
from typing import Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

import jobs
from core import AppError, current_user, db, ist_label, now_iso, owner_only
from importers import legacy

router = APIRouter(prefix="/api", tags=["owner"], dependencies=[Depends(current_user)])
import_owner = owner_only("Only the owner can import catalogues")
ledger_owner = owner_only("Only the owner can change the pocket ledger")
ledger_view = owner_only("Only the owner can open the pocket ledger")
STATUSES = ["Pending", "Active", "Blocked", "Verified", "Reopened"]


class SourceIn(BaseModel):
    source_path: Optional[str] = Field(default=None, max_length=400)


@router.get("/imports", summary="Import sources and latest jobs (owner only)")
async def imports(user=Depends(import_owner)):
    latest = {}
    for kind in jobs.RUNNERS:
        j = await db.import_jobs.find_one({"kind": kind}, {"_id": 0}, sort=[("created_at", -1)])
        latest[kind] = jobs.public_job(j)
    src = legacy.build()["source"]
    return {"sources": {"wholeflat": {"path": legacy.WHOLEFLAT, "manifest_sha256": src["sha256"], "manifest_bytes": src["bytes"],
                                      "media": src["mediaOccurrences"], "join_rule": src["joinRule"]},
                        "ceiling": {"path": legacy.CEILING}, "freepack": {"path": legacy.PDF, "pages": "251–275"}},
            "latest": latest}


@router.post("/imports/wholeflat/dry-run", summary="Dry run: verify digest + per-family counts; writes nothing")
async def dry_run(body: SourceIn, user=Depends(import_owner)):
    return await legacy.dry_run(body.source_path)


@router.post("/imports/{kind}/commit", summary="Start (or join) a background import job: wholeflat | ceiling | freepack")
async def commit(kind: str, body: SourceIn, user=Depends(import_owner)):
    if kind not in jobs.RUNNERS:
        raise AppError(404, "Unknown import")
    if kind == "wholeflat":
        path = legacy.check_path(body.source_path, legacy.WHOLEFLAT, ".html")
        legacy.verify_source(path)
    return await jobs.start(kind, {"source_path": body.source_path}, user)


@router.get("/imports/jobs/{job_id}", summary="Import job progress and report")
async def job(job_id: str, user=Depends(import_owner)):
    j = await db.import_jobs.find_one({"id": job_id}, {"_id": 0})
    if not j:
        raise AppError(404, "Import job not found")
    return jobs.public_job(j)


@router.post("/imports/jobs/{job_id}/resume", summary="Resume an interrupted import")
async def resume(job_id: str, user=Depends(import_owner)):
    return await jobs.resume(job_id)


def pockets(plan):
    if plan not in ("pdf", "v4"):
        raise AppError(400, "Choose the PDF ledger or Master plan v4")
    return db.pockets_v4 if plan == "v4" else db.pockets


@router.get("/ledger", summary="Pocket ledger: 800 IDs under 32 phases (owner only); plan=pdf (original) or v4 (Master plan v4)")
async def ledger(plan: str = "pdf", user=Depends(ledger_view)):
    rows = [p async for p in pockets(plan).find({}, {"_id": 0}).sort("id", 1)]
    phases = {}
    for p in rows:
        ph = phases.setdefault(p["phase_code"], {"code": p["phase_code"], "number": p["phase_number"], "name": p["phase_name"], "pockets": []})
        p["updated_label"] = ist_label(p.get("updated_at"))
        ph["pockets"].append(p)
    for ph in phases.values():
        ph["counts"] = dict(Counter(p["status"] for p in ph["pockets"]))
    c = Counter(p["status"] for p in rows)
    return {"phases": sorted(phases.values(), key=lambda x: x["number"]), "counts": {s: c.get(s, 0) for s in STATUSES},
            "total": len(rows), "statuses": STATUSES}


class PocketIn(BaseModel):
    status: str
    note: str = Field(default="", max_length=2000)


@router.patch("/ledger/{pocket_id}", summary="Change a pocket status (owner only)")
async def set_pocket(pocket_id: str, body: PocketIn, plan: str = "pdf", user=Depends(ledger_owner)):
    coll = pockets(plan)
    if body.status not in STATUSES:
        raise AppError(400, "Choose Pending, Active, Blocked, Verified or Reopened")
    note = body.note.strip()
    if body.status == "Verified" and not note:
        raise AppError(400, "Evidence is required to verify a pocket", fields=["note"])
    if body.status == "Blocked" and not note:
        raise AppError(400, "Add the reason and missing input", fields=["note"])
    p = await coll.find_one({"id": pocket_id}, {"_id": 0, "status": 1})
    if not p:
        raise AppError(404, "Pocket not found")
    at = now_iso()
    await coll.update_one({"id": pocket_id}, {"$set": {"status": body.status, "note": note or None, "updated_at": at,
                                                             "updated_by": user["name"]},
                                                    "$push": {"history": {"from": p["status"], "to": body.status, "note": note,
                                                                          "by": user["name"], "at": at}}})
    doc = await coll.find_one({"id": pocket_id}, {"_id": 0})
    doc["updated_label"] = ist_label(doc["updated_at"])
    return doc
