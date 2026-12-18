"""SUPA2 — 7-day Supabase uploads trial + "Where files landed" (REQ-1828..1847). Owner only; builds on supa1's adapter and store_files records.
Trial state lives in this environment's own database (production stays OFF after a republish until an Owner starts a trial there)."""
import csv
import hashlib
import io
import re
from datetime import timedelta
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from pydantic import BaseModel
from starlette.concurrency import run_in_threadpool

import supa1
from core import AppError, db, owner_only

router = APIRouter(prefix="/api/storage/supabase/trial", tags=["SUPA2 Supabase uploads trial"])
owner = owner_only("Only the owner can see the storage trial")
DAYS = 7
IST = ZoneInfo("Asia/Kolkata")
LIMIT_WORD = "limit"


def ist(iso: str | None) -> str | None:
    from datetime import datetime
    return datetime.fromisoformat(iso).astimezone(IST).strftime("%d %b %Y, %H:%M IST") if iso else None


async def trial() -> dict:
    tr = await db.supa1_state.find_one({"id": supa1.trial_id()}, {"_id": 0}) or {}
    st = supa1.trial_status(tr)
    left = None
    if st == "running":
        from datetime import datetime
        secs = (datetime.fromisoformat(tr["ends_at"]) - supa1.now()).total_seconds()
        left = max(0, int(-(-secs // 86400)))
    return {"status": st, "started_at": tr.get("started_at"), "ends_at": tr.get("ends_at"), "ends_ist": ist(tr.get("ends_at")),
            "started_ist": ist(tr.get("started_at")), "days_left": left, "by": tr.get("by"), "new_uploads_on": st in ("running", "kept_on"),
            "decided_at": tr.get("decided_at")}


async def _set(upd: dict):
    await db.supa1_state.update_one({"id": supa1.trial_id()}, {"$set": upd}, upsert=True)
    supa1._sw["at"] = 0.0


@router.get("", summary="Owner: trial state (running / ended / stopped / kept_on / kept_off), end time in IST, days left")
async def get_trial(user=Depends(owner)):
    return await trial()


@router.post("/start", summary="Owner: Start 7-day trial — connection check first; new uploads go to Supabase until the end time")
async def start(user=Depends(owner)):
    h = {"connected": False} if supa1.TEST_DOWN.get() else await supa1.health()
    if not h.get("connected"):
        raise AppError(409, "Supabase not reachable — trial not started")
    t = supa1.now()
    await db.supa1_state.replace_one({"id": supa1.trial_id()}, {"id": supa1.trial_id(), "status": "running", "started_at": t.isoformat(),
                                                                "ends_at": (t + timedelta(days=DAYS)).isoformat(), "by": user["name"]}, upsert=True)
    supa1._sw["at"] = 0.0
    return await trial()


@router.post("/stop", summary="Owner: Stop trial now — new uploads go back to Emergent at once (Supabase files stay readable)")
async def stop(user=Depends(owner)):
    if (await trial())["status"] not in ("running", "kept_on"):
        raise AppError(409, "No trial is running")
    await _set({"status": "stopped", "decided_at": supa1.now().isoformat(), "decided_by": user["name"]})
    return await trial()


class KeepIn(BaseModel):
    on: bool


@router.post("/keep", summary="Owner, after the trial ended: Keep Supabase on / Keep off")
async def keep(b: KeepIn, user=Depends(owner)):
    if (await trial())["status"] != "ended":
        raise AppError(409, "The trial has not ended yet")
    await _set({"status": "kept_on" if b.on else "kept_off", "decided_at": supa1.now().isoformat(), "decided_by": user["name"]})
    return await trial()


# ---------- Where files landed ----------
TYPES = ("Pattern", "Product", "PDF picture", "Plan", "Plan thumbnail", "Sync import")
LANDED = ("Supabase", "Emergent fallback", "Emergent – over 50 MB", "Emergent")
_AID = re.compile(r"catalogue/[^/]+/([0-9a-f-]{36})/([^/]+)$")


def landed(r: dict) -> str:
    if r.get("store") == "supabase":
        return "Supabase"
    if not r.get("reason"):
        return "Emergent"
    return "Emergent – over 50 MB" if LIMIT_WORD in r["reason"] else "Emergent fallback"


async def _rows(since: str | None) -> list[dict]:
    q = {"created_at": {"$gte": since or "9999"}}
    q["key"] = {"$regex": f"^{supa1.TEST_PREFIX}"} if supa1.TEST.get() else {"$not": {"$regex": f"^{supa1.TEST_PREFIX}"}}
    if supa1.TEST.get():
        q["test_ns"] = supa1.TEST_NS.get() or None
    rows = [r async for r in db.store_files.find(q, {"_id": 0}).sort("created_at", -1).limit(5000)]
    aids = {m.group(1) for r in rows if (m := _AID.search(r["key"]))}
    items = {i["asset_id"]: i async for i in db.vv_items.find({"asset_id": {"$in": list(aids)}}, {"_id": 0, "asset_id": 1, "kind": 1, "file": 1, "site_id": 1, "tower_id": 1, "owner_kind": 1, "owner_id": 1, "from_pdf": 1})}
    mids = {r["area"].split(":", 1)[1].split("/")[0] for r in rows if r["area"].startswith("mod1:")} | {i["owner_id"] for i in items.values() if i.get("owner_kind") == "model"}
    models = {m["id"]: m async for m in db.models.find({"id": {"$in": list(mids)}}, {"_id": 0, "id": 1, "name": 1, "site_id": 1, "tower_id": 1})}
    sids = {x.get("site_id") for x in [*items.values(), *models.values()]} - {None}
    tids = {x.get("tower_id") for x in [*items.values(), *models.values()]} - {None}
    sites = {s["id"]: s["name"] async for s in db.sites.find({"id": {"$in": list(sids)}}, {"_id": 0, "id": 1, "name": 1})}
    towers = {t["id"]: t["name"] async for t in db.towers.find({"id": {"$in": list(tids)}}, {"_id": 0, "id": 1, "name": 1})}
    shas = [r["sha256"] for r in rows if r["area"].startswith("sync1:")]
    sync = {v["sha256"]: v["file"] async for v in db.sync_versions.find({"sha256": {"$in": shas}}, {"_id": 0, "sha256": 1, "file": 1})}
    out = []
    for r in rows:
        m, it, mod = _AID.search(r["key"]), None, None
        variant = m.group(2).rsplit(".", 1)[0] if m else None
        if m:
            it = items.get(m.group(1))
        if r["area"].startswith("mod1:"):
            mod = models.get(r["area"].split(":", 1)[1].split("/")[0])
            typ, name = ("Plan thumbnail" if m else "Plan"), f"{r['area'].rsplit('/', 1)[-1]} plan" + (f" · {variant}" if m else f" · {r['key'].rsplit('/', 1)[-1]}")
        elif r["area"].startswith("sync1:"):
            typ, name = "Sync import", sync.get(r["sha256"]) or r["key"].rsplit("/", 1)[-1]
        else:
            typ = "PDF picture" if (it or {}).get("from_pdf") else ("Product" if r["area"] == "prod1" else "Pattern")
            name = f"{(it or {}).get('file') or 'image'} · {variant}"
        if it and it.get("owner_kind") == "model":
            mod = models.get(it["owner_id"])
        src = it or mod or {}
        place = " · ".join(x for x in (sites.get(src.get("site_id")), towers.get(src.get("tower_id")), (mod or {}).get("name") and (mod["name"] if mod["name"].lower().startswith("model") else f"Model {mod['name']}"),
                                       r["area"].split(":", 1)[1] if r["area"].startswith("sync1:") else None) if x)
        lo = landed(r)
        out.append({"id": r["id"], "name": name, "type": typ, "place": place or "—", "bytes": r["bytes"], "landed": lo, "reason": r.get("reason"),
                    "at": r["created_at"], "at_ist": ist(r["created_at"]), "backup": bool(r.get("emergent_path")) if lo == "Supabase" else None,
                    "served_from_backup": bool(r.get("served_from_backup")), "key": r["key"], "test": r.get("env") == "local"})
    return out


def _totals(rows):
    t = {k: {"files": 0, "bytes": 0} for k in LANDED}
    for r in rows:
        t[r["landed"]]["files"] += 1
        t[r["landed"]]["bytes"] += r["bytes"]
    return t


@router.get("/files", summary="Owner: Where files landed since the trial started, newest first, with totals; filter by landed-on and type")
async def files(landed_on: str | None = Query(None), type: str | None = Query(None), test: bool = Query(False, description="PRE4: include env 'local' test uploads"),
                user=Depends(owner)):
    every = await _rows((await trial())["started_at"])
    rows = [r for r in every if test or supa1.TEST.get() or not r["test"]]  # SUPA2's own tests read their tscheck/ rows
    tot = _totals(rows)
    shown = [r for r in rows if (not landed_on or r["landed"] == landed_on) and (not type or r["type"] == type)]
    return {"total": len(rows), "count": len(shown), "totals": tot, "rows": shown, "types": TYPES, "landed_on": LANDED, "test_hidden": 0 if test else len(every) - len(rows)}


@router.get("/files.csv", summary="Owner: the full Where files landed list as CSV")
async def files_csv(user=Depends(owner)):
    rows = await _rows((await trial())["started_at"])
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["File", "Type", "Project / tower / model", "Size (bytes)", "Landed on", "Reason", "Time (IST)", "Backup", "Served from backup"])
    for r in rows:
        w.writerow([r["name"], r["type"], r["place"], r["bytes"], r["landed"], r["reason"] or "", r["at_ist"], "✓" if r["backup"] else "", "yes" if r["served_from_backup"] else ""])
    return Response(buf.getvalue().encode("utf-8-sig"), media_type="text/csv", headers={"Content-Disposition": 'attachment; filename="where-files-landed.csv"'})


def _verify(rec: dict) -> bool:
    try:
        data, _ = supa1.read(rec["path"], fallback=False)
    except Exception:  # noqa: BLE001 — unreadable counts as failing
        return False
    return len(data) == rec["bytes"] and hashlib.sha256(data).hexdigest() == rec["sha256"]


@router.post("/check", summary="Owner: Check trial files — size + sha256 of every Supabase copy; failing ones are served from their Emergent backup")
async def check(user=Depends(owner)):
    t = await trial()
    q = {"store": "supabase", "created_at": {"$gte": t["started_at"] or "9999"},
         "key": {"$regex": f"^{supa1.TEST_PREFIX}"} if supa1.TEST.get() else {"$not": {"$regex": f"^{supa1.TEST_PREFIX}"}}}
    if supa1.TEST.get():
        q["test_ns"] = supa1.TEST_NS.get() or None
    recs = [r async for r in db.store_files.find(q, {"_id": 0})]
    bad = []
    for r in recs:
        if not await run_in_threadpool(_verify, r):
            bad.append(r)
            await db.store_files.update_one({"id": r["id"]}, {"$set": {"served_from_backup": True, "check_failed_at": supa1.now().isoformat()}})
    rows = {x["id"]: x["name"] for x in await _rows(t["started_at"])}
    return {"checked": len(recs), "ok": len(recs) - len(bad), "label": f"{len(recs) - len(bad)}/{len(recs)} OK", "failing": [rows.get(r["id"], r["key"]) for r in bad]}


@router.post("/drop-site/{site_id}", summary="Owner: delete only this test fixture's Supabase files and records (site must be test-only)")
async def drop_site(site_id: str, user=Depends(owner)):
    s = await db.sites.find_one({"id": site_id}, {"_id": 0, "test_only": 1})
    if not s or not s.get("test_only"):
        raise AppError(400, "Only test fixture projects can have their files dropped")
    aids = [i["asset_id"] async for i in db.vv_items.find({"site_id": site_id, "asset_id": {"$ne": None}}, {"_id": 0, "asset_id": 1})]
    mids = [m["id"] async for m in db.models.find({"site_id": site_id}, {"_id": 0, "id": 1})]
    ors = [{"key": {"$regex": f"/catalogue/[^/]+/{re.escape(a)}/"}} for a in aids] + [{"area": {"$regex": f"^mod1:{re.escape(m)}/"}} for m in mids]
    if not ors:
        return {"deleted_files": 0, "deleted_records": 0}
    recs = [r async for r in db.store_files.find({"$or": ors}, {"_id": 0, "id": 1, "key": 1, "store": 1})]
    keys = [r["key"] for r in recs if r["store"] == "supabase"]
    if keys:
        await run_in_threadpool(lambda: supa1._s.delete(f"{supa1._base()}/object/{supa1.BUCKET}", json={"prefixes": keys}, headers=supa1._h(), timeout=60))
    res = await db.store_files.delete_many({"id": {"$in": [r["id"] for r in recs]}})
    return {"deleted_files": len(keys), "deleted_records": res.deleted_count}
