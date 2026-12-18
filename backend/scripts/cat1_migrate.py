"""C1.5: run the CAT1 migration between two content hashes of every collection it reads or that placements / meetings / fit results live in.
python scripts/cat1_migrate.py → memory/product/cat1/migration_report.json (links, unmapped list, guard diff: must be 0 changed collections)."""
import asyncio
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
import cat1  # noqa: E402
from core import db  # noqa: E402

GUARD = ["pictures", "fit_cards", "eng0_pictures", "boards", "items", "asset_cards", "fit_cur", "fit_data", "fit_flat", "fit_layouts", "fit_rooms", "fit_kits", "slot_claims", "present_sessions", "poster_renders", "families"]


async def snap():
    out = {}
    for c in GUARD:
        h, n = hashlib.sha256(), 0
        hs = []
        async for d in db[c].find({}, {"_id": 0}):
            hs.append(hashlib.sha1(json.dumps(d, sort_keys=True, default=str).encode()).hexdigest())
            n += 1
        for x in sorted(hs):
            h.update(x.encode())
        out[c] = [n, h.hexdigest()[:16]]
    return out


async def main():
    a = await snap()
    res = await cat1.migrate()
    b = await snap()
    res["guard"] = {"collections": GUARD, "changed": [c for c in GUARD if a[c] != b[c]], "before": a, "after": b}
    res["unmapped"] = [u async for u in db.tag_unmapped.find({}, {"_id": 0}).sort("count", -1)]
    res["ignored"] = {"list": "Ignored: internal design ids", "lists": ["Ignored: internal design ids", "Ignored: media types (asset cards hold no item type)"], "decision": "root 18 Dec: fit_cards.style slugs (modern-1…5, royal-1…5…) are internal design ids, not tags; C1.19: asset_cards kinds are media types, not items", "values": [u async for u in db.tag_ignored.find({}, {"_id": 0}).sort("count", -1)]}
    names = {t["id"]: t["name"] async for t in db.tags.find({"group": "categories"}, {"_id": 0, "id": 1, "name": 1})}
    cov = {}
    async for u in db.tag_usage.aggregate([{"$match": {"tag_id": {"$regex": "^tg-cat-"}}}, {"$group": {"_id": {"t": "$tag_id", "k": "$kind", "f": "$field"}, "n": {"$sum": 1}}}]):
        cov.setdefault(names.get(u["_id"]["t"], u["_id"]["t"]), {})[f"{u['_id']['k']}.{u['_id']['f']}"] = u["n"]
    res["category_coverage"] = dict(sorted(cov.items()))
    boards = [b async for b in db.boards.find({"mb23": True, "mb23_status": "approved"}, {"_id": 0, "code": 1, "mb23_credits": 1})]
    cof = await cat1.categories_of({c["picture_id"] for b in boards for c in b.get("mb23_credits") or [] if c.get("picture_id")})
    per = [{t for c in b.get("mb23_credits") or [] for t in cof.get(c.get("picture_id"), ())} for b in boards]
    facet = {}
    for ts in per:
        for t in ts:
            facet[names.get(t, t)] = facet.get(names.get(t, t), 0) + 1
    res["boards_with_category"] = {"boards": len(boards), "with_any": sum(1 for x in per if x), "facet": dict(sorted(facet.items(), key=lambda x: -x[1]))}
    by = {}
    async for u in db.tag_usage.aggregate([{"$group": {"_id": "$kind", "n": {"$sum": 1}}}]):
        by[u["_id"]] = u["n"]
    res["usage_by_kind"] = by
    json.dump(res, open("/app/memory/product/cat1/migration_report.json", "w"), indent=1, default=str)
    print(json.dumps({k: v for k, v in res.items() if k not in ("guard", "unmapped")}), "changed:", res["guard"]["changed"], "unmapped:", [(u["group"], u["value"], u["count"]) for u in res["unmapped"]][:40])


asyncio.run(main())
