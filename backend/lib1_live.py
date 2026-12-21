"""LIB1-LIVE: the live reader. New boards / images → free metadata at once → queue → (transfer from the preview bundle, else) paid AI under the
Owner switch lib1_live, ₹200 per calendar month IST (warning ₹160). Past the cap items stay queued (next month or the Owner's "Read now"); never dropped.
No CLIP in production: crop category + material are verified by a cheap AI call inside the cap. Tests never reach the AI (refused in TEST)."""
import asyncio
import io
import logging
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from starlette.concurrency import run_in_threadpool
from PIL import Image

import taxonomy as tx
from core import AppError, db, now_iso, owner_only

router = APIRouter(prefix="/api/lib1/live", tags=["LIB1-LIVE"])
owner = owner_only("Only the owner can run the LIB1 live reader")
log = logging.getLogger("vv.lib1_live")
IST = timezone(timedelta(hours=5, minutes=30))
CAP, WARN = 200.0, 160.0
KINDS = ["lib1_live_tag", "lib1_live_board", "lib1_live_verify"]
VERIFY = """Look at this cropped product picture. Answer JSON only: {{"is": true|false, "conf": 0.0-1.0, "material_ok": true|false|null}}
Question: is this a {cat}?{mat}"""


def month_start(now=None):
    n = (now or datetime.now(timezone.utc)).astimezone(IST)
    return datetime(n.year, n.month, 1, tzinfo=IST).astimezone(timezone.utc).isoformat()


async def month_spent():
    r = await db.ai_calls.aggregate([{"$match": {"kind": {"$in": KINDS}, "at": {"$gte": month_start()}}},
                                     {"$group": {"_id": None, "inr": {"$sum": "$cost_inr"}, "n": {"$sum": 1}}}]).to_list(1)
    return (round(r[0]["inr"], 2), r[0]["n"]) if r else (0.0, 0)


async def cap_msg():
    return "LIB1 live monthly cap reached (₹200) — items stay queued" if (await month_spent())[0] >= CAP - 0.05 else None


def in_test():
    """Test requests / fake-store processes never reach the reader — unless the AI itself is a test double (lib1_ai.call.mocked)."""
    import lib1_ai
    import supa1
    return bool(supa1.TEST.get()) and not getattr(lib1_ai.call, "mocked", False)


async def enqueue(kind, key, **kw):
    r = await db.lib1_live_queue.update_one({"key": key}, {"$setOnInsert": {"id": uuid.uuid4().hex[:12], "key": key, "kind": kind, "status": "queued", "at": now_iso(), **kw}}, upsert=True)
    return bool(r.upserted_id)


async def baseline():
    """Deploy safety: the first ingest in an environment records a baseline; pictures that existed before it are never queued for paid reading
    (their reads come with the preview bundle) — only pictures added after it are."""
    b = await db.settings.find_one({"id": "lib1_live_baseline"}, {"_id": 0})
    if not b:
        b = {"id": "lib1_live_baseline", "at": now_iso()}
        await db.settings.update_one({"id": "lib1_live_baseline"}, {"$setOnInsert": b}, upsert=True)
        b = await db.settings.find_one({"id": "lib1_live_baseline"}, {"_id": 0})
    return b["at"]


async def after(base, asset_ids):
    return bool(asset_ids) and bool(await db.assets.find_one({"id": {"$in": list(asset_ids)}, "created_at": {"$gt": base}}, {"_id": 1}))


async def ingest():
    """Free, at once: pass-1 metadata (+ palette) for every new picture; new board pictures and new library images join the queue."""
    import lib1
    import lib1_ai
    known = set(await db.lib1_inventory.distinct("id"))
    new = {a["sha256"] async for a in db.assets.find({"sha256": {"$nin": [None, ""]}, "meta.kind": {"$not": {"$regex": "^lib1_board_crop"}}}, {"_id": 0, "sha256": 1})} - known
    if new:
        await lib1.build(only=new)
        await palettes(new)
    n = 0
    base = await baseline()
    boards = await lib1_ai.board_sources()
    bas = {s["asset_id"] for s in boards}
    async for r in db.lib1_inventory.find({"id": {"$in": list(new)}, "owned": True, "ai": {"$exists": False}}, {"_id": 0, "id": 1, "assets": 1}):
        if not bas & set(r.get("assets") or []) and await after(base, r.get("assets") or []):  # a board picture is read once, as a board
            n += await enqueue("image", f"image:{r['id']}", inv_id=r["id"])
    done = {r["asset_id"] async for r in db.lib1_board_results.find({}, {"_id": 0, "asset_id": 1})}
    for s in boards:
        if s["asset_id"] not in done and await after(base, [s["asset_id"]]):
            n += await enqueue("board", f"board:{s['asset_id']}", board=s["board"], asset_id=s["asset_id"], source=s["source"])
    return {"new_pictures": len(new), "queued": n}


