"""BOOK3 dev preview: compose + render the fixture version's New design book straight to /tmp/d3.pdf (no storage write, no version change)."""
import asyncio
import json
import sys
import time

sys.path.insert(0, "/app/backend")
from dotenv import load_dotenv  # noqa: E402
load_dotenv("/app/backend/.env")
import server  # noqa: E402,F401 — registers every module
import design3  # noqa: E402
from core import db  # noqa: E402

FX = json.load(open("/app/memory/product/book3/fixture.json"))


async def main():
    v = await db.pre5_versions.find_one({"id": sys.argv[1] if len(sys.argv) > 1 else FX["version"]}, {"_id": 0})
    t = time.perf_counter()
    b = await design3.compose(v)
    t1 = time.perf_counter()
    data, miss = await design3.pdf(b)
    open("/tmp/d3.pdf", "wb").write(data)
    print(json.dumps({"compose": round(t1 - t, 1), "pdf": round(time.perf_counter() - t1, 1), "mb": round(len(data) / 1e6, 2), "pages": b["total"], "missing": miss}))


asyncio.run(main())
