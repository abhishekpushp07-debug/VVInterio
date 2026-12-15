"""FM2b-R production pack proof: fresh DB and upgrade (v2 → v3) imports are add-only and idempotent.
python scripts/fm2br_pack_proof.py OLD_PACK NEW_PACK → JSON summary (scratch DBs dropped at the end)"""
import asyncio
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
from bson import json_util  # noqa: E402
from motor.motor_asyncio import AsyncIOMotorClient  # noqa: E402

import prod_pack  # noqa: E402


async def snap(d):
    out = {}
    for n in prod_pack.ORDER:
        async for x in d[n].find({}, {"_id": 0}):
            out[(n, x["id"])] = hashlib.sha1(json_util.dumps(x, sort_keys=True).encode()).hexdigest()
    return out


async def main(old, new):
    cl = AsyncIOMotorClient(os.environ["MONGO_URL"])
    fresh, up = cl["vv_fm2br_fresh_scratch"], cl["vv_fm2br_upgrade_scratch"]
    res = {}
    try:
        res["fresh_first"] = await prod_pack.import_pack(fresh, new)
        res["fresh_second"] = await prod_pack.import_pack(fresh, new)
        res["fresh_double_concurrent"] = await asyncio.gather(prod_pack.import_pack(fresh, new), prod_pack.import_pack(fresh, new))
        res["upgrade_v2"] = await prod_pack.import_pack(up, old)
        await up.eng0_pictures.update_one({}, {"$set": {"prod_edit": "kept"}})  # a production-side change must survive the upgrade
        before = await snap(up)
        res["upgrade_v3"] = await prod_pack.import_pack(up, new)
        after = await snap(up)
        res["upgrade_existing_changed"] = sum(1 for k, h in before.items() if after.get(k) != h)
        res["upgrade_existing_missing"] = sum(1 for k in before if k not in after)
        res["upgrade_added"] = len(after) - len(before)
        res["upgrade_prod_edit_kept"] = await up.eng0_pictures.count_documents({"prod_edit": "kept"})
        res["upgrade_again"] = await prod_pack.import_pack(up, new)
        rv = [x async for x in up.fm2b_review.find({}, {"_id": 0})]
        ok = {x["picture_id"] for x in rv if x["verdict"] == "approved"}
        bad = {x["picture_id"] for x in rv if x["verdict"] == "rejected" and x["kind"] == "ai"}
        res["review_docs"] = len(rv)
        res["approved_ai_in_db"] = await up.eng0_pictures.count_documents({"fm2b": True, "id": {"$in": list(ok)}})
        res["fm2b_not_approved_in_db_from_v3"] = await up.eng0_pictures.count_documents({"fm2b": True, "id": {"$nin": list(ok)}})
        res["rejected_ai_ids"] = len(bad)
        for name in ("fresh", "upgrade"):
            d = fresh if name == "fresh" else up
            res[f"{name}_dup_ids"] = {n: (await d[n].count_documents({})) - len(await d[n].distinct("id")) for n in prod_pack.ORDER}
    finally:
        await cl.drop_database("vv_fm2br_fresh_scratch")
        await cl.drop_database("vv_fm2br_upgrade_scratch")
    print(json.dumps(res, indent=1, default=str))


asyncio.run(main(sys.argv[1], sys.argv[2]))
