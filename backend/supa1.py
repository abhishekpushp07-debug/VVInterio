"""SUPA1 — Supabase Storage for assets (REQ-1820..1827). Pocket 1: connection check, private bucket create/verify, plan per-file limit.
The service-role key is read from env by name, used only in request headers here, never returned, logged or sent to a browser (REQ-1825)."""
import base64
import contextvars
import hashlib
import os
import time
import uuid

import httpx
import requests
from fastapi import APIRouter, BackgroundTasks, Depends
from pydantic import BaseModel
from pymongo import MongoClient

from core import AppError, db, now_iso, owner_only

router = APIRouter(prefix="/api/storage/supabase", tags=["SUPA1 Supabase storage"])
owner = owner_only("Only the owner can manage asset storage")
BUCKET = "vv-assets"
TEST_PREFIX = "tscheck/"
MB = 1024 * 1024
SB = "sb://"
CHUNK = 6 * MB  # Supabase resumable (TUS) uploads take 6 MB chunks
_sdb = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]  # sync client: adapter calls run in threadpools
_s = requests.Session()
_down = {"until": 0.0, "why": None}
TEST = contextvars.ContextVar("supa1_test", default=os.environ.get("VV_FAKE_STORE") == "1")  # STO3: test processes / fixtures use the fake store  # set by server middleware for local test requests only
_URL = os.environ.get("APP_URL") or os.environ.get("PUBLIC_BASE_URL") or ""
HOME_ENV = "preview" if ".preview." in _URL else "live"  # STO3: preview and live never share a top-level prefix (a URL-less process counts as live)
ENVF = contextvars.ContextVar("supa1_env", default=HOME_ENV)  # SUPA2: preview/ or live/ folder, from the request host
NOW = contextvars.ContextVar("supa1_now", default=None)  # SUPA2 test clock (tests only)
TEST_DOWN = contextvars.ContextVar("supa1_down", default=False)
TEST_NS = contextvars.ContextVar("supa1_ns", default="")  # test namespace: parallel test files never share a trial record or rows  # SUPA2: tests simulate Supabase refusing writes
_lim = {"at": 0.0, "v": None}


def configured() -> bool:
    return bool(os.environ.get("SUPABASE_URL") and os.environ.get("SUPABASE_SERVICE_ROLE_KEY"))


def _base() -> str:
    return os.environ["SUPABASE_URL"].rstrip("/") + "/storage/v1"


def _h(extra=None) -> dict:
    k = os.environ["SUPABASE_SERVICE_ROLE_KEY"]
    return {"apikey": k, "Authorization": f"Bearer {k}", **(extra or {})}


def _client(timeout=20) -> httpx.AsyncClient:
    return httpx.AsyncClient(base_url=_base(), headers=_h(), timeout=timeout)


def _err(r) -> str:
    try:
        j = r.json()
        return f"{r.status_code} {j.get('error') or ''} {j.get('message') or ''}".strip()
    except ValueError:
        return f"{r.status_code}"


async def ensure_bucket(c: httpx.AsyncClient) -> dict:
    r = await c.get(f"/bucket/{BUCKET}")
    created = False
    if r.status_code in (400, 404):
        r2 = await c.post("/bucket", json={"id": BUCKET, "name": BUCKET, "public": False})
        if r2.status_code != 200:
            raise AppError(502, f"Supabase refused to create the bucket: {_err(r2)}")
        created, r = True, await c.get(f"/bucket/{BUCKET}")
    if r.status_code != 200:
        raise AppError(502, _why(r))
    b = r.json()
    if b.get("public"):  # private is the rule; never leave the bucket public
        await c.put(f"/bucket/{BUCKET}", json={"public": False, "file_size_limit": b.get("file_size_limit")})
        b["public"] = False
    return {"id": b["id"], "public": b["public"], "bucket_limit": b.get("file_size_limit"), "created": created}


async def _accepts(c, n: int) -> bool:
    r = await c.put(f"/bucket/{BUCKET}", json={"public": False, "file_size_limit": n})
    return r.status_code == 200


