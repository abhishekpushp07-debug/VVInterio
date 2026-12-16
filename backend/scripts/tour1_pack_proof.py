"""TOUR1 pack proof: production pack v6 → v7 adds only the TOUR1 library entries (+ cover assets); fresh DB, double run, concurrent boot and an upgrade
over a DB with Owner edits (renamed entry + an Owner-made link) are add-only and keep every edit.
python scripts/tour1_pack_proof.py OLD_PROD_PACK [NAME] → memory/product/tour1/pack_proof[_NAME].json (scratch DBs dropped at the end)"""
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

COLLS = ("pictures", "poster_renders", "tour_links") + prod_pack.ORDER
h = lambda x: hashlib.sha1(json_util.dumps(x, sort_keys=True).encode()).hexdigest()  # noqa: E731


async def snap(d):
    return {(n, x.get("id")): h(x) for n in set(COLLS) async for x in d[n].find({}, {"_id": 0})}


async def both(d, pp, pr):
    return [await pictures_pack.import_pack(d, pp), await prod_pack.import_pack(d, pr)]


def pack_diff(old, new):
    o, n = prod_pack.read_pack(old)["collections"], prod_pack.read_pack(new)["collections"]
    out = {}
    for k in set(o) | set(n):
        a, b = {x["id"]: h(x) for x in o.get(k) or []}, {x["id"]: h(x) for x in n.get(k) or []}
        out[k] = {"added": sorted(set(b) - set(a)), "removed": len(set(a) - set(b)), "changed": sum(1 for i in a if i in b and a[i] != b[i])}
    return {k: v for k, v in out.items() if v["added"] or v["removed"] or v["changed"]}


async def main(old_pr, name):
    pp, new_pr = pictures_pack.PACK, prod_pack.PACK
    cl = AsyncIOMotorClient(os.environ["MONGO_URL"])
    fresh, up = cl["vv_tour1_fresh_scratch"], cl["vv_tour1_upgrade_scratch"]
    res = {"pack_diff_v6_v7": pack_diff(old_pr, new_pr)}
    try:
        res["fresh_first"] = await both(fresh, pp, new_pr)
        res["fresh_second"] = await both(fresh, pp, new_pr)
        res["double_boot_concurrent"] = await asyncio.gather(both(fresh, pp, new_pr), both(fresh, pp, new_pr))
        res["fresh_tours"] = [x async for x in fresh.tours.find({}, {"_id": 0, "id": 1, "title": 1, "type": 1, "cover_asset": 1})]
        res["fresh_tour_links"] = await fresh.tour_links.count_documents({})
        res["upgrade_v6"] = await both(up, pp, old_pr)
        await up.tours.insert_one({"id": "prod-own-tour", "title": "made in production", "url": "https://example.com/", "prod_edit": "kept", "archived": False})
        res["upgrade_v7"] = await both(up, pp, new_pr)
        await up.tours.update_one({"id": "tour1-marine"}, {"$set": {"title": "Owner renamed in production", "prod_edit": "kept"}})
        await up.tour_links.insert_one({"id": "prod-own-link", "tour_id": "tour1-marine", "kind": "flat_type", "target_id": "prod-type", "level": "general", "prod_edit": "kept"})
        before = await snap(up)
        res["upgrade_again"] = await both(up, pp, new_pr)
        after = await snap(up)
        res["upgrade_existing_changed"] = sum(1 for k, v in before.items() if after.get(k) != v)
        res["upgrade_existing_missing"] = sum(1 for k in before if k not in after)
        res["upgrade_prod_edits_kept"] = {"tours": await up.tours.count_documents({"prod_edit": "kept"}), "tour_links": await up.tour_links.count_documents({"prod_edit": "kept"}),
                                          "marine_title": (await up.tours.find_one({"id": "tour1-marine"}, {"_id": 0, "title": 1}))["title"]}
        for n, d in (("fresh", fresh), ("upgrade", up)):
            res[f"{n}_dup_ids"] = {c: (await d[c].count_documents({})) - len(await d[c].distinct("id")) for c in set(COLLS)}
        res["pack_version"] = await up.boot_meta.find_one({"id": "production_pack"}, {"_id": 0, "version": 1, "imports": 1})
    finally:
        await cl.drop_database("vv_tour1_fresh_scratch")
        await cl.drop_database("vv_tour1_upgrade_scratch")
    out = f"/app/memory/product/tour1/pack_proof{'_' + name if name else ''}.json"
    json.dump(res, open(out, "w"), indent=1, default=str)
    print(json.dumps({k: res[k] for k in ("pack_diff_v6_v7", "fresh_tour_links", "upgrade_existing_changed", "upgrade_existing_missing", "upgrade_prod_edits_kept", "pack_version")}, default=str))
    print([r[1][-90:] for r in (res["fresh_first"], res["fresh_second"], res["upgrade_again"])])


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else ""))
