"""MBR3 content fix (root, before M3.5): recompose a board with no new spend from approved, correct-room pictures only (strict room class), excluding named
pictures; the board goes back to a hidden draft and is re-rendered for a fresh review by eye. python scripts/mbr3_fix.py CODE [exclude_id,...]"""
import asyncio
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
import pictures_quality as Q  # noqa: E402
import posters  # noqa: E402
import posters_templates as PT  # noqa: E402
from core import db, now_iso  # noqa: E402
from mbr3_rescue import CAP, CLASSES, compose_ok, lum, photo_ids, usage  # noqa: E402

STRICT = {"Study": ["study"], "Kids room": ["kids"], "Pooja": ["pooja"], "Kitchen": ["kitchen_l", "kitchen_parallel", "kitchen_straight", "kitchen_u", "kitchen"]}


async def main(code, exclude):
    b = await db.boards.find_one({"code": code}, {"_id": 0})
    sets = [{c["picture_id"] for c in x.get("mb23_credits") or [] if c.get("picture_id")}
            async for x in db.boards.find({"mb23": True, "mb23_status": "approved", "code": {"$ne": code}}, {"mb23_credits": 1})]
    async for x in db.boards.find({"mb23": True, "mb23_status": "draft", "mbr4": "rescued", "code": {"$ne": code}}, {"_id": 0}):  # MBR4: un-reviewed rescues count too
        sets.append(photo_ids((await posters.assign(x, posters.poster_of(x)))[1]))
    used = {}
    for s in sets:
        for p in s:
            used[p] = used.get(p, 0) + 1
    hexes = [r["hex"] for r in b.get("roles") or [] if isinstance(r, dict) and r.get("hex")]
    pool = [p async for p in db.pictures.find({"status": "Approved", "room_class": {"$in": STRICT.get(b["hero_room"]) or CLASSES[b["hero_room"]]}, "id": {"$nin": exclude}, "reuse_blocked": {"$exists": False}, "palette": {"$exists": True}},
                                             {"_id": 0, "id": 1, "palette": 1, "mbr3_board": 1})]
    pool = sorted((p for p in pool if Q.palette_distance(p["palette"], hexes) <= posters.PAL_MAX), key=lambda p: Q.palette_distance(p["palette"], hexes))
    pool.sort(key=lambda p: (p.get("mbr3_board") != code, used.get(p["id"], 0) > 0))
    hero_use, use = await usage(skip_code=code)  # M5.7i: caps from what approved boards show, whatever pools list
    pool = [p for p in pool if use.get(p["id"], 0) < CAP]
    heroes = [p["id"] for p in pool if lum(p["palette"]) >= 85 and hero_use.get(p["id"], 0) < CAP][:8]
    for h in heroes:
        pl = [h] + [p["id"] for p in pool if p["id"] != h][:15]
        for t in [b["poster"]["template"]] + [x for x in PT.TEMPLATE_IDS if x != b["poster"]["template"]]:
            d = {**b, "poster_pool": pl, "poster": {**b["poster"], "template": t, "slots": {"hero": f"picture:{h}"}}}
            _, got, miss = await posters.assign(d, posters.poster_of(d))
            ids = photo_ids(got)
            if miss or got.get("hero", {}).get("picture_id") != h or any(len(ids & s) > 1 for s in sets) or not await compose_ok(got, hero_use, use):
                continue
            p = {**d["poster"], "version": b["poster"].get("version", 1) + 1}
            await db.boards.update_one({"code": code}, {"$set": {"poster_pool": pl, "poster": p, "mb23_status": "draft", "hidden": True,
                                                                 "mbr3_fix": {"excluded": exclude, "pool": len(pool), "template": t, "at": now_iso()}}})
            nb = await db.boards.find_one({"code": code}, {"_id": 0})
            await posters.enqueue(nb, posters.poster_of(nb), "MBR3 content fix: recomposed from correct-room pictures")
            print(json.dumps({"code": code, "recomposed": True, "template": t, "hero": h, "photos": sorted(ids), "pool": len(pool)}))
            return
    print(json.dumps({"code": code, "recomposed": False, "pool": len(pool)}))


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1], sys.argv[2].split(",") if len(sys.argv) > 2 else []))
