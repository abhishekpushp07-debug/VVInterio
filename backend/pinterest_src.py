"""HJ5: Pinterest as a Home Jewels source through the official API only (Owner's agreement; no scraping). Reads the Owner's own boards named
"VV · …" or "Home Jewels …" via the Emergent Pinterest connector (token from access-token). Reads are cached in Mongo for 24 h; never polled."""
import os
import re
import time
from datetime import datetime, timedelta, timezone

import asyncio
import uuid

import httpx
from fastapi import APIRouter, Depends
from pydantic import BaseModel

import hj1
from core import AppError, db, now_iso

router = APIRouter(prefix="/api/hj5/pinterest", tags=["Home Jewels from Pinterest (HJ5)"])

API = "https://api.pinterest.com/v5"
CONNECTORS_BASE = (os.environ.get("INTEGRATION_PROXY_URL") or "").strip() or "https://integrations.emergentagent.com"
BOARD = re.compile(r"^\s*(VV\s*·|Home Jewels)", re.I)
DAY_CAP = 300  # our share of the ~1,000 calls/day trial limit shared across Emergent
_tokens = {}


class ConnectorError(Exception):
    def __init__(self, code, message=""):
        super().__init__(message or code)
        self.code = code


async def provider_token(cid, fresh=False):
    tok, exp = _tokens.get(cid, ("", 0.0))
    if tok and not fresh and time.time() < exp - 60:
        return tok
    async with httpx.AsyncClient(timeout=30) as c:
        r = await c.post(CONNECTORS_BASE.rstrip("/") + "/connectors/v2/access-token", headers={"Authorization": f"Bearer {os.environ['EMERGENT_LLM_KEY']}"}, json={"connection_id": cid})
    body = r.json() if r.content else {}
    if r.status_code != 200 or "access_token" not in body:
        raise ConnectorError(body.get("code") or f"http_{r.status_code}", body.get("message", ""))
    e = body.get("expires_at")
    _tokens[cid] = (body["access_token"], datetime.fromisoformat(e.replace("Z", "+00:00")).timestamp() if e else time.time() + 1800)
    return body["access_token"]


async def conf():
    return await db.settings.find_one({"id": "pinterest"}, {"_id": 0}) or {}


async def get(path, **params):
    """Read-only GET on api.pinterest.com (never a write). Counts every call toward the shared daily trial budget."""
    cid = (await conf()).get("connection_id")
    if not cid:
        raise ConnectorError("not_connected", "Pinterest isn't connected")
    day = now_iso()[:10]
    c = await db.settings.find_one_and_update({"id": "pinterest_calls"}, [{"$set": {"day": day, "n": {"$cond": [{"$eq": ["$day", day]}, {"$add": [{"$ifNull": ["$n", 0]}, 1]}, 1]}}}],
                                              upsert=True, return_document=True)
    if (c or {}).get("n", 0) > DAY_CAP:
        raise ConnectorError("rate_limited", f"daily read budget ({DAY_CAP}) used — try tomorrow")
    for fresh in (False, True):
        tok = await provider_token(cid, fresh)
        async with httpx.AsyncClient(timeout=30) as c:
            r = await c.get(f"{API}{path}", params=params, headers={"Authorization": f"Bearer {tok}"})
        if r.status_code == 401 and not fresh:
            continue
        if r.status_code == 429:
            raise ConnectorError("rate_limited", f"retry after {r.headers.get('x-ratelimit-reset')} s")
        if r.status_code == 401:
            raise ConnectorError("reconnect", "Pinterest asks to be connected again (its session ended) — reconnect Pinterest, then reload")
        if r.status_code >= 400:
            raise ConnectorError(f"pinterest_{r.status_code}", (r.json() if r.content else {}).get("message") or f"Pinterest answered {r.status_code}")
        return r.json()


_FAIL = {}  # key → (until, ConnectorError): a failed read is not retried for 10 minutes (no hammering the shared trial budget)


