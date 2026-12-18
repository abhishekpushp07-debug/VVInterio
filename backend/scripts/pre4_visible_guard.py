"""PRE4 Q-1855: every real family's earlier pool / WoA hearts (insp_hearts + favourites) are still visible as CARD1 selections, with a room or "Whole home".
  python scripts/pre4_visible_guard.py   → {"families", "flats", "earlier_hearts", "visible", "missing": []}"""
import asyncio
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
import card1  # noqa: E402
from core import db  # noqa: E402

TEST = ("TEST", "tscheck", "uitest")


async def main():
    out = {"families": 0, "flats": 0, "earlier_hearts": 0, "visible": 0, "missing": []}
    async for f in db.projects.find({"kind": "family"}, {"_id": 0, "id": 1, "name": 1, "sels": 1}):
        if any(t in (f.get("name") or "") for t in TEST):
            continue
        fam = False
        for uid, sel in (f.get("sels") or {}).items():
            keys = set((sel.get("insp_hearts") or {})) | {f"item:{x['item_key']}" for x in sel.get("favourites") or []}
            if not keys:
                continue
            fam = True
            out["flats"] += 1
            out["earlier_hearts"] += len(keys)
            h = card1.summary(await card1.selections(f["id"], uid))
            seen = {k for k in keys if k in h and h[k].get("chip")}
            out["visible"] += len(seen)
            out["missing"] += [f"{f['id']}:{k}" for k in keys - seen]
        out["families"] += fam
    print(json.dumps(out))


asyncio.run(main())
