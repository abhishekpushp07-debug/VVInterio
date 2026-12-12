import asyncio
import logging
import uuid

from core import AppError, db, ist_label, now_iso
from importers import ceiling, freepack, legacy

log = logging.getLogger("vv.jobs")
RUNNERS = {"wholeflat": legacy.run_commit, "ceiling": ceiling.run, "freepack": freepack.run}
LABELS = {"wholeflat": "Whole-flat catalogue", "ceiling": "Ceiling Studio", "freepack": "Free starter library"}
_tasks = {}


def public_job(j: dict) -> dict:
    if not j:
        return None
    j = {k: v for k, v in j.items() if k != "_id"}
    j["started_label"] = ist_label(j.get("started_at"))
    j["finished_label"] = ist_label(j.get("finished_at"))
    return j


async def start(kind: str, params: dict, user: dict) -> dict:
    running = await db.import_jobs.find_one({"kind": kind, "state": {"$in": ["queued", "running"]}}, {"_id": 0})
    if running:
        return public_job(running)
    job = {"id": uuid.uuid4().hex, "kind": kind, "label": LABELS[kind], "params": params, "state": "queued",
           "progress": {"stage": "Queued", "done": 0, "total": 0}, "attempts": 0,
           "created_by": user["id"], "created_at": now_iso(), "started_at": None, "finished_at": None,
           "result": None, "error": None}
    await db.import_jobs.insert_one(dict(job))
    _spawn(job["id"])
    return public_job(job)


def _spawn(job_id: str):
    _tasks[job_id] = asyncio.create_task(_run(job_id))


async def _run(job_id: str):
    job = await db.import_jobs.find_one({"id": job_id}, {"_id": 0})

    async def progress(**kw):
        await db.import_jobs.update_one({"id": job_id}, {"$set": {"progress": kw}})
    await db.import_jobs.update_one({"id": job_id}, {"$set": {"state": "running", "started_at": job.get("started_at") or now_iso()},
                                                     "$inc": {"attempts": 1}})
    try:
        result = await RUNNERS[job["kind"]](job, progress)
        await db.import_jobs.update_one({"id": job_id}, {"$set": {"state": "completed", "result": result, "finished_at": now_iso(),
                                                                  "progress.stage": "Completed"}})
    except AppError as e:
        await db.import_jobs.update_one({"id": job_id}, {"$set": {"state": "failed", "error": e.message, "finished_at": now_iso()}})
    except Exception as e:
        log.exception("import job %s failed", job_id)
        await db.import_jobs.update_one({"id": job_id}, {"$set": {"state": "interrupted", "error": f"Stopped: {str(e)[:160]}. Resume to continue"}})
    finally:
        _tasks.pop(job_id, None)


async def resume(job_id: str) -> dict:
    job = await db.import_jobs.find_one({"id": job_id}, {"_id": 0})
    if not job:
        raise AppError(404, "Import job not found")
    if job["state"] not in ("interrupted", "failed") and job_id in _tasks:
        return public_job(job)
    if job["state"] == "completed":
        raise AppError(409, "This import already completed")
    await db.import_jobs.update_one({"id": job_id}, {"$set": {"state": "queued", "error": None}})
    _spawn(job_id)
    return public_job(await db.import_jobs.find_one({"id": job_id}, {"_id": 0}))


async def resume_after_restart():
    async for j in db.import_jobs.find({"state": {"$in": ["queued", "running"]}}, {"id": 1}):
        log.info("resuming interrupted import %s", j["id"])
        _spawn(j["id"])
