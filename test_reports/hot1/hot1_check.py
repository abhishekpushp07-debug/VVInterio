"""HOT1 proofs: python hot1_check.py snap|diff|ready|dups  (preview DB; read-only)."""
import asyncio
import hashlib
import json
import sys
from collections import Counter

sys.path.insert(0, "/app/backend")
from dotenv import load_dotenv  # noqa: E402

load_dotenv("/app/backend/.env")
from looks import db, styles_of  # noqa: E402

SNAP = "/app/test_reports/hot1/snapshot_before.json"


def h(x):
    return hashlib.sha256(json.dumps(x, sort_keys=True, default=str).encode()).hexdigest()[:16]


async def snapshot():
    auto = {r["package_id"] async for r in db.package_revs.find({"created_by": "Auto-prepare"}, {"package_id": 1})}
    pk = {p["id"]: p async for p in db.packages.find({"id": {"$nin": list(auto)}}, {"_id": 0})}
    active = {p["id"]: h(await db.package_revs.find_one({"package_id": p["id"], "rev": p["active_rev"]}, {"_id": 0})) for p in pk.values() if p.get("active_rev")}
    chosen = {}
    async for f in db.projects.find({"kind": "family", "sels": {"$exists": True}}, {"_id": 0, "id": 1, "sels": 1}):
        for u, s in (f.get("sels") or {}).items():
            if (s or {}).get("chosen"):
                chosen[f"{f['id']}:{u}"] = h(s["chosen"])
    frozen = {}
    async for f in db.projects.find({"kind": "family"}, {"_id": 0, "id": 1, "sels": 1}):
        for u, s in (f.get("sels") or {}).items():
            for v in (s or {}).get("versions") or []:
                frozen[f"{f['id']}:{v.get('ref')}"] = v.get("pdf_hash")
    return {"packages": len(pk), "packages_hash": h(pk), "active_looks": len(active), "active_hash": h(active), "chosen": len(chosen), "chosen_hash": h(chosen),
            "frozen_pdfs": len(frozen), "frozen_hash": h(frozen)}


async def readiness():
    sts = await styles_of(live=True)
    live = {(s["theme"], s["order"]) for s in sts}
    by_lay = {}
    async for p in db.packages.find({"active_rev": {"$ne": None}}, {"_id": 0, "layout_id": 1, "theme": 1, "style_no": 1}):
        by_lay.setdefault(p["layout_id"], set()).add((p["theme"], p["style_no"]))
    themes = {s["theme"] for s in sts}
    stuck, no_type, ok, n = [], 0, 0, 0
    async for u in db.units.find({}, {"_id": 0, "id": 1, "label": 1, "site_id": 1, "layout_id": 1}):
        n += 1
        if not u.get("layout_id"):
            no_type += 1
            continue
        act = by_lay.get(u["layout_id"], set()) & live
        if all(any(t == th for t, _ in act) for th in themes):
            ok += 1
        else:
            stuck.append(u["label"])
    lays = [x["id"] async for x in db.layouts.find({}, {"id": 1})]
    no_looks = sum(1 for x in lays if not by_lay.get(x))
    return {"units": n, "units_with_flat_type": n - no_type, "stuck": len(stuck), "stuck_sample": stuck[:10], "choosable_every_level": ok,
            "units_without_flat_type": no_type, "flat_types": len(lays), "flat_types_without_active_looks": no_looks,
            "full_coverage_flat_types": sum(1 for x in lays if live <= by_lay.get(x, set()))}


async def dups():
    c = Counter([(p["layout_id"], p["theme"], p["style_no"]) async for p in db.packages.find({}, {"_id": 0, "layout_id": 1, "theme": 1, "style_no": 1})])
    revs = Counter([(r["package_id"], r["rev"]) async for r in db.package_revs.find({}, {"_id": 0, "package_id": 1, "rev": 1})])
    return {"packages": sum(c.values()), "duplicate_looks": sum(1 for v in c.values() if v > 1), "package_revs": sum(revs.values()), "duplicate_revs": sum(1 for v in revs.values() if v > 1)}


async def main(cmd):
    if cmd == "snap":
        s = await snapshot()
        json.dump(s, open(SNAP, "w"), indent=1)
        print(json.dumps(s, indent=1))
    elif cmd == "diff":
        a, b = json.load(open(SNAP)), await snapshot()
        print(json.dumps({k: ("same" if a[k] == b[k] else f"CHANGED {a[k]} → {b[k]}") for k in a}, indent=1))
    elif cmd == "ready":
        print(json.dumps(await readiness(), indent=1))
    elif cmd == "dups":
        print(json.dumps(await dups(), indent=1))


asyncio.run(main(sys.argv[1]))