async def probe_limit(c: httpx.AsyncClient) -> int:
    """The plan's per-file limit: largest bucket limit Supabase accepts (1 KB precision); bucket left with no own limit."""
    try:
        if not await _accepts(c, MB):
            raise AppError(502, "Supabase refused even a 1 MB per-file limit")
        lo, hi = MB, 5 * 1024 * MB
        if await _accepts(c, hi):
            return hi
        while hi - lo > 1024:
            mid = (lo + hi) // 2
            lo, hi = (mid, hi) if await _accepts(c, mid) else (lo, mid)
        n = round(hi / MB) * MB  # plans use whole MB limits: confirm exactly
        return n if await _accepts(c, n) and not await _accepts(c, n + 1) else lo
    finally:
        await c.put(f"/bucket/{BUCKET}", json={"public": False, "file_size_limit": None})


async def round_trip(c: httpx.AsyncClient) -> dict:
    """Tiny write → read → signed URL check under tscheck/ (the only prefix this phase may delete)."""
    path = f"{TEST_PREFIX}health-{uuid.uuid4().hex[:10]}.txt"
    body = os.urandom(256)
    sha = hashlib.sha256(body).hexdigest()
    t = time.perf_counter()
    r = await c.post(f"/object/{BUCKET}/{path}", content=body, headers={"Content-Type": "text/plain", "x-upsert": "false"})
    if r.status_code != 200:
        raise AppError(502, f"Supabase write failed: {_err(r)}")
    try:
        g = await c.get(f"/object/{BUCKET}/{path}")
        s = await c.post(f"/object/sign/{BUCKET}/{path}", json={"expiresIn": 60})
        signed = s.status_code == 200 and (await httpx.AsyncClient(timeout=20).get(os.environ["SUPABASE_URL"].rstrip("/") + "/storage/v1" + s.json()["signedURL"])).content == body
        return {"write_read_ok": g.status_code == 200 and hashlib.sha256(g.content).hexdigest() == sha, "signed_url_ok": signed, "ms": round((time.perf_counter() - t) * 1000)}
    finally:
        await delete_test(c, path)


async def delete_test(c: httpx.AsyncClient, path: str):
    if not path.startswith(TEST_PREFIX):  # REQ-1826: nothing outside tscheck/ is ever deleted
        raise AppError(400, "Only tscheck/ test files may be deleted")
    await c.request("DELETE", f"/object/{BUCKET}", json={"prefixes": [path]})


async def _usage(c: httpx.AsyncClient) -> dict:
    r = await c.post(f"/object/list/{BUCKET}", json={"prefix": "", "limit": 1000, "offset": 0})
    rows = r.json() if r.status_code == 200 else []
    return {"top_level_entries": len(rows), "bytes_top_level": sum(((x.get("metadata") or {}).get("size") or 0) for x in rows)}


