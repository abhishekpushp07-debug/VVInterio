"""HJ2: tag every ready/approved Home Jewel (colour palette from pixels, free; six tags + title + description from one cheap vision call).
Turns the `hj` switch ON for the run and OFF at the end, on SIGTERM or on error; while a collection run is going it rides on that run's switch.
Usage: python scripts/hj2_tag.py            (paid AI — only within the Owner's ₹1,000 HJ budget)
       python scripts/hj2_tag.py --palettes (free: colour palettes only)"""
import asyncio
import os
import signal
import sys
import uuid

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
import hj1  # noqa: E402
import hj2  # noqa: E402
from core import db, now_iso  # noqa: E402


async def main():
    if "--palettes" in sys.argv:
        print({"palettes": await hj2.add_palettes("--force" in sys.argv)})
        return
    rid, rep = uuid.uuid4().hex, {"kind": "tags", "stopped": None}
    riding = bool(await db.hj_runs.find_one({"state": "running", "kind": {"$ne": "tags"}}))  # a collection run owns the switch (already ON) — never turn it off under it
    await db.hj_runs.insert_one({"id": rid, "state": "running", "pid": os.getpid(), "by": "HJ2 tag script", "kind": "tags", "started_at": now_iso()})
    if not riding:
        await db.paid_ai_switch.update_one({"id": "owner"}, {"$set": {"hj": True}}, upsert=True)
    try:
        await hj2.run_tags(rep)
    finally:
        if not riding:
            await db.paid_ai_switch.update_one({"id": "owner"}, {"$set": {"hj": False}})
        rep["spent_inr"] = await hj1.spent()
        await db.hj_runs.update_one({"id": rid}, {"$set": {"state": "done", "ended_at": now_iso(), "report": rep}})
        print(rep)


def _stop(*_):
    raise KeyboardInterrupt


signal.signal(signal.SIGTERM, _stop)
try:
    asyncio.run(main())
finally:
    os._exit(0)
