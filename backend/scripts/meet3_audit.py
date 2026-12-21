"""MEET3 snapshot (P0) and diff (P10), read only: every asset's id → (source_key, sha256, file paths), confirmed version PDF shas, hearts
(card1_selections) and named WoA cards. LIVE1 fixture rows (id prefix live1-) are left out. → /app/memory/product/meet3/snap_p1.json · --diff → snap_diff.json"""
import asyncio
import hashlib
import json
import sys

from core import db

OUT = "/app/memory/product/meet3"
MINE = {"$not": {"$regex": "^live1-"}}


def h(x):
    return hashlib.sha256(json.dumps(x, sort_keys=True, default=str).encode()).hexdigest()[:16]


async def snap():
    import woa_snap
    assets, keys = {}, {}
    async for a in db.assets.find({"id": MINE}, {"_id": 0, "id": 1, "source_key": 1, "sha256": 1, "variants": 1}):
        keys[a["id"]] = h([a.get("source_key"), a.get("sha256")])
        assets[a["id"]] = h({k: (v or {}).get("path") for k, v in (a.get("variants") or {}).items()})
    return {"asset_keys": keys, "asset_files": assets,
            "versions": {v["id"]: v.get("pdf_sha256") async for v in db.pre5_versions.find({}, {"_id": 0, "id": 1, "pdf_sha256": 1})},
            "hearts": {r["id"]: h(r) async for r in db.card1_selections.find({}, {"_id": 0})}, "woa": await woa_snap.cards(db),
            "boards": {b["id"]: h(b) async for b in db.boards.find({}, {"_id": 0})}, "vibe_boards": {b["id"]: h(b) async for b in db.vibe_boards.find({}, {"_id": 0})},
            "skips": {str(r.get("id") or r.get("_id")): h(r) async for r in db.card1_vibe_skips.find({}, {"_id": 0})},
            "notes": {str(r.get("id")): h(r) async for r in db.sum_notes.find({}, {"_id": 0})},
            "pdf_shas": {v["id"]: v.get("pdf_sha256") async for v in db.pre5_versions.find({}, {"_id": 0, "id": 1, "pdf_sha256": 1})},
            "selreview": {str(v.get("family_id") or v.get("id")): h(v.get("versions")) async for v in db.selections.find({}, {"_id": 0})},
            "plans": {r["id"]: h(r) async for r in db.roomplan_choices.find({}, {"_id": 0})} if "roomplan_choices" in await db.list_collection_names() else {}}


async def main():
    import woa_snap
    s = await snap()
    if "--diff" not in sys.argv:
        json.dump(s, open(f"{OUT}/snap_p1.json", "w"))
        print({k: len(v) for k, v in s.items()})
        return
    old = json.load(open(f"{OUT}/snap_p1.json"))
    rep = {"woa_named": woa_snap.diff(old.pop("woa"), s.pop("woa"))}
    rep.update({k: {"at_p1": len(old[k]), "now": len(s[k]), "changed": [i for i in old[k] if i in s[k] and s[k][i] != old[k][i]], "gone": [i for i in old[k] if i not in s[k]]} for k in old})
    json.dump(rep, open(f"{OUT}/snap_diff.json", "w"), indent=1)
    print(json.dumps({k: (v if not isinstance(v, dict) else {x: (len(y) if isinstance(y, list) else y) for x, y in v.items()}) for k, v in rep.items()})[:1500])


if __name__ == "__main__":
    asyncio.run(main())
