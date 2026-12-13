"""Cycle 9B one-off: re-check approved concept room shots for collage / multi-panel output (straight full-width seam detector);
failures are held for designer review and logged. Usage: python sweep_collage.py [--apply]"""
import asyncio, json, sys
sys.path.insert(0, "/app/backend")
from dotenv import load_dotenv
load_dotenv("/app/backend/.env")
from core import db, now_iso
import growth
from storage import get_object


async def main():
    held = []
    async for c in db.concepts.find({"status": "approved", "approved_by": "Studio pre-approval"}, {"_id": 0, "id": 1, "name": 1, "images": 1}):
        room = next(i for i in c["images"] if i["kind"] == "room")
        a = await db.assets.find_one({"id": room["asset_id"]}, {"_id": 0, "variants": 1})
        data, _ = await asyncio.to_thread(get_object, a["variants"]["original"]["path"])
        if await asyncio.to_thread(growth.collage_score, data) >= 0.95:
            held.append(c["name"])
            if "--apply" in sys.argv:
                await db.concepts.update_one({"id": c["id"]}, {"$set": {"status": "review", "approved_levels": [], "approval_label": None,
                                                                      "hold": "Room shot is a collage / multi-panel image — designer review"}})
                await growth.publish(c["id"])
    with open("/app/backend/logs_collage_sweep.jsonl", "a") as f:
        f.write(json.dumps({"at": now_iso(), "apply": "--apply" in sys.argv, "held": held}) + "\n")
    print("held", len(held), held[:8])

asyncio.run(main())
