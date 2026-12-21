"""LIVE1 P7–P9: Import library from preview as a staged background job — download → read → copy decisions → crops → boards → WoA rebuild → done.
One run at a time (lock document), progress written at least every second, resumable after a reload or a backend restart (every stage is
idempotent: rows are keyed by batch + id, decisions keep one undo record each). A failure rolls back only the failing stage and keeps the job
resumable from that stage. Undo is a job too (restore → unstage → WoA rebuild). Functions take the database handle (tests use a throwaway DB)."""
import asyncio
import gzip
import json
import logging
import os
import time
import uuid

from pymongo import UpdateOne
from pymongo.errors import DuplicateKeyError

from core import AppError, db as main_db, now_iso

log = logging.getLogger("vv.lib1_import")
IMPORT = ["download", "read", "copy", "crops", "boards", "woa"]
UNDO = ["restore", "unstage", "woa"]
WEIGHT = {"download": 10, "read": 15, "copy": 35, "crops": 15, "boards": 10, "woa": 15, "restore": 50, "unstage": 25}
LABEL = {"download": "Download", "read": "Read", "copy": "Copy decisions", "crops": "Crops", "boards": "Boards", "woa": "WoA rebuild", "restore": "Restore",
         "unstage": "Unstage", "done": "Done"}
DIR = "/tmp/lib1_import"
CHUNK = 400
_tasks = set()


def _file(jid):
    return os.path.join(DIR, f"{jid}.json.gz")


class Ticker:
    def __init__(self, db, job):
        self.db, self.job, self.last = db, job, 0.0

    async def __call__(self, done, total, force=False, **counts):
        self.job["pos"], self.job["total"] = done, total
        self.job.setdefault("counts", {}).update(counts)
        if force or time.monotonic() - self.last >= 1 or done >= total:
            self.last = time.monotonic()
            await self.db.lib1_import_jobs.update_one({"id": self.job["id"]}, {"$set": {"pos": done, "total": total, "counts": self.job["counts"], "updated_at": now_iso()}})
        await asyncio.sleep(self.job.get("slow") or 0)  # test hook: a visible mid-run


def _fail_here(job, stage):
    if job.get("fail_at") == stage and not job.get("failed_once"):
        raise RuntimeError(f"test hook: forced failure in {stage}")


async def _bundle(job, db):
    if job.get("bundle"):  # tests: an in-memory bundle
        return job["bundle"]
    with gzip.open(_file(job["id"])) as f:
        return json.load(f)


# ---------- import stages ----------
async def s_download(job, db, tick):
    os.makedirs(DIR, exist_ok=True)
    if job.get("bundle") or os.path.exists(_file(job["id"])):
        return await tick(1, 1, force=True, bytes=job.get("counts", {}).get("bytes", 0))
    from starlette.concurrency import run_in_threadpool
    import lib1_live
    import supa1
    from storage import get_object
    ptr = json.loads((await run_in_threadpool(supa1.read, supa1.sb_path(lib1_live.POINTER), False))[0])
    await tick(0, 1, force=True)
    data = (await run_in_threadpool(get_object, ptr["path"]))[0]
    _fail_here(job, "download")
    with open(_file(job["id"]) + ".part", "wb") as f:
        f.write(data)
    os.replace(_file(job["id"]) + ".part", _file(job["id"]))
    await db.lib1_import_jobs.update_one({"id": job["id"]}, {"$set": {"bundle_from": ptr.get("made_at")}})
    await tick(1, 1, force=True, bytes=len(data))


async def s_read(job, db, tick):
    b = await _bundle(job, db)
    inv, B = b["inventory"], job["id"]
    for i in range(0, len(inv), CHUNK):
        part = inv[i:i + CHUNK]
        await db.lib1_bundle_inv.bulk_write([UpdateOne({"_batch": B, "id": r["id"]}, {"$set": {**r, "_batch": B}}, upsert=True) for r in part])
        if i:
            _fail_here(job, "read")
        await tick(i + len(part), len(inv), staged=i + len(part))
    if not inv:
        await tick(0, 0, force=True, staged=0)


async def rb_read(job, db):
    await db.lib1_bundle_inv.delete_many({"_batch": job["id"]})


