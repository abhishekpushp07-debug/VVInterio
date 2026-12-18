"""EXP6 X2 — Marine media library: a niced, resumable server-side importer (kit manifest → origin → sha256 check → Object Storage)
and the media route the preview mediaBase points at: GET /api/exp/media/marine/<file> (manifest MIME, Range 206, ETag = sha256, long cache)."""
import hashlib
import json
import os
import re

from fastapi import APIRouter, Request
from fastapi.responses import FileResponse

from core import AppError, db

router = APIRouter(prefix="/api/exp/media", tags=["EXP6 media"])
ORIGIN = "https://vv-interio-marine.quick-hare-6379.chatgpt.site/"
MANIFEST = "/app/memory/product/exp6/manifest.json"
REPORT = "/app/memory/product/exp6/import_report.json"
CACHE = "/tmp/exp6_media"
GUESS = ["", "views/", "media/", "films/", "film/", "docs/", "downloads/", "models/", "assets/", "data/", "plan/", "pdf/"]


def files():
    d = json.load(open(MANIFEST))
    return [v for a in d["assets"] for v in a["variants"]]


def discover(get):
    """Folders the origin's own pages and scripts mention, after root and views/."""
    seen, out = set(), list(GUESS)
    pages = [ORIGIN]
    i = 0
    while i < len(pages) and i < 30:  # pages grows while we read (scripts the pages load)
        url = pages[i]
        i += 1
        try:
            text = get(url).decode("utf-8", "ignore")
        except Exception:  # noqa: BLE001
            continue
        for src in re.findall(r'(?:src|href)=["\']([^"\'?]+\.(?:m?js|html))(?:\?[^"\']*)?["\']', text):
            u = src if src.startswith("http") else ORIGIN + src.lstrip("./").lstrip("/")
            if u.startswith(ORIGIN) and u not in pages:
                pages.append(u)
        for folder in re.findall(r'["\'(/]([A-Za-z0-9_-]+)/[A-Za-z0-9_.-]+\.(?:jpg|png|webp|glb|mp4|json|pdf)', text) + re.findall(r"['\"`]([A-Za-z0-9_-]+)/['\"`]", text):
            if folder not in seen:
                seen.add(folder)
                out.append(folder + "/")
    return list(dict.fromkeys(out))


def run(limit=None):
    """Blocking, resumable: files already stored with the same sha256 are skipped."""
    import requests
    from pymongo import MongoClient
    from storage import APP_NAME, put_object
    mdb = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    sess = requests.Session()

    def get(url):
        r = sess.get(url, timeout=120)
        r.raise_for_status()
        return r.content

    folders = discover(get)
    report = {"origin": ORIGIN, "folders_tried": folders, "stored": [], "skipped": [], "failed": []}
    for v in files()[:limit]:
        if mdb.exp_media.find_one({"file": v["file"], "sha256": v["sha256"], "status": "stored"}):
            report["skipped"].append(v["file"])
            continue
        why = "not found under any folder"
        tries = [(f, n) for f in folders for n in [v["file"]] + ([v["file"][len(f) - 1:]] if f and v["file"].startswith(f[:-1]) and len(v["file"]) > len(f) - 1 else [])]
        for f, name in tries:  # gallery0.jpg lives at gallery/0.jpg (folder name dropped from the file name)
            try:
                r = sess.get(ORIGIN + f + name, timeout=180)
            except Exception as e:  # noqa: BLE001
                why = f"fetch error: {str(e)[:80]}"
                continue
            if r.status_code != 200:
                continue
            data = r.content
            if len(data) != v["bytes"] or hashlib.sha256(data).hexdigest() != v["sha256"]:
                why = f"{f}{name}: bytes/sha256 mismatch ({len(data)} bytes, manifest {v['bytes']})"
                continue
            path = put_object(f"{APP_NAME}/exp/marine/{v['file']}", data, v["mime"])["path"]
            mdb.exp_media.update_one({"file": v["file"]}, {"$set": {"file": v["file"], "path": path, "bytes": v["bytes"], "sha256": v["sha256"], "mime": v["mime"],
                                                                     "source_url": ORIGIN + f + name, "status": "stored", "stable_id": v.get("stableVariantId")}}, upsert=True)
            report["stored"].append({"file": v["file"], "from": f + name if name != v["file"] else (f or "/"), "bytes": v["bytes"]})
            break
        else:
            mdb.exp_media.update_one({"file": v["file"]}, {"$set": {"file": v["file"], "status": "failed", "reason": why, "sha256": v["sha256"], "mime": v["mime"]}}, upsert=True)
            report["failed"].append({"file": v["file"], "reason": why})
    report["totals"] = {"manifest": len(files()), "stored_now": len(report["stored"]), "already": len(report["skipped"]), "failed": len(report["failed"]),
                        "in_library": mdb.exp_media.count_documents({"status": "stored"})}
    json.dump(report, open(REPORT, "w"), indent=1)
    return report["totals"]


def cached(doc):
    """The stored object on local disk once (Range needs a seekable file); refetched from Object Storage when missing."""
    from storage import get_object
    os.makedirs(CACHE, exist_ok=True)
    p = os.path.join(CACHE, doc["sha256"])
    if not os.path.exists(p):
        data, _ = get_object(doc["path"])
        if hashlib.sha256(data).hexdigest() != doc["sha256"]:
            raise AppError(502, "Stored file is damaged")
        tmp = p + ".part"
        with open(tmp, "wb") as fh:
            fh.write(data)
        os.replace(tmp, p)
    return p


@router.head("/marine/{file:path}", operation_id="exp6_media_head", include_in_schema=False)
@router.get("/marine/{file:path}", summary="EXP6: a Marine library file from Object Storage — manifest MIME (model/gltf-binary for .glb), Range 206, ETag, long cache")
async def media(file: str, request: Request):
    from starlette.concurrency import run_in_threadpool
    doc = await db.exp_media.find_one({"file": file.split("/")[-1], "status": "stored"}, {"_id": 0})
    if not doc:
        raise AppError(404, "Not in the media library")
    etag = f'"{doc["sha256"]}"'
    if etag in request.headers.get("if-none-match", ""):
        from fastapi.responses import Response
        return Response(status_code=304, headers={"ETag": etag, "Cache-Control": "public, max-age=31536000, immutable"})
    p = await run_in_threadpool(cached, doc)
    return FileResponse(p, media_type=doc["mime"], headers={"ETag": etag, "Cache-Control": "public, max-age=31536000, immutable", "Accept-Ranges": "bytes",
                                                            "Access-Control-Allow-Origin": "*", "X-Content-Type-Options": "nosniff"})
