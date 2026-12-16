"""FM4-A pack proof: pictures pack (v3 → v4) and production pack — fresh DB and upgrade imports are add-only and idempotent.
python scripts/fm4a_pack_proof.py OLD_PICTURES_PACK OLD_PROD_PACK → JSON (scratch DBs dropped at the end)"""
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


async def main(old_pp, old_pr):
    new_pp, new_pr = pictures_pack.PACK, prod_pack.PACK
    cl = AsyncIOMotorClient(os.environ["MONGO_URL"])
    fresh, up = cl["vv_fm4a_fresh_scratch"], cl["vv_fm4a_upgrade_scratch"]
    res = {}
    try:
        res["fresh_first"] = await both(fresh, new_pp, new_pr)
        res["fresh_second"] = await both(fresh, new_pp, new_pr)
        res["fresh_concurrent"] = await asyncio.gather(both(fresh, new_pp, new_pr), both(fresh, new_pp, new_pr))
        res["upgrade_old"] = await both(up, old_pp, old_pr)
        await up.pictures.update_one({}, {"$set": {"prod_edit": "kept"}})
        await up.fit_cards.update_one({}, {"$set": {"prod_edit": "kept"}})
        before = await snap(up)
        res["upgrade_new"] = await both(up, new_pp, new_pr)
        after = await snap(up)
        res["upgrade_existing_changed"] = sum(1 for k, h in before.items() if after.get(k) != h)
        res["upgrade_existing_missing"] = sum(1 for k in before if k not in after)
        res["upgrade_added"] = len(after) - len(before)
        res["upgrade_prod_edits_kept"] = [await up.pictures.count_documents({"prod_edit": "kept"}), await up.fit_cards.count_documents({"prod_edit": "kept"})]
        res["upgrade_again"] = await both(up, new_pp, new_pr)
        res["fm4a_pictures_in_upgrade"] = await up.pictures.count_documents({"fm4a.verdict": "approved"})
        res["fm4a_rejected_in_upgrade"] = await up.pictures.count_documents({"fm4a.verdict": "rejected"})
        res["fm4a_reviewed_cards_in_upgrade"] = await up.fit_cards.count_documents({"reviewed": {"$exists": True}})
        for name, d in (("fresh", fresh), ("upgrade", up)):
            res[f"{name}_dup_ids"] = {n: (await d[n].count_documents({})) - len(await d[n].distinct("id")) for n in set(COLLS)}
    finally:
        await cl.drop_database("vv_fm4a_fresh_scratch")
        await cl.drop_database("vv_fm4a_upgrade_scratch")
    print(json.dumps(res, indent=1, default=str))


asyncio.run(main(sys.argv[1], sys.argv[2]))