async def palettes(shas):
    from pictures_quality import palette
    from storage import get_object
    async for r in db.lib1_inventory.find({"id": {"$in": list(shas)}, "path": {"$nin": [None, ""]}}, {"_id": 0, "id": 1, "path": 1}):
        try:
            p = palette(Image.open(io.BytesIO(get_object(r["path"])[0])).convert("RGB"))
        except Exception:  # noqa: BLE001
            continue
        await db.lib1_inventory.update_one({"id": r["id"]}, {"$set": {"clip.palette": p, "palette": p}})


async def process(q, force=False):
    """One queue item. force = the Owner's "Read now" (past the cap / with the switch off). Returns its new status."""
    import lib1_ai
    import lib1_bundle
    import paid_ai
    if in_test():
        raise AppError(409, "The LIB1 live reader never runs in a test request")
    if await lib1_bundle.transfer(q):
        return await _mark(q, "transferred")
    if not force:
        if not await paid_ai.is_on("lib1_live"):
            return await _mark(q, "queued", why="switch off")
        if await cap_msg():
            return await _mark(q, "queued", why="monthly cap — next month or Read now")
    ck = {"switch": None if force else "lib1_live", "cap_fn": None if force else cap_msg}
    try:
        if q["kind"] == "image":
            await read_image(q, lib1_ai, ck)
        else:
            await read_board(q, lib1_ai, ck)
    except lib1_ai.Stop as e:
        return await _mark(q, "queued", why=str(e)[:160])
    return await _mark(q, "done")


async def _mark(q, status, why=None):
    await db.lib1_live_queue.update_one({"id": q["id"]}, {"$set": {"status": status, "why": why, "updated_at": now_iso()}, "$inc": {"tries": 1}})
    return status


async def read_image(q, lib1_ai, ck):
    import lib1
    import woa_lib1
    r = await db.lib1_inventory.find_one({"id": q["inv_id"]}, {"_id": 0})
    ai = await lib1_ai.read_photo(r, kind="lib1_live_tag", **ck) if r else None
    if ai:
        r["ai"] = ai
        cur = lib1.current(r)
        await db.lib1_inventory.update_one({"id": r["id"]}, {"$set": {"ai": ai, **cur, "filed": lib1.filed(cur)}})
        await woa_lib1.upsert([r["id"]])


async def read_board(q, lib1_ai, ck):
    """AI boxes → the same free gates as preview (size / shape, colour words, board-list sanity, taxonomy rooms) → AI verify per crop →
    WebP crops through the adapter → inventory + WoA (incremental)."""
    import lib1_gates_free as G
    import woa_lib1
    s = {"board": q["board"], "asset_id": q["asset_id"], "source": q.get("source")}
    doc = await lib1_ai.read_board(s, kind="lib1_live_board", **ck)
    if not doc:
        return
    data = await lib1_ai.asset_bytes(q["asset_id"])
    im = Image.open(io.BytesIO(data)).convert("RGB")
    names = doc["board_items"]
    items, seen = [], []
    for p in doc["products"]:
        x0, y0, x1, y1 = p["box"]
        w, h = x1 - x0, y1 - y0
        if min(w, h) < 96 or max(w, h) > 3 * max(1, min(w, h)) or w * h < 0.002 * im.width * im.height or not p.get("category"):
            continue
        crop = im.crop((x0, y0, x1, y1))
        if not G.colour_ok(p["name"], crop):
            continue
        if not await verify(lib1_ai, crop, p, ck):
            continue
        row = {"category": p["category"], "rooms": p.get("rooms") or tx.rooms(p["category"])[:3], "box": p["box"], "low_res": min(w, h) < 200, "conf": p.get("conf")}
        (items if p["name"] in names else seen).append({**row, "item": p["name"]} if p["name"] in names else row)
    flag = "item list doesn't match picture" if names and len({i["item"] for i in items}) < 0.3 * len(names) else None
    if flag:
        seen, items = seen + [{k: v for k, v in i.items() if k != "item"} for i in items], []
    await db.lib1_board_results.update_one({"asset_id": q["asset_id"]}, {"$set": {"asset_id": q["asset_id"], "board": q["board"], "source": q.get("source"), "flag": flag,
                                                                                 "items": items, "seen_products": seen, "listed": len(names), "live": True, "at": now_iso()}}, upsert=True)
    ids = [await store_crop(im, q, x, "item" if x.get("item") else "seen") for x in items + seen]
    await woa_lib1.upsert([i for i in ids if i])


