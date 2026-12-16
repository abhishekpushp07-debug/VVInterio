"""MBR2 R2.3: the edge-cut rejects become fresh drafts on the fixed template and are re-rendered (their earlier review is kept in mb23_review_history).
python scripts/mbr2_rerender.py edge | status"""
import asyncio
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
import posters  # noqa: E402
from core import db, now_iso  # noqa: E402

EDGE = {"mb23": True, "mb23_status": "rejected", "mb23_review.reason": {"$regex": "cut at the poster edge"}}


async def edge():
    codes = []
    async for b in db.boards.find(EDGE, {"_id": 0}):
        p = {**(b.get("poster") or {}), "version": (b.get("poster") or {}).get("version", 1) + 1}
        await db.boards.update_one({"code": b["code"]}, {"$set": {"mb23_status": "draft", "hidden": True, "poster": p, "mbr2": "edge-fix"},
                                                         "$unset": {"mb23_review": 1}, "$push": {"mb23_review_history": {**b["mb23_review"], "closed_at": now_iso()}}})
        b = await db.boards.find_one({"code": b["code"]}, {"_id": 0})
        await posters.enqueue(b, posters.poster_of(b), "MBR2 edge fix")
        codes.append(b["code"])
    print(json.dumps({"redrafted": len(codes), "codes": codes}))


async def status():
    rows = [b async for b in db.boards.find({"mbr2": "edge-fix"}, {"_id": 0, "code": 1, "poster": 1})]
    out = {}
    for b in rows:
        j = await db.poster_jobs.find_one({"board_code": b["code"], "version": b["poster"]["version"]}, {"_id": 0, "state": 1})
        out[(j or {}).get("state", "none")] = out.get((j or {}).get("state", "none"), 0) + 1
    print(json.dumps(out))


if __name__ == "__main__":
    asyncio.run({"edge": edge, "status": status}[sys.argv[1]]())
