"""LIVE1: missing pictures (report → de-duplicated log → Re-upload into the SAME asset / Mark as gone) and the Owner's Live setup page.
Re-upload keeps the asset id and source_key (every link, heart, board, book and version keeps pointing at it); the new files get fresh storage
paths (rev-N), so Undo can restore the previous file reference exactly. Confirmed version PDFs are stored files and are never touched."""
import hashlib
import os
import uuid

from fastapi import APIRouter, Depends, File, Request, UploadFile
from pydantic import BaseModel
from starlette.concurrency import run_in_threadpool

import media
import supa1
import twg
from core import AppError, current_user, db, now_iso, owner_only

router = APIRouter(prefix="/api/live1", tags=["LIVE1"])
owner = owner_only("Only the owner can open Live setup")
FIXERS = ("Owner", "Designer")
VK = ("original", "card", "thumb", "large")


async def fixer(user=Depends(current_user)):
    if user["role"] not in FIXERS:
        raise AppError(403, "Only the owner or a designer can fix missing pictures")
    return user


def _readable(a):
    v = (a.get("variants") or {})
    p = (v.get("card") or v.get("original") or {}).get("path")
    if not p:
        return False
    try:
        media.get_object(p)
        return True
    except Exception:  # noqa: BLE001
        return False


async def _guard(aid):
    """TEST WRITE GUARD: a local test request may only fix / retire the LIVE1 fixture assets."""
    if twg.ON.get() and not aid.startswith("live1-"):
        raise twg.Blocked("assets", {aid})


# ---------- P1 missing-picture log ----------
class MissIn(BaseModel):
    asset_id: str
    surface: str = "unknown"


@router.post("/missing", summary="Report a picture that failed to load (de-duplicated per asset; ignored when the file actually reads)")
async def report_missing(b: MissIn, user=Depends(current_user)):
    a = await db.assets.find_one({"id": b.asset_id}, {"_id": 0, "id": 1, "variants": 1, "meta": 1})
    if not a:
        return {"missing": False, "status": "unknown"}
    m = await db.media_missing.find_one({"asset_id": b.asset_id}, {"_id": 0, "status": 1})
    if m and m["status"] == "gone":
        return {"missing": True, "status": "gone"}
    if await run_in_threadpool(_readable, a):
        return {"missing": False, "status": "ok"}
    surf = b.surface[:40]
    await db.media_missing.update_one({"asset_id": b.asset_id}, {"$set": {"status": "missing", "last_seen": now_iso(), "last_surface": surf},
                                                                 "$addToSet": {"surfaces": surf}, "$inc": {"reports": 1},
                                                                 "$setOnInsert": {"asset_id": b.asset_id, "first_seen": now_iso(),
                                                                                  "title": (a.get("meta") or {}).get("title") or (a.get("meta") or {}).get("name")}}, upsert=True)
    return {"missing": True, "status": "missing"}


@router.get("/missing", summary="Studio → Missing pictures (Owner, Designer): one row per asset, where it was seen, last seen")
async def list_missing(user=Depends(fixer)):
    rows = await db.media_missing.find({"status": "missing"}, {"_id": 0}).sort("last_seen", -1).to_list(500)
    return {"rows": rows, "count": len(rows)}


@router.get("/missing/count", summary="Studio home banner count (Owner, Designer)")
async def count_missing(user=Depends(fixer)):
    return {"count": await db.media_missing.count_documents({"status": "missing"})}


@router.post("/missing/{asset_id}/gone", summary="Mark as gone: leaves the list, staff tiles show 'Picture removed'; nothing is deleted")
async def mark_gone(asset_id: str, user=Depends(fixer)):
    await _guard(asset_id)
    r = await db.media_missing.update_one({"asset_id": asset_id}, {"$set": {"status": "gone", "gone_at": now_iso(), "gone_by": user["name"]}})
    if not r.matched_count:
        raise AppError(404, "This picture is not on the missing list")
    return {"ok": True}