async def health(verify=False, probe=True) -> dict:
    if not configured():
        return {"configured": False, "connected": False, "message": "Supabase keys are not set"}
    st = await db.supa1_state.find_one({"id": "state"}, {"_id": 0}) or {}
    try:
        async with _client() as c:
            t = time.perf_counter()
            ping = await c.get(f"/bucket/{BUCKET}")
            ms = round((time.perf_counter() - t) * 1000)
            b = await ensure_bucket(c)
            out = {"configured": True, "connected": True, "bucket": b, "latency_ms": ms, "edge": (ping.headers.get("cf-ray") or "-").rsplit("-", 1)[-1],
                   "project_ref": ping.headers.get("sb-project-ref")}
            if (verify and probe) or not st.get("file_limit_bytes") or st.get("project_ref") != project_ref():  # a new project may have another plan
                st = {"id": "state", "file_limit_bytes": await probe_limit(c), "probed_at": now_iso(), "project_ref": project_ref()}
                _lim["at"] = 0.0
                await db.supa1_state.update_one({"id": "state"}, {"$set": st}, upsert=True)
            if verify:
                out["round_trip"] = await round_trip(c)
                st["round_trip"] = out["round_trip"]
                await db.supa1_state.update_one({"id": "state"}, {"$set": st}, upsert=True)
            out["usage"] = await _usage(c)
    except (httpx.HTTPError, AppError) as e:
        why = getattr(e, "message", None) or f"Supabase unreachable: {type(e).__name__}"
        return {"configured": True, "connected": False, "message": why, "file_limit_bytes": st.get("file_limit_bytes"), **(await _panel(st))}
    lim = st.get("file_limit_bytes")
    big = [{"collection": d["collection"], "file": d["file"], "bytes": d["bytes"]} async for d in db.exp_media.find({"status": {"$ne": "failed"}, "bytes": {"$gt": lim or 0}}, {"_id": 0, "collection": 1, "file": 1, "bytes": 1})] if lim else []
    return {**out, **(await _panel(st)), "file_limit_bytes": lim, "file_limit_mb": lim and round(lim / MB, 2), "probed_at": st.get("probed_at"), "round_trip": out.get("round_trip") or st.get("round_trip"), "too_large_stay_on_emergent": big}


async def _panel(st) -> dict:
    st = await db.supa1_state.find_one({"id": "state"}, {"_id": 0}) or st
    jobs = [j async for j in db.supa1_jobs.find({}, {"_id": 0, "items": 0}).sort("started_at", -1).limit(5)]
    _sw["at"] = 0.0
    return {"switches": switches(), "project_ref_from_url": project_ref(), "store_usage": await usage_by_store(), "warning": st.get("last_warning"), "fallbacks": st.get("fallbacks", 0), "writes_paused": not available() and configured(),
            "mirror_jobs": jobs, "region": None, "region_note": "Supabase's storage API does not report the project region; it shows in the dashboard → Project Settings → General"}


class SwitchIn(BaseModel):
    new_uploads: bool | None = None
    mirror: bool | None = None


@router.put("/switches", summary="Owner: turn new uploads to Supabase / Mirror on or off (both start off)")
async def put_switches(b: SwitchIn, user=Depends(owner)):
    upd = {k: v for k, v in b.model_dump().items() if v is not None}
    await db.supa1_state.update_one({"id": "switches"}, {"$set": {**upd, "by": user["name"], "at": now_iso()}}, upsert=True)
    _sw["at"] = 0.0
    return switches()


@router.post("/sweep-tests", summary="Owner: delete test objects under tscheck/ only (called at the end of test runs)")
async def post_sweep(user=Depends(owner)):
    from starlette.concurrency import run_in_threadpool
    n = await run_in_threadpool(sweep_tests)
    await db.store_files.delete_many({"key": {"$regex": f"^{TEST_PREFIX}"}})
    cut = time.time() - 2 * 86400  # test docs from recent runs still point at their files
    for f in os.listdir(FAKE_DIR) if os.path.isdir(FAKE_DIR) else []:
        if os.path.getmtime(os.path.join(FAKE_DIR, f)) < cut:
            os.remove(os.path.join(FAKE_DIR, f))
    import fakesweep
    return {"deleted": n, "fake_refs": await run_in_threadpool(fakesweep.neutralise, _sdb)}  # no row keeps pointing at a swept fake:// file


@router.get("/health", summary="Owner: Supabase connection, private bucket vv-assets, plan per-file limit, usage (never returns the key)")
async def get_health(user=Depends(owner)):
    return await health()


@router.post("/verify", summary="Owner: create/verify the private bucket, re-probe the plan's per-file limit, tiny tscheck/ round trip")
async def post_verify(probe: bool = True, user=Depends(owner)):
    return await health(verify=True, probe=probe)


# ---------- U2 adapter: one place that writes and reads asset files on either store ----------
def sb_path(key: str) -> str:
    return f"{SB}{BUCKET}/{key}"


