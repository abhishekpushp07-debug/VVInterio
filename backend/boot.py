"""Startup bootstrap (deploy-safe): /api/health answers at once; the production seed bundle (empty DB only) and every seed step run in a background task, each step isolated, with a status the Owner can see."""
import asyncio
import gzip
import logging
import os
import time
from datetime import datetime, timedelta, timezone

from bson import json_util
from pymongo.errors import BulkWriteError, DuplicateKeyError
from fastapi import APIRouter, Depends

from core import db, now_iso
from routes_studio import roles_only

log = logging.getLogger("vv.boot")
router = APIRouter(prefix="/api", tags=["platform"])
BUNDLE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "seed_data", "vv_seed_bundle.json.gz")
STATE = {"state": "starting", "steps": [], "started_at": None, "finished_at": None}


async def import_bundle():
    """Empty DB only: insert the verified master data from seed_data/; never touches a collection that already has documents."""
    if await db.items.count_documents({}, limit=1) or await db.boot_meta.find_one({"id": "bundle"}):
        return "skipped — database already has data"
    try:  # two replicas booting together: only the one that claims the lock imports (a stale claim > 15 min may be retaken)
        await db.boot_meta.insert_one({"_id": "bundle_lock", "at": now_iso(), "pid": os.getpid()})
    except DuplicateKeyError:
        lock = await db.boot_meta.find_one({"_id": "bundle_lock"}) or {}
        if lock.get("at", "") > (datetime.now(timezone.utc) - timedelta(minutes=15)).isoformat():
            t = time.perf_counter()  # wait, so this replica's later steps never run on a half-imported database
            while time.perf_counter() - t < 600 and not await db.boot_meta.find_one({"id": "bundle"}, {"_id": 1}):
                await asyncio.sleep(2)
            return f"skipped — another instance imported the bundle (waited {round(time.perf_counter() - t)} s)"
        await db.boot_meta.update_one({"_id": "bundle_lock"}, {"$set": {"at": now_iso(), "pid": os.getpid()}})
    if not os.path.exists(BUNDLE):
        log.warning("Seed bundle %s missing — starting with an empty studio", BUNDLE)
        return "skipped — bundle file missing"
    from starlette.concurrency import run_in_threadpool

    def read():
        with gzip.open(BUNDLE, "rt", encoding="utf-8") as f:
            return json_util.loads(f.read())
    b = await run_in_threadpool(read)
    done = {}
    for name, docs in b["collections"].items():
        if not docs or ("id" not in docs[0] and await db[name].count_documents({}, limit=1)):
            continue
        if "id" in docs[0]:  # by id: a collection a content pack already started on still gets every bundle document
            try:
                await db[name].create_index("id", unique=True)
            except Exception:  # index may exist under another name — inserts below stay ordered=False
                pass
        for i in range(0, len(docs), 500):
            try:
                await db[name].insert_many(docs[i:i + 500], ordered=False)
            except BulkWriteError:  # a document already there (unique id) is kept as it is
                pass
        done[name] = len(docs)
    await db.boot_meta.update_one({"id": "bundle"}, {"$set": {"id": "bundle", "version": b["version"], "exported_at": b["exported_at"], "imported_at": now_iso(), "counts": done}}, upsert=True)
    return f"imported bundle v{b['version']}: {sum(done.values())} documents in {len(done)} collections"


async def storage_probe():
    from storage import get_object
    from starlette.concurrency import run_in_threadpool
    a = await db.assets.find_one({"variants.card.path": {"$exists": True}}, {"_id": 0, "variants.card.path": 1})
    if not a:
        return "skipped — no assets"
    data, _ = await run_in_threadpool(get_object, a["variants"]["card"]["path"])
    return f"image store readable ({len(data)} bytes)"


async def run(steps):
    STATE.update(state="running", started_at=now_iso(), steps=[])
    for name, fn in steps:
        t = time.perf_counter()
        try:
            note = await fn()
            STATE["steps"].append({"step": name, "ok": True, "note": note if isinstance(note, str) else None, "seconds": round(time.perf_counter() - t, 2)})
        except Exception as e:  # one failing seed must never stop the app or the other steps
            log.exception("Startup step %s failed", name)
            STATE["steps"].append({"step": name, "ok": False, "note": f"{type(e).__name__}: {str(e)[:300]}", "seconds": round(time.perf_counter() - t, 2)})
    STATE.update(state="done" if all(s["ok"] for s in STATE["steps"]) else "done with warnings", finished_at=now_iso())
    await db.boot_meta.update_one({"id": "last_boot"}, {"$set": {"id": "last_boot", **{k: v for k, v in STATE.items() if k != "task"}}}, upsert=True)  # the asyncio task is not storable
    log.info("Startup bootstrap %s", STATE["state"])


def start(steps):
    STATE["task"] = asyncio.create_task(run(steps))


@router.get("/boot/status", summary="Owner: startup bootstrap status — bundle import, each seed step, image-store probe")
async def status(user=Depends(roles_only(["Owner"], "Only the Owner can see startup status"))):
    meta = await db.boot_meta.find_one({"id": "bundle"}, {"_id": 0})
    return {**{k: v for k, v in STATE.items() if k != "task"}, "bundle": meta}
