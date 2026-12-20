"""STO3 — save everything in Supabase: real bucket usage, the Owner's plan setting and the space guard, "Move to Supabase later",
and the Owner-only "Clean up Supabase" (dry run → typed CLEAN → delete only keys this database's store_files prove it wrote, never referenced)."""
import time

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from starlette.concurrency import run_in_threadpool

import supa1
from core import AppError, db, now_iso, owner_only

owner = owner_only("Only the owner can manage Supabase space")

router = APIRouter(prefix="/api/sto3", tags=["STO3 storage"])
GB = 1024 ** 3
PLANS = {"free": 1 * GB, "pro": 100 * GB}
WARN, FULL = 0.80, 0.95
DEFAULT_PLAN = "pro"


def _area(key: str) -> str:
    parts = [x for x in key.split("/") if x not in ("catalogue",)]
    if parts[0] == "tscheck":
        return "tscheck"
    rest = parts[1:] if parts[0] in ("preview", "live", "local", "other") else parts
    head = rest[0] if rest else ""
    return {"hj": "hj", "hj1": "hj", "hj2": "hj", "gal1": "gal1", "lib1": "lib1 crops", "lib1crop": "lib1 crops", "sized": "media", "media": "media"}.get(head, head or "other")


def list_all(prefix="") -> list:
    """Recursive list of the bucket (folders have no id). Blocking."""
    out, stack = [], [prefix]
    while stack:
        p = stack.pop()
        off = 0
        while True:
            r = supa1._s.post(f"{supa1._base()}/object/list/{supa1.BUCKET}", json={"prefix": p, "limit": 1000, "offset": off, "sortBy": {"column": "name", "order": "asc"}},
                              headers=supa1._h({"Content-Type": "application/json"}), timeout=60)
            r.raise_for_status()
            rows = r.json()
            for x in rows:
                k = f"{p}{x['name']}"
                if x.get("id") is None:
                    stack.append(k + "/")
                else:
                    out.append((k, int((x.get("metadata") or {}).get("size") or 0)))
            if len(rows) < 1000:
                break
            off += 1000
    return out


def measure_sync() -> dict:
    t = time.time()
    objs = list_all()
    by_env, by_area = {}, {}
    for k, n in objs:
        e = k.split("/")[0] if k.split("/")[0] in ("preview", "live", "local", "other", "tscheck") else "(root)"
        a = _area(k)
        for d, kk in ((by_env, e), (by_area, a)):
            d.setdefault(kk, [0, 0])
            d[kk][0] += 1
            d[kk][1] += n
    used = sum(n for _, n in objs)
    doc = {"id": "usage", "bytes": used, "files": len(objs), "by_prefix": {k: {"files": v[0], "mb": round(v[1] / 2 ** 20, 1)} for k, v in by_env.items()},
           "by_area": {k: {"files": v[0], "mb": round(v[1] / 2 ** 20, 1)} for k, v in by_area.items()}, "measured_at": now_iso(), "secs": round(time.time() - t, 1)}
    supa1._sdb.supa1_state.update_one({"id": "usage"}, {"$set": doc}, upsert=True)
    _cache["at"] = 0.0
    return doc


_cache = {"at": 0.0, "v": None}


def plan_bytes() -> int:
    st = supa1._sdb.supa1_state.find_one({"id": "plan"}, {"_id": 0}) or {}
    return int(st.get("bytes") or PLANS[DEFAULT_PLAN])  # Owner confirmed Pro 100 GB; still changeable in Studio


def used_bytes() -> int:
    """Last real measurement + what this database wrote to Supabase since then (cheap, cached 30 s)."""
    if time.time() - _cache["at"] > 30:
        u = supa1._sdb.supa1_state.find_one({"id": "usage"}, {"_id": 0, "bytes": 1, "measured_at": 1}) or {}
        since = list(supa1._sdb.store_files.aggregate([{"$match": {"store": "supabase", "fake": {"$ne": True}, "dedupe_of": None, "created_at": {"$gt": u.get("measured_at") or ""}}},
                                                       {"$group": {"_id": None, "b": {"$sum": "$bytes"}}}]))
        _cache.update(at=time.time(), v=int(u.get("bytes") or 0) + int(since[0]["b"] if since else 0))
    return _cache["v"]


