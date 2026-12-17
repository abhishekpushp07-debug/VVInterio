"""MBR3 pack v10 guarded fix proof: MB-002 is replaced over an untouched v8 copy, and left alone when the Owner edited it in production."""
import asyncio
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
from motor.motor_asyncio import AsyncIOMotorClient  # noqa: E402

import prod_pack as P  # noqa: E402


def strip(x):  # v12 FOOT1 then moves the credited render pointer; the fix itself is about the rest of the board
    return {k: v for k, v in x.items() if k not in ("mb23_credit_render", "foot1_at")}


async def main(v8):
    cl = AsyncIOMotorClient(os.environ["MONGO_URL"])
    new = next(f["doc"] for f in P.read_pack()["fixes"] if f["code"] == "MB-002")
    out = {}
    for case in ("untouched", "owner_edited"):
        d = cl[f"vv_mbr3_fix_{case}"]
        await cl.drop_database(d.name)
        await P.import_pack(d, v8)
        if case == "owner_edited":
            await d.boards.update_one({"code": "MB-002"}, {"$set": {"name": "Owner renamed in production"}})
        before = await d.boards.count_documents({})
        msg = await P.import_pack(d, P.PACK)
        b = await d.boards.find_one({"code": "MB-002"}, {"_id": 0})
        out[case] = {"import": msg[-60:], "replaced": P.doc_hash(strip(b)) == P.doc_hash(strip(new)), "name": b["name"], "boards_added": await d.boards.count_documents({}) - before}
        await cl.drop_database(d.name)
    out["ok"] = out["untouched"]["replaced"] and not out["owner_edited"]["replaced"] and out["owner_edited"]["name"] == "Owner renamed in production"
    json.dump(out, open("/app/memory/product/mbr3/pack_fix_proof.json", "w"), indent=1)
    print(json.dumps(out))


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1]))
