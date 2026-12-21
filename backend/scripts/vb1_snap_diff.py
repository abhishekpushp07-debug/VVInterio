"""VB1 pocket 24 — the phase snapshot diff: pocket 1's hearts / selections / versions / board-file sha (vb1/snap_p1.json) vs now.
Rows added since pocket 1 are new work (tests, fixtures) and are not changes; a row present at pocket 1 that differs or is gone is a change
(test-registered families — removed or rebuilt by their own suites — are counted apart).
→ /app/memory/product/vb1/snap_diff.json. Read only. Run: cd /app/backend && PYTHONPATH=. python scripts/vb1_snap_diff.py"""
import asyncio
import json

from core import db
from scripts.vb1_audit import h

OUT = "/app/memory/product/vb1"


async def now():
    return {"hearts": {r["id"]: h(r) async for r in db.card1_selections.find({}, {"_id": 0})},
            "sels": {p["id"]: h(p.get("sels")) async for p in db.projects.find({"kind": "family"}, {"_id": 0, "id": 1, "sels": 1})},
            "versions": {v["id"]: v.get("pdf_sha256") async for v in db.pre5_versions.find({}, {"_id": 0, "id": 1, "pdf_sha256": 1})},
            "board_files": {r["asset_id"]: (await db.assets.find_one({"id": r["asset_id"]}, {"_id": 0, "sha256": 1}) or {}).get("sha256")
                            async for r in db.lib1_board_results.find({}, {"_id": 0, "asset_id": 1})}}


async def main():
    import woa_snap
    p1 = json.load(open(f"{OUT}/snap_p1.json"))
    cur = await now()
    woa_old = p1.pop("woa", None)
    rep = {"woa_named": woa_snap.diff(woa_old, await woa_snap.cards(db))} if woa_old is not None else {}
    for k, old in p1.items():
        changed = [i for i, v in old.items() if i in cur[k] and cur[k][i] != v]
        gone = [i for i in old if i not in cur[k]]
        test = {t["id"] async for t in db.test_registry.find({"id": {"$in": changed + gone}}, {"_id": 0, "id": 1})} if k == "sels" else set()
        rep[k] = {"at_pocket_1": len(old), "now": len(cur[k]), "changed": len(changed), "gone": len(gone), "of_which_test_families": len(test),
                  "changed_ids": changed[:20], "gone_ids": gone[:20]}
    rep["total_changed"] = sum(v["changed"] + v["gone"] for k, v in rep.items() if isinstance(v, dict) and k != "woa_named")
    rep["total_changed_real"] = rep["total_changed"] - sum(v["of_which_test_families"] for k, v in rep.items() if isinstance(v, dict) and k != "woa_named")
    json.dump(rep, open(f"{OUT}/snap_diff.json", "w"), indent=1)
    print(json.dumps({k: (v if not isinstance(v, dict) else {x: v[x] for x in ("at_pocket_1", "now", "changed", "gone", "of_which_test_families")}) for k, v in rep.items()}))


if __name__ == "__main__":
    asyncio.run(main())
