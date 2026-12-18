"""SUPA1 — Supabase Storage for assets (REQ-1820..1827). Pocket 1: connection check, private bucket create/verify, plan per-file limit.
The service-role key is read from env by name, used only in request headers here, never returned, logged or sent to a browser (REQ-1825)."""
import hashlib
import os
import time
import uuid

import httpx
from fastapi import APIRouter, Depends

from core import AppError, db, now_iso, owner_only

router = APIRouter(prefix="/api/storage/supabase", tags=["SUPA1 Supabase storage"])
owner = owner_only("Only the owner can manage asset storage")
BUCKET = "vv-assets"
TEST_PREFIX = "tscheck/"
MB = 1024 * 1024


def configured() -> bool:
    return bool(os.environ.get("SUPABASE_URL") and os.environ.get("SUPABASE_SERVICE_ROLE_KEY"))


def _base() -> str:
    return os.environ["SUPABASE_URL"].rstrip("/") + "/storage/v1"


def _h(extra=None) -> dict:
    k = os.environ["SUPABASE_SERVICE_ROLE_KEY"]
    return {"apikey": k, "Authorization": f"Bearer {k}", **(extra or {})}


def _client(timeout=20) -> httpx.AsyncClient:
    return httpx.AsyncClient(base_url=_base(), headers=_h(), timeout=timeout)


def _err(r: httpx.Response) -> str:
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
        raise AppError(502, f"Supabase bucket check failed: {_err(r)}")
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


async def health(verify=False) -> dict:
    if not configured():
        return {"configured": False, "connected": False, "message": "Supabase keys are not set"}
    st = await db.supa1_state.find_one({"id": "state"}, {"_id": 0}) or {}
    try:
        async with _client() as c:
            t = time.perf_counter()
            b = await ensure_bucket(c)
            ms = round((time.perf_counter() - t) * 1000)
            out = {"configured": True, "connected": True, "bucket": b, "latency_ms": ms}
            if verify or not st.get("file_limit_bytes"):
                st = {"id": "state", "file_limit_bytes": await probe_limit(c), "probed_at": now_iso()}
                out["round_trip"] = await round_trip(c)
                st["round_trip"] = out["round_trip"]
                await db.supa1_state.update_one({"id": "state"}, {"$set": st}, upsert=True)
            out["usage"] = await _usage(c)
    except (httpx.HTTPError, AppError) as e:
        return {"configured": True, "connected": False, "message": f"Supabase unreachable: {getattr(e, 'message', None) or type(e).__name__}", "file_limit_bytes": st.get("file_limit_bytes")}
    lim = st.get("file_limit_bytes")
    big = [{"collection": d["collection"], "file": d["file"], "bytes": d["bytes"]} async for d in db.exp_media.find({"status": {"$ne": "failed"}, "bytes": {"$gt": lim or 0}}, {"_id": 0, "collection": 1, "file": 1, "bytes": 1})] if lim else []
    return {**out, "file_limit_bytes": lim, "file_limit_mb": lim and round(lim / MB, 2), "probed_at": st.get("probed_at"), "round_trip": out.get("round_trip") or st.get("round_trip"), "too_large_stay_on_emergent": big}


@router.get("/health", summary="Owner: Supabase connection, private bucket vv-assets, plan per-file limit, usage (never returns the key)")
async def get_health(user=Depends(owner)):
    return await health()


@router.post("/verify", summary="Owner: create/verify the private bucket, re-probe the plan's per-file limit, tiny tscheck/ round trip")
async def post_verify(user=Depends(owner)):
    return await health(verify=True)
