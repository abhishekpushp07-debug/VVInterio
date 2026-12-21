"""DRM1 pocket 1 audit (read only) + the phase snapshot (pocket 24 diffs it): hearts / selections, confirmed versions (PDF sha), Vibe Board boards and
WoA library cards (sha of each doc), plus where DRM1 plugs in. → /app/memory/product/drm1/audit.json + snap_p1.json.  --diff → snap_diff.json."""
import asyncio
import hashlib
import json
import sys

from core import db

OUT = "/app/memory/product/drm1"
TEST = {"$regex": "uitest|tscheck", "$options": "i"}


def h(x):
    return hashlib.sha256(json.dumps(x, sort_keys=True, default=str).encode()).hexdigest()[:16]


async def snap():
    fx = json.load(open(f"{OUT}/fixture.json"))
    mine = {fx["vb1"]["family"], fx["older"]["family"]}
    sel = {r["id"]: h(r) async for r in db.card1_selections.find({"family_id": {"$nin": list(mine)}}, {"_id": 0})}
    ver = {v["id"]: v.get("pdf_sha256") async for v in db.pre5_versions.find({}, {"_id": 0, "id": 1, "pdf_sha256": 1})}
    boards = {b["id"]: h(b) async for b in db.boards.find({"collection": {"$ne": "Meeting upload"}}, {"_id": 0})}
    import woa_snap
    return {"selections": sel, "versions": ver, "boards": boards, "woa": await woa_snap.cards(db)}


async def main():
    s = await snap()
    if "--diff" in sys.argv:
        import woa_snap
        old = json.load(open(f"{OUT}/snap_p1.json"))
        woa_old = old.pop("woa")
        rep = {"woa_named": woa_snap.diff(woa_old, s.pop("woa"))}
        rep.update({k: {"at_p1": len(old[k]), "now": len(s[k]), "changed": [i for i in old[k] if i in s[k] and s[k][i] != old[k][i]], "gone": [i for i in old[k] if i not in s[k]]} for k in old})
        rep["total_changed"] = sum(len(v["changed"]) + len(v["gone"]) for k, v in rep.items() if isinstance(v, dict) and k != "woa_named")
        json.dump(rep, open(f"{OUT}/snap_diff.json", "w"), indent=1)
        print(json.dumps({k: (v if not isinstance(v, dict) else {x: (len(y) if isinstance(y, list) else y) for x, y in v.items()}) for k, v in rep.items()}))
        return
    audit = {"counts": {k: len(v) for k, v in s.items()},
             "pdf2_entry": "pdf_jobs row (place_kind drm1, pdf2 block) → pdf1.ensure() → pdf1_worker.process → pdf2_text.run (free: text, OCR via pdf3_free with the memory guard, suggestions)",
             "woa": "lib1_inventory row (method staff) → woa_lib1.upsert([sha]) (new aisle waits for 6 in woa_lib1_waiting)",
             "vibe_board": "boards (collection 'Meeting upload') → vb1.merged() source 'meeting' → row 'From our meetings'",
             "planner": "card1_selections row (drm1, planner vb1) → roomplan.plan: source 'upload' / 'Your upload', newer wins only in rooms with an upload",
             "drm1_uploads_real": await db.drm1_uploads.count_documents({"family_id": {"$nin": [json.load(open(f'{OUT}/fixture.json'))['vb1']['family']]}}),
             "families_with_hearts": len(await db.card1_selections.distinct("family_id")), "test_families_like": TEST["$regex"]}
    json.dump(audit, open(f"{OUT}/audit.json", "w"), indent=1)
    json.dump(s, open(f"{OUT}/snap_p1.json", "w"))
    print(json.dumps(audit["counts"]), audit["drm1_uploads_real"])


if __name__ == "__main__":
    asyncio.run(main())
