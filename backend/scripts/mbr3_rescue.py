"""MBR3 M3.3 (compose; copy of MBR2 R2.5 restricted to Pooja / Kitchen / Kids room / Study): rescue held MB23 boards with the reviewed pictures (now incl. approved AI-made photos) — composer rules unchanged: palette-matched pool of the focus room, hero in ≤3 boards
and bright enough, other photos not already shaping an approved / rescued board (two boards share ≤1 photo), no missing slot. A board that cannot be composed
honestly stays held. Rescued boards are fresh hidden drafts; their renders are queued through the studio API. python scripts/mbr3_rescue.py [dry]"""
import asyncio
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
import pictures_quality as Q  # noqa: E402
import posters  # noqa: E402
import posters_templates as PT  # noqa: E402
from core import db, now_iso  # noqa: E402
from scripts.mb23_boards import FOCI  # noqa: E402
from scripts.mbr2_needs import BLOCK, HERO_MAX, lum  # noqa: E402

CLASSES = dict(FOCI)
PHASE = os.environ.get("MBR_PHASE", "mbr3")  # MBR4 reuses this composer unchanged: MBR_PHASE=mbr4 MBR_ROOMS="Kids room,Balcony"
ROOMS = os.environ.get("MBR_ROOMS", "Pooja,Kitchen,Kids room,Study").split(",")


def photo_ids(got):
    return {v["picture_id"] for k, v in got.items() if isinstance(v, dict) and v.get("picture_id")}


async def main(dry):
    block = set()
    for f in BLOCK:
        block |= set(json.load(open(f)))
    pics = [p async for p in db.pictures.find({"status": {"$in": ["Approved", "Pre-approved"]}, "reuse_blocked": {"$exists": False}, "asset_id": {"$exists": True}, "palette": {"$exists": True},
                                               "reported": {"$ne": True}, "test_only": {"$ne": True}}, {"_id": 0, "id": 1, "room_class": 1, "palette": 1, "mbr3_board": 1})]
    pics = [p for p in pics if p["id"] not in block]
    hero_use, sets = {}, []
    async for b in db.boards.find({"mb23": True, "mb23_status": "approved"}, {"_id": 0, "poster": 1, "mb23_credits": 1}):
        h = ((b.get("poster") or {}).get("slots") or {}).get("hero", "")[8:]
        hero_use[h] = hero_use.get(h, 0) + 1
        sets.append({c["picture_id"] for c in b.get("mb23_credits") or [] if c.get("picture_id")})
    used = {}
    for s in sets:
        for p in s:
            used[p] = used.get(p, 0) + 1
    held = [b async for b in db.boards.find({"mb23": True, "mb23_hold": {"$exists": True}, "hero_room": {"$in": ROOMS}}, {"_id": 0}).sort("code", 1)]
    rescued, still = [], 0
    for b in held:
        hexes = [r["hex"] for r in (b.get("roles") or []) if isinstance(r, dict)]
        pool = sorted([p for p in pics if p.get("room_class") in CLASSES[b["hero_room"]] and Q.palette_distance(p["palette"], hexes) <= posters.PAL_MAX],
                      key=lambda p: Q.palette_distance(p["palette"], hexes))
        bright = 60 if b["hero_room"] == "Pooja" else 85
        pool.sort(key=lambda p: (p.get("mbr3_board") != b["code"], used.get(p["id"], 0) > 0))  # MBR3: this board's own new photos, then photos no approved board uses yet (stable: then by palette)
        heroes = [p["id"] for p in pool if hero_use.get(p["id"], 0) < HERO_MAX and lum(p["palette"]) >= bright][:6]
        others = [p["id"] for p in pool if not hero_use.get(p["id"]) and used.get(p["id"], 0) < 3]
        done = None
        for h in heroes:
            pl = [h] + [x for x in others if x != h][:15]
            for t in [b["poster"]["template"]] + [x for x in PT.TEMPLATE_IDS if x != b["poster"]["template"]]:
                d = {**b, "poster_pool": pl, "poster": {**b["poster"], "template": t, "slots": {"hero": f"picture:{h}"}}}
                _, got, miss = await posters.assign(d, posters.poster_of(d))
                ids = photo_ids(got)
                if miss or got.get("hero", {}).get("picture_id") != h or any(len(ids & s) > 1 for s in sets):
                    continue
                done = (d, ids, h)
                break
            if done:
                break
        if not done:
            still += 1
            continue
        d, ids, h = done
        sets.append(ids)
        hero_use[h] = hero_use.get(h, 0) + 1
        for p in ids:
            used[p] = used.get(p, 0) + 1
        rescued.append(b["code"])
        if dry:
            continue
        p = {**d["poster"], "version": (b.get("poster") or {}).get("version", 1) + 1}
        await db.boards.update_one({"code": b["code"]}, {"$set": {"poster_pool": d["poster_pool"], "poster": p, "mb23_status": "draft", "hidden": True, PHASE: "rescued",
                                                                  f"{PHASE}_rescued_at": now_iso(), f"{PHASE}_was_held": b["mb23_hold"]}, "$unset": {"mb23_hold": 1}})
    out = {"held_before": len(held), "rescued": len(rescued), "still_held": still, "codes": rescued, "dry": dry, "at": now_iso()}
    json.dump(out, open(f"/app/memory/product/{PHASE}/rescue" + ("_dry" if dry else "") + ".json", "w"), indent=1)
    print(json.dumps({k: v for k, v in out.items() if k != "codes"}))  # renders are queued through the studio API (POST /posters/boards/{code}/render)


if __name__ == "__main__":
    asyncio.run(main(len(sys.argv) > 1 and sys.argv[1] == "dry"))
