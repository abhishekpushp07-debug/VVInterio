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


SIX = ["Marine-720p.mp4", "Marine_360_Plan.pdf", "Marine_Start_Here.pdf", "VV_Interio_Marine_Details.pdf", "VV_Interio_Marine_Interiors.pdf", "Marine-1080p.mp4"]
DESCRIPTOR = "Marine-1080p.source.json"
WORK = "/tmp/exp6b"


def fetch_to(sess, url, path, want_bytes, want_sha):
    """Stream a URL to disk with a running sha256; raise unless bytes and sha256 match."""
    h, n = hashlib.sha256(), 0
    with sess.get(url, stream=True, timeout=300) as r:
        r.raise_for_status()
        with open(path, "wb") as fh:
            for chunk in r.iter_content(1 << 20):
                fh.write(chunk)
                h.update(chunk)
                n += len(chunk)
    if n != want_bytes or h.hexdigest() != want_sha:
        raise ValueError(f"{url.rsplit('/', 1)[-1]}: {n} bytes / sha256 {h.hexdigest()[:12]} — pinned {want_bytes} / {want_sha[:12]}")
    return path


def put_file(path, key, mime):
    """Streamed upload of a disk file (rewound on each retry — never a half-sent body)."""
    import time
    import storage
    import supa1
    if supa1.TEST.get():  # STO3: tests never write to Emergent
        with open(path, "rb") as fh:
            return {"path": supa1._fake_put(key, fh.read(15 * 1024 * 1024), mime, "emergent")}
    supa1.count_write("emergent")
    for attempt in range(4):
        with open(path, "rb") as fh:
            r = storage._session.put(f"{storage.STORAGE_URL}/objects/{key}", headers={"X-Storage-Key": storage.storage_key(), "Content-Type": mime}, data=fh, timeout=600)
        if r.status_code in (502, 503, 504) and attempt < 3:
            time.sleep(2 * (attempt + 1))
            continue
        r.raise_for_status()
        return r.json()


def rebuild(index_path, seg_paths, seg_sizes, out_path, want_bytes, want_sha):
    """021 §2: index = le uint32 (records, segment bytes, output bytes) + records × (offset, length) + literal pool; segments concatenated in order."""
    import bisect
    import struct
    raw = open(index_path, "rb").read()
    count, seg_total, out_total = struct.unpack_from("<3I", raw, 0)
    pairs = struct.unpack_from(f"<{2 * count}I", raw, 12)
    pool = raw[12 + 8 * count:]
    if seg_total != sum(seg_sizes) or out_total != want_bytes:
        raise ValueError(f"index header {seg_total}/{out_total} ≠ segments {sum(seg_sizes)} / expected {want_bytes}")
    starts = [0]
    for b in seg_sizes:
        starts.append(starts[-1] + b)
    total = 0
    for i in range(count):
        off, ln = pairs[2 * i], pairs[2 * i + 1]
        if (off < seg_total and off + ln > seg_total) or (off >= seg_total and off - seg_total + ln > len(pool)):
            raise ValueError(f"record {i} range {off}+{ln} outside its source")
        total += ln
    if total != want_bytes:
        raise ValueError(f"records add up to {total}, expected {want_bytes}")
    fhs = [open(p, "rb") for p in seg_paths]
    h = hashlib.sha256()
    try:
        with open(out_path, "wb") as out:
            for i in range(count):
                off, ln = pairs[2 * i], pairs[2 * i + 1]
                if off >= seg_total:
                    chunk = pool[off - seg_total:off - seg_total + ln]
                    out.write(chunk)
                    h.update(chunk)
                    continue
                while ln:  # a range may span segment files
                    k = bisect.bisect_right(starts, off) - 1
                    fhs[k].seek(off - starts[k])
                    take = min(ln, starts[k + 1] - off, 1 << 20)
                    chunk = fhs[k].read(take)
                    out.write(chunk)
                    h.update(chunk)
                    off, ln = off + take, ln - take
    finally:
        for f in fhs:
            f.close()
    if os.path.getsize(out_path) != want_bytes or h.hexdigest() != want_sha:
        raise ValueError(f"rebuilt {os.path.getsize(out_path)} bytes / {h.hexdigest()[:12]} — expected {want_bytes} / {want_sha[:12]}")
    return out_path


