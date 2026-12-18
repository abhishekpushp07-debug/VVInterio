"""SYNC1 — Incremental Asset Sync (REQ-1780..1787): one engine for every collection (Marine, Pearl, Olive, Neon, future sites).
Owns only the asset library: sources (manifest URL per collection), manifest snapshots, checks (diff), Owner-approved imports, versions with restore,
sha256-deduped blobs. It never creates or changes assignments, Specific items, patterns / products or Present data.
Current files are served by exp6's media route (/api/exp/media/<collection>/<file>, Marine URLs unchanged); exp_media is the current-version pointer."""
import asyncio
import concurrent.futures
import hashlib
import json
import os
import re
import uuid
from typing import List, Optional
from urllib.parse import urljoin, urlparse

import requests
from fastapi import APIRouter, Depends
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

import exp6
from core import AppError, db, now_iso, owner_only

router = APIRouter(prefix="/api/sync", tags=["SYNC1 asset sync"])
owner = owner_only("Only the owner can manage asset sync")
SLUG = re.compile(r"[a-z0-9][a-z0-9-]{0,39}")
SHA = re.compile(r"[0-9a-f]{64}")
WORK = "/tmp/sync1"
MARINE_FOLDERS = ["", "views/", "gallery/", "details/", "movie/"]
_tasks = {}


def ok_url(u, allow_local=False):
    p = urlparse(u or "")
    if allow_local and p.scheme == "http" and p.hostname in ("127.0.0.1", "localhost"):
        return True
    return p.scheme == "https" and bool(p.hostname) and not p.username and not p.password


def validate(m, collection):
    """Kit manifest schema v2 → (variants, problems). A manifest is the whole collection; problems block a check."""
    errs = []
    if not isinstance(m, dict) or m.get("schemaVersion") != 2:
        errs.append("Not a kit manifest (schemaVersion 2)")
        return [], errs
    if m.get("collection") != collection:
        errs.append(f"Manifest is for '{m.get('collection')}', not '{collection}'")
    vs, seen = [], set()
    for a in m.get("assets") or []:
        for v in a.get("variants") or []:
            f = v.get("file") or ""
            if not f or "/" in f or ".." in f or f in seen:
                errs.append(f"Bad or repeated file name: {f!r}")
                continue
            if not SHA.fullmatch(str(v.get("sha256", ""))) or not isinstance(v.get("bytes"), int) or v["bytes"] <= 0 or not v.get("mime"):
                errs.append(f"{f}: needs bytes, sha256 and mime")
                continue
            seen.add(f)
            vs.append({"file": f, "bytes": v["bytes"], "sha256": v["sha256"], "mime": v["mime"], "stable_id": v.get("stableVariantId") or f, "path": v.get("path")})
    if m.get("fileCount") not in (None, len(vs)):
        errs.append(f"fileCount {m.get('fileCount')} ≠ {len(vs)} files listed")
    if m.get("totalBytes") not in (None, sum(v["bytes"] for v in vs)):
        errs.append(f"totalBytes {m.get('totalBytes')} ≠ sum of files")
    return vs, errs


# ---------- sources ----------
async def bootstrap():
    """Marine becomes the first source with no behaviour change: its 61 files are version 1; the Kit 01 manifest is its snapshot (no hosted URL yet)."""
    if await db.sync_sources.find_one({"collection": "marine"}):
        return
    man = json.load(open(exp6.MANIFEST))
    src = {"id": f"src-{uuid.uuid4().hex[:10]}", "collection": "marine", "name": "Marine", "manifest_url": "", "base_url": exp6.ORIGIN, "folders": MARINE_FOLDERS,
           "note": "Kit 01 manifest (revision 2) — no hosted manifest URL yet", "created_by": "system", "created_at": now_iso(), "archived_at": None}
    await db.sync_sources.insert_one(dict(src))
    await snapshot(src, man, "kit file memory/product/exp6/manifest.json")
    async for d in db.exp_media.find({"status": "stored", "collection": {"$in": [None, "marine"]}}, {"_id": 0}):
        await db.sync_versions.update_one({"collection": "marine", "file": d["file"], "sha256": d["sha256"]}, {"$setOnInsert": {
            "id": uuid.uuid4().hex, "collection": "marine", "file": d["file"], "stable_id": d.get("stable_id") or d["file"], "v": 1, "sha256": d["sha256"], "bytes": d["bytes"],
            "mime": d["mime"], "path": d["path"], "source_url": d.get("source_url"), "import_id": "exp6", "at": now_iso(), "current": True}}, upsert=True)
        await db.exp_media.update_one({"file": d["file"], "collection": {"$in": [None, "marine"]}}, {"$set": {"collection": "marine", "version": 1}})


