"""FRESH1 — Owner-only Fresh start: delete test/demo entries (and chosen demo societies), keep every structure and library, 30-day restore."""
import asyncio
import gzip
import hashlib
import logging
import re
import uuid
from datetime import datetime, timedelta, timezone

from bson import json_util
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from pymongo.errors import BulkWriteError
from starlette.concurrency import run_in_threadpool

import storage
from core import AppError, db, now_iso, owner_only

log = logging.getLogger("fresh1")
router = APIRouter(prefix="/api/fresh-start", tags=["fresh-start"])
OWNER = owner_only("Only the Owner can use Fresh start")
PHRASE, RESTORE_PHRASE, KEEP_DAYS, CHUNK = "FRESH START", "RESTORE", 30, 400
TEST_NAME = re.compile(r"uitest|tscheck|sdet|\btest\b|proof", re.I)
VV_NAME = re.compile(r"veena\s*vatika", re.I)
SET = {"$nin": [None, ""]}

GROUPS = [  # key, label, note, ticked by default, [(collection, filter)]
    ("customers", "Customers & families", "Families and everything entered for them: leads, visits, notes, measurements, documents, referrals, queued messages. Flats stay — only the family links go.", True,
     [("projects", {}), ("enquiries", {}), ("lead_audit", {}), ("lead_migrations", {}), ("visits", {}), ("visit_waitlist", {}), ("slot_claims", {}), ("followup_notes", {}),
      ("measurements", {}), ("family_docs", {}), ("referrals", {}), ("outbox", {}), ("plan_files", {"family_id": SET}), ("sum_notes", {}), ("sum_notes_audit", {}), ("drm1_uploads", {}), ("drm1_undo", {})]),
    ("meetings", "Meetings, TV and hearts", "Meetings, TV pairings, hearts, reactions, completed rooms and selection shares.", True,
     [("present_sessions", {}), ("tv_links", {}), ("card1_selections", {}), ("card1_undo", {}), ("card1_audit", {}), ("sel_shares", {}), ("fav_shares", {})]),
    ("books", "Books and shares", "Draft and confirmed books, versions, frozen PDF records, book options and share links (the stored PDF files stay).", True,
     [("pre5_versions", {}), ("book2_options", {}), ("share_links", {})]),
    ("money", "Quotes, estimates and money", "Quotations, estimates, deals, payments, receipts and agreements.", True,
     [("quotations", {}), ("quote_links", {}), ("estimates", {}), ("deals", {}), ("payments", {}), ("receipt_shares", {}), ("agreements", {}), ("wa_reminders", {})]),
    ("demo", "Demo / test entries", "Accounts and entries created by seeds and importers (test only). The Owner, studio and libraries stay.", True,
     [("users", {"test_only": True, "role": {"$ne": "Owner"}}), ("testimonials", {"demo": True}), ("offers", {"demo": True})]),
    ("staff", "Staff accounts (other than the Owner)", "Every real staff login except the Owner. Not ticked unless you want it.", False,
     [("users", {"role": {"$ne": "Owner"}, "test_only": {"$ne": True}})]),
]
GROUP = {g[0]: g for g in GROUPS}
CUSTOMER_PARTS = ("meetings", "books", "money")  # clearing customers always clears what hangs off them
FAMILY_COLLS = ["enquiries", "visits", "followup_notes", "measurements", "family_docs", "referrals", "wa_reminders", "present_sessions", "card1_selections", "card1_undo",
                "card1_audit", "sel_shares", "fav_shares", "pre5_versions", "share_links", "quotations", "quote_links", "deals", "payments", "receipt_shares", "agreements", "plan_files",
                "sum_notes", "sum_notes_audit", "drm1_uploads", "drm1_undo"]
UNIT_COLLS = ["present_sessions", "card1_selections", "card1_undo", "sel_shares", "fav_shares", "share_links", "pre5_versions", "quotations", "deals", "measurements",
              "sum_notes", "sum_notes_audit", "drm1_uploads", "drm1_undo"]