async def verify(lib1_ai, crop, p, ck):
    mats = sorted(tx.materials_in(p["name"]))
    b = io.BytesIO()
    crop.save(b, "JPEG", quality=85)
    got, _ = await lib1_ai.call("lib1_live_verify", VERIFY.format(cat=tx.label(p["category"]), mat=f" Is it {mats[0]}?" if mats else ""), b.getvalue(), side=384, max_tokens=60, **ck)
    return bool(got.get("is")) and float(got.get("conf") or 0) >= 0.6 and (not mats or got.get("material_ok") is not False)


async def store_crop(im, q, x, kind):
    """WebP ≤1200 px straight through the adapter (no local folder); one inventory row (same shape as preview's board crops)."""
    import gal1
    import lib1
    from pictures_quality import phash
    crop = im.crop(tuple(x["box"]))
    key = f"{q['asset_id']}:{x['box']}"
    if await db.lib1_crops2.find_one({"keys": key}):
        return None
    b = await db.boards.find_one({"code": q["board"]}, {"_id": 0, "name": 1, "title": 1}) or {}
    bname = b.get("title") or b.get("name") or q["board"]
    buf = io.BytesIO()
    crop.thumbnail((1200, 1200))
    crop.save(buf, "WEBP", quality=86, method=4)
    st = await gal1.store_image(buf.getvalue(), {"kind": "lib1_board_crop_v2", "board": q["board"], "box": x["box"]}, derived=1200)
    a = await db.assets.find_one({"id": st["asset_id"]}, {"_id": 0, "sha256": 1, "variants": 1})
    src = {"board": q["board"], "board_name": bname, "board_asset": q["asset_id"], "box": x["box"], "item": x.get("item"), "kind": kind}
    await db.lib1_crops2.insert_one({"id": uuid.uuid4().hex[:12], "asset_id": st["asset_id"], "phash": phash(crop), "category": x["category"], "rooms": x["rooms"],
                                     "low_res": x["low_res"], "conf": x.get("conf"), "sources": [src], "keys": [key], "credit": f"From the {bname} vibe", "live": True, "at": now_iso()})
    meta = {"kind": "product", "category": x["category"], "conf": 0.9, "method": "board crop", "title": x.get("item") or tx.label(x["category"]),
            "rooms": x["rooms"], "tags": [bname], "material": [], "credit": f"From the {bname} vibe"}
    cur = lib1.current({"meta": meta})
    av = a.get("variants") or {}
    await db.lib1_inventory.update_one({"id": a["sha256"]}, {"$set": {
        "assets": [st["asset_id"]], "n_assets": 1, "sources": ["Board crop v2"], "refs": [{"source": "Board crop v2", "ref": q["board"]}], "w": crop.width, "h": crop.height,
        "path": (av.get("card") or av.get("large") or {}).get("path"), "owned": True, "meta": meta, "meta_at": now_iso(), "low_res": x["low_res"],
        "board_vibe": {"board": q["board"], "name": bname, "item": x.get("item")}, **cur, "filed": lib1.filed(cur)},
        "$setOnInsert": {"id": a["sha256"], "created_at": now_iso()}}, upsert=True)
    return a["sha256"]


async def run_queue(limit=5):
    out = []
    async for q in db.lib1_live_queue.find({"status": "queued"}, {"_id": 0}).sort("at", 1).limit(limit):
        out.append(await process(q))
        if out[-1] == "queued":
            break  # switch off / cap: the rest wait too
    return out


async def worker():
    """Startup loop (live only): ingest every minute, then read a few queue items when the switch is on. Never in preview tests."""
    import supa1
    while True:
        await asyncio.sleep(60)
        if supa1.HOME_ENV != "live" or await db.settings.find_one({"id": "jobs_pause", "lib1": True}, {"_id": 1}):  # deploy pause: settings.jobs_pause
            continue
        try:
            await ingest()
            await run_queue()
        except Exception:  # noqa: BLE001
            log.exception("LIB1 live worker")