async def s_copy(job, db, tick):
    from lib1_bundle import INV_F, LAYERS
    B = job["id"]
    total = await db.lib1_bundle_inv.count_documents({"_batch": B})
    seen = copied = 0
    done_ids = set(await db.lib1_bundle_undo.distinct("id", {"batch": B}))
    cur = db.lib1_bundle_inv.find({"_batch": B}, {"_id": 0}).sort("id", 1)
    rows = []
    async for r in cur:
        rows.append(r)
        if len(rows) < CHUNK:
            continue
        copied += await _copy(db, B, rows, done_ids, INV_F, LAYERS)
        seen += len(rows)
        rows = []
        _fail_here(job, "copy")
        await tick(seen, total, copied=len(done_ids))
    copied += await _copy(db, B, rows, done_ids, INV_F, LAYERS)
    await tick(total, total, force=True, copied=len(done_ids), match_existing=await db.lib1_inventory.count_documents({"id": {"$in": await db.lib1_bundle_inv.distinct("id", {"_batch": B})}}))


async def _copy(db, B, rows, done_ids, INV_F, LAYERS):
    if not rows:
        return 0
    local = {r["id"]: r async for r in db.lib1_inventory.find({"id": {"$in": [r["id"] for r in rows]}}, {"_id": 0, "id": 1, **{k: 1 for k in INV_F}})}
    n = 0
    for r in rows:
        lo = local.get(r["id"])
        if r["id"] in done_ids or not lo or lo.get("staff") or not any(r.get(k) for k in LAYERS) or not any(r.get(k) != lo.get(k) for k in LAYERS):
            continue
        await db.lib1_bundle_undo.update_one({"batch": B, "id": r["id"]}, {"$setOnInsert": {"batch": B, "id": r["id"], "before": {k: lo.get(k) for k in LAYERS}}}, upsert=True)
        await db.lib1_inventory.update_one({"id": r["id"]}, {"$set": {k: r.get(k) for k in LAYERS if r.get(k)}})
        done_ids.add(r["id"])
        n += 1
    return n


async def _restore(db, B, tick=None, ids=None):
    q = {"batch": B, **({"id": {"$in": ids}} if ids is not None else {})}
    total, n = await db.lib1_bundle_undo.count_documents(q), 0
    async for u in db.lib1_bundle_undo.find(q, {"_id": 0}):
        await db.lib1_inventory.update_one({"id": u["id"]}, {"$set": {k: v for k, v in u["before"].items() if v is not None},
                                                             "$unset": {k: 1 for k, v in u["before"].items() if v is None}})
        n += 1
        if tick and n % CHUNK == 0:
            await tick(n, total, restored=n)
    if tick:
        await tick(n, total, force=True, restored=n)
    return n


async def rb_copy(job, db):
    await _restore(db, job["id"])
    await db.lib1_bundle_undo.delete_many({"batch": job["id"]})


async def _stage_rows(job, db, tick, coll, rows, key, count_name, stage):
    B = job["id"]
    for i in range(0, len(rows), CHUNK):
        part = rows[i:i + CHUNK]
        await db[coll].bulk_write([UpdateOne({"_batch": B, key: r[key]}, {"$set": {**r, "_batch": B}}, upsert=True) for r in part if r.get(key)])
        if i:
            _fail_here(job, stage)
        await tick(i + len(part), len(rows), **{count_name: i + len(part)})
    if not rows:
        await tick(0, 0, force=True, **{count_name: 0})


async def s_crops(job, db, tick):
    b = await _bundle(job, db)
    await _stage_rows(job, db, tick, "lib1_bundle_crops", b["crops"], "sha", "crops", "crops")
    _fail_here(job, "crops")


async def rb_crops(job, db):
    await db.lib1_bundle_crops.delete_many({"_batch": job["id"]})


async def s_boards(job, db, tick):
    b = await _bundle(job, db)
    await _stage_rows(job, db, tick, "lib1_bundle_boards", b["boards"], "board_sha", "boards", "boards")
    n = 0
    for x in b.get("lookalikes") or []:
        n += (await db.vb1_lookalikes.update_one({"key": x["key"]}, {"$setOnInsert": {**x, "_batch": job["id"]}}, upsert=True)).upserted_id is not None
    _fail_here(job, "boards")
    await tick(len(b["boards"]), len(b["boards"]), force=True, lookalikes_added=n + job.get("counts", {}).get("lookalikes_added", 0))


