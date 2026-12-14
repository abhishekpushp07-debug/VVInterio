"""OPS1 add-on: prove seed_data/pictures_pack.json.gz on a scratch Mongo DB — empty DB → seed bundle (as boot.import_bundle) → pictures pack → designs pack;
compare with preview; re-import twice and prove idempotent (no duplicates, nothing updated or deleted); drop the scratch DB."""
import asyncio
import gzip
import hashlib
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from bson import json_util  # noqa: E402
from dotenv import dotenv_values, load_dotenv  # noqa: E402

load_dotenv(os.path.join(HERE, ".env"))
from motor.motor_asyncio import AsyncIOMotorClient  # noqa: E402

import pictures_pack as P  # noqa: E402

E = dotenv_values(os.path.join(HERE, ".env"))
SCRATCH = E["DB_NAME"] + "_ops1_scratch"
COLS = ("pictures", "assets", "poster_renders", "indesign_styles", "room_styles", "boards")
cli = AsyncIOMotorClient(E["MONGO_URL"])
prev, s = cli[E["DB_NAME"]], cli[SCRATCH]
LEVEL = {"minimal": "Minimal", "modern": "Modern", "royal": "Luxe"}


async def live(d):
    return dict(sorted(Counter([LEVEL.get(x.get("theme"), x.get("theme")) async for x in d.indesign_styles.find({"status": "Live", "code": {"$exists": True}}, {"theme": 1})]).items()))


async def shown(d):
    return await d.pictures.count_documents({"status": {"$in": P.SHOWN}, "source": {"$ne": "vault"}})


async def snapshot(d):
    out = {}
    for c in COLS:
        h = hashlib.sha256()
        async for x in d[c].find({}, {"_id": 0}).sort("id", 1):
            h.update(json_util.dumps(x, sort_keys=True).encode())
        out[c] = (await d[c].count_documents({}), h.hexdigest()[:16])
    return out


async def dups(d):
    return {c: len([1 async for _ in d[c].aggregate([{"$group": {"_id": "$id", "n": {"$sum": 1}}}, {"$match": {"n": {"$gt": 1}}}])]) for c in COLS}


async def main():
    await cli.drop_database(SCRATCH)
    with gzip.open(os.path.join(HERE, "seed_data", "vv_seed_bundle.json.gz"), "rt", encoding="utf-8") as f:
        b = json_util.loads(f.read())
    for name, docs in b["collections"].items():
        if docs:
            await s[name].insert_many(docs, ordered=False)
    print("1 empty scratch DB + seed bundle:", sum(len(v) for v in b["collections"].values()), "docs")
    print("2", await P.import_pack(target=s))
    print("3", await P.import_designs(target=s))
    print("COMPARE preview vs scratch")
    print("  Live designs per level  preview", await live(prev), "| scratch", await live(s))
    print("  shown pictures          preview", await shown(prev), "| scratch", await shown(s))
    print("  pictures by status      scratch", dict(Counter([x["status"] async for x in s.pictures.find({}, {"status": 1})])))
    for c in ("assets", "poster_renders", "room_styles", "boards"):
        print(f"  {c:<22} scratch {await s[c].count_documents({})}")
    pa = {x["asset_id"] async for x in s.pictures.find({"asset_id": {"$exists": True}}, {"asset_id": 1})}
    have = {x["id"] async for x in s.assets.find({"id": {"$in": list(pa)}}, {"id": 1})}
    print("  pictures with stored copy whose asset record is missing:", len(pa - have))
    before = await snapshot(s)
    print("4 re-import", await P.import_pack(target=s), "|", await P.import_designs(target=s))
    print("5 re-import", await P.import_pack(target=s), "|", await P.import_designs(target=s))
    after = await snapshot(s)
    print("IDEMPOTENT (counts + content hashes identical):", before == after, "| duplicate ids:", await dups(s))
    await cli.drop_database(SCRATCH)
    print("scratch DB dropped:", SCRATCH not in await cli.list_database_names())


asyncio.run(main())