SHELL = ["units", "towers", "floors", "models", "vv1_log"]  # a society's shell; its design library stays
LIBRARY_REFS = ["layouts", "spec_items", "vv_items", "vv_categories", "pdf_jobs", "plan_files"]
KEPT = [("Flat types (design library)", "layouts", {}), ("Design packages", "packages", {}), ("Design revisions", "package_revs", {}), ("Fit cards", "fit_cards", {}),
        ("InDesign looks", "look_films", {}), ("Mood boards", "boards", {}), ("Room styles", "room_styles", {}), ("Pictures library", "pictures", {}),
        ("Inspiration / WoA items", "items", {}), ("Pattern & product items", "vv_items", {}), ("Home Jewels", "hj_items", {}), ("Guides", "guides", {}),
        ("Walkthroughs & films", "tours", {}), ("Stored files", "store_files", {}), ("Owner account", "users", {"role": "Owner"})]


async def blocked():
    """True once a Fresh start ran (and was not restored): seeds and importers must not bring demo data back."""
    return bool(await db.boot_meta.find_one({"id": "fresh_start"}, {"_id": 1}))


def _testy(s):
    return bool(s.get("test_only") or s.get("uitest") or TEST_NAME.search(s.get("name") or ""))


async def societies():
    rows = [s async for s in db.sites.find({"library_only": {"$ne": True}}, {"_id": 0, "id": 1, "name": 1, "kind": 1, "vv1": 1, "test_only": 1, "uitest": 1, "builtin": 1, "created_at": 1}).sort("created_at", 1)]
    vv = [s for s in rows if s.get("vv1") and VV_NAME.search(s.get("name") or "") and not _testy(s)]

    async def per_site(c):  # REL3: one grouped count per collection for every society (was ~10 queries per society)
        return c, {r["_id"]: r["n"] async for r in db[c].aggregate([{"$group": {"_id": "$site_id", "n": {"$sum": 1}}}])}
    counts = dict(await asyncio.gather(*(per_site(c) for c in [*LIBRARY_REFS, "towers", "models"])))
    units = {}
    async for u in db.units.find({}, {"_id": 0, "id": 1, "site_id": 1}):
        units.setdefault(u.get("site_id"), []).append(u["id"])
    unit_site = {u: sid for sid, us in units.items() for u in us}
    fams = {}
    async for f in db.projects.find({}, {"_id": 1, "site_id": 1, "flats.project.id": 1, "flats.unit_id": 1}):
        for sid in {f.get("site_id"), *((x.get("project") or {}).get("id") for x in f.get("flats") or []), *(unit_site.get(x.get("unit_id")) for x in f.get("flats") or [])} - {None}:
            fams[sid] = fams.get(sid, 0) + 1
    return [_society(s, vv, units.get(s["id"], []), fams.get(s["id"], 0), counts) for s in rows]


def _society(s, vv, uids, nfam, counts):
    sid = s["id"]
    lib = {c: counts[c].get(sid, 0) for c in LIBRARY_REFS}
    real_vv, builtin = len(vv) == 1 and s in vv, bool(s.get("builtin"))
    return {"id": sid, "name": s.get("name"), "kind": s.get("kind"), "vv": bool(s.get("vv1")), "test": _testy(s), "flats": len(uids),
            "towers": counts["towers"].get(sid, 0), "models": counts["models"].get(sid, 0), "families": nfam,
            "library": {k: v for k, v in lib.items() if v}, "keeps_library": any(lib.values()), "locked": real_vv or builtin,
            "reason": "The real Veena Vatika project" if real_vv else "Built-in (personal homes)" if builtin else "Possible Veena Vatika — you decide" if s in vv else "",
            "default": not (real_vv or builtin or s in vv)}


async def _families(sid, uids):
    q = [{"site_id": sid}, {"flats.project.id": sid}] + ([{"flats.unit_id": {"$in": uids}}] if uids else [])
    return [f async for f in db.projects.find({"$or": q}, {"_id": 1, "id": 1, "flats": 1})]