async def status():
    import paid_ai
    inr, n = await month_spent()
    by = {x["_id"]: x["n"] async for x in db.lib1_live_queue.aggregate([{"$group": {"_id": "$status", "n": {"$sum": 1}}}])}
    return {"on": await paid_ai.is_on("lib1_live"), "month_inr": inr, "calls": n, "cap_inr": CAP, "warn_inr": WARN, "warning": inr >= WARN, "capped": inr >= CAP - 0.05,
            "queue": by, "waiting_for_6": await __import__("woa_lib1").waiting(),
            "line": f"This month ₹{inr:.2f} of ₹{CAP:.0f} · {by.get('queued', 0)} queued"}


@router.get("/status", summary="LIB1-LIVE: switch, this month's spend (₹200 cap, warning ₹160) and the queue")
async def get_status(user=Depends(owner)):
    return await status()


@router.post("/ingest", summary="LIB1-LIVE: free metadata now for new pictures; queue new boards / images (no AI)")
async def post_ingest(user=Depends(owner)):
    return await ingest()


@router.post("/read-now/{qid}", summary="LIB1-LIVE: the Owner reads one queued item now (past the cap or with the switch off)")
async def read_now(qid: str, user=Depends(owner)):
    q = await db.lib1_live_queue.find_one({"id": qid}, {"_id": 0})
    if not q:
        raise AppError(404, "Queue item not found")
    return {"status": await process(q, force=True), **await status()}


class BundleIn(__import__("pydantic").BaseModel):
    bundle: dict
    dry_run: bool = True


@router.post("/bundle/export", summary="LIB1 bundle (REL3): export what this environment has read — tags, decisions, board results, crops by sb:// reference")
async def bundle_export(user=Depends(owner)):
    import lib1_bundle
    return await lib1_bundle.export()


@router.post("/bundle/import", summary="LIB1 bundle (REL3): dry run first (default); apply stages it and copies decisions reversibly")
async def bundle_import(b: BundleIn, user=Depends(owner)):
    import lib1_bundle
    return await lib1_bundle.import_(b.bundle, dry_run=b.dry_run)


POINTER = "preview/bundles/lib1-latest.json"


@router.post("/bundle/publish", summary="LIB1 bundle (deploy): export this environment's reads to Supabase preview/bundles/lib1-<date>.json.gz + a 'latest' pointer live can read")
async def bundle_publish(user=Depends(owner)):
    import gzip
    import json as _j
    import lib1_bundle
    import supa1
    from starlette.concurrency import run_in_threadpool
    b = await lib1_bundle.export()
    try:  # VB1 look-alikes travel too (verified library look-alikes for board item pictures)
        b["lookalikes"] = [r async for r in db.vb1_lookalikes.find({}, {"_id": 0})]
    except Exception:  # noqa: BLE001
        b["lookalikes"] = []
    data = gzip.compress(_j.dumps(b, default=str).encode())
    day = now_iso()[:10]
    rec = await run_in_threadpool(supa1.put_bytes, f"preview/bundles/lib1-{day}.json.gz", data, "application/gzip", "lib1_bundle")
    counts = {"inventory": len(b["inventory"]), "boards": len(b["boards"]), "crops": len(b["crops"]), "lookalikes": len(b["lookalikes"])}
    ptr = {"path": rec.get("path"), "made_at": b["made_at"], "counts": counts, "bytes": len(data)}
    await run_in_threadpool(supa1.put_bytes, POINTER, _j.dumps(ptr).encode(), "application/json", "lib1_bundle")
    return ptr


class StoreImportIn(__import__("pydantic").BaseModel):
    dry_run: bool = True
    confirm: str = ""


async def _stored_bundle():
    import gzip
    import json as _j
    import supa1
    from starlette.concurrency import run_in_threadpool
    from storage import get_object
    try:
        ptr = _j.loads((await run_in_threadpool(supa1.read, supa1.sb_path(POINTER), False))[0])
        return ptr, _j.loads(gzip.decompress((await run_in_threadpool(get_object, ptr["path"]))[0]))
    except Exception as e:  # noqa: BLE001
        raise AppError(404, "No library bundle from preview yet — publish one in preview first") from e


