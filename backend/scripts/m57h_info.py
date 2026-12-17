"""M5.7h: facts for the pocket — MB-216 / MB-432 slots, the "Goan Coastal Porch" boards, and picture repeats across approved boards."""
import asyncio
import collections
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
import posters_templates as PT  # noqa: E402
from core import db  # noqa: E402

V8 = set(json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "seed_data", "shipped_v8_ids.json")))["ids"]["boards"])


async def main():
    use = collections.defaultdict(list)
    async for b in db.boards.find({"mb23": True, "mb23_status": "approved"}, {"_id": 0, "code": 1, "mb23_credit_render": 1}):
        r = await db.poster_renders.find_one({"id": b["mb23_credit_render"]}, {"_id": 0, "used": 1})
        for k, v in (r or {}).get("used", {}).items():
            if v.startswith("picture:"):
                use[v[8:]].append(f"{b['code']}:{k}")
    over = {p: u for p, u in use.items() if len(u) > 3}
    print("pictures on >3 approved boards:", len(over), json.dumps(over)[:600])
    for c in ("MB-216", "MB-432"):
        b = await db.boards.find_one({"code": c}, {"_id": 0})
        r = await db.poster_renders.find_one({"id": b["mb23_credit_render"]}, {"_id": 0, "used": 1, "template": 1, "asset_id": 1})
        cx = PT.Ctx("spec", {}, {})
        PT.FN[r["template"]](cx)
        pos = {s["id"]: (s["x"] * 2, s["y"] * 2) for s in cx.slots}
        print(c, b["mb23_credit_render"], r["asset_id"], "c1dd in pool:", "c1dd55cefecc" in (b.get("poster_pool") or []),
              {k: (v, pos.get(k), len(use.get(v[8:], []))) for k, v in r["used"].items() if v.startswith("picture:")})
    async for b in db.boards.find({"name": "Goan Coastal Porch"}, {"_id": 0, "code": 1, "id": 1, "hero_room": 1, "mb23_status": 1, "mb23_credit_render": 1}).sort("code", 1):
        print(b["code"], b.get("hero_room"), b["mb23_status"], b.get("mb23_credit_render"), "shipped" if b["id"] in V8 else "unshipped")




async def repeats():
    """M5.7h (3): approved boards per picture (credited renders) — the MBR5 boards' pictures and the 3D living render."""
    use = collections.defaultdict(set)
    async for b in db.boards.find({"mb23": True, "mb23_status": "approved"}, {"_id": 0, "code": 1, "mb23_credit_render": 1}):
        r = await db.poster_renders.find_one({"id": b["mb23_credit_render"]}, {"_id": 0, "used": 1})
        for v in (r or {}).get("used", {}).values():
            if v.startswith("picture:"):
                use[v[8:]].add(b["code"])
    mb5 = {b["code"] async for b in db.boards.find({"mbr5": {"$exists": True}, "mb23_status": "approved"}, {"code": 1})}
    on5 = {p: sorted(c) for p, c in use.items() if c & mb5}
    out = {"3d_render_25f9dce1331b": sorted(use.get("25f9dce1331b", [])), "mbr5_boards": sorted(mb5), "mbr5_pictures_over_3": {p: c for p, c in on5.items() if len(c) > 3},
           "mbr5_pictures_max": max(len(c) for c in on5.values()), "all_pictures_over_3": len([p for p, c in use.items() if len(c) > 3]),
           "all_over_3_max": max(len(c) for c in use.values())}
    json.dump(out, open("/app/memory/product/mbr5/repeats_m57h.json", "w"), indent=1)
    print(json.dumps(out)[:900])



async def heroes():
    """M5.7i / MOVE2: HERO photos (REQ-1130 cap) on more than 3 approved boards, from the credited renders."""
    use = collections.defaultdict(list)
    async for b in db.boards.find({"mb23": True, "mb23_status": "approved"}, {"_id": 0, "code": 1, "mb23_credit_render": 1}):
        r = await db.poster_renders.find_one({"id": b["mb23_credit_render"]}, {"_id": 0, "used": 1})
        h = (r or {}).get("used", {}).get("hero", "")
        if h.startswith("picture:"):
            use[h[8:]].append(b["code"])
    over = {p: sorted(c) for p, c in use.items() if len(c) > 3}
    json.dump({"hero_over_3": over, "heroes": len(use)}, open("/app/memory/product/mbr5/hero_over3_move2.json", "w"), indent=1)
    print(json.dumps(over))


if __name__ == "__main__":
    asyncio.run({"repeats": repeats, "heroes": heroes}.get((sys.argv[1:] or [""])[0], main)())
