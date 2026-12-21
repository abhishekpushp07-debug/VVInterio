"""Deploy: LIB1 bundle round trip in throwaway DBs (vvtest_bundle_src → gzip JSON → vvtest_bundle_dst): dry run → apply → Undo; real DB untouched."""
import asyncio
import gzip
import json
import os

from motor.motor_asyncio import AsyncIOMotorClient

import lib1_bundle

SRC, DST = "vvtest_bundle_src", "vvtest_bundle_dst"


def test_bundle_roundtrip():
    async def go():
        cli = AsyncIOMotorClient(os.environ["MONGO_URL"])
        real = cli[os.environ["DB_NAME"]]
        before = await real.lib1_inventory.count_documents({})
        await cli.drop_database(SRC)
        await cli.drop_database(DST)
        try:
            src, dst = cli[SRC], cli[DST]
            rows = [r async for r in real.lib1_inventory.find({"owned": True, "staff": None, "$or": [{"ai": {"$ne": None}}, {"rule": {"$ne": None}}]}, {"_id": 0}).limit(40)]
            assert rows, "need some read library rows to copy"
            ids = [a for r in rows for a in r.get("assets") or []]
            await src.lib1_inventory.insert_many([dict(r) for r in rows])
            await src.assets.insert_many([a async for a in real.assets.find({"id": {"$in": ids}}, {"_id": 0})])
            await dst.lib1_inventory.insert_many([{k: v for k, v in r.items() if k not in lib1_bundle.LAYERS} for r in rows])
            blob = gzip.compress(json.dumps(await lib1_bundle.export(db=src), default=str).encode())
            bundle = json.loads(gzip.decompress(blob))
            dry = await lib1_bundle.import_(bundle, dry_run=True, db=dst)
            assert dry["match_existing"] == len(rows) and dry["decisions_to_copy"] == len(rows) and dry["dry_run"]
            assert await dst.lib1_bundle_undo.count_documents({}) == 0  # dry run writes nothing
            done = await lib1_bundle.import_(bundle, dry_run=False, db=dst)
            assert done["applied"] == len(rows)
            got = await dst.lib1_inventory.find_one({"id": rows[0]["id"]}, {"_id": 0})
            assert all(got.get(k) == rows[0].get(k) for k in lib1_bundle.LAYERS if rows[0].get(k))
            u = await lib1_bundle.undo(done["batch"], db=dst)
            assert u["restored"] == len(rows)
            back = await dst.lib1_inventory.find_one({"id": rows[0]["id"]}, {"_id": 0})
            assert all(back.get(k) is None for k in lib1_bundle.LAYERS)
            assert await dst.lib1_bundle_inv.count_documents({}) == 0
            print("round trip:", len(rows), "rows,", len(blob), "bytes gz | dry", dry)
        finally:
            await cli.drop_database(SRC)
            await cli.drop_database(DST)
        assert await real.lib1_inventory.count_documents({}) == before
    asyncio.run(go())
