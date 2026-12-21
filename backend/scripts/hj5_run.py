"""HJ5 P2: the collector in the background (nohup). Stops itself at ₹1,000 (own ledger), 2,000 ready, /tmp/hj5.stop or jobs_pause.hj5."""
import asyncio, uuid
import hj5
from core import db, now_iso


async def main():
    rid = f"hj5-{uuid.uuid4().hex[:8]}"
    await db.hj_runs.insert_one({"id": rid, "kind": "hj5", "state": "running", "started_at": now_iso(), "spent_start": await hj5.spent5()})
    try:
        print(rid, await hj5.collect(rid))
    finally:  # the paid switch turns itself off whenever the run stops
        await db.paid_ai_switch.update_one({"id": "owner"}, {"$set": {"hj5": False}})

asyncio.run(main())