async def snapshot(src, man, origin):
    raw = json.dumps(man, sort_keys=True).encode()
    sha = hashlib.sha256(raw).hexdigest()
    await db.sync_manifests.update_one({"source_id": src["id"], "sha256": sha}, {"$setOnInsert": {"id": uuid.uuid4().hex, "source_id": src["id"], "sha256": sha, "revision": man.get("revision"),
                                                                                                  "doc": man, "origin": origin, "at": now_iso()}}, upsert=True)
    return sha


async def latest(src):
    return await db.sync_manifests.find_one({"source_id": src["id"]}, {"_id": 0}, sort=[("at", -1)])


async def summary(src):
    cur = [d async for d in db.exp_media.find({"collection": src["collection"], "status": "stored"}, {"_id": 0, "bytes": 1})]
    snap = await latest(src)
    imp = await db.sync_imports.find_one({"source_id": src["id"]}, {"_id": 0, "id": 1, "at": 1, "status": 1, "counts": 1, "by": 1}, sort=[("at", -1)])
    chk = await db.sync_checks.find_one({"source_id": src["id"]}, {"_id": 0, "id": 1, "at": 1, "counts": 1}, sort=[("at", -1)])
    m = (snap or {}).get("doc") or {}
    return {**{k: src.get(k) for k in ("id", "collection", "name", "manifest_url", "base_url", "folders", "note")}, "revision": m.get("revision"), "manifest_files": m.get("fileCount"),
            "manifest_bytes": m.get("totalBytes"), "files": len(cur), "bytes": sum(x["bytes"] for x in cur), "last_import": imp, "last_check": chk,
            "media_route": f"/api/exp/media/{src['collection']}/<file>"}


async def source(sid):
    s = await db.sync_sources.find_one({"id": sid, "archived_at": None}, {"_id": 0})
    if not s:
        raise AppError(404, "Source not found")
    return s


def fetch_manifest(url):
    r = requests.get(url, timeout=30)
    r.raise_for_status()
    if len(r.content) > 5_000_000:
        raise ValueError("Manifest larger than 5 MB")
    return r.json()


class SourceIn(BaseModel):
    collection: str = Field(min_length=1, max_length=40)
    name: str = Field(min_length=1, max_length=80)
    manifest_url: str = Field(min_length=8, max_length=500)
    base_url: Optional[str] = Field(None, max_length=500)
    folders: List[str] = Field(default_factory=lambda: [""], max_length=20)


async def add_source(b, user, allow_local=False):
    col = b.collection.strip().lower()
    if not SLUG.fullmatch(col):
        raise AppError(400, "Collection: lowercase letters, digits and dashes, e.g. pearl")
    if not ok_url(b.manifest_url, allow_local) or (b.base_url and not ok_url(b.base_url, allow_local)):
        raise AppError(400, "Use a full https manifest link")
    if await db.sync_sources.find_one({"collection": col, "archived_at": None}):
        raise AppError(409, f"{col} already has a source")
    try:
        man = await run_in_threadpool(fetch_manifest, b.manifest_url)
    except Exception as e:  # noqa: BLE001
        raise AppError(400, f"Could not read the manifest: {str(e)[:120]}")
    vs, errs = validate(man, col)
    if errs:
        raise AppError(400, "Manifest problems: " + "; ".join(errs[:5]))
    folders = [f.strip().strip("/") + "/" if f.strip().strip("/") else "" for f in b.folders] or [""]
    src = {"id": f"src-{uuid.uuid4().hex[:10]}", "collection": col, "name": b.name.strip(), "manifest_url": b.manifest_url, "base_url": b.base_url or b.manifest_url.rsplit("/", 1)[0] + "/",
           "folders": folders, "note": None, "created_by": user["name"], "created_at": now_iso(), "archived_at": None}
    await db.sync_sources.insert_one(dict(src))
    await snapshot(src, man, b.manifest_url)
    await log(src, "source", f"Source {src['name']} added — revision {man.get('revision')}, {len(vs)} files, {sum(v['bytes'] for v in vs):,} bytes", user)
    return await summary(src)