def project_ref() -> str | None:
    """The Supabase project these two keys point at (from SUPABASE_URL alone) — moving project = change the keys + re-run Mirror."""
    u = os.environ.get("SUPABASE_URL") or ""
    return u.split("//", 1)[-1].split(".", 1)[0] or None


def store_of(path: str | None) -> str:
    return "supabase" if (path or "").startswith(SB) else "emergent"


def file_limit() -> int | None:
    if time.time() - _lim["at"] > 60:
        st = _sdb.supa1_state.find_one({"id": "state"}, {"_id": 0, "file_limit_bytes": 1, "project_ref": 1}) or {}
        _lim.update(at=time.time(), v=st.get("file_limit_bytes") if st.get("project_ref") == project_ref() else None)  # limits are per project
    return _lim["v"]


def available() -> bool:
    return configured() and time.time() >= _down["until"]


def mark_down(why: str):
    """REQ-1824: Supabase refused / unreachable → writes go to Emergent for 60 s and Studio shows the reason."""
    if TEST.get():  # test requests never pause or warn the real app
        return
    _down.update(until=time.time() + 60, why=why)
    _sdb.supa1_state.update_one({"id": "state"}, {"$set": {"last_warning": {"at": now_iso(), "message": why}}, "$inc": {"fallbacks": 1}}, upsert=True)


def _why(e) -> str:
    if isinstance(e, requests.Response):
        msg = _err(e)
        return "The Supabase key does not match SUPABASE_URL's project (signature verification failed)" if "signature verification failed" in (e.text or "") else f"Supabase refused: {msg}"
    return f"Supabase unreachable: {type(e).__name__}"


def count_write(store, n=1):
    """STO3 proof: every real write is counted; a test run must leave these counters unchanged (tscheck/ round trip excepted)."""
    _sdb.sto3_counters.update_one({"id": "writes"}, {"$inc": {("test_real_" + store) if TEST.get() and store != "supabase_tscheck" else store: n}}, upsert=True)


def _put_small(key, data, mime):
    count_write("supabase_tscheck" if key.startswith(TEST_PREFIX) else "supabase")
    r = _s.post(f"{_base()}/object/{BUCKET}/{key}", data=data, headers=_h({"Content-Type": mime, "x-upsert": "true", "cache-control": "31536000"}), timeout=300)
    if r.status_code != 200:
        raise _Refused(r)


class _Refused(Exception):
    def __init__(self, r):
        super().__init__(_why(r))
        self.r = r


def _tus(key, fpath, mime, size):
    """Resumable upload: on a dropped chunk ask the server for its offset and continue (never re-sends from zero)."""
    count_write("supabase")
    meta = ",".join(f"{k} {base64.b64encode(v.encode()).decode()}" for k, v in
                    {"bucketName": BUCKET, "objectName": key, "contentType": mime, "cacheControl": "31536000"}.items())
    tus = {"Tus-Resumable": "1.0.0"}
    r = _s.post(f"{_base()}/upload/resumable", headers=_h({**tus, "Upload-Length": str(size), "Upload-Metadata": meta, "x-upsert": "true"}), timeout=60)
    if r.status_code != 201:
        raise _Refused(r)
    loc = r.headers["Location"]
    off, tries = 0, 0
    with open(fpath, "rb") as fh:
        while off < size:
            fh.seek(off)
            try:
                r = _s.patch(loc, data=fh.read(CHUNK), headers=_h({**tus, "Upload-Offset": str(off), "Content-Type": "application/offset+octet-stream"}), timeout=300)
                if r.status_code == 204:
                    off = int(r.headers["Upload-Offset"])
                    continue
                if r.status_code in (400, 401, 403, 413):
                    raise _Refused(r)
            except requests.RequestException:
                pass
            tries += 1
            if tries > 6:
                raise RuntimeError("Supabase resumable upload kept failing")
            time.sleep(2 * tries)
            off = int(_s.head(loc, headers=_h(tus), timeout=60).headers.get("Upload-Offset", off))