@router.post("/bundle/import-from-preview", summary="LIB1 bundle (deploy, Owner): import the latest preview bundle — dry run with counts, then typed IMPORT applies; Undo by batch")
async def bundle_import_from_preview(b: StoreImportIn, user=Depends(owner)):
    import lib1_bundle
    ptr, bundle = await _stored_bundle()
    if not b.dry_run and b.confirm != "IMPORT":
        raise AppError(400, "Type IMPORT to apply", fields=["confirm"])
    r = await lib1_bundle.import_(bundle, dry_run=b.dry_run)
    if not b.dry_run:
        n = 0
        for x in bundle.get("lookalikes") or []:
            n += (await db.vb1_lookalikes.update_one({"key": x["key"]}, {"$setOnInsert": {**x, "_batch": r["batch"]}}, upsert=True)).upserted_id is not None
        await db.settings.update_one({"id": "lib1_bundle_imported"}, {"$set": {"at": now_iso(), "batch": r["batch"], "from": ptr.get("made_at"), "by": user["name"]}}, upsert=True)
        r["lookalikes_added"] = n
    return {**r, "bundle": {k: ptr.get(k) for k in ("made_at", "counts", "bytes")}, "lookalikes": len(bundle.get("lookalikes") or [])}


@router.post("/bundle/undo/{batch}", summary="LIB1 bundle (REL3): undo one import exactly")
async def bundle_undo(batch: str, user=Depends(owner)):
    import lib1_bundle
    r = await lib1_bundle.undo(batch)
    await db.vb1_lookalikes.delete_many({"_batch": batch})
    await db.settings.delete_one({"id": "lib1_bundle_imported", "batch": batch})
    return r


@router.get("/queue", summary="LIB1-LIVE: queued items (oldest first) with why they wait")
async def get_queue(user=Depends(owner)):
    return {"items": [q async for q in db.lib1_live_queue.find({"status": "queued"}, {"_id": 0}).sort("at", 1).limit(20)]}


# ---------- LIVE1 P7/P8: the import as a staged background job (progress, resume, single run) ----------
class JobIn(__import__("pydantic").BaseModel):
    confirm: str = ""
    fail_at: str | None = None  # test hooks (local test requests only): stop in a stage / pause per chunk
    slow: float = 0
    throwaway: bool = False  # test hook: run the job on the throwaway DB below (browser checks via a local proxy)


_TW = None


def _target(throwaway):
    """Local test requests may run the job on a throwaway DB; everything else uses the app DB."""
    global _TW
    if not (throwaway and _hook(True)):
        return db
    if _TW is None:
        from motor.motor_asyncio import AsyncIOMotorClient
        _TW = AsyncIOMotorClient(__import__("os").environ["MONGO_URL"])["vvtest_live1_ui"]
    return _TW


def _hook(v):
    import twg
    import supa1
    return v if (twg.ON.get() or supa1.TEST.get()) else None


@router.post("/bundle/import-job", summary="LIVE1 (Owner): start Import library from preview as a background job — typed IMPORT; refused while one runs")
async def import_job(b: JobIn, user=Depends(owner)):
    import lib1_import
    if b.confirm != "IMPORT":
        raise AppError(400, "Type IMPORT to apply", fields=["confirm"])
    if _hook(True):  # a local test request imports the LIVE1 fixture bundle, never the real preview bundle
        bundle = await _test_bundle()
        if not bundle:
            raise AppError(404, "No LIVE1 fixture bundle — run uitest_live1_fixture.py")
        j = await lib1_import.start("import", user["name"], db=_target(b.throwaway), fail_at=b.fail_at, bundle=bundle, slow=b.slow)
    else:
        await _stored_bundle()  # a clear 404 before anything starts
        j = await lib1_import.start("import", user["name"])
    return lib1_import.progress(j)


async def _test_bundle():
    """Local test requests import a tiny built-in bundle (no Supabase, no real rows touched beyond the LIVE1 fixture ids)."""
    import json as _j
    p = "/app/memory/product/live1/fixture_bundle.json"
    return _j.load(open(p)) if __import__("os").path.exists(p) else None


@router.get("/bundle/import-job", summary="LIVE1 (Owner): the latest import / undo job with % / stage / counts / elapsed / estimate (poll ≤ 5 s)")
async def import_job_status(throwaway: bool = False, user=Depends(owner)):
    import lib1_import
    t = _target(throwaway)
    j = await t.lib1_import_jobs.find_one({}, {"_id": 0, "bundle": 0}, sort=[("started_at", -1)])
    last_import = await t.lib1_import_jobs.find_one({"kind": "import", "state": "done", "undone": {"$ne": True}}, {"_id": 0, "id": 1}, sort=[("started_at", -1)])
    return {"job": lib1_import.progress(j) if j else None, "undo_batch": (last_import or {}).get("id")}