async def plan(groups, site_ids):
    """Ops in order (deletes before updates): (group, collection, filter, update_fn|None)."""
    ops = [(g, c, f, None) for g in groups for c, f in GROUP[g][4]]
    for sid in site_ids:
        uids = await db.units.distinct("id", {"site_id": sid})
        fams = await _families(sid, uids)
        whole = [f["id"] for f in fams if all(x.get("unit_id") in uids or (x.get("project") or {}).get("id") == sid for x in f.get("flats") or [])]
        sess = await db.present_sessions.distinct("id", {"$or": [{"family_id": {"$in": whole}}, {"unit_id": {"$in": uids}}]})
        ops += [("societies", c, {"site_id": sid}, None) for c in SHELL]
        ops += [("societies", "trash", {"collection": {"$in": ["sites", "towers", "floors", "units"]}, "$or": [{"record_id": sid}, {"doc.site_id": sid}]}, None),
                ("societies", "projects", {"id": {"$in": whole}}, None), ("societies", "tv_links", {"session_id": {"$in": sess}}, None)]
        ops += [("societies", c, {"family_id": {"$in": whole}}, None) for c in FAMILY_COLLS]
        ops += [("societies", c, {"unit_id": {"$in": uids}}, None) for c in UNIT_COLLS]
        if any([await db[c].find_one({"site_id": sid}, {"_id": 1}) for c in LIBRARY_REFS]):  # its flat types / designs stay: the shell becomes a hidden library holder
            ops.append(("societies", "sites", {"id": sid}, lambda d: {"kind": "library", "archived": True, "library_only": True, "library_of": d.get("kind"),
                                                                     "library_note": "Holds flat types and designs only — kept by Fresh start"}))
        else:
            ops.append(("societies", "sites", {"id": sid}, None))
        mixed = [f["id"] for f in fams if f["id"] not in whole]  # a family that also has a flat elsewhere keeps that flat
        drop = lambda d, u=set(uids), s=sid: {"flats": [x for x in d.get("flats") or [] if x.get("unit_id") not in u and (x.get("project") or {}).get("id") != s],
                                              "sels": {k: v for k, v in (d.get("sels") or {}).items() if k not in u}}
        ops.append(("societies", "projects", {"id": {"$in": mixed}}, drop))
    return sorted(ops, key=lambda o: o[3] is not None)


async def collect(ops, rid):
    seen, entries, counts = set(), [], {}
    for g, c, f, fn in ops:
        async for d in db[c].find(f):
            if (c, d["_id"]) in seen:
                continue
            seen.add((c, d["_id"]))
            entries.append({"c": c, "doc": d, "set": {**fn(d), "fresh_start_run": rid} if fn else None})
            counts.setdefault(g, {}).setdefault(c, 0)
            counts[g][c] += 1
    return entries, counts


def _pack(chunk):
    raw = gzip.compress(json_util.dumps(chunk, json_options=json_util.CANONICAL_JSON_OPTIONS).encode())  # canonical: every BSON type comes back exactly
    return raw, hashlib.sha256(raw).hexdigest()


async def _save(rid, entries):
    paths = []
    for i in range(0, len(entries), CHUNK):
        raw, sha = _pack(entries[i:i + CHUNK])
        path = f"{storage.APP_NAME}/fresh-start/{rid}/{i // CHUNK:04}.json.gz"
        await run_in_threadpool(storage.put_object, path, raw, "application/gzip")
        paths.append({"path": path, "sha": sha, "n": len(entries[i:i + CHUNK])})
        await db.fresh_start_runs.update_one({"id": rid}, {"$set": {"progress.saved": i + len(entries[i:i + CHUNK])}})
    return paths


async def _load(p):
    raw, _ = await run_in_threadpool(storage.get_object, p["path"])
    if hashlib.sha256(raw).hexdigest() != p["sha"]:
        raise RuntimeError(f"restore point file changed: {p['path']}")
    return json_util.loads(gzip.decompress(raw).decode(), json_options=json_util.CANONICAL_JSON_OPTIONS)


async def _apply(rid, chunks):
    done = 0
    for chunk in chunks:
        dels = {}
        for e in chunk:
            if e["set"] is None:
                dels.setdefault(e["c"], []).append(e["doc"]["_id"])
            else:
                await db[e["c"]].update_one({"_id": e["doc"]["_id"]}, {"$set": e["set"]})
        for c, ids in dels.items():
            await db[c].delete_many({"_id": {"$in": ids}})
        done += len(chunk)
        await db.fresh_start_runs.update_one({"id": rid}, {"$set": {"progress.done": done}})


