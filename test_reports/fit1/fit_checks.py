"""FIT1 Q-751 / Q-752 / Q-753 / Q-755 checks over every flat type (Q-755 force-rebuilds OWNER-3BHK 3 times; free). Usage: python fit_checks.py"""
import asyncio
import itertools
import json
import sys
import time

sys.path.insert(0, "/app/backend")
from dotenv import load_dotenv  # noqa: E402

load_dotenv("/app/backend/.env")
import eng0_fit as F  # noqa: E402
import fit  # noqa: E402
from core import db  # noqa: E402


async def main():
    out = {}
    lays = [x async for x in db.layouts.find({}, {"_id": 0, "id": 1, "current_rev": 1})]
    sized = 0
    for lay in lays:
        lr = await db.layout_revs.find_one({"layout_id": lay["id"], "rev": lay["current_rev"]}, {"_id": 0, "rooms": 1})
        if any((r.get("size") or {}).get("L") and fit.kind_of(r.get("area_type")) for r in (lr or {}).get("rooms", [])):
            sized += 1
    fitted = await db.fit_layouts.count_documents({"has_sizes": True})
    out["Q-752 coverage"] = f"{fitted}/{sized} flat types with room sizes have fitted options"
    groups = {g["id"]: g async for g in db.fit_rooms.find({}, {"_id": 0, "id": 1, "sig": 1, "a_in": 1, "b_in": 1, "breaks": 1, "cells.options.walkway_violations": 1, "cells.options.id": 1})}
    out["Q-751 breaks"] = {"options": sum(len(o["cells"]) and sum(len(c["options"]) for c in o["cells"]) for o in groups.values()),
                           "walkway / door-swing breaks": sum(len(op["walkway_violations"]) for g in groups.values() for c in g["cells"] for op in c["options"])}
    rooms = [(d["layout_id"], r) async for d in db.fit_layouts.find({}, {"_id": 0, "layout_id": 1, "rooms": 1}) for r in d["rooms"]]
    outside, same_ok = [], 0
    for lid, r in rooms:
        g = groups[r["group_id"]]
        a, b = fit.inches(r["L"], r["W"])
        if g["sig"].startswith("std") and not fit.like(a, b, g["a_in"], g["b_in"]):
            outside.append((lid, r["name"], a, b, g["id"]))
        else:
            same_ok += 1
    std = [(lid, r, fit.inches(r["L"], r["W"])) for lid, r in rooms if groups[r["group_id"]]["sig"].startswith("std")]
    near_split = 0
    for (l1, r1, (a1, b1)), (l2, r2, (a2, b2)) in itertools.combinations(std, 2):
        if groups[r1["group_id"]]["sig"] == groups[r2["group_id"]]["sig"] and fit.like(a1, b1, a2, b2) and r1["group_id"] != r2["group_id"]:
            near_split += 1
    out["Q-753 rooms like yours"] = {"rooms": len(rooms), "groups": len(groups), "rooms outside ±4″ of their group": len(outside), "examples": outside[:5],
                                     "room pairs within ±4″ of each other but in neighbouring groups (each still within ±4″ of its own group)": near_split}
    t = []
    lid = "34cc6ad467dd"
    for _ in range(3):
        t0 = time.perf_counter()
        await fit.build_layout(lid, force=True)
        t.append(round(time.perf_counter() - t0, 1))
    out["Q-755 build OWNER-3BHK (force, 3 runs) s"] = t
    print(json.dumps(out, indent=1, default=str))


asyncio.run(main())
F  # noqa: B018