def _record(area, key, rec, size, sha, mime, orig_path=None):
    _sdb.store_files.insert_one({"id": uuid.uuid4().hex, "area": area, "key": key, **rec, **({"orig_path": orig_path} if orig_path else {}), "bytes": size, "sha256": sha, "mime": mime,
                                 "env": ENVF.get(), "created_at": now().isoformat(), **({"test_ns": TEST_NS.get() or None} if TEST.get() else {})})
    return rec


def _scoped(key: str) -> str:
    """SUPA2/STO3: preview/ or live/ folder (from APP_URL; localhost scripts use the same) so environments never mix; tests under tscheck/."""
    if not key.startswith(("preview/", "live/", "local/", "other/", TEST_PREFIX)):
        env = ENVF.get()
        key = f"{HOME_ENV if env in ('local', 'other') else env}/{key}"
    return TEST_PREFIX + key if TEST.get() and not key.startswith(TEST_PREFIX) else key


OFF = "off"
_sw = {"at": 0.0, "v": {}}


def now():
    from datetime import datetime, timezone
    return NOW.get() or datetime.now(timezone.utc)


def trial_id() -> str:
    return (f"trial:tscheck:{TEST_NS.get()}" if TEST_NS.get() else "trial:tscheck") if TEST.get() else "trial"  # tests never touch the real trial


def trial_status(tr: dict | None) -> str | None:
    """running · ended (end time passed, not yet decided) · stopped · kept_on · kept_off — computed, so the switch-back needs no timer."""
    if not tr:
        return None
    if tr.get("status") == "running" and now().isoformat() >= tr["ends_at"]:
        return "ended"
    return tr.get("status")


def switches() -> dict:
    """Owner switches, both OFF by default: new uploads to Supabase (= 7-day trial running or kept on), Mirror."""
    if time.time() - _sw["at"] > 10:
        st = _sdb.supa1_state.find_one({"id": "switches"}, {"_id": 0}) or {}
        _sw.update(at=time.time(), v={"new_uploads": bool(st.get("new_uploads")), "mirror": bool(st.get("mirror"))})
    tr = trial_status(_sdb.supa1_state.find_one({"id": trial_id()}, {"_id": 0}))
    return {**_sw["v"], "new_uploads": (_sw["v"]["new_uploads"] and not TEST.get()) or tr in ("running", "kept_on")}


def _route(size, area=""):
    """STO3: new uploads go to Supabase only. Emergent only when Supabase is unreachable / refuses, the file is over the per-file limit,
    or the space guard tripped — the reason is recorded on the file and "Move to Supabase later" copies it once Supabase is back."""
    import sto3
    lim = file_limit()
    if not configured():
        return "Supabase is not configured"
    if lim and size > lim:
        return f"Over the Supabase plan's {lim // MB} MB per-file limit — kept on Emergent"
    if TEST_DOWN.get():
        return "Supabase unreachable: test"
    if not available():
        return _down["why"] or "Supabase unavailable"
    if area != "tscheck" and not TEST.get():
        return sto3.space_reason(size)
    return None


# ---------- STO3 fake store: tests and fixtures never write to Emergent or Supabase (blobs live in this DB, swept after the run) ----------
FAKE = "fake://"


FAKE_DIR = "/opt/vv_fake_store"  # STO3: on the big scratch disk, never the shared app/database disk


def _fake_file(path):
    return os.path.join(FAKE_DIR, hashlib.sha256(path.encode()).hexdigest())


def _fake_put(key, data, mime, store):
    path = f"{FAKE}{store}/{key}"
    os.makedirs(FAKE_DIR, exist_ok=True)
    with open(_fake_file(path), "wb") as fh:
        fh.write(data)
    with open(_fake_file(path) + ".mime", "w") as fh:
        fh.write(mime or "")
    return path


def fake_read(path):
    f = _fake_file(path)
    if not os.path.exists(f):
        raise RuntimeError("Test file not found")
    return open(f, "rb").read(), (open(f + ".mime").read() if os.path.exists(f + ".mime") else "") or "application/octet-stream"