def run_six():
    """EXP6b (021): the six missing originals only. The descriptor gives sources; bytes, sha256, MIME and stable IDs must equal the kit manifest."""
    import shutil
    import requests
    from pymongo import MongoClient
    from storage import APP_NAME
    mdb = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    sess = requests.Session()
    man = {v["file"]: v for v in files()}
    failed_006 = {x["file"] for x in json.load(open(REPORT)).get("failed", [])}
    if set(SIX) != failed_006:  # reply_006's list (the 006 report is left as it was)
        raise SystemExit(f"STOP: the six names differ from reply_006's failed list: {sorted(set(SIX) ^ failed_006)}")
    d = sess.get(ORIGIN + DESCRIPTOR, timeout=60).json()
    entries = {e["file"]: e for e in d["directFiles"] + [d["reconstructedFile"]]}
    if set(entries) != set(SIX):
        raise SystemExit(f"STOP: descriptor lists {sorted(entries)}")
    for f in SIX:
        e, v = entries[f], man[f]
        if (e["bytes"], e["sha256"], e["stableVariantId"], e["mime"]) != (v["bytes"], v["sha256"], v["stableVariantId"], v["mime"]):
            raise SystemExit(f"STOP: {f} — descriptor and kit manifest disagree")
    os.makedirs(WORK, exist_ok=True)
    os.makedirs(CACHE, exist_ok=True)
    out = {"source": ORIGIN, "descriptor": DESCRIPTOR, "stored": [], "skipped": [], "failed": []}
    for f in SIX:
        v = man[f]
        if mdb.exp_media.find_one({"file": f, "sha256": v["sha256"], "status": "stored"}):
            out["skipped"].append(f)
            continue
        try:
            if f in [x["file"] for x in d["directFiles"]]:
                local = fetch_to(sess, ORIGIN + f, os.path.join(WORK, f), v["bytes"], v["sha256"])
                how = f"/{f}"
            else:
                rc = d["reconstruction"]
                idx = fetch_to(sess, ORIGIN + rc["index"]["path"], os.path.join(WORK, "index.bin"), rc["index"]["bytes"], rc["index"]["sha256"])
                segs = [fetch_to(sess, ORIGIN + sg["path"], os.path.join(WORK, f"seg{i:02d}"), sg["bytes"], sg["sha256"]) for i, sg in enumerate(rc["segments"])]
                local = rebuild(idx, segs, [sg["bytes"] for sg in rc["segments"]], os.path.join(WORK, f), v["bytes"], v["sha256"])
                for p in segs + [idx]:
                    os.remove(p)
                how = f"rebuilt from {rc['index']['path']} + {len(segs)} segments ({rc['algorithm']})"
            path = put_file(local, f"{APP_NAME}/exp/marine/{f}", v["mime"])["path"]
            shutil.move(local, os.path.join(CACHE, v["sha256"]))  # serve cache: the route never reloads it into memory
            mdb.exp_media.update_one({"file": f}, {"$set": {"file": f, "path": path, "bytes": v["bytes"], "sha256": v["sha256"], "mime": v["mime"], "source_url": ORIGIN + (f if how.startswith("/") else DESCRIPTOR),
                                                           "status": "stored", "stable_id": v["stableVariantId"], "reason": None, "how": how}}, upsert=True)
            out["stored"].append({"file": f, "bytes": v["bytes"], "stable_id": v["stableVariantId"], "how": how})
        except Exception as e:  # noqa: BLE001 — never store a mismatch; report it
            out["failed"].append({"file": f, "reason": str(e)[:200]})
    shutil.rmtree(WORK, ignore_errors=True)
    lib = list(mdb.exp_media.find({"status": "stored"}, {"_id": 0, "bytes": 1}))
    out["totals"] = {"stored_now": len(out["stored"]), "already": len(out["skipped"]), "failed": len(out["failed"]), "in_library": len(lib), "library_bytes": sum(x["bytes"] for x in lib)}
    json.dump(out, open(REPORT.replace(".json", "_six.json"), "w"), indent=1)
    return out["totals"]


def cached(doc):
    """The stored object on local disk once (Range needs a seekable file); refetched from Object Storage when missing."""
    from storage import get_object
    os.makedirs(CACHE, exist_ok=True)
    p = os.path.join(CACHE, doc["sha256"])
    if not os.path.exists(p):
        data = None
        for src in [x for x in (doc.get("sb_path"), doc["path"]) if x]:  # SUPA1: verified Supabase copy first, Emergent copy as fallback
            try:
                got, _ = get_object(src)
            except Exception:  # noqa: BLE001 — try the next store
                continue
            if hashlib.sha256(got).hexdigest() == doc["sha256"]:
                data = got
                break
        if data is None:
            raise AppError(502, "Stored file is damaged or its store is not answering")
        tmp = p + ".part"
        with open(tmp, "wb") as fh:
            fh.write(data)
        os.replace(tmp, p)
    return p


async def serve(collection, file, request):
    """One collection's current file (SYNC1 keeps exp_media as the current-version pointer; Marine rows predate the collection field)."""
    from starlette.concurrency import run_in_threadpool
    q = {"collection": {"$in": [None, "marine"]}} if collection == "marine" else {"collection": collection}
    doc = await db.exp_media.find_one({"file": file.split("/")[-1], "status": "stored", **q}, {"_id": 0})
    if not doc:
        raise AppError(404, "Not in the media library")
    etag = f'"{doc["sha256"]}"'
    if etag in request.headers.get("if-none-match", ""):
        from fastapi.responses import Response
        return Response(status_code=304, headers={"ETag": etag, "Cache-Control": "public, max-age=31536000, immutable"})
    p = await run_in_threadpool(cached, doc)
    return FileResponse(p, media_type=doc["mime"], headers={"ETag": etag, "Cache-Control": "public, max-age=31536000, immutable", "Accept-Ranges": "bytes",
                                                            "Access-Control-Allow-Origin": "*", "X-Content-Type-Options": "nosniff"})


@router.head("/marine/{file:path}", operation_id="exp6_media_head", include_in_schema=False)
@router.get("/marine/{file:path}", summary="EXP6: a Marine library file from Object Storage — manifest MIME (model/gltf-binary for .glb), Range 206, ETag, long cache")
async def media(file: str, request: Request):
    return await serve("marine", file, request)


@router.head("/{collection}/{file:path}", operation_id="sync1_media_head", include_in_schema=False)
@router.get("/{collection}/{file:path}", summary="SYNC1: any synced collection's current file — same MIME, Range 206, ETag / 304, long cache as Marine")
async def collection_media(collection: str, file: str, request: Request):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,39}", collection):
        raise AppError(404, "Not in the media library")
    return await serve(collection, file, request)
