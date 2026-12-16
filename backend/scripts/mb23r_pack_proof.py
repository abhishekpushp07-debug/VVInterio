"""MB23R pack proof: production pack v5 → v6 (pictures pack unchanged) — fresh DB and upgrade imports are add-only and idempotent.
python scripts/mb23r_pack_proof.py OLD_PROD_PACK → JSON (scratch DBs dropped at the end)"""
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

import pictures_pack  # noqa: E402
import prod_pack  # noqa: E402

COLLS = ("pictures", "assets", "poster_renders") + prod_pack.ORDER


async def snap(d):
    out = {}
    for n in set(COLLS):
        async for x in d[n].find({}, {"_id": 0}):
            out[(n, x["id"])] = hashlib.sha1(json_util.dumps(x, sort_keys=True).encode()).hexdigest()
    return out


async def both(d, pp, pr):
    a = await pictures_pack.import_pack(d, pp)
    b = await prod_pack.import_pack(d, pr)
    return [a, b]


async def main(old_pr):
    pp, new_pr = pictures_pack.PACK, prod_pack.PACK
    cl = AsyncIOMotorClient(os.environ["MONGO_URL"])
    fresh, up = cl["vv_mb23r_fresh_scratch"], cl["vv_mb23r_upgrade_scratch"]
    res = {}
    try:
        res["fresh_first"] = await both(fresh, pp, new_pr)
        res["fresh_second"] = await both(fresh, pp, new_pr)
        res["double_boot_concurrent"] = await asyncio.gather(both(fresh, pp, new_pr), both(fresh, pp, new_pr))
        res["upgrade_v5"] = await both(up, pp, old_pr)
        await up.fit_cards.update_one({}, {"$set": {"prod_edit": "kept"}})
        await up.boards.insert_one({"id": "prod-own-board", "code": "PROD-1", "name": "made in production", "prod_edit": "kept"})
        before = await snap(up)
        res["upgrade_v6"] = await both(up, pp, new_pr)
        after = await snap(up)
        res["upgrade_existing_changed"] = sum(1 for k, h in before.items() if after.get(k) != h)
        res["upgrade_existing_missing"] = sum(1 for k in before if k not in after)
        res["upgrade_added"] = len(after) - len(before)
        res["upgrade_prod_edits_kept"] = [await up.fit_cards.count_documents({"prod_edit": "kept"}), await up.boards.count_documents({"prod_edit": "kept"})]
        res["upgrade_again"] = await both(up, pp, new_pr)
        for name, d in (("fresh", fresh), ("upgrade", up)):
            res[f"{name}_dup_ids"] = {n: (await d[n].count_documents({})) - len(await d[n].distinct("id")) for n in set(COLLS)}
            res[f"{name}_mb23"] = {"approved": await d.boards.count_documents({"mb23": True, "mb23_status": "approved"}),
                                   "not_approved": await d.boards.count_documents({"mb23": True, "mb23_status": {"$ne": "approved"}}),
                                   "renders": await d.poster_renders.count_documents({"board_code": {"$regex": "^MB-"}}),
                                   "renders_not_credited": sum([1 async for b in d.boards.find({"mb23": True}, {"_id": 0, "code": 1, "mb23_credit_render": 1})
                                                                if await d.poster_renders.count_documents({"board_code": b["code"], "id": {"$ne": b["mb23_credit_render"]}})]),
                                   "uncredited_boards": await d.boards.count_documents({"mb23": True, "mb23_credits.0": {"$exists": False}})}
        res["pack_version"] = (await up.boot_meta.find_one({"id": "production_pack"}, {"_id": 0, "version": 1, "imports": 1}))
    finally:
        await cl.drop_database("vv_mb23r_fresh_scratch")
        await cl.drop_database("vv_mb23r_upgrade_scratch")
    print(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1]))
