"""A1.12 proof: recompute every room group's picture placements from the current cards; write a snapshot, or diff against one."""
import asyncio
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
import fit  # noqa: E402
from core import db  # noqa: E402


async def snap():
    cards, out = await fit.all_cards(), {}
    async for g in db.fit_rooms.find({}, {"_id": 0, "id": 1, "room_def": 1}):
        rd = g.get("room_def") or {}
        if not rd.get("L"):
            continue
        cells = await fit.group_cells(g["id"])
        out[g["id"]] = {k: v["picture_id"] for k, v in fit.fill_group(cells, cards, rd["L"], rd["W"]).items()}
    return out


async def main(mode, path):
    s = await snap()
    if mode == "before":
        json.dump(s, open(path, "w"))
        print(json.dumps({"groups": len(s), "placements": sum(map(len, s.values()))}))
        return
    b = json.load(open(path))
    ch = [(g, o, b.get(g, {}).get(o), s.get(g, {}).get(o)) for g in set(b) | set(s) for o in set(b.get(g, {})) | set(s.get(g, {})) if b.get(g, {}).get(o) != s.get(g, {}).get(o)]
    print(json.dumps({"groups": len(s), "placements": sum(map(len, s.values())), "changed": len(ch), "examples": ch[:5]}))


asyncio.run(main(sys.argv[1], sys.argv[2]))
