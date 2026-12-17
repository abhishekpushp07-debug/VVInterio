"""M5.7e/h pack v14/v15 proof (v15: + guarded fixes for MB-216 hidden and 8 retitled boards; an Owner-edited MB-240 keeps production's copy) (scratch DBs, dropped at the end): fresh install, upgrade over shipped v8 (FOOT1 then TITLE1 swaps chain), Owner-edited board kept,
second import is a no-op, v8 → v14 is add-only, and v13 → v14 only drops never-shipped rejected rows. python scripts/mbr5_pack_proof.py V8_PACK V13_PACK"""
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
    sw = {}
    for s in p["swaps"]:  # v14: the last swap of a board is where its chain ends; "old" is where it started
        sw[s["board_id"]] = {**s, "old": sw.get(s["board_id"], s)["old"]}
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


async def main(v8, v13):
    cl = AsyncIOMotorClient(os.environ["MONGO_URL"])
    p = P.read_pack()
    res = {"version": p["version"], "swaps": len(p["swaps"]), "swap_boards": len({s["board_id"] for s in p["swaps"]}), "title1_swaps": sum(1 for s in p["swaps"] if s.get("kind") == "title1"),
           "fixes": [f["code"] for f in p["fixes"]], "v8_to_v14": add_only(P.read_pack(v8), p), "v13_to_v14": add_only(P.read_pack(v13), p)}
    if len(sys.argv) > 4:
        res["v14_to_v15"] = add_only(P.read_pack(sys.argv[4]), p)
    pb = {b["code"] for b in p["collections"]["boards"]}
    res["rejected_m57_in_pack"] = sorted(pb & {"MB-512", "MB-190", "MB-506", "MB-383", "MB-407", "MB-427", "MB-448", "MB-449", "MB-459", "MB-483", "MB-474", "MB-123"})
    res["MB-474_in_pack"] = next(((b["name"], b.get("name_was")) for b in p["collections"]["boards"] if b["code"] == "MB-474"), None)  # M5.7g: rejected, so not in the pack
    names = ["vv_m57_fresh", "vv_m57_upgrade", "vv_m57_owner"]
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
        res["upgrade_fix_boards"] = {b["code"]: [b["name"], b.get("name_was"), b["mb23_status"], bool(b.get("hidden")), bool(await d.poster_renders.find_one({"id": b["mb23_credit_render"]}, {"_id": 1}))]
                                     async for b in d.boards.find({"code": {"$in": P.FIX_V15}}, {"_id": 0})}
        d = cl[names[2]]
        await cl.drop_database(d.name)
        await P.import_pack(d, v8)
        await d.boards.update_one({"code": "MB-001"}, {"$set": {"name": "Owner renamed in production"}})
        await d.boards.update_one({"code": "MB-240"}, {"$set": {"name": "Owner kept porch"}})
        old = (await d.boards.find_one({"code": "MB-001"}, {"mb23_credit_render": 1}))["mb23_credit_render"]
        await P.import_pack(d, P.PACK)
        b = await d.boards.find_one({"code": "MB-001"}, {"_id": 0})
        r = await d.poster_renders.find_one({"id": old}, {"_id": 0, "outdated": 1})
        res["owner_edited_MB-001"] = {"name": b["name"], "still_old_render": b["mb23_credit_render"] == old, "old_render_outdated": bool(r.get("outdated"))}
        res["owner_rest"] = await state(d, p)
        res["owner_edited_MB-240"] = (await d.boards.find_one({"code": "MB-240"}, {"_id": 0, "name": 1}))["name"]
    finally:
        for n in names:
            await cl.drop_database(n)
    u, f, o = res["upgrade"], res["fresh"], res["owner_edited_MB-001"]
    res["ok"] = (all(v["removed"] == 0 == v["changed"] for v in res["v8_to_v14"].values()) and u["on_new"] == res["swap_boards"] and not res["rejected_m57_in_pack"]
                 and f["credited_render_missing_or_outdated"] == 0 == u["credited_render_missing_or_outdated"] and f["dup_collections"] == 0 == u["dup_collections"]
                 and res["fresh_after_second"] == f and o["still_old_render"] and not o["old_render_outdated"] and o["name"] == "Owner renamed in production" and res["owner_edited_MB-240"] == "Owner kept porch"
                 and all(v[4] or v[2] == "rejected" for v in res["upgrade_fix_boards"].values()))
    json.dump(res, open(sys.argv[3] if len(sys.argv) > 3 else "/app/memory/product/mbr5/pack_proof_v15.json", "w"), indent=1)
    print(json.dumps(res)[:1500])


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1], sys.argv[2]))