def _dedupe(sha):
    """SHA-256 dedupe before every Supabase write: the same bytes already on this project are reused, not uploaded again."""
    return _sdb.store_files.find_one({"sha256": sha, "store": "supabase", "fake": {"$ne": True}, "deleted_at": None, "project_ref": project_ref(), "env": ENVF.get()},
                                     {"_id": 0, "path": 1, "key": 1, "id": 1})


def _put(key, size, sha, mime, area, write_sb, write_em, orig_path=None):
    _rec = globals()["_record"]

    def _record(*a):  # noqa: F811 — every row of this write remembers the caller's own path
        return _rec(*a, orig_path=orig_path)
    key = _scoped(key)  # tests never write outside tscheck/
    why = _route(size, area)
    if TEST.get():  # fake store: same routing and records, no real file anywhere
        store = "emergent" if why else "supabase"
        path = _fake_put(key, write_em(None, fake=True), mime, store)
        rec = {"store": store, "bucket": BUCKET if store == "supabase" else None, "path": path, "fake": True, **({"reason": why} if why else {})}
        return _record(area, key, rec, size, sha, mime)
    if not why:
        hit = sha and _dedupe(sha)
        if hit:
            return _record(area, hit["key"], {"store": "supabase", "bucket": BUCKET, "path": hit["path"], "project_ref": project_ref(), "dedupe_of": hit["id"]}, size, sha, mime)
        try:
            write_sb(key)
            return _record(area, key, {"store": "supabase", "bucket": BUCKET, "path": sb_path(key), "project_ref": project_ref()}, size, sha, mime)
        except (_Refused, requests.RequestException, RuntimeError) as e:
            why = str(e) if isinstance(e, _Refused) else _why(e)
            mark_down(why)
    from storage import APP_NAME
    return _record(area, key, {"store": "emergent", "bucket": None, "path": write_em(f"{APP_NAME}/{key}"), "reason": why, "move_later": True, "moved_at": None}, size, sha, mime)


def put_bytes(key: str, data: bytes, mime: str, area: str, orig_path: str | None = None) -> dict:
    """Blocking. STO3: Supabase only (no Emergent backup copy); Emergent only as the recorded fallback."""
    from storage import _emergent_put

    def em(path, fake=False):
        return data if fake else _emergent_put(path, data, mime)["path"]
    return _put(key, len(data), hashlib.sha256(data).hexdigest(), mime, area, lambda k: _put_small(k, data, mime), em, orig_path)


def put_file(key: str, fpath: str, mime: str, area: str, sha: str | None = None) -> dict:
    """Blocking, for large files on disk: resumable on Supabase above 6 MB; same rules as put_bytes."""
    import exp6
    size = os.path.getsize(fpath)

    def sb(k):
        if size <= CHUNK:
            with open(fpath, "rb") as fh:
                _put_small(k, fh.read(), mime)
        else:
            _tus(k, fpath, mime, size)

    def em(path, fake=False):
        if fake:
            with open(fpath, "rb") as fh:
                return fh.read(15 * MB)
        return exp6.put_file(fpath, path, mime)["path"]
    return _put(key, size, sha, mime, "tscheck" if area.startswith("mirror:") or area == "tscheck" else area, sb, em)


class NotStored(RuntimeError):
    """REL3: Supabase answered 'not found' and there is no Emergent copy — the file is gone (a 404), not an outage (a 502)."""


