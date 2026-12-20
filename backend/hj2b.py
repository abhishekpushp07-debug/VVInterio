"""HJ2 bundle, Owner-run: export the curated Home Jewels library on preview, import it once on production, verify, undo (hj2_bundle.py does the work)."""
import asyncio
import gzip
import os
import uuid

from bson import json_util
from fastapi import APIRouter, Depends

import hj2_bundle
from core import AppError, db, now_iso, owner_only

router = APIRouter(prefix="/api/hj2/bundle", tags=["Home Jewels (HJ2)"])
OWNER = owner_only("Only the Owner can move the Home Jewels library")
MANIFEST = os.path.join(hj2_bundle.DIR, "manifest.json.gz")


def _shipped():
    if not os.path.exists(MANIFEST):
        return None
    with gzip.open(MANIFEST, "rt", encoding="utf-8") as f:
        m = json_util.loads(f.read())
    st = [i.get("status") for i in m["items"]]
    return {"items": len(st), "approved": st.count("approved"), "ready": st.count("ready"), "assets": len(m["assets"]), "exported_at": m.get("exported_at"), "ids": {i["id"] for i in m["items"]}}


async def _job(jid, fn):
    try:
        res = await fn()
        await db.hj_bundle_jobs.update_one({"id": jid}, {"$set": {"state": "done", "result": res, "finished_at": now_iso()}})
    except Exception as e:  # noqa: BLE001 — shown on the panel
        await db.hj_bundle_jobs.update_one({"id": jid}, {"$set": {"state": "failed", "error": str(e)[:300]}})


async def _start(kind, fn, user):
    if await db.hj_bundle_jobs.find_one({"state": "running"}, {"_id": 1}):
        raise AppError(409, "A Home Jewels bundle job is already running", code="busy")
    jid = uuid.uuid4().hex[:12]
    await db.hj_bundle_jobs.insert_one({"id": jid, "kind": kind, "state": "running", "by": user["name"], "at": now_iso()})
    asyncio.create_task(_job(jid, fn))
    return {"job": jid}


@router.get("")
async def status(user=Depends(OWNER)):
    s = _shipped()
    live = {x["_id"]: x["n"] async for x in db.hj_items.aggregate([{"$match": {"uitest": {"$exists": False}, "status": {"$in": hj2_bundle.STATUSES}}}, {"$group": {"_id": "$status", "n": {"$sum": 1}}}])}
    here = await db.hj_items.count_documents({"id": {"$in": list(s["ids"])}}) if s else 0
    imports = [b async for b in db.hj_bundle_imports.find({}, {"_id": 0, "id": 1, "at": 1, "by": 1, "reverted_at": 1, "items": 1, "assets": 1}).sort("at", -1).limit(5)]
    job = await db.hj_bundle_jobs.find_one({}, {"_id": 0}, sort=[("at", -1)])
    return {"shipped": {k: v for k, v in s.items() if k != "ids"} if s else None, "shipped_present_here": here, "library_here": live,
            "imports": [{**{k: b.get(k) for k in ("id", "at", "by", "reverted_at")}, "items": len(b.get("items") or []), "assets": len(b.get("assets") or [])} for b in imports],
            "job": job}


@router.post("/export")
async def export(user=Depends(OWNER)):
    async def go():
        res = await hj2_bundle.export(db)
        with gzip.open(MANIFEST, "rt", encoding="utf-8") as f:
            m = json_util.loads(f.read())
        m["exported_at"], m["exported_by"] = now_iso(), user["name"]
        with gzip.open(MANIFEST, "wt", encoding="utf-8") as f:
            f.write(json_util.dumps(m))
        return res
    return await _start("export", go, user)


@router.post("/import")
async def import_(user=Depends(OWNER)):
    if not _shipped():
        raise AppError(404, "No Home Jewels bundle is shipped with this release", code="no_bundle")

    async def go():
        res = await hj2_bundle.import_bundle(db)
        await db.hj_bundle_imports.update_one({"id": res["batch"]}, {"$set": {"by": user["name"]}})
        return res
    return await _start("import", go, user)


@router.post("/revert/{batch}")
async def revert(batch: str, user=Depends(OWNER)):
    b = await db.hj_bundle_imports.find_one({"id": batch}, {"_id": 0, "reverted_at": 1})
    if not b or b.get("reverted_at"):
        raise AppError(409, "That import is not active", code="state")
    return await hj2_bundle.revert(db, batch)