def space_reason(size: int) -> str | None:
    """Space guard: at 95 % of the plan new uploads go to Emergent so Supabase never restricts the project."""
    if (used_bytes() + size) >= FULL * plan_bytes():
        return "Supabase space full"
    return None


async def status() -> dict:
    u = await db.supa1_state.find_one({"id": "usage"}, {"_id": 0}) or {}
    p = await db.supa1_state.find_one({"id": "plan"}, {"_id": 0}) or {"plan": DEFAULT_PLAN, "bytes": PLANS[DEFAULT_PLAN]}
    used, cap = await run_in_threadpool(used_bytes), int(p.get("bytes") or PLANS[DEFAULT_PLAN])
    pct = round(100 * used / cap, 1) if cap else None
    lim = supa1.file_limit()
    return {"plan": p.get("plan", DEFAULT_PLAN), "file_limit_mb": lim and round(lim / 2 ** 20), "file_limit_note": "the bucket/global upload limit set in the Supabase dashboard (not a plan cap)", "plan_gb": round(cap / GB, 1), "plan_set_by": p.get("by"), "used_mb": round(used / 2 ** 20, 1), "pct": pct,
            "level": "full" if pct >= 100 * FULL else "warn" if pct >= 100 * WARN else "ok", "measured": u,
            "pending_move": await db.store_files.count_documents({"store": "emergent", "move_later": True, "moved_at": None})}


@router.get("/status", summary="Owner: Supabase used vs plan (real measurement + writes since), warning at 80 %, Emergent at 95 %")
async def get_status(user=Depends(owner)):
    return await status()


@router.post("/measure", summary="Owner: measure the real vv-assets usage (recursive list) by prefix and area")
async def post_measure(user=Depends(owner)):
    if not supa1.configured():
        raise AppError(409, "Supabase is not configured")
    return await run_in_threadpool(measure_sync)


class PlanIn(BaseModel):
    plan: str
    gb: float | None = None


@router.put("/plan", summary="Owner: Supabase plan — free (1 GB) / pro (100 GB) / custom GB")
async def put_plan(b: PlanIn, user=Depends(owner)):
    if b.plan not in ("free", "pro", "custom") or (b.plan == "custom" and not (b.gb and 0.1 <= b.gb <= 100000)):
        raise AppError(422, "Pick free, pro, or custom with a size in GB")
    cap = PLANS.get(b.plan) or int(b.gb * GB)
    await db.supa1_state.update_one({"id": "plan"}, {"$set": {"plan": b.plan, "bytes": cap, "by": user["name"], "at": now_iso()}}, upsert=True)
    _cache["at"] = 0.0
    return await status()


# ---------- Move to Supabase later: files that fell back to Emergent (Supabase down / refused / space full) ----------
def move_later_sync(limit=500) -> dict:
    from storage import get_object
    moved = failed = 0
    for r in supa1._sdb.store_files.find({"store": "emergent", "move_later": True, "moved_at": None}, {"_id": 0}).limit(limit):
        if supa1._route(r.get("bytes") or 0, r.get("area") or ""):
            break  # still down / full: try again later
        try:
            data, mime = get_object(r["path"])
            supa1._put_small(r["key"], data, mime or r.get("mime") or "application/octet-stream")
        except Exception:  # noqa: BLE001
            failed += 1
            continue
        sb = supa1.sb_path(r["key"])
        supa1._sdb.store_files.update_one({"id": r["id"]}, {"$set": {"store": "supabase", "bucket": supa1.BUCKET, "path": sb, "project_ref": supa1.project_ref(),
                                                                      "emergent_path": r["path"], "moved_at": now_iso()}})
        for v in ("card", "large", "thumb", "original", "display"):  # reads switch to Supabase (the Emergent copy stays as the fallback)
            supa1._sdb.assets.update_many({f"variants.{v}.path": r["path"]}, {"$set": {f"variants.{v}.path": sb}})
        moved += 1
    return {"moved": moved, "failed": failed, "left": supa1._sdb.store_files.count_documents({"store": "emergent", "move_later": True, "moved_at": None})}


@router.post("/move-later", summary="Owner: copy files that fell back to Emergent onto Supabase now that it is back; reads then come from Supabase")
async def post_move_later(user=Depends(owner)):
    return await run_in_threadpool(move_later_sync)