def read(path: str, fallback=True) -> tuple[bytes, str]:
    """Blocking read of an sb://bucket/key path (storage.get_object routes here); Emergent copy when Supabase can't answer."""
    from storage import get_object
    rec = _sdb.store_files.find_one({"path": path}, {"_id": 0, "emergent_path": 1, "project_ref": 1, "served_from_backup": 1}, sort=[("created_at", -1)]) if fallback else None
    bucket, key = path[len(SB):].split("/", 1)
    missing = False
    if configured() and not (rec or {}).get("served_from_backup") and (not rec or rec.get("project_ref") in (None, project_ref())):
        try:
            bust = "" if fallback else f"?v={uuid.uuid4().hex[:8]}"  # integrity checks must see the stored object, never a CDN copy
            r = _s.get(f"{_base()}/object/authenticated/{bucket}/{key}{bust}", headers=_h(), timeout=120)
            if r.status_code == 200:
                return r.content, r.headers.get("Content-Type", "application/octet-stream")
            missing = r.status_code in (400, 404) and ("not_found" in r.text or "not found" in r.text.lower())
            if not missing:  # a missing object is not an outage
                mark_down(_why(r))
        except requests.RequestException as e:
            mark_down(_why(e))
    if rec and rec.get("emergent_path"):
        return get_object(rec["emergent_path"])
    if missing:
        raise NotStored("This file is not in the store (and has no Emergent copy)")
    raise RuntimeError("Supabase read failed and no Emergent copy exists")


def asset_put(area: str):
    """media.make_asset hook: catalogue derivatives of VV module uploads land on Supabase."""
    from storage import APP_NAME
    return lambda path, data, mime: put_bytes(path.removeprefix(f"{APP_NAME}/"), data, mime, area)


# ---------- U4 Mirror a collection (Marine): copy once, verify, switch reads only when verified ----------
def _mirror(job_id: str, collection: str):
    import exp6
    q = {"status": "stored", **({"collection": {"$in": [None, "marine"]}} if collection == "marine" else {"collection": collection})}
    items, counts = [], {"mirrored": 0, "already": 0, "kept_on_emergent": 0, "failed": 0}
    for d in list(_sdb.exp_media.find(q, {"_id": 0})):
        row = {"file": d["file"], "bytes": d["bytes"]}
        try:
            if (d.get("sb_path") and d.get("sb_project") == project_ref()) or (store_of(d.get("path")) == "supabase" and not d.get("sb_path")):
                counts["already"] += 1
                row["result"] = "already on Supabase"
            elif (why := _route(d["bytes"], "tscheck")):
                counts["kept_on_emergent" if "limit" in why else "failed"] += 1
                row.update(result="kept on Emergent" if "limit" in why else "failed", reason=why)
                _sdb.exp_media.update_one({"file": d["file"], "sha256": d["sha256"], "status": "stored"}, {"$set": {"store": "emergent", "store_note": why}})
            else:
                key = f"exp/{collection}/{d['sha256']}/{d['file']}"
                same = _sdb.exp_media.find_one({"sha256": d["sha256"], "sb_path": {"$ne": None}, "sb_project": project_ref()}, {"_id": 0, "sb_path": 1})
                if same:
                    sp = same["sb_path"]
                else:
                    rec = put_file(key, exp6.cached(d), d["mime"], f"mirror:{collection}", d["sha256"])
                    if rec["store"] != "supabase":
                        raise RuntimeError(rec.get("reason") or "not stored on Supabase")
                    sp = rec["path"]
                data, _ = read(sp, fallback=False)  # verify the Supabase copy itself before any read switches (Q-1820)
                if len(data) != d["bytes"] or hashlib.sha256(data).hexdigest() != d["sha256"]:
                    raise RuntimeError("Supabase copy differs from its sha256 — reads stay on Emergent")
                upd = {"store": "supabase", "bucket": BUCKET, "sb_path": sp, "sb_project": project_ref(), "mirrored_at": now_iso()}
                _sdb.exp_media.update_one({"file": d["file"], "sha256": d["sha256"], "status": "stored"}, {"$set": upd, "$unset": {"store_note": ""}})
                _sdb.sync_versions.update_many({"sha256": d["sha256"]}, {"$set": {"sb_path": sp, "sb_project": project_ref()}})
                counts["mirrored"] += 1
                row["result"] = "mirrored"
        except Exception as e:  # noqa: BLE001 — one file failing never stops the rest; its reads stay on Emergent
            counts["failed"] += 1
            row.update(result="failed", reason=str(e)[:200])
        items.append(row)
        _sdb.supa1_jobs.update_one({"id": job_id}, {"$set": {"items": items, "counts": counts}})
    _sdb.supa1_jobs.update_one({"id": job_id}, {"$set": {"status": "done", "finished_at": now_iso(), "items": items, "counts": counts}})