async def rb_boards(job, db):
    await db.lib1_bundle_boards.delete_many({"_batch": job["id"]})
    await db.vb1_lookalikes.delete_many({"_batch": job["id"]})


async def s_woa(job, db, tick):
    import lib1
    from lib1_bundle import _refresh
    B = job.get("batch") or job["id"]
    ids = sorted(await db.lib1_bundle_undo.distinct("id", {"batch": B}))
    if job["kind"] == "undo":
        ids = job.get("ids") or []
    for i in range(0, len(ids), CHUNK):
        part = ids[i:i + CHUNK]
        await _refresh(db, part, lib1)
        real = [i for i in part if not str(i).startswith("live1-")]  # LIVE1 fixture rows never reach WoA
        if db is main_db and real:
            import woa_lib1
            await woa_lib1.upsert(real)
        _fail_here(job, "woa")
        await tick(i + len(part), len(ids), refreshed=i + len(part))
    if not ids:
        await tick(0, 0, force=True, refreshed=0)


async def rb_none(job, db):
    return None


# ---------- undo stages ----------
async def u_restore(job, db, tick):
    ids = sorted(await db.lib1_bundle_undo.distinct("id", {"batch": job["batch"]}))
    if ids:
        await db.lib1_import_jobs.update_one({"id": job["id"]}, {"$set": {"ids": ids}})
        job["ids"] = ids
    await _restore(db, job["batch"], tick)
    _fail_here(job, "restore")


async def u_unstage(job, db, tick):
    B = job["batch"]
    for i, c in enumerate(("lib1_bundle_inv", "lib1_bundle_boards", "lib1_bundle_crops", "vb1_lookalikes", "lib1_bundle_undo")):
        if c == "lib1_bundle_undo":
            await db[c].delete_many({"batch": B})
        else:
            await db[c].delete_many({"_batch": B})
        await tick(i + 1, 5)
    _fail_here(job, "unstage")


RUN = {"download": (s_download, rb_none), "read": (s_read, rb_read), "copy": (s_copy, rb_copy), "crops": (s_crops, rb_crops), "boards": (s_boards, rb_boards),
       "woa": (s_woa, rb_none), "restore": (u_restore, rb_none), "unstage": (u_unstage, rb_none)}


# ---------- job control ----------
async def start(kind, user_name, db=main_db, bundle=None, fail_at=None, batch=None, spawn=True, slow=0):
    jid = f"b-{uuid.uuid4().hex[:10]}" if kind == "import" else f"u-{uuid.uuid4().hex[:10]}"
    try:
        await db.lib1_import_lock.insert_one({"_id": "single", "job": jid, "at": now_iso()})
    except DuplicateKeyError:
        cur = await db.lib1_import_lock.find_one({"_id": "single"})
        raise AppError(409, "An import or undo is already running — watch its progress", fields=[(cur or {}).get("job")])
    stages = IMPORT if kind == "import" else UNDO
    job = {"id": jid, "kind": kind, "state": "running", "stage": stages[0], "stages": stages, "done_stages": [], "pos": 0, "total": 0, "counts": {},
           "started_at": now_iso(), "updated_at": now_iso(), "by": user_name, "fail_at": fail_at, "batch": batch, "slow": min(float(slow or 0), 2.0), "test": bundle is not None}
    await db.lib1_import_jobs.insert_one({**job, **({"bundle": bundle} if bundle is not None else {})})
    if spawn:
        _spawn(jid, db)
    return job


def _spawn(jid, db):
    t = asyncio.get_running_loop().create_task(run(jid, db))
    _tasks.add(t)
    t.add_done_callback(_tasks.discard)


async def resume(jid, user_name, db=main_db, spawn=True):
    """Retry after a failure (from the failed stage) — takes the lock again."""
    job = await db.lib1_import_jobs.find_one({"id": jid}, {"_id": 0, "state": 1})
    if not job or job["state"] != "failed":
        raise AppError(400, "Only a stopped import can be resumed")
    try:
        await db.lib1_import_lock.insert_one({"_id": "single", "job": jid, "at": now_iso()})
    except DuplicateKeyError:
        raise AppError(409, "An import or undo is already running — watch its progress")
    await db.lib1_import_jobs.update_one({"id": jid}, {"$set": {"state": "running", "failed_once": True, "updated_at": now_iso()}, "$unset": {"error": 1, "ref": 1}})
    if spawn:
        _spawn(jid, db)