# ---------- Clean up Supabase (Owner only): dry run → typed CLEAN → delete ----------
REF_FIELDS = [("pictures", "asset_id"), ("items", "hero_asset"), ("lib1_board_pictures", "asset_id"), ("boards", "images.asset_id"), ("vibe_boards", "render.asset_id"),
              ("asset_cards", "asset_id"), ("fit_cards", "asset_id"), ("hj_items", "asset_id")]
TEXT_SCAN = ["card1_selections", "projects", "pre5_versions"]  # hearts / selections / versions: any mention keeps the file


def _referenced(ids: set, skip_hj_rejected=True) -> set:
    db_ = supa1._sdb
    live = set()
    for col, f in REF_FIELDS:
        q = {f: {"$in": list(ids)}}
        if col == "hj_items" and skip_hj_rejected:
            q["status"] = {"$nin": ["rejected", "duplicate"]}
        for d in db_[col].find(q, {"_id": 0, f.split(".")[0]: 1}):
            v = d
            for part in f.split("."):
                v = [x.get(part) for x in v] if isinstance(v, list) else (v or {}).get(part)
            flat = v if isinstance(v, list) else [v]
            live |= {x for y in flat for x in (y if isinstance(y, list) else [y]) if x in ids}
    members = {m for a in db_.lib1_aisles.find({}, {"_id": 0, "members": 1}) for m in a.get("members") or []}
    for r in db_.lib1_inventory.find({"assets": {"$in": list(ids)}}, {"_id": 0, "id": 1, "assets": 1}):  # in a WoA aisle = live
        if r["id"] in members:
            live |= set(r["assets"]) & ids
    for col in TEXT_SCAN:
        for d in db_[col].find({}, {"_id": 0}):
            s = str(d)
            live |= {i for i in ids if i in s}
    return live


def _asset_keys(ids: set) -> dict:
    """asset id → its store_files rows on Supabase (this database wrote them; dedupe rows share a key and keep it alive)."""
    rows = {}
    for r in supa1._sdb.store_files.find({"store": "supabase", "fake": {"$ne": True}, "deleted_at": None, "dedupe_of": None}, {"_id": 0, "id": 1, "key": 1, "bytes": 1, "area": 1}):
        parts = r["key"].split("/")
        if "catalogue" in parts and len(parts) > parts.index("catalogue") + 2 and parts[parts.index("catalogue") + 2] in ids:
            rows.setdefault(parts[parts.index("catalogue") + 2], []).append(r)
    return rows


NEVER = ("media", "mod1", "sized", "plan", "model")


def plan_cleanup() -> dict:
    db_ = supa1._sdb
    groups = {}
    hj_rej = {i["asset_id"] for i in db_.hj_items.find({"status": {"$in": ["rejected", "duplicate"]}, "asset_id": {"$ne": None}}, {"_id": 0, "asset_id": 1})}
    fake_site = {a["id"] for a in db_.assets.find({"source": "gal1", "meta.url": {"$regex": r"^https?://(127\.0\.0\.1|localhost)[:/]"}}, {"_id": 0, "id": 1})}
    crops_rej = {c["asset_id"] for c in db_.lib1_board_crops.find({"rejected": True, "asset_id": {"$exists": True}}, {"_id": 0, "asset_id": 1})}
    every = hj_rej | fake_site | crops_rej
    live = _referenced(every)
    keys = _asset_keys(every - live)
    for name, ids in (("HJ rejected / duplicate candidates", hj_rej), ("GAL1 test / fake-site imports", fake_site), ("Rejected LIB1 crops", crops_rej)):
        rows = [r for i in ids - live for r in keys.get(i, []) if not any(f"/{n}/" in r["key"] for n in NEVER)]
        groups[name] = {"assets": len(ids - live), "kept_referenced": len(ids & live), "files": len(rows), "mb": round(sum(r.get("bytes") or 0 for r in rows) / 2 ** 20, 1), "rows": rows}
    ts = list(db_.store_files.find({"store": "supabase", "fake": {"$ne": True}, "deleted_at": None, "key": {"$regex": f"^{supa1.TEST_PREFIX}"}}, {"_id": 0, "id": 1, "key": 1, "bytes": 1}))
    groups["tscheck/ leftovers"] = {"assets": None, "kept_referenced": 0, "files": len(ts), "mb": round(sum(r.get("bytes") or 0 for r in ts) / 2 ** 20, 1), "rows": ts}
    shared = {}
    for g in groups.values():  # a key some other record still points at (dedupe rows) is never deleted
        for r in g["rows"]:
            shared[r["key"]] = r
    alive = {r["key"] for r in db_.store_files.find({"key": {"$in": list(shared)}, "dedupe_of": {"$ne": None}}, {"_id": 0, "key": 1})}
    for g in groups.values():
        g["rows"] = [r for r in g["rows"] if r["key"] not in alive]
    return {"groups": groups, "files": sum(len(g["rows"]) for g in groups.values()), "mb": round(sum(g["mb"] for g in groups.values()), 1)}