@router.post("/mirror/{collection}", summary="Owner: Mirror a collection to Supabase (copy once by sha256, verify, switch reads; Emergent copy kept)")
async def post_mirror(collection: str, bg: BackgroundTasks, user=Depends(owner)):
    if not switches()["mirror"]:
        raise AppError(409, "Mirror is switched off (Owner decision: no existing assets are copied to Supabase for now)")
    if await db.supa1_jobs.find_one({"collection": collection, "status": "running"}, {"_id": 1}):
        raise AppError(409, "A mirror of this collection is already running")
    if not await db.exp_media.count_documents({"status": "stored", **({"collection": {"$in": [None, "marine"]}} if collection == "marine" else {"collection": collection})}):
        raise AppError(404, "No such collection in the asset library")
    h = await health()
    if not h.get("connected"):
        raise AppError(409, h.get("message") or "Supabase is not connected")
    job = {"id": uuid.uuid4().hex[:12], "collection": collection, "status": "running", "by": user["name"], "started_at": now_iso(), "items": [], "counts": {}}
    await db.supa1_jobs.insert_one(dict(job))
    from starlette.concurrency import run_in_threadpool
    bg.add_task(run_in_threadpool, _mirror, job["id"], collection)
    return job


@router.get("/mirror/{collection}", summary="Owner: the latest mirror job of a collection (progress and per-file results)")
async def get_mirror(collection: str, user=Depends(owner)):
    return await db.supa1_jobs.find_one({"collection": collection}, {"_id": 0}, sort=[("started_at", -1)]) or {}


async def usage_by_store() -> dict:
    out = {}
    async for g in db.store_files.aggregate([{"$match": {"key": {"$not": {"$regex": f"^{TEST_PREFIX}"}}}}, {"$group": {"_id": "$store", "files": {"$sum": 1}, "bytes": {"$sum": "$bytes"}, "fallbacks": {"$sum": {"$cond": [{"$ifNull": ["$reason", False]}, 1, 0]}}}}]):
        out[g["_id"]] = {"files": g["files"], "bytes": g["bytes"], "fallbacks": g["fallbacks"]}
    lib = {}
    async for g in db.exp_media.aggregate([{"$match": {"status": "stored"}}, {"$group": {"_id": {"$cond": [{"$ifNull": ["$sb_path", False]}, "supabase", {"$cond": [{"$eq": [{"$substrCP": ["$path", 0, 5]}, SB]}, "supabase", "emergent"]}]}, "files": {"$sum": 1}, "bytes": {"$sum": "$bytes"}}}]):
        lib[g["_id"]] = {"files": g["files"], "bytes": g["bytes"]}
    return {"new_writes": out, "asset_library": lib}


def sweep_tests() -> int:
    """Delete every object under tscheck/ (the only prefix this phase may ever delete). Returns how many were removed."""
    if not configured():
        return 0
    gone, stack = 0, [TEST_PREFIX.rstrip("/")]
    while stack:
        pre = stack.pop()
        r = _s.post(f"{_base()}/object/list/{BUCKET}", json={"prefix": pre, "limit": 1000, "offset": 0}, headers=_h(), timeout=60)
        if r.status_code != 200:
            return gone
        files = []
        for x in r.json():
            (files if x.get("id") else stack).append(f"{pre}/{x['name']}")
        files = [f for f in files if f.startswith(TEST_PREFIX)]
        if files:
            _s.delete(f"{_base()}/object/{BUCKET}", json={"prefixes": files}, headers=_h(), timeout=60)
            gone += len(files)
    return gone