@router.get("/sources", summary="SYNC1: asset sources (one manifest per collection) with revision, counts and the last check / import — Owner")
async def sources(user=Depends(owner)):
    await bootstrap()
    return {"sources": [await summary(s) async for s in db.sync_sources.find({"archived_at": None}, {"_id": 0}).sort("created_at", 1)]}


@router.post("/sources", summary="SYNC1: add a source — name + collection + HTTPS manifest URL; the manifest is fetched and validated first — Owner")
async def post_source(b: SourceIn, user=Depends(owner)):
    return await add_source(b, user)


class UrlIn(BaseModel):
    manifest_url: str = Field(min_length=8, max_length=500)


async def set_url(src, url, user, allow_local=False):
    if not ok_url(url, allow_local):
        raise AppError(400, "Use a full https manifest link")
    try:
        man = await run_in_threadpool(fetch_manifest, url)
    except Exception as e:  # noqa: BLE001
        raise AppError(400, f"Could not read the manifest: {str(e)[:120]}")
    vs, errs = validate(man, src["collection"])
    if errs:
        raise AppError(400, "Manifest problems: " + "; ".join(errs[:5]))
    await db.sync_sources.update_one({"id": src["id"]}, {"$set": {"manifest_url": url, "note": None, "updated_by": user["name"], "updated_at": now_iso()}})
    await snapshot(src, man, url)
    await log(src, "source", f"Manifest URL set to {url} — revision {man.get('revision')}, {len(vs)} files", user)
    return await summary(await source(src["id"]))


@router.patch("/sources/{sid}", summary="SYNC1: change a source's manifest URL (https only; fetched and validated before it is saved) — Owner")
async def patch_source(sid: str, b: UrlIn, user=Depends(owner)):
    return await set_url(await source(sid), b.manifest_url, user)


# ---------- check (diff) ----------
def urls_for(src, v):
    base = src.get("base_url") or ""
    if v.get("path"):
        return [urljoin(base, v["path"])]
    out = []
    for f in src.get("folders") or [""]:
        out.append(urljoin(base, f + v["file"]))
        stem = f.rstrip("/")
        if stem and v["file"].startswith(stem) and len(v["file"]) > len(stem):  # galleryN.jpg → gallery/N.jpg
            out.append(urljoin(base, f + v["file"][len(stem):]))
    return out


def probe(sess, src, v):
    """HEAD the candidate locations → (url, None) | (None, why). Length mismatch = mismatch at source."""
    for u in urls_for(src, v):
        try:
            r = sess.head(u, timeout=20, allow_redirects=True)
        except requests.RequestException:
            continue
        if r.status_code == 200:
            n = r.headers.get("content-length")
            if n and r.headers.get("content-encoding") in (None, "identity") and int(n) != v["bytes"]:
                return u, f"source has {int(n):,} bytes, manifest says {v['bytes']:,}"
            return u, None
    return None, "not found at source"


