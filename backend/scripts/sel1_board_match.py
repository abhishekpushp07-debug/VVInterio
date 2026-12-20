"""SEL1: how many board items (furniture + lighting, the ones the room plan uses) resolve to a library item with a picture. Read only."""
import asyncio
import collections
import json
import sys

sys.path.insert(0, "/app/backend")
import roomplan  # noqa: E402
from core import db  # noqa: E402


async def main():
    lib = await roomplan.library()
    n = got = 0
    how, boards_any, misses = collections.Counter(), 0, collections.Counter()
    async for b in db.boards.find({"test_only": {"$ne": True}}, {"_id": 0, "code": 1, "furniture": 1, "lighting": 1}):
        texts = (b.get("furniture") or []) + (b.get("lighting") or [])
        hit = 0
        for t in texts:
            n += 1
            m = roomplan.match(t, lib)
            if m:
                got += 1
                hit += 1
                how[m["how"].split()[0]] += 1
            else:
                misses[roomplan.norm(t)] += 1
        boards_any += bool(hit)
    print(json.dumps({"board_items": n, "matched": got, "rate": round(got / max(n, 1), 3), "by": how, "boards_with_a_match": boards_any,
                      "top_unmatched_categories": misses.most_common(12)}, indent=1))


asyncio.run(main())