# ---------- P3 re-upload into the same asset + Undo ----------
@router.post("/reupload/{asset_id}", summary="Re-upload: new file for the SAME asset (id + source_key kept), variants regenerated, missing mark cleared; Undo-able")
async def reupload(asset_id: str, file: UploadFile = File(...), user=Depends(fixer)):
    await _guard(asset_id)
    a = await db.assets.find_one({"id": asset_id}, {"_id": 0})
    if not a:
        raise AppError(404, "Picture not found")
    data = await file.read()
    if not data or len(data) > 25 * 1024 * 1024:
        raise AppError(400, "Pick a picture up to 25 MB")
    import drm1
    try:
        data, mime = drm1._image(data, file.content_type or "")
    except AppError:
        raise
    except Exception:  # noqa: BLE001
        raise AppError(400, "That file is not a picture we can read")
    rev = (a.get("live1_rev") or 0) + 1
    key = f"live1-{asset_id}-r{rev}"  # the files get a fresh path; the asset keeps its id and source_key
    new = await run_in_threadpool(media.make_asset, a.get("source") or "live1", key, data, mime, {}, supa1.asset_put("media"))
    uid = uuid.uuid4().hex[:12]
    inv_paths = {(v or {}).get("path") for v in (a.get("variants") or {}).values()} - {None}
    inv = [r["id"] async for r in db.lib1_inventory.find({"path": {"$in": list(inv_paths)}}, {"_id": 0, "id": 1})]
    await db.live1_reuploads.insert_one({"id": uid, "asset_id": asset_id, "before": {"variants": a.get("variants"), "width": a.get("width"), "height": a.get("height"),
                                         "mime": a.get("mime"), "live1_rev": a.get("live1_rev")}, "inventory": inv, "by": user["name"], "at": now_iso(),
                                         "file_sha256": new["sha256"]})
    await db.assets.update_one({"id": asset_id}, {"$set": {"variants": new["variants"], "width": new["width"], "height": new["height"], "mime": new["mime"],
                                                           "live1_rev": rev, "live1_file_sha256": new["sha256"]}, "$unset": {"gone": 1, "gone_why": 1}})
    if inv:
        await db.lib1_inventory.update_many({"id": {"$in": inv}}, {"$set": {"path": new["variants"]["card"]["path"]}})
    media.cache.drop(asset_id)
    await db.media_missing.update_one({"asset_id": asset_id}, {"$set": {"status": "fixed", "fixed_at": now_iso(), "fixed_by": user["name"], "undo": uid}})
    return {"ok": True, "asset_id": asset_id, "undo": uid, "rev": rev}


@router.post("/reupload/undo/{uid}", summary="Undo a re-upload: the asset points at its previous files again (same id)")
async def undo_reupload(uid: str, user=Depends(fixer)):
    u = await db.live1_reuploads.find_one({"id": uid, "undone": {"$ne": True}}, {"_id": 0})
    if not u:
        raise AppError(404, "Nothing to undo")
    await _guard(u["asset_id"])
    b = u["before"]
    await db.assets.update_one({"id": u["asset_id"]}, {"$set": {"variants": b["variants"], "width": b["width"], "height": b["height"], "mime": b["mime"]},
                                                       "$unset": {"live1_file_sha256": 1, **({"live1_rev": 1} if b.get("live1_rev") is None else {})}})
    if b.get("live1_rev") is not None:
        await db.assets.update_one({"id": u["asset_id"]}, {"$set": {"live1_rev": b["live1_rev"]}})
    if u["inventory"]:
        await db.lib1_inventory.update_many({"id": {"$in": u["inventory"]}}, {"$set": {"path": (b["variants"].get("card") or {}).get("path")}})
    media.cache.drop(u["asset_id"])
    await db.live1_reuploads.update_one({"id": uid}, {"$set": {"undone": True, "undone_at": now_iso()}})
    await db.media_missing.update_one({"asset_id": u["asset_id"], "status": "fixed"}, {"$set": {"status": "missing", "last_seen": now_iso()}})
    return {"ok": True, "asset_id": u["asset_id"]}


