"""PKG1 — Owner-only downloads of the packaged presentation module (REQ-2930..): build records in `pkg1_builds`, zip in private object storage,
authenticated stream; optional GitHub push to the Owner's private repo (one commit per version)."""
import os
from fastapi import APIRouter, Depends
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import Response
from core import AppError, db, now_iso, owner_only

router = APIRouter(prefix="/api/pkg1", tags=["PKG1 module package downloads"])
OWNER = owner_only("Downloads are for the Owner only")
FIELDS = {"_id": 0, "version": 1, "commit": 1, "created_at": 1, "bytes": 1, "sha256": 1, "files": 1, "scan_hits": 1, "github": 1}


def store(version, commit, data, report):
    """Called by scripts/pkg1_build.py --store (sync): upload the zip privately and upsert its build record."""
    from pymongo import MongoClient
    from storage import put_object
    path = f"pkg1/{version}.zip"
    put_object(path, data, "application/zip")
    rec = {"version": version, "commit": commit, "created_at": now_iso(), "bytes": len(data), "sha256": report["sha256"], "files": report["files"],
           "frontend_files": report["frontend_files"], "backend_modules": report["backend_modules"], "api_paths": report["api_paths"],
           "scan_hits": report["scan_hits"], "path": path}
    MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]].pkg1_builds.update_one({"version": version}, {"$set": rec}, upsert=True)
    return path


@router.get("/builds")
async def builds(user=Depends(OWNER)):
    return {"builds": await db.pkg1_builds.find({}, FIELDS).sort("created_at", -1).to_list(50)}


@router.get("/builds/{version}/download")
async def download(version: str, user=Depends(OWNER)):
    b = await db.pkg1_builds.find_one({"version": version}, {"_id": 0, "path": 1})
    if not b:
        raise AppError(404, "That package version does not exist")
    from storage import get_object
    data, _ = await run_in_threadpool(get_object, b["path"])
    return Response(data, media_type="application/zip", headers={"Content-Disposition": f'attachment; filename="vv-presentation-module-{version}.zip"'})
