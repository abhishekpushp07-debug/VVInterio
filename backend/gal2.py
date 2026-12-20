"""GAL2: each model imports its photos by itself — when its link is saved or the first time Present opens it — one import at a time, 3 tries then a 6 h pause."""
import asyncio
import logging
import re
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse

import gal1
import mod1
from core import AppError, db, now_iso

log = logging.getLogger("gal2")
SYSTEM = {"id": "system", "name": "Auto-import", "role": "Owner"}
TRIES, PAUSE, STALE = 3, timedelta(hours=6), timedelta(minutes=10)
FAILED = "Couldn't read photos from this link — add photos manually"
_running = set()


def link_of(m):
    return m.get("gallery_url") or (m.get("walkthrough") or {}).get("url") or (m.get("gallery_import") or {}).get("url")


def _ago(iso, delta):
    return bool(iso) and datetime.fromisoformat(iso) > datetime.now(timezone.utc) - delta


async def status(m):
    """Studio / Present line: Photos imported · N, Importing…, or the plain failure."""
    st = await db.gal2_imports.find_one({"model_id": m["id"]}, {"_id": 0}) or {}
    n = len(m.get("gallery_items") or [])
    importing = m["id"] in _running or (st.get("state") == "importing" and _ago(st.get("started_at"), STALE))
    state = "importing" if importing else "imported" if n else "failed" if st.get("state") == "failed" else "none"
    label = {"importing": "Importing…", "imported": f"Photos imported · {n}", "failed": FAILED if st.get("tries", 0) >= TRIES else "Couldn't read photos yet — will try again",
             "none": "Not imported yet" if link_of(m) else None}[state]
    return {"state": state, "label": label, "tries": st.get("tries", 0), "last_try": st.get("last_try"), "next_try": st.get("next_try"), "error": st.get("error")}


async def kick(m, request=None, url=None):
    """Start one background import if it is due; never raises (the caller's save / Present carries on)."""
    saved, url = url is not None, url or link_of(m)
    if not url or m["id"] in _running:
        return
    if m.get("gallery_items") and (not saved or (m.get("gallery_import") or {}).get("url") == url):  # Present: photos already there; save: same link already imported
        return
    site = await db.sites.find_one({"id": m.get("site_id")}, {"_id": 0, "test_only": 1, "name": 1}) or {}
    if (site.get("test_only") or re.match(r"(uitest|tscheck)", site.get("name") or "")) and urlparse(url).hostname not in ("127.0.0.1", "localhost"):
        return  # test societies only ever read the local fake sites — never an outside site, never a fixture changed behind a test's back
    st = await db.gal2_imports.find_one({"model_id": m["id"]}, {"_id": 0}) or {}
    tries = st.get("tries", 0) if st.get("url") == url else 0  # a new link starts afresh
    if st.get("state") == "importing" and _ago(st.get("started_at"), STALE):
        return
    if tries >= TRIES and _ago(st.get("last_try"), PAUSE):
        return
    gal1.allow_loopback(request)  # the task inherits this context: fake local sites only on preview
    _running.add(m["id"])
    await db.gal2_imports.update_one({"model_id": m["id"]}, {"$set": {"model_id": m["id"], "state": "importing", "url": url, "tries": tries, "started_at": now_iso()}}, upsert=True)
    asyncio.create_task(_run(m["id"], url, tries))


async def _run(mid, url, tries):
    try:
        got = await gal1.collect(url, SYSTEM)
        m = await mod1.model(mid)
        await gal1.snapshot(m, SYSTEM, "auto-import")
        await gal1.apply_read(m, got, url, SYSTEM)
        await db.gal2_imports.update_one({"model_id": mid}, {"$set": {"state": "done", "tries": 0, "count": len(got["items"]), "last_try": now_iso(), "error": None, "next_try": None}})
    except Exception as e:  # noqa: BLE001 — recorded for Studio; the next try waits once 3 have failed
        if not isinstance(e, AppError):
            log.exception("gal2 auto-import %s failed", mid)
        n, at = tries + 1, datetime.now(timezone.utc)
        await db.gal2_imports.update_one({"model_id": mid}, {"$set": {"state": "failed", "tries": n, "last_try": at.isoformat(), "error": e.message if isinstance(e, AppError) else FAILED,
                                                                     "next_try": (at + PAUSE).isoformat() if n >= TRIES else None}})
    finally:
        _running.discard(mid)
