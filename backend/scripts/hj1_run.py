"""HJ1: run the Home Jewels collection in its own process (survives backend reloads). Usage: python scripts/hj1_run.py"""
import asyncio
import os
import signal
import sys
import uuid

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
import hj1  # noqa: E402
from core import db, now_iso  # noqa: E402


async def main():
    hj1.BULK = "--no-bulk" not in sys.argv
    await hj1.ensure()  # picks up new search terms
    rid = uuid.uuid4().hex
    await db.hj_runs.insert_one({"id": rid, "state": "running", "pid": os.getpid(), "by": "HJ1 script", "started_at": now_iso()})
    await hj1.run_all(rid)
    print((await db.hj_runs.find_one({"id": rid}, {"_id": 0}))["report"])


def _stop(*_):
    raise KeyboardInterrupt  # asyncio.run cancels the run, so its finally turns the hj switch OFF


signal.signal(signal.SIGTERM, _stop)
try:
    asyncio.run(main())
finally:
    os._exit(0)  # don't wait for search threads still sleeping on a rate limit
