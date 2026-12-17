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

GUARD = ["pictures", "fit_cards", "eng0_pictures", "boards", "fit_cur", "fit_data", "fit_flat", "fit_layouts", "fit_rooms", "fit_kits", "slot_claims", "present_sessions", "poster_renders", "families"]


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
    res["ignored"] = {"list": "Ignored: internal design ids", "decision": "root 18 Dec: fit_cards.style slugs (modern-1…5, royal-1…5…) are internal design ids, not tags", "values": [u async for u in db.tag_ignored.find({}, {"_id": 0}).sort("count", -1)]}
    by = {}
    async for u in db.tag_usage.aggregate([{"$group": {"_id": "$kind", "n": {"$sum": 1}}}]):
        by[u["_id"]] = u["n"]
    res["usage_by_kind"] = by
    json.dump(res, open("/app/memory/product/cat1/migration_report.json", "w"), indent=1, default=str)
    print(json.dumps({k: v for k, v in res.items() if k not in ("guard", "unmapped")}), "changed:", res["guard"]["changed"], "unmapped:", [(u["group"], u["value"], u["count"]) for u in res["unmapped"]][:40])


asyncio.run(main())