async def run_check(src, user, allow_local=False):
    man = None
    if src.get("manifest_url"):
        try:
            man = await run_in_threadpool(fetch_manifest, src["manifest_url"])
        except Exception as e:  # noqa: BLE001
            raise AppError(502, f"Could not read the manifest: {str(e)[:120]}")
        await snapshot(src, man, src["manifest_url"])
    else:
        man = (await latest(src))["doc"]
    vs, errs = validate(man, src["collection"])
    if errs:
        raise AppError(400, "Manifest problems: " + "; ".join(errs[:5]))
    cur = {d["file"]: d async for d in db.exp_media.find({"collection": src["collection"], "status": "stored"}, {"_id": 0})}
    vers = {}
    async for x in db.sync_versions.find({"collection": src["collection"]}, {"_id": 0, "file": 1, "sha256": 1, "v": 1}):
        vers.setdefault(x["file"], {})[x["sha256"]] = x["v"]
    todo = [v for v in vs if cur.get(v["file"], {}).get("sha256") != v["sha256"]]
    sess = requests.Session()
    with concurrent.futures.ThreadPoolExecutor(8) as ex:
        found = dict(zip([v["file"] for v in todo], await asyncio.gather(*(asyncio.get_running_loop().run_in_executor(ex, probe, sess, src, v) for v in todo))))
    rows = []
    for v in vs:
        c = cur.get(v["file"])
        if c and c["sha256"] == v["sha256"]:
            rows.append({**v, "status": "unchanged", "version": c.get("version", 1)})
            continue
        url, why = found[v["file"]]
        st = "missing" if not url else "mismatch" if why else ("updated" if c else "new")
        nv = vers.get(v["file"], {}).get(v["sha256"]) or (max(vers.get(v["file"], {0: 0}).values(), default=0) + 1)
        rows.append({**v, "status": st, "url": url, "reason": why, "current_sha256": c and c["sha256"], "new_version": nv})
    extra = [f for f in cur if f not in {v["file"] for v in vs}]
    counts = {k: sum(1 for r in rows if r["status"] == k) for k in ("new", "updated", "unchanged", "mismatch", "missing")}
    counts["kept_not_in_manifest"] = len(extra)
    chk = {"id": f"chk-{uuid.uuid4().hex[:10]}", "source_id": src["id"], "collection": src["collection"], "at": now_iso(), "by": user["name"], "revision": man.get("revision"),
           "rows": rows, "kept": extra, "counts": counts, "bytes_to_fetch": sum(r["bytes"] for r in rows if r["status"] in ("new", "updated"))}
    await db.sync_checks.insert_one(dict(chk))
    await log(src, "check", f"Check {src['name']}: {counts['new']} new, {counts['updated']} updated, {counts['unchanged']} unchanged, {counts['mismatch']} mismatch, {counts['missing']} missing", user)
    return chk


@router.post("/sources/{sid}/check", summary="SYNC1: Check for updates — diff new / updated (new version) / unchanged / mismatch / missing at source, with bytes; nothing downloads")
async def check(sid: str, user=Depends(owner)):
    return await run_check(await source(sid), user)


@router.get("/checks/{cid}", summary="SYNC1: a stored check (diff)")
async def get_check(cid: str, user=Depends(owner)):
    c = await db.sync_checks.find_one({"id": cid}, {"_id": 0})
    if not c:
        raise AppError(404, "Check not found")
    return c


# ---------- import ----------
def download(sess, url, path, v):
    h, n = hashlib.sha256(), 0
    with sess.get(url, stream=True, timeout=600) as r:
        r.raise_for_status()
        with open(path, "wb") as fh:
            for chunk in r.iter_content(1 << 20):
                fh.write(chunk)
                h.update(chunk)
                n += len(chunk)
                if n > v["bytes"]:
                    break
    if n != v["bytes"] or h.hexdigest() != v["sha256"]:
        raise ValueError(f"source sent {n:,} bytes / sha256 {h.hexdigest()[:12]} — manifest {v['bytes']:,} / {v['sha256'][:12]}")


async def blob_for(sha):
    """sha256 dedupe across collections: an already stored object with these bytes (any collection, any version)."""
    x = await db.sync_versions.find_one({"sha256": sha}, {"_id": 0, "path": 1}) or await db.exp_media.find_one({"sha256": sha, "status": "stored"}, {"_id": 0, "path": 1})
    return x and x["path"]