async def cached(key, fn, fresh=False):
    until, err = _FAIL.get(key, (0, None))
    if err and time.time() < until and not fresh:
        raise err
    row = await db.pinterest_cache.find_one({"id": key}, {"_id": 0})
    if row and not fresh and row["at"] > (datetime.now(timezone.utc) - timedelta(hours=24)).isoformat():
        return row["data"]
    try:
        data = await fn()
    except ConnectorError as e:
        _FAIL[key] = (time.time() + 600, e)
        raise
    _FAIL.pop(key, None)
    await db.pinterest_cache.replace_one({"id": key}, {"id": key, "data": data, "at": now_iso()}, upsert=True)
    return data


async def pages(path):
    out, bm = [], None
    while True:
        r = await get(path, page_size=100, **({"bookmark": bm} if bm else {}))
        out += r.get("items") or []
        bm = r.get("bookmark")
        if not bm:
            return out


def category_of(board_name):
    """'VV · Lamps' → lamps; else the free guess (hj4.guess) on the board name."""
    import hj4
    rest = BOARD.sub("", board_name).strip(" ·-").lower()
    for k, n, terms in hj1.CATS:
        if rest and (rest in n.lower() or any(rest == t.lower() for t in terms)):
            return k
    return hj4.guess(rest)[0]


def row_of(p, cat):
    imgs = (p.get("media") or {}).get("images") or {}
    im = imgs.get("1200x") or max(imgs.values(), key=lambda x: x.get("width", 0), default={})
    link = f"https://www.pinterest.com/pin/{p['id']}/"
    return {"source": "pinterest", "source_id": p["id"], "title": p.get("title") or p.get("alt_text") or "", "tags": [], "store_url": im.get("url"),
            "width": im.get("width"), "height": im.get("height"), "landing_url": link, "hj_category": cat,
            "credit": {"name": "Pinterest", "url": link, "text": f"Pinterest · {link}"}, "licence": {"code": "pinterest_agreement", "label": "Pinterest agreement", "url": link}}


async def boards(fresh=False):
    """The Owner's 'VV · …' / 'Home Jewels …' boards, with the mapped category (Owner's override, else from the name)."""
    m = (await conf()).get("map") or {}
    return [{"id": b["id"], "name": b["name"], "pin_count": b.get("pin_count", 0), "category": m.get(b["id"]) or category_of(b["name"]), "mapped": b["id"] in m}
            for b in await cached("boards", lambda: pages("/boards"), fresh) if BOARD.match(b.get("name") or "")]


async def pins(b, fresh=False):
    return [p for p in await cached(f"pins:{b['id']}", lambda: pages(f"/boards/{b['id']}/pins"), fresh) if (p.get("media") or {}).get("images")]


def _err(e):
    raise AppError(409 if e.code != "rate_limited" else 429, str(e), e.code)


@router.get("", summary="HJ5 (Owner): the 'From Pinterest' card — VV boards (cached), category mapping, last run, the 'Show Pinterest jewels' switch")
async def card(user=Depends(hj1.owner)):
    c = await conf()
    out = {"connected": bool(c.get("connection_id")), "show": c.get("show", True), "last": c.get("last"), "boards": [], "cats": [{"key": k, "name": n} for k, n, _ in hj1.CATS]}
    if out["connected"]:
        try:
            out["boards"] = await boards()
        except ConnectorError as e:
            out["error"] = str(e)
    return out


class MapIn(BaseModel):
    board_id: str
    category: str


@router.put("/map", summary="HJ5 (Owner): map a board to a Home Jewels category")
async def put_map(b: MapIn, user=Depends(hj1.owner)):
    if b.category not in {k for k, _, _ in hj1.CATS}:
        raise AppError(400, "Pick a Home Jewels category", "bad_category")
    await db.settings.update_one({"id": "pinterest"}, {"$set": {f"map.{b.board_id}": b.category, "updated_by": user["name"], "updated_at": now_iso()}}, upsert=True)
    return {"ok": True}