@router.post("/bundle/import-job/{jid}/resume", summary="LIVE1 (Owner): retry a stopped import / undo from the stage it stopped at")
async def import_job_resume(jid: str, throwaway: bool = False, user=Depends(owner)):
    import lib1_import
    await lib1_import.resume(jid, user["name"], db=_target(throwaway))
    return {"ok": True}


@router.post("/bundle/undo-job/{batch}", summary="LIVE1 (Owner): undo an import as a background job with its own progress")
async def undo_job(batch: str, user=Depends(owner)):
    import lib1_import
    if not await db.lib1_import_jobs.find_one({"id": batch, "kind": "import", "state": "done", "undone": {"$ne": True}}, {"_id": 1}):
        raise AppError(404, "No finished import with that batch to undo")
    j = await lib1_import.start("undo", user["name"], batch=batch)
    return lib1_import.progress(j)


# ---------- evening release: Home Jewels part of "Import library from preview" ----------
HJ_POINTER = "preview/bundles/hj-latest.json"


@router.post("/hj/publish", summary="Preview (Owner): publish the APPROVED Home Jewels by sb:// reference to preview/bundles/hj-<date>.json.gz + latest pointer")
async def hj_publish(user=Depends(owner)):
    import gzip as _gz
    import json as _j
    import hj2_bundle
    import supa1
    b = await hj2_bundle.export_ref(db)
    b["made_at"] = now_iso()
    data = _gz.compress(_j.dumps(b, default=str).encode())
    day = b["made_at"][:10]
    put = await run_in_threadpool(supa1.put_bytes, f"preview/bundles/hj-{day}.json.gz", data, "application/gzip", "bundles")
    ptr = {"path": put["path"], "made_at": b["made_at"], "jewels": len(b["items"]), "bytes": len(data)}
    await run_in_threadpool(supa1.put_bytes, HJ_POINTER, _j.dumps(ptr).encode(), "application/json", "bundles")
    return ptr


async def _hj_stored():
    import gzip as _gz
    import json as _j
    import supa1
    from storage import get_object
    try:
        ptr = _j.loads((await run_in_threadpool(supa1.read, supa1.sb_path(HJ_POINTER), False))[0])
        return ptr, _j.loads(_gz.decompress((await run_in_threadpool(get_object, ptr["path"]))[0]))
    except Exception:  # noqa: BLE001
        raise AppError(404, "No Home Jewels bundle published from preview yet")


class HjIn(__import__("pydantic").BaseModel):
    dry_run: bool = True
    confirm: str = ""


@router.post("/hj/import-from-preview", summary="Live (Owner): Home Jewels from preview — dry run → typed IMPORT → apply; insert-only, never overwrites a live jewel")
async def hj_import(b: HjIn, user=Depends(owner)):
    import hj2_bundle
    if not b.dry_run and b.confirm != "IMPORT":
        raise AppError(400, "Type IMPORT to apply", fields=["confirm"])
    ptr, m = await _hj_stored()
    r = await hj2_bundle.import_ref(db, m, dry_run=b.dry_run)
    if not b.dry_run:
        await db.hj_bundle_imports.update_one({"id": r["batch"]}, {"$set": {"by": user["name"], "bundle_made_at": ptr.get("made_at")}})
    return {**r, "bundle": {"made_at": ptr.get("made_at"), "jewels": ptr.get("jewels")}}


@router.post("/hj/undo/{batch}", summary="Live (Owner): undo one Home Jewels import exactly")
async def hj_undo(batch: str, user=Depends(owner)):
    import hj2_bundle
    return await hj2_bundle.revert_ref(db, batch)


# ---------- VBL1: Vibe boards part of "Import library from preview" ----------
VIBE_POINTER = "preview/bundles/vibe-latest.json"