async def run_import(imp_id, src, chk, user):
    os.makedirs(WORK, exist_ok=True)
    os.makedirs(exp6.CACHE, exist_ok=True)
    sess = requests.Session()
    res, counts = [], {"stored": 0, "linked": 0, "failed": 0, "skipped": 0}
    nbytes = 0
    for r in chk["rows"]:
        if r["status"] not in ("new", "updated", "mismatch"):
            continue
        cur = await db.exp_media.find_one({"collection": src["collection"], "file": r["file"], "status": "stored"}, {"_id": 0})
        if cur and cur["sha256"] == r["sha256"]:
            counts["skipped"] += 1
            res.append({"file": r["file"], "result": "skipped", "reason": "already current"})
            continue
        try:
            path = await blob_for(r["sha256"])
            how = "linked"
            if not path:
                tmp = os.path.join(WORK, f"{imp_id}-{r['sha256'][:16]}")
                await run_in_threadpool(download, sess, r["url"] or (urls_for(src, r) or [""])[0], tmp, r)
                import supa1  # SUPA1: new imports go to Supabase (resumable; Emergent when over the plan limit or unreachable)
                path = (await run_in_threadpool(supa1.put_file, f"sync/blobs/{r['sha256']}", tmp, r["mime"], f"sync1:{src['collection']}", r["sha256"]))["path"]
                os.replace(tmp, os.path.join(exp6.CACHE, r["sha256"]))
                how, nbytes = "stored", nbytes + r["bytes"]
            v = (await db.sync_versions.find_one({"collection": src["collection"], "file": r["file"], "sha256": r["sha256"]}, {"_id": 0, "v": 1}) or {}).get("v")
            if not v:
                top = await db.sync_versions.find_one({"collection": src["collection"], "file": r["file"]}, {"_id": 0, "v": 1}, sort=[("v", -1)])
                v = (top or {}).get("v", 0) + 1
                await db.sync_versions.insert_one({"id": uuid.uuid4().hex, "collection": src["collection"], "file": r["file"], "stable_id": r["stable_id"], "v": v, "sha256": r["sha256"],
                                                   "bytes": r["bytes"], "mime": r["mime"], "path": path, "source_url": r.get("url"), "import_id": imp_id, "at": now_iso(), "current": False})
            await make_current(src["collection"], r["file"], v)
            counts[how] += 1
            res.append({"file": r["file"], "result": how, "version": v, "bytes": r["bytes"]})
        except Exception as e:  # noqa: BLE001 — keep the current version; carry on
            counts["failed"] += 1
            res.append({"file": r["file"], "result": "failed", "reason": str(e)[:200]})
        await db.sync_imports.update_one({"id": imp_id}, {"$set": {"rows": res, "counts": counts, "bytes_downloaded": nbytes}})
    await db.sync_imports.update_one({"id": imp_id}, {"$set": {"status": "done", "finished_at": now_iso(), "rows": res, "counts": counts, "bytes_downloaded": nbytes}})
    await log(src, "import", f"Import {src['name']}: {counts['stored']} stored, {counts['linked']} linked, {counts['failed']} failed, {nbytes:,} bytes downloaded", user)
    for f in os.listdir(WORK):
        if f.startswith(imp_id):
            os.remove(os.path.join(WORK, f))
    return counts


async def make_current(collection, file, v):
    x = await db.sync_versions.find_one({"collection": collection, "file": file, "v": v}, {"_id": 0})
    await db.sync_versions.update_many({"collection": collection, "file": file}, {"$set": {"current": False}})
    await db.sync_versions.update_one({"collection": collection, "file": file, "v": v}, {"$set": {"current": True}})
    await db.exp_media.update_one({"collection": collection, "file": file}, {"$set": {"collection": collection, "file": file, "path": x["path"], "bytes": x["bytes"], "sha256": x["sha256"],
                                                                                       "mime": x["mime"], "stable_id": x["stable_id"], "status": "stored", "version": v,
                                                                                       "source_url": x.get("source_url"), "reason": None,
                                                                                       "store": "supabase" if (x.get("sb_path") or x["path"].startswith("sb://")) else "emergent",
                                                                                       "sb_path": x.get("sb_path"), "sb_project": x.get("sb_project")}}, upsert=True)  # SUPA1: the record says where the file lives


async def approve(src, chk_id, user, wait=False):
    chk = await db.sync_checks.find_one({"id": chk_id, "source_id": src["id"]}, {"_id": 0})
    if not chk:
        raise AppError(404, "Check not found — tap Check for updates first")
    if any(not t.done() for k, t in _tasks.items() if k.startswith(src["id"])):
        raise AppError(409, "An import is already running for this source")
    imp = {"id": f"imp-{uuid.uuid4().hex[:10]}", "source_id": src["id"], "collection": src["collection"], "check_id": chk_id, "revision": chk["revision"], "by": user["name"],
           "at": now_iso(), "status": "running", "planned": sum(1 for r in chk["rows"] if r["status"] in ("new", "updated", "mismatch")), "rows": [],
           "counts": {"stored": 0, "linked": 0, "failed": 0, "skipped": 0}, "bytes_downloaded": 0}
    await db.sync_imports.insert_one(dict(imp))
    await log(src, "approve", f"Approve import of {src['name']} (check {chk_id}: {imp['planned']} files)", user)
    task = asyncio.get_running_loop().create_task(run_import(imp["id"], src, chk, user))
    _tasks[f"{src['id']}:{imp['id']}"] = task
    if wait:
        await task
    return await db.sync_imports.find_one({"id": imp["id"]}, {"_id": 0})