class ShowIn(BaseModel):
    show: bool


@router.put("/show", summary="HJ5 (Owner): 'Show Pinterest jewels' — off hides every Pinterest jewel from meetings at once; nothing is deleted")
async def put_show(b: ShowIn, user=Depends(hj1.owner)):
    import hj3
    await db.settings.update_one({"id": "pinterest"}, {"$set": {"show": b.show, "updated_by": user["name"], "updated_at": now_iso()}}, upsert=True)
    hj3._CACHE["at"] = 0
    return {"show": b.show}


async def _sorted(fresh):
    """Every pin on the VV boards → new / duplicate / too small (from Pinterest's own sizes; no downloads)."""
    import hj5
    _, _, seen = await hj5.known()
    rep = {"new": 0, "duplicate": 0, "small": 0, "boards": []}
    todo = []
    for b in await boards(fresh):
        r = {"id": b["id"], "name": b["name"], "category": b["category"], "new": 0, "duplicate": 0, "small": 0}
        for p in await pins(b, fresh):
            row = row_of(p, b["category"])
            k = "duplicate" if f"pinterest:{p['id']}" in seen else "small" if min(row["width"] or 0, row["height"] or 0) < 736 else "new"
            r[k] += 1
            rep[k] += 1
            if k == "new":
                todo.append(row)
        rep["boards"].append(r)
    return rep, todo


@router.post("/check", summary="HJ5 (Owner): Check boards — dry run (new pins, duplicates, too small). Read-only, no AI, no writes")
async def check(user=Depends(hj1.owner)):
    try:
        rep, _ = await _sorted(True)
    except ConnectorError as e:
        _err(e)
    return rep


async def bring_run(run_id, todo):
    import hj5
    sha, ph, _ = await hj5.known()
    n = {"ready": 0, "rejected": 0, "fetch": 0}
    stop = None
    for row in todo:
        stop = await hj5.stop_reason()
        if stop:
            break
        name = next(nm for k, nm, _ in hj1.CATS if k == row["hj_category"])
        r = await hj5.take(row, row["hj_category"], name, run_id, sha, ph)
        if r not in n:
            stop = r
            break
        n[r] += 1
        await db.hj_runs.update_one({"id": run_id}, {"$set": n})
    await db.hj_runs.update_one({"id": run_id}, {"$set": {**n, "state": "stopped" if stop else "done", "stopped": stop, "at_end": now_iso(), "spent_inr": await hj5.spent5()}})
    await db.settings.update_one({"id": "pinterest"}, {"$set": {"last": {"ref": run_id, "at": now_iso(), **n, "stopped": stop}}})


@router.post("/bring", summary="HJ5 (Owner): Bring into review — new pins through the free gates and the premium AI check (HJ5 cap) into the review sheets. Nothing is approved")
async def bring(user=Depends(hj1.owner)):
    try:
        rep, todo = await _sorted(False)
    except ConnectorError as e:
        _err(e)
    run_id = "pin-" + uuid.uuid4().hex[:8]
    await db.hj_runs.insert_one({"id": run_id, "kind": "hj5_pinterest", "state": "running", "queued": len(todo), "by": user["name"], "at": now_iso()})
    await db.settings.update_one({"id": "pinterest"}, {"$set": {"last": {"ref": run_id, "at": now_iso(), "queued": len(todo), "state": "running"}}}, upsert=True)
    asyncio.create_task(bring_run(run_id, todo))
    return {"ref": run_id, "queued": len(todo), "duplicate": rep["duplicate"], "small": rep["small"]}


@router.get("/runs/{run_id}", summary="HJ5 (Owner): one Pinterest run")
async def run(run_id: str, user=Depends(hj1.owner)):
    r = await db.hj_runs.find_one({"id": run_id}, {"_id": 0})
    if not r:
        raise AppError(404, "No such run", "not_found")
    return r
