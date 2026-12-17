"""MBR3 pack proof: production pack v8 → v9 adds only the MBR3 approved boards + their renders (+ the render assets); fresh DB, double run, concurrent boot,
and an upgrade over v8 with Owner edits (an approved board renamed in production, a production-only board) — add-only, every edit kept.
python scripts/mbr2_pack_proof.py OLD_V8_PACK [OUT] → memory/product/mbr3/pack_proof.json (or OUT) (scratch DBs dropped at the end)"""
import asyncio
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
from motor.motor_asyncio import AsyncIOMotorClient  # noqa: E402

import pictures_pack  # noqa: E402
import prod_pack  # noqa: E402
from scripts.tour1_pack_proof import COLLS, both, pack_diff, snap  # noqa: E402


async def main(old_pr):
    pp, new_pr = pictures_pack.PACK, prod_pack.PACK
    cl = AsyncIOMotorClient(os.environ["MONGO_URL"])
    fresh, up = cl["vv_mbr3_fresh_scratch"], cl["vv_mbr3_upgrade_scratch"]
    diff = pack_diff(old_pr, new_pr)
    res = {"pack_diff_v8_v9": {k: {**v, "added": len(v["added"])} for k, v in diff.items()}}
    new_boards = set(diff.get("boards", {}).get("added", []))
    try:
        res["fresh_first"] = await both(fresh, pp, new_pr)
        res["fresh_second"] = await both(fresh, pp, new_pr)
        res["double_boot_concurrent"] = await asyncio.gather(both(fresh, pp, new_pr), both(fresh, pp, new_pr))
        res["fresh_boards"] = {"approved_mb23": await fresh.boards.count_documents({"mb23": True, "mb23_status": "approved"}),
                               "non_approved": await fresh.boards.count_documents({"mb23": True, "mb23_status": {"$ne": "approved"}})}
        res["upgrade_v8_base"] = await both(up, pp, old_pr)
        old_ids = {x["id"] async for x in up.boards.find({"mb23": True}, {"id": 1})}
        await up.boards.update_one({"id": next(iter(sorted(old_ids)))}, {"$set": {"name": "Owner renamed in production", "prod_edit": "kept"}})
        await up.boards.insert_one({"id": "prod-own-board", "code": "PROD-1", "name": "made in production", "prod_edit": "kept"})
        before = await snap(up)
        res["upgrade_v9"] = await both(up, pp, new_pr)
        res["upgrade_v9_again"] = await both(up, pp, new_pr)
        after = await snap(up)
        res["upgrade_existing_changed"] = sum(1 for k, v in before.items() if after.get(k) != v)
        res["upgrade_existing_missing"] = sum(1 for k in before if k not in after)
        res["upgrade_added_boards"] = await up.boards.count_documents({"mb23": True}) - len(old_ids)
        res["upgrade_prod_edits_kept"] = await up.boards.count_documents({"prod_edit": "kept"})
        res["new_boards_in_pack_all_approved"] = all(b.get("mb23_status") == "approved" for b in prod_pack.read_pack(new_pr)["collections"]["boards"] if b["id"] in new_boards)
        for n, d in (("fresh", fresh), ("upgrade", up)):
            res[f"{n}_dup_ids"] = sum([(await d[c].count_documents({})) - len(await d[c].distinct("id")) for c in set(COLLS)])
        res["pack_version"] = await up.boot_meta.find_one({"id": "production_pack"}, {"_id": 0, "version": 1, "imports": 1})
    finally:
        await cl.drop_database("vv_mbr3_fresh_scratch")
        await cl.drop_database("vv_mbr3_upgrade_scratch")
    json.dump(res, open(sys.argv[2] if len(sys.argv) > 2 else "/app/memory/product/mbr3/pack_proof.json", "w"), indent=1, default=str)
    print(json.dumps({k: res[k] for k in ("pack_diff_v8_v9", "fresh_boards", "upgrade_existing_changed", "upgrade_existing_missing", "upgrade_added_boards", "upgrade_prod_edits_kept",
                                          "new_boards_in_pack_all_approved", "fresh_dup_ids", "upgrade_dup_ids", "pack_version")}, default=str))
    print([r[1][-80:] for r in (res["fresh_first"], res["fresh_second"], res["upgrade_v9"], res["upgrade_v9_again"])])


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1]))
