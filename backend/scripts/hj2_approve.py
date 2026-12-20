"""HJ2: delegated approval — approve every clean ready Home Jewel with the actor "CTO (on Owner's behalf)" (one bulk action with Undo + audit).
Usage: python scripts/hj2_approve.py [--dry]   (run only after the contact-sheet review)"""
import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
import hj2  # noqa: E402
from core import db  # noqa: E402


async def main():
    ids = [i["id"] for i in await db.hj_items.find({"status": "ready", "tag_conf": {"$exists": True}, "jewel_title": {"$nin": [None, ""]}}, {"_id": 0, "id": 1}).to_list(5000)]
    if "--dry" in sys.argv:
        print({"would_approve": len(ids)})
        return
    print(await hj2.apply_review(ids, "approve", {"id": "cto", "name": hj2.CTO, "actor": hj2.CTO, "role": "Owner"}))


asyncio.run(main())