# ---------- P5 Live setup ----------
def _version():
    """This build: a hash of the backend + frontend source (changes with every deploy that changes code)."""
    h = hashlib.sha256()
    for root in ("/app/backend", "/app/frontend/src"):
        for d, dirs, files in os.walk(root):
            dirs[:] = sorted(x for x in dirs if x not in ("e1_tests", "tests", "scripts", "__pycache__", "node_modules", "curation_env"))
            for f in sorted(files):
                if f.endswith((".py", ".js", ".jsx")):
                    st = os.stat(os.path.join(d, f))
                    h.update(f"{d}/{f}:{st.st_size}".encode())
    return h.hexdigest()[:12]


VERSION = os.environ.get("APP_BUILD") or _version()


async def _state():
    return await db.settings.find_one({"id": "live1_setup"}, {"_id": 0}) or {}


@router.get("/setup", summary="Owner: Live setup steps, each from real state (+ whether to auto-show it for this build)")
async def setup(request: Request, user=Depends(owner)):
    import brand
    import paid_ai
    from urllib.parse import urlparse
    host = (request.headers.get("x-forwarded-host") or request.headers.get("host") or "").split(",")[0].strip().lower()
    page = urlparse(request.headers.get("origin") or request.headers.get("referer") or "").netloc.lower()
    origin_ok = not page or page == host  # LIVE2: the page and its API are on one host, so the session cookie travels
    live = supa1.HOME_ENV == "live"
    st = await _state()
    where = "emergent" if await run_in_threadpool(supa1._route, 0, "") else "supabase"
    last = await db.store_files.find_one({"fake": {"$ne": True}, "key": {"$not": {"$regex": f"^{supa1.TEST_PREFIX}"}}, "test_ns": None, "store": "supabase"},
                                         {"_id": 0, "created_at": 1}, sort=[("created_at", -1)])
    imp = await db.settings.find_one({"id": "lib1_bundle_imported"}, {"_id": 0})
    job = await db.lib1_import_jobs.find_one({"kind": "import", "state": "done", "undone": {"$ne": True}}, {"_id": 0, "id": 1, "finished_at": 1, "counts": 1}, sort=[("finished_at", -1)])
    sw = await paid_ai.switches()
    import lib1_live
    spend = round((await lib1_live.month_spent())[0], 2)
    fr = await db.fresh_start_runs.find_one({}, {"_id": 0, "at": 1, "by": 1, "restored": 1}, sort=[("at", -1)])
    owner_ok = user["role"] == "Owner" and (not live or user.get("email", "").lower() == "mani@vvinterio.com")
    looked = st.get("looked_version") == VERSION
    import home6
    import vb1  # LIVE1 P38: each import step ticks from what this site really has
    hj = await db.hj_items.count_documents({"status": "approved", "uitest": {"$exists": False}, "fixture": {"$exists": False}})  # the bundle rule (approved, incl. HJ4 uploads)
    hj_n = await hj_target(live, hj)
    hv, ds = await db.vibe_boards.count_documents({}), await db.boards.count_documents({"type": "design"})
    looks = len(await vb1.merged())
    hjb = await db.hj_bundle_imports.find_one({"reverted_at": None}, {"_id": 0, "id": 1}, sort=[("at", -1)])
    vbb = await db.vibe_bundle_imports.find_one({"reverted_at": None}, {"_id": 0, "id": 1}, sort=[("at", -1)])
    steps = [
        {"id": "owner", "label": "Signed in as the Owner (Manishankar)", "done": owner_ok, "detail": user.get("email"), "go": "/studio/home"},
        {"id": "origin", "label": "This address reaches the app, so sign-in stays", "done": origin_ok,
         "detail": host if origin_ok else f"{page} isn't routed to the app's API ({host}) — ask Emergent Support to check the domain setting", "go": "/studio/home"},
        {"id": "logo", "label": "Brand logo · Use the VV Interio logo", "done": await brand.vv_logo_set(), "detail": "Shown on the site, staff app, meetings, TV, share pages and new PDFs",
         "action": {"post": "/brand/logo-vv", "label": "Use the VV Interio logo", "done": "VV Interio logo is now the brand logo"}, "go": "/studio/brand"},
        {"id": "supabase", "label": "New uploads go to Supabase", "done": where == "supabase" and bool(last), "detail": (last or {}).get("created_at") or "no real upload yet" if where == "supabase" else "going to Emergent", "go": "/studio/asset-sync"},
        {"id": "import", "label": "The library import is done", "done": bool(imp), "detail": {"batch": (imp or {}).get("batch"), "at": (job or {}).get("finished_at"), "counts": (job or {}).get("counts")} if imp else None, "go": "/studio/library-import"},
        {"id": "hj_import", "label": "Home Jewels imported", "done": hj > 0, "detail": {"approved": hj, "batch": (hjb or {}).get("id")}, "go": "/studio/library-import"},
        {"id": "vibe_import", "label": "Vibe boards imported", "done": hv > 0, "detail": {"home_vibe": hv, "designs": ds, "batch": (vbb or {}).get("id")}, "go": "/studio/library-import"},
        {"id": "vibe_504", "label": "The Vibe Board shows 504 vibes", "done": looks == 504, "detail": {"vibes": looks}, "go": "/studio/vibe-sources"},
        {"id": "hj_count", "label": f"Home Jewels shows {hj_n}", "done": bool(hj_n) and hj >= hj_n, "detail": {"jewels": hj, "bundle": hj_n}, "go": "/studio/home-jewels"},
        {"id": "reader", "label": "The live reader is ON", "done": bool(sw.get("lib1_live")), "detail": {"on": bool(sw.get("lib1_live")), "month_inr": spend}, "go": "/studio/ai"},
        {"id": "home", "label": "Home sites (status only)", "done": None, "status_only": True, "detail": await home6.health(), "go": "/studio/home-sites"},  # HOME H6 REQ-3156
        {"id": "fresh", "label": "Fresh start (optional, status only)", "done": None, "status_only": True, "detail": fr, "go": "/studio/fresh-start"},
        {"id": "looked", "label": "Looked at the new parts", "done": looked, "manual": True, "go": "/gallery",
         "links": [{"label": "Gallery", "to": "/gallery"}, {"label": "Vibe Board", "to": "/studio/vibe"}, {"label": "Notes", "to": "/families"}, {"label": "Upload your dream", "to": "/families"}]}]
    need = [s for s in steps if s["done"] is not None]
    all_done = all(s["done"] for s in need)
    return {"env": "live" if live else "preview", "label": "Live" if live else "Preview", "version": VERSION, "steps": steps, "all_done": all_done,
            "auto_show": not all_done and st.get("dismissed_version") != VERSION, "dismissed": st.get("dismissed_version") == VERSION}