class ApproveIn(BaseModel):
    check_id: str


@router.post("/sources/{sid}/import", summary="SYNC1: Owner 'Approve import' of a check — downloads only new / updated files in the background, verifies bytes + sha256, current only after it verifies")
async def post_import(sid: str, b: ApproveIn, user=Depends(owner)):
    return await approve(await source(sid), b.check_id, user)


@router.get("/imports/{iid}", summary="SYNC1: an import's progress and per-file results")
async def get_import(iid: str, user=Depends(owner)):
    x = await db.sync_imports.find_one({"id": iid}, {"_id": 0})
    if not x:
        raise AppError(404, "Import not found")
    return x


@router.get("/sources/{sid}/log", summary="SYNC1: the source's checks and imports (counts, bytes, failures, who approved)")
async def source_log(sid: str, user=Depends(owner)):
    src = await source(sid)
    return {"log": [x async for x in db.sync_log.find({"source_id": src["id"]}, {"_id": 0}).sort("at", -1).limit(100)],
            "imports": [x async for x in db.sync_imports.find({"source_id": src["id"]}, {"_id": 0, "rows": 0}).sort("at", -1).limit(30)]}


@router.get("/imports/{iid}/report.md", response_class=PlainTextResponse, summary="SYNC1: Report B export for Studio — counts, bytes, failures, approver and time")
async def report(iid: str, user=Depends(owner)):
    x = await get_import(iid, user)
    src = await source(x["source_id"])
    c = x["counts"]
    lines = [f"# Report B — {src['name']} import {x['id']}", "", f"- Collection: `{src['collection']}` · manifest revision {x.get('revision')} · check `{x['check_id']}`",
             f"- Approved by {x['by']} at {x['at']}; finished {x.get('finished_at') or '(running)'}",
             f"- Stored {c['stored']} · linked (same sha256 already stored) {c['linked']} · failed {c['failed']} · already current {c['skipped']}",
             f"- Bytes downloaded: {x.get('bytes_downloaded', 0):,}", f"- Served at `/api/exp/media/{src['collection']}/<file>` (MIME, Range 206, ETag / 304)", "",
             "| File | Result | Version | Reason |", "|---|---|---|---|"]
    lines += [f"| {r['file']} | {r['result']} | {r.get('version', '')} | {r.get('reason') or ''} |" for r in x["rows"]]
    lines += ["", "Preview only — production changes only on deploy."]
    return "\n".join(lines) + "\n"


# ---------- versions ----------
@router.get("/files/{collection}/{file}/versions", summary="SYNC1: a file's versions (current marked)")
async def versions(collection: str, file: str, user=Depends(owner)):
    return {"versions": [x async for x in db.sync_versions.find({"collection": collection, "file": file}, {"_id": 0}).sort("v", -1)]}


class RestoreIn(BaseModel):
    v: int = Field(ge=1)


@router.post("/files/{collection}/{file}/restore", summary="SYNC1: make an older version current again (logged)")
async def restore(collection: str, file: str, b: RestoreIn, user=Depends(owner)):
    if not await db.sync_versions.find_one({"collection": collection, "file": file, "v": b.v}):
        raise AppError(404, "Version not found")
    await make_current(collection, file, b.v)
    src = await db.sync_sources.find_one({"collection": collection, "archived_at": None}, {"_id": 0})
    if src:
        await log(src, "restore", f"{file}: version {b.v} made current", user)
    return {"file": file, "current": b.v}


async def log(src, kind, text, user):
    await db.sync_log.insert_one({"id": uuid.uuid4().hex, "source_id": src["id"], "collection": src["collection"], "kind": kind, "text": text, "by": user["name"], "at": now_iso()})