@router.post("/vibe/publish", summary="Preview (Owner): publish Home Vibe + Design boards, posters, pictures (by reference) to preview/bundles/vibe-<date>.json.gz + latest pointer")
async def vibe_publish(user=Depends(owner)):
    import gzip as _gz
    import json as _j
    import supa1
    import vibe_bundle
    b = await vibe_bundle.export_ref(db)
    b["made_at"] = now_iso()
    data = _gz.compress(_j.dumps(b, default=str).encode())
    put = await run_in_threadpool(supa1.put_bytes, f"preview/bundles/vibe-{b['made_at'][:10]}.json.gz", data, "application/gzip", "bundles")
    ptr = {"path": put["path"], "made_at": b["made_at"], **b["counts"], "bytes": len(data)}
    await run_in_threadpool(supa1.put_bytes, VIBE_POINTER, _j.dumps(ptr).encode(), "application/json", "bundles")  # a fresh pointer every publish
    return ptr


async def _vibe_stored():
    import gzip as _gz
    import json as _j
    import supa1
    from storage import get_object
    try:
        ptr = _j.loads((await run_in_threadpool(supa1.read, supa1.sb_path(VIBE_POINTER), False))[0])  # never a cached pointer
        m = _j.loads(_gz.decompress((await run_in_threadpool(get_object, ptr["path"]))[0]))
        assert m.get("kind") == "vibe"
        return ptr, m
    except Exception:  # noqa: BLE001
        log.exception("vibe bundle read")
        raise AppError(502, "Couldn't read the vibe boards bundle", code="vibe_bundle_unreadable")


async def _vibe_reachable(m, n=12):
    """A sample of the bundle's pictures must load here (same stored keys) — else nothing is imported."""
    import random
    import vb2
    sample = random.Random(7).sample(m["assets"], min(n, len(m["assets"])))
    bad = [a["id"] for a in sample if (await run_in_threadpool(vb2._check, a))[1] in ("not_loading", "no_picture")]
    if bad:
        log.warning("vibe bundle pictures not reachable: %s", bad)
        raise AppError(502, f"Couldn't reach {len(bad)} of {len(sample)} sample pictures — nothing was imported", code="vibe_pictures_unreachable")


async def vibe_gate_after(batch_id, covers):
    """REQ-2525: after an import, the Vibe Board quality gate checks the new boards' pictures (free), then the board list rebuilds."""
    import vb1
    import vb2
    try:
        r = await vb2.gate_refresh(ids=covers, max_age_h=0)
        await vb1.merged(force=True)
        await db.vibe_bundle_imports.update_one({"id": batch_id}, {"$set": {"gate": {**r, "at": now_iso()}}})
    except Exception:  # noqa: BLE001
        log.exception("vibe gate after import")
        await db.vibe_bundle_imports.update_one({"id": batch_id}, {"$set": {"gate": {"failed": True, "at": now_iso()}}})


@router.post("/vibe/import-from-preview", summary="Live (Owner): Vibe boards from preview — dry run → typed IMPORT → apply; insert-only, then the quality gate re-checks")
async def vibe_import(b: HjIn, user=Depends(owner)):
    import asyncio
    import vibe_bundle
    if not b.dry_run and b.confirm != "IMPORT":
        raise AppError(400, "Type IMPORT to apply", fields=["confirm"])
    ptr, m = await _vibe_stored()
    await _vibe_reachable(m)
    r = await vibe_bundle.import_ref(db, m, dry_run=b.dry_run)
    if not b.dry_run:
        await db.vibe_bundle_imports.update_one({"id": r["batch"]}, {"$set": {"by": user["name"], "bundle_made_at": ptr.get("made_at")}})
        covers = [x for x in (await db.vibe_bundle_imports.find_one({"id": r["batch"]}, {"_id": 0, "covers": 1}))["covers"]]
        asyncio.create_task(vibe_gate_after(r["batch"], covers))
    return {**r, "bundle": {"made_at": ptr.get("made_at"), **{k: ptr.get(k) for k in ("homevibe", "designs", "posters", "pictures")}}}


@router.get("/vibe/import/{batch}", summary="Live (Owner): one Vibe boards import — counts and the quality gate's re-check")
async def vibe_import_state(batch: str, user=Depends(owner)):
    b = await db.vibe_bundle_imports.find_one({"id": batch}, {"_id": 0, "added": 0, "covers": 0})
    if not b:
        raise AppError(404, "No such import")
    return b


@router.post("/vibe/undo/{batch}", summary="Live (Owner): undo one Vibe boards import exactly")
async def vibe_undo(batch: str, user=Depends(owner)):
    import vb1
    import vibe_bundle
    r = await vibe_bundle.revert_ref(db, batch)
    await vb1.merged(force=True)
    return r