async def _run(rid, entries=None):
    try:
        run = await db.fresh_start_runs.find_one({"id": rid}, {"_id": 0})
        if entries is None:  # continue an interrupted run from its saved restore point
            chunks = [await _load(p) for p in run["bundle"]]
        else:
            await db.fresh_start_runs.update_one({"id": rid}, {"$set": {"phase": "saving restore point"}})
            bundle = await _save(rid, entries)
            await db.fresh_start_runs.update_one({"id": rid}, {"$set": {"bundle": bundle, "phase": "deleting"}})
            chunks = [entries[i:i + CHUNK] for i in range(0, len(entries), CHUNK)]
        await db.boot_meta.update_one({"id": "fresh_start"}, {"$set": {"id": "fresh_start", "run_id": rid, "at": now_iso()}}, upsert=True)  # before the first delete
        await _apply(rid, chunks)
        await db.fresh_start_runs.update_one({"id": rid}, {"$set": {"phase": "done", "finished_at": now_iso()}})
    except Exception as e:  # noqa: BLE001 — the run record shows it; "Continue" resumes from the restore point
        log.exception("fresh start %s failed", rid)
        await db.fresh_start_runs.update_one({"id": rid}, {"$set": {"phase": "failed", "error": str(e)[:300]}})


async def _restore(rid):
    run = await db.fresh_start_runs.find_one({"id": rid}, {"_id": 0})
    res = {}
    try:
        for p in run["bundle"]:
            chunk = await _load(p)
            ins = {}
            for e in chunk:
                r = res.setdefault(e["c"], {"restored": 0, "kept_newer": 0})
                if e["set"] is None:
                    ins.setdefault(e["c"], []).append(e["doc"])
                    continue
                cur = await db[e["c"]].find_one({"_id": e["doc"]["_id"], "fresh_start_run": rid}, {"_id": 1})
                if not cur:  # changed since — keep what is there now
                    r["kept_newer"] += 1
                    continue
                keys = [k for k in e["set"]]
                await db[e["c"]].update_one({"_id": e["doc"]["_id"]}, {"$set": {k: e["doc"][k] for k in keys if k in e["doc"]},
                                                                    **({"$unset": {k: "" for k in keys if k not in e["doc"]}} if any(k not in e["doc"] for k in keys) else {})})
                r["restored"] += 1
            for c, docs in ins.items():
                have = {x["_id"] async for x in db[c].find({"_id": {"$in": [d["_id"] for d in docs]}}, {"_id": 1})}
                new = [d for d in docs if d["_id"] not in have]
                n = 0
                if new:
                    try:
                        n = len((await db[c].insert_many(new, ordered=False)).inserted_ids)
                    except BulkWriteError as bwe:  # a newer record took the same unique key (e.g. an email) — the newer one stays
                        n = bwe.details.get("nInserted", 0)
                res[c]["restored"] += n
                res[c]["kept_newer"] += len(docs) - n
            await db.fresh_start_runs.update_one({"id": rid}, {"$set": {"restore.counts": res}})
        await db.boot_meta.delete_one({"id": "fresh_start", "run_id": rid})
        await db.fresh_start_runs.update_one({"id": rid}, {"$set": {"phase": "restored", "restored_at": now_iso(), "restore.counts": res, "restore.phase": "done"}})
    except Exception as e:  # noqa: BLE001
        log.exception("fresh start restore %s failed", rid)
        await db.fresh_start_runs.update_one({"id": rid}, {"$set": {"restore.phase": "failed", "restore.error": str(e)[:300]}})


def _out(run):
    if not run:
        return None
    until = run.get("restorable_until") or ""
    return {**{k: run.get(k) for k in ("id", "at", "by", "groups", "societies", "society_names", "counts", "total", "phase", "progress", "error", "finished_at",
                                        "restored_at", "restore", "restorable_until")},
            "can_restore": run.get("phase") == "done" and until > now_iso(), "can_continue": run.get("phase") in ("deleting", "failed") and bool(run.get("bundle"))}


async def _counts(groups, sites):
    out = {}
    pl = await plan(groups, sites)
    for (g, *_), n in zip(pl, await asyncio.gather(*[db[c].count_documents(f) for _, c, f, _ in pl])):  # REL3: counted together, not one by one
        out[g] = out.get(g, 0) + n
    return out


@router.get("")
async def preview(user=Depends(OWNER)):
    socs, per, kn, shells = await asyncio.gather(societies(), _counts([g[0] for g in GROUPS], []), asyncio.gather(*[db[c].count_documents(f) for _, c, f in KEPT]),
                                                 db.sites.count_documents({"library_only": True}))
    kept = [{"label": lab, "count": n} for (lab, _, _), n in zip(KEPT, kn)]
    kept.insert(0, {"label": "Society shells kept only for their designs", "count": shells})
    for s in socs:
        if s["locked"]:
            kept.insert(0, {"label": f"{s['name']} — flats", "count": s["flats"]})
    last = await db.fresh_start_runs.find_one({}, {"_id": 0}, sort=[("at", -1)])
    return {"phrase": PHRASE, "restore_phrase": RESTORE_PHRASE, "keep_days": KEEP_DAYS, "customer_parts": list(CUSTOMER_PARTS),
            "groups": [{"key": k, "label": lab, "note": note, "default": dflt, "count": per.get(k, 0)} for k, lab, note, dflt, _ in GROUPS],
            "societies": socs, "kept": kept, "last_run": _out(last), "active": await blocked()}