_HJN = {"at": 0.0, "n": None}


async def hj_target(live, here):
    """REL3/HJ5: N = the jewels in the published bundle (preview/bundles/hj-latest.json; read ≤ once per 5 min) on live; on preview, what a publish carries now."""
    import json as _j
    import time as _t
    if not live:
        return here
    if _t.time() - _HJN["at"] > 300:
        import lib1_live
        import supa1
        try:
            _HJN["n"] = _j.loads((await run_in_threadpool(supa1.read, supa1.sb_path(lib1_live.HJ_POINTER), False))[0]).get("jewels")
        except Exception:  # noqa: BLE001 — no pointer yet: fall back to the count that was shipped before HJ5
            _HJN["n"] = _HJN["n"] or 372
        _HJN["at"] = _t.time()
    return _HJN["n"]


class Tick(BaseModel):
    done: bool = True


@router.post("/setup/looked", summary="Owner: the one manual tick — looked at the new parts (for this build)")
async def looked(b: Tick, user=Depends(owner)):
    await db.settings.update_one({"id": "live1_setup"}, {"$set": {"looked_version": VERSION if b.done else None, "looked_at": now_iso()}}, upsert=True)
    return {"ok": True}


@router.post("/setup/dismiss", summary="Owner: keep Live setup closed until the next deploy")
async def dismiss(user=Depends(owner)):
    await db.settings.update_one({"id": "live1_setup"}, {"$set": {"dismissed_version": VERSION, "dismissed_at": now_iso()}}, upsert=True)
    return {"ok": True}
