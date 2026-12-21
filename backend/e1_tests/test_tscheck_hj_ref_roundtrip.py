"""Evening release: the Home Jewels by-reference bundle round trip in a throwaway DB — dry run counts, apply inserts only, a jewel already on
'live' is never overwritten, Undo removes exactly what was added. Real DB untouched."""
import asyncio
import gzip
import json
import os
import sys

from motor.motor_asyncio import AsyncIOMotorClient

sys.path.insert(0, "/app/backend")
import hj2_bundle  # noqa: E402


def test_hj_ref_roundtrip():
    async def go():
        cli = AsyncIOMotorClient(os.environ["MONGO_URL"])
        real = cli[os.environ["DB_NAME"]]
        n_real = await real.hj_items.count_documents({})
        await cli.drop_database("vvtest_hj_src")
        await cli.drop_database("vvtest_hj_live")
        try:
            src, live = cli["vvtest_hj_src"], cli["vvtest_hj_live"]
            items = [i async for i in real.hj_items.find({"status": {"$in": ["ready", "approved"]}, "uitest": {"$exists": False}}, {"_id": 0}).limit(12)]
            for i in items:
                i["status"] = "approved"
            await src.hj_items.insert_many([dict(i) for i in items])
            await src.assets.insert_many([a async for a in real.assets.find({"id": {"$in": [i["asset_id"] for i in items]}}, {"_id": 0})])
            await src.hj_categories.insert_many([c async for c in real.hj_categories.find({}, {"_id": 0})])
            await src.hj3_palettes.insert_many([{"asset_id": items[0]["asset_id"], "names": ["Brass"]}])
            m = json.loads(gzip.decompress(gzip.compress(json.dumps(await hj2_bundle.export_ref(src), default=str).encode())))
            assert len(m["items"]) == len(items) and all(a["variants"]["card"]["path"].startswith("sb://") for a in m["assets"])
            mine = {**items[0], "jewel_title": "LIVE's own title", "status": "approved"}  # already on live, must stay as it is
            await live.hj_items.insert_one(dict(mine))
            dry = await hj2_bundle.import_ref(live, m, dry_run=True)
            assert dry["jewels_already_here"] == 1 and dry["jewels_to_add"] == len(items) - 1 and await live.hj_bundle_imports.count_documents({}) == 0
            done = await hj2_bundle.import_ref(live, m, dry_run=False)
            assert await live.hj_items.count_documents({}) == len(items)
            assert (await live.hj_items.find_one({"id": items[0]["id"]}))["jewel_title"] == "LIVE's own title"
            again = await hj2_bundle.import_ref(live, m, dry_run=True)
            assert again["jewels_to_add"] == 0  # idempotent
            await hj2_bundle.revert_ref(live, done["batch"])
            assert await live.hj_items.count_documents({}) == 1 and await live.assets.count_documents({}) == 0 and await live.hj3_palettes.count_documents({}) == 0
        finally:
            await cli.drop_database("vvtest_hj_src")
            await cli.drop_database("vvtest_hj_live")
        assert await real.hj_items.count_documents({}) == n_real
    asyncio.run(go())
