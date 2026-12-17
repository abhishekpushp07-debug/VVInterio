"""M5.7c: list the 18 approved MBR5 boards, their credited render assets, and every in-use MBR5 AI picture (with all boards using it)."""
import asyncio
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
import posters as P  # noqa: E402
from core import db  # noqa: E402


async def main():
    batches = await db.pictures.distinct("batch_id", {"kind": "ai"})
    print("ai batches:", batches)
    boards = []
    async for b in db.boards.find({"mbr5": {"$exists": True}, "mb23_status": "approved"}, {"_id": 0}).sort("code", 1):
        r = await db.poster_renders.find_one({"id": b["mb23_credit_render"]}, {"_id": 0, "asset_id": 1, "template": 1})
        _, got, _ = await P.assign(b, P.poster_of(b))
        slots = {k: g.get("picture_id") or g.get("id") for k, g in got.items()}
        boards.append({"code": b["code"], "room": b.get("room") or b.get("mb23_room"), "name": b["name"], "render": b["mb23_credit_render"], "asset": r["asset_id"], "template": r["template"], "slots": slots})
    json.dump(boards, open("/app/memory/product/mbr5/review_list.json", "w"), indent=1)
    for x in boards:
        print(x["code"], x["template"], x["room"], x["name"], json.dumps(x["slots"]))



async def ai_in_use():
    ai = {p["id"]: p for p in await db.pictures.find({"batch_id": {"$in": ["mbr5", "mbr5_poc"]}}, {"_id": 0, "id": 1, "status": 1, "mbr3_room": 1, "mbr3_board": 1, "width": 1, "height": 1}).to_list(None)}
    use = {}
    async for b in db.boards.find({"mb23_status": "approved"}, {"_id": 0}):
        _, got, _ = await P.assign(b, P.poster_of(b))
        for k, g in got.items():
            pid = g.get("picture_id") or g.get("id")
            if pid in ai:
                use.setdefault(pid, []).append(f"{b['code']}:{k}")
    rows = [{**ai[p], "used_by": u} for p, u in sorted(use.items())]
    json.dump(rows, open("/app/memory/product/mbr5/ai_in_use.json", "w"), indent=1)
    print(len(ai), "mbr5 ai pictures;", len(rows), "in use;", sum(1 for r in rows if any(not u.split(":")[0] in MB5 for u in r["used_by"])), "used on a non-MBR5 board")
    for r in rows:
        print(r["id"], r["status"], r["mbr3_room"], r["used_by"])


MB5 = {x["code"] for x in json.load(open("/app/memory/product/mbr5/review_list.json"))}
if __name__ == "__main__":
    asyncio.run(ai_in_use() if sys.argv[1:] == ["ai"] else main())