class RunIn(BaseModel):
    groups: list[str] = Field(default_factory=list)
    societies: list[str] = Field(default_factory=list)
    phrase: str = ""


@router.post("/run")
async def start(b: RunIn, user=Depends(OWNER)):
    if b.phrase.strip() != PHRASE:
        raise AppError(400, f"Type {PHRASE} to confirm", code="phrase")
    groups = [g for g in GROUP if g in b.groups or (g in CUSTOMER_PARTS and "customers" in b.groups)]
    if len(set(b.groups) - set(GROUP)):
        raise AppError(400, "Unknown group", code="group")
    socs = {s["id"]: s for s in await societies()}
    bad = [x for x in b.societies if x not in socs or socs[x]["locked"]]
    if bad:
        raise AppError(400, "That society is kept and cannot be removed", code="kept")
    if not groups and not b.societies:
        raise AppError(400, "Tick at least one group", code="empty")
    if await db.fresh_start_runs.find_one({"phase": {"$in": ["collecting", "saving restore point", "deleting"]}}, {"_id": 1}):
        raise AppError(409, "A Fresh start is already running", code="busy")
    rid = uuid.uuid4().hex[:12]
    at = datetime.now(timezone.utc)
    await db.fresh_start_runs.insert_one({"id": rid, "at": at.isoformat(), "by": user["name"], "by_id": user["id"], "groups": groups, "societies": b.societies,
                                          "society_names": [socs[x]["name"] for x in b.societies], "phase": "collecting", "progress": {"saved": 0, "done": 0},
                                          "restorable_until": (at + timedelta(days=KEEP_DAYS)).isoformat()})
    entries, counts = await collect(await plan(groups, b.societies), rid)
    total = len(entries)
    await db.fresh_start_runs.update_one({"id": rid}, {"$set": {"counts": counts, "total": total, "progress.total": total}})
    asyncio.create_task(_run(rid, entries))
    return _out(await db.fresh_start_runs.find_one({"id": rid}, {"_id": 0}))


@router.get("/runs/{rid}")
async def get_run(rid: str, user=Depends(OWNER)):
    run = await db.fresh_start_runs.find_one({"id": rid}, {"_id": 0})
    if not run:
        raise AppError(404, "Run not found")
    return _out(run)


@router.post("/runs/{rid}/continue")
async def resume(rid: str, user=Depends(OWNER)):
    run = await db.fresh_start_runs.find_one({"id": rid}, {"_id": 0})
    if not run or not _out(run)["can_continue"]:
        raise AppError(409, "Nothing to continue", code="state")
    await db.fresh_start_runs.update_one({"id": rid}, {"$set": {"phase": "deleting", "error": None}})
    asyncio.create_task(_run(rid))
    return _out(await db.fresh_start_runs.find_one({"id": rid}, {"_id": 0}))


class RestoreIn(BaseModel):
    phrase: str = ""


@router.post("/runs/{rid}/restore")
async def restore(rid: str, b: RestoreIn, user=Depends(OWNER)):
    if b.phrase.strip() != RESTORE_PHRASE:
        raise AppError(400, f"Type {RESTORE_PHRASE} to confirm", code="phrase")
    last = await db.fresh_start_runs.find_one({}, {"_id": 0, "id": 1}, sort=[("at", -1)])
    run = await db.fresh_start_runs.find_one({"id": rid}, {"_id": 0})
    if not run or last["id"] != rid or not _out(run)["can_restore"] or (run.get("restore") or {}).get("phase") == "running":
        raise AppError(409, "Only the last finished Fresh start can be restored, within 30 days", code="state")
    await db.fresh_start_runs.update_one({"id": rid}, {"$set": {"restore": {"phase": "running", "by": user["name"], "at": now_iso()}}})
    asyncio.create_task(_restore(rid))
    return _out(await db.fresh_start_runs.find_one({"id": rid}, {"_id": 0}))
