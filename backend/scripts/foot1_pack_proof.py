"""FOOT1 pack v12 proof (scratch DBs, dropped at the end): fresh install, upgrade over shipped v8, Owner-edited board kept, second import is a no-op,
and v11 → v12 is add-only. python scripts/foot1_pack_proof.py V8_PACK V11_PACK → memory/product/foot1/pack_proof.json"""
import asyncio
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
from motor.motor_asyncio import AsyncIOMotorClient  # noqa: E402

import prod_pack as P  # noqa: E402


async def state(d, p):
    sw = {s["board_id"]: s for s in p["swaps"]}
    on_new = on_old = 0
    async for b in d.boards.find({"id": {"$in": list(sw)}}, {"_id": 0, "id": 1, "mb23_credit_render": 1}):
        on_new += b["mb23_credit_render"] == sw[b["id"]]["render"]["id"]
        on_old += b["mb23_credit_render"] == sw[b["id"]]["old"]
    missing = 0
    async for b in d.boards.find({"mb23": True, "mb23_status": "approved"}, {"_id": 0, "mb23_credit_render": 1}):
        missing += not await d.poster_renders.find_one({"id": b["mb23_credit_render"], "outdated": {"$ne": True}}, {"_id": 1})
    dups = 0
    for n in ("boards", "poster_renders", "assets"):
        dups += await d[n].count_documents({}) != len(await d[n].distinct("id"))
    return {"on_new": on_new, "on_old": on_old, "credited_render_missing_or_outdated": missing, "dup_collections": dups}


def add_only(a, b):
    out = {}
    for k, rows in a["collections"].items():
        nb = {r["id"]: r for r in b["collections"].get(k, [])}
        out[k] = {"removed": sum(1 for r in rows if r["id"] not in nb), "changed": sum(1 for r in rows if r["id"] in nb and P.doc_hash(nb[r["id"]]) != P.doc_hash(r)),
                  "added": len(set(nb) - {r["id"] for r in rows})}
    return out


async def main(v8, v11):
    cl = AsyncIOMotorClient(os.environ["MONGO_URL"])
    p = P.read_pack()
    res = {"version": p["version"], "swaps": len(p["swaps"]), "fixes": [f["code"] for f in p["fixes"]], "v11_to_v12": add_only(P.read_pack(v11), p)}
    names = ["vv_foot1_fresh", "vv_foot1_upgrade", "vv_foot1_owner"]
    try:
        d = cl[names[0]]
        await cl.drop_database(d.name)
        res["fresh_import"] = (await P.import_pack(d, P.PACK))[-70:]
        res["fresh"] = await state(d, p)
        res["fresh_again"] = (await P.import_pack(d, P.PACK))[-70:]
        res["fresh_after_second"] = await state(d, p)
        d = cl[names[1]]
        await cl.drop_database(d.name)
        await P.import_pack(d, v8)
        res["upgrade_import"] = (await P.import_pack(d, P.PACK))[-70:]
        res["upgrade"] = await state(d, p)
        d = cl[names[2]]
        await cl.drop_database(d.name)
        await P.import_pack(d, v8)
        await d.boards.update_one({"code": "MB-001"}, {"$set": {"name": "Owner renamed in production"}})
        old = (await d.boards.find_one({"code": "MB-001"}, {"mb23_credit_render": 1}))["mb23_credit_render"]
        await P.import_pack(d, P.PACK)
        b = await d.boards.find_one({"code": "MB-001"}, {"_id": 0})
        r = await d.poster_renders.find_one({"id": old}, {"_id": 0, "outdated": 1})
        res["owner_edited_MB-001"] = {"name": b["name"], "still_old_render": b["mb23_credit_render"] == old, "old_render_outdated": bool(r.get("outdated"))}
        res["owner_rest"] = await state(d, p)
    finally:
        for n in names:
            await cl.drop_database(n)
    u, f, o = res["upgrade"], res["fresh"], res["owner_edited_MB-001"]
    res["ok"] = (all(v["removed"] == 0 == v["changed"] for v in res["v11_to_v12"].values()) and f["on_new"] == res["swaps"] == u["on_new"]
                 and f["credited_render_missing_or_outdated"] == 0 == u["credited_render_missing_or_outdated"] and f["dup_collections"] == 0 == u["dup_collections"]
                 and res["fresh_after_second"] == f and o["still_old_render"] and not o["old_render_outdated"] and o["name"] == "Owner renamed in production")
    json.dump(res, open(sys.argv[3] if len(sys.argv) > 3 else "/app/memory/product/foot1/pack_proof.json", "w"), indent=1)
    print(json.dumps(res)[:1500])


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1], sys.argv[2]))