def _public(p):
    return {"groups": {k: {x: y for x, y in g.items() if x != "rows"} for k, g in p["groups"].items()}, "files": p["files"], "mb": p["mb"]}


@router.get("/cleanup", summary="Owner: dry run of Clean up Supabase — counts and MB per group, nothing is deleted")
async def get_cleanup(user=Depends(owner)):
    p = await run_in_threadpool(plan_cleanup)
    await db.supa1_state.update_one({"id": "cleanup_dry"}, {"$set": {**_public(p), "at": now_iso(), "by": user["name"]}}, upsert=True)
    return _public(p)


class CleanIn(BaseModel):
    confirm: str


def run_cleanup_sync(by) -> dict:
    p = plan_cleanup()
    rows = [r for g in p["groups"].values() for r in g["rows"]]
    done = 0
    for i in range(0, len(rows), 100):
        part = rows[i:i + 100]
        r = supa1._s.request("DELETE", f"{supa1._base()}/object/{supa1.BUCKET}", json={"prefixes": [x["key"] for x in part]}, headers=supa1._h({"Content-Type": "application/json"}), timeout=120)
        if r.status_code != 200:
            break
        supa1._sdb.store_files.update_many({"id": {"$in": [x["id"] for x in part]}}, {"$set": {"deleted_at": now_iso(), "deleted_by": by}})
        done += len(part)
    gone = {r["key"].split("/")[r["key"].split("/").index("catalogue") + 2] for r in rows[:done] if "catalogue" in r["key"].split("/")}
    supa1._sdb.lib1_inventory.update_many({"assets": {"$in": list(gone)}}, {"$pull": {"assets": {"$in": list(gone)}}})
    supa1._sdb.lib1_inventory.update_many({"assets": []}, {"$set": {"owned": False, "gone": "Clean up Supabase"}})
    _cache["at"] = 0.0
    return {"deleted_files": done, "of": len(rows), "mb": p["mb"]}


@router.post("/cleanup", summary="Owner: Clean up Supabase — type CLEAN; deletes only keys this database wrote and nothing references")
async def post_cleanup(b: CleanIn, user=Depends(owner)):
    if b.confirm != "CLEAN":
        raise AppError(422, "Type CLEAN to delete")
    if supa1.TEST.get():
        raise AppError(409, "Tests never delete real files")
    return await run_in_threadpool(run_cleanup_sync, user["name"])


@router.get("/where", summary="Owner: where new uploads go right now — Supabase, or Emergent with the reason")
async def get_where(user=Depends(owner)):
    why = await run_in_threadpool(supa1._route, 0, "")
    st = await status()
    return {"to": "emergent" if why else "supabase", "reason": why, "space": {k: st[k] for k in ("pct", "level", "used_mb", "plan_gb")}, "pending_move": st["pending_move"]}


@router.get("/recent", summary="Owner: the last 10 real uploads (tests excluded) — time, area and store")
async def get_recent(user=Depends(owner)):
    rows = await db.store_files.find({"fake": {"$ne": True}, "key": {"$not": {"$regex": f"^{supa1.TEST_PREFIX}"}}, "test_ns": None},
                                     {"_id": 0, "created_at": 1, "area": 1, "store": 1, "reason": 1, "key": 1, "bytes": 1}).sort("created_at", -1).to_list(10)
    return {"rows": [{"at": r["created_at"], "area": r.get("area"), "store": "Supabase" if r.get("store") == "supabase" else "Emergent", "reason": r.get("reason"),
                      "file": r["key"].rsplit("/", 2)[-2] + "/" + r["key"].rsplit("/", 1)[-1] if r["key"].count("/") >= 2 else r["key"], "bytes": r.get("bytes")} for r in rows]}