async def run(jid, db=main_db):
    job = await db.lib1_import_jobs.find_one({"id": jid}, {"_id": 0})
    tick = Ticker(db, job)
    stages = job["stages"]
    for st in stages[stages.index(job["stage"]):]:
        job["stage"] = st
        await db.lib1_import_jobs.update_one({"id": jid}, {"$set": {"stage": st, "pos": 0, "total": 0, "stage_started": now_iso(), "updated_at": now_iso()}})
        fn, rollback = RUN[st]
        try:
            await fn(job, db, tick)
        except Exception as e:  # noqa: BLE001 — stage-level rollback, then stop with a Ref
            ref = uuid.uuid4().hex[:8].upper()
            log.exception("lib1 import %s stopped at %s · Ref %s", jid, st, ref)
            try:
                await rollback(job, db)
            except Exception:  # noqa: BLE001
                log.exception("rollback of %s failed · Ref %s", st, ref)
            await db.lib1_import_jobs.update_one({"id": jid}, {"$set": {"state": "failed", "error": f"{type(e).__name__}: {str(e)[:200]}", "ref": ref,
                                                                       "failed_at": now_iso(), "updated_at": now_iso(), "pos": 0}})
            await db.lib1_import_lock.delete_one({"_id": "single", "job": jid})
            return
        await db.lib1_import_jobs.update_one({"id": jid}, {"$addToSet": {"done_stages": st}})
    await _finish(job, db)


async def _finish(job, db):
    jid = job["id"]
    if job["kind"] == "import":
        await db.settings.update_one({"id": "lib1_bundle_imported"}, {"$set": {"at": now_iso(), "batch": jid, "by": job.get("by"), "job": jid}}, upsert=True)
    else:
        await db.settings.delete_one({"id": "lib1_bundle_imported", "batch": job["batch"]})
        await db.lib1_import_jobs.update_one({"id": job["batch"]}, {"$set": {"undone": True, "undone_by_job": jid}})
    await db.lib1_import_jobs.update_one({"id": jid}, {"$set": {"state": "done", "stage": "done", "finished_at": now_iso(), "updated_at": now_iso()}})
    await db.lib1_import_lock.delete_one({"_id": "single", "job": jid})
    if os.path.exists(_file(jid)):
        os.remove(_file(jid))


async def resume_running(db=main_db):
    """Startup: a job that was running when the backend stopped carries on from its stage."""
    if await db.settings.find_one({"id": "jobs_pause", "lib1": True}, {"_id": 1}):  # deploy pause
        return
    async for j in db.lib1_import_jobs.find({"state": "running"}, {"_id": 0, "id": 1}):
        log.info("lib1 import %s resumes after restart", j["id"])
        _spawn(j["id"], db)


def progress(job):
    """% across stages (weighted), elapsed and an estimate."""
    from datetime import datetime
    stages = job["stages"]
    tot = sum(WEIGHT[s] for s in stages)
    frac_stage = (job.get("pos") or 0) / job["total"] if job.get("total") else 0
    done_w = sum(WEIGHT[s] for s in job.get("done_stages") or [])
    cur_w = WEIGHT.get(job["stage"], 0) * frac_stage if job["state"] == "running" else 0
    pct = 100 if job["state"] == "done" else min(99, round(100 * (done_w + cur_w) / tot))
    t0 = datetime.fromisoformat(job["started_at"])
    t1 = datetime.fromisoformat(job.get("finished_at") or now_iso())
    el = max(0, (t1 - t0).total_seconds())
    eta = round(el * (100 - pct) / pct) if job["state"] == "running" and pct >= 3 else None
    return {**{k: job.get(k) for k in ("id", "kind", "state", "stage", "pos", "total", "counts", "started_at", "updated_at", "finished_at", "ref", "error", "batch", "undone")},
            "stage_label": LABEL.get(job["stage"], job["stage"]), "stages": [{"id": s, "label": LABEL[s], "done": s in (job.get("done_stages") or [])} for s in stages],
            "pct": pct, "elapsed_s": round(el), "eta_s": eta}
