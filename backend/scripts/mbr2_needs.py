"""MBR2 R2.1: what each held MB23 board still needs, as count + kind (REQ-1120..1122). Read-only on boards; writes db.mbr2_held.
Rules = the MB23 composer's: hero from the board's own palette-matched, stored pool of its focus room, hero in ≤3 boards (REQ-1130) and bright enough;
other photos are fresh (not on an approved board) so two boards never share a look; tiles / cut-outs from the style's kits. python scripts/mbr2_needs.py"""
import asyncio
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
import posters  # noqa: E402
import posters_templates as PT  # noqa: E402
from core import db, now_iso  # noqa: E402

BLOCK = "/app/test_reports/mb23/blocked_pictures.json", "/app/test_reports/mb23/blocked_heroes.json"
HERO_MAX = 3


def lum(pal):
    tot = sum(c.get("share", 0) for c in pal) or 1
    return sum((0.299 * int(c["hex"][1:3], 16) + 0.587 * int(c["hex"][3:5], 16) + 0.114 * int(c["hex"][5:7], 16)) * c.get("share", 0) for c in pal) / tot


def plural(n, one, many=None):
    return f"{n} {one if n == 1 else (many or one + 's')}"


async def usage():
    hero, used = {}, {}
    async for b in db.boards.find({"mb23": True, "mb23_status": "approved"}, {"_id": 0, "poster": 1, "mb23_credits": 1}):
        h = ((b.get("poster") or {}).get("slots") or {}).get("hero", "")
        if h.startswith("picture:"):
            hero[h[8:]] = hero.get(h[8:], 0) + 1
        for c in b.get("mb23_credits") or []:
            if c.get("picture_id"):
                used[c["picture_id"]] = used.get(c["picture_id"], 0) + 1
    return hero, used


async def needs_of(b, hero_use, used, block, pal):
    t = (b.get("poster") or {}).get("template") or "arch_grid"
    slots = PT.spec(t)
    rooms = [s for s in slots if s["kind"] in ("room", "flatlay")]
    hs = next(s for s in slots if s["id"] == "hero")
    cands = [c for c in (await posters.candidates(b, live=False))["room"] if c.get("picture_id") and c["picture_id"] not in block]
    bright = 60 if b["hero_room"] == "Pooja" else 85
    heroes = [c for c in cands if hero_use.get(c["picture_id"], 0) < HERO_MAX and posters.fits(c, hs, 0.8) and lum(pal.get(c["picture_id"], [])) >= bright]
    hero = heroes[0]["picture_id"] if heroes else None
    fresh = [c for c in cands if c["picture_id"] != hero and not used.get(c["picture_id"]) and not hero_use.get(c["picture_id"])]
    out, room, style = [], b["hero_room"], b["style"]
    if not hero:
        out.append({"count": 1, "kind": "hero photo", "label": f"1 hero photo · {room} · {style}"})
    short = max(0, len(rooms) - 1 - len(fresh))
    if short:
        out.append({"count": short, "kind": "room photo", "label": f"{plural(short, 'more photo')} · {room} · {style}"})
    tiles = sum(1 for s in slots if s["kind"] == "tile") - len(b.get("material_kit") or [])
    if tiles > 0:
        mat = (posters._list(b.get("materials")) or ["material"])[0]
        out.append({"count": tiles, "kind": "material tile", "label": f"{plural(tiles, 'material tile')} · {mat}"})
    prods = sum(1 for s in slots if s["kind"] == "product") - len(b.get("cutout_kit") or [])
    if prods > 0:
        item = (posters._list(b.get("furniture")) or ["furniture"])[0]
        out.append({"count": prods, "kind": "cut-out", "label": f"{plural(prods, 'cut-out')} · {item}"})
    if not out:  # enough pictures exist, but every candidate already shapes another board's look (two boards share ≤1 photo)
        out.append({"count": 1, "kind": "room photo", "label": f"1 fresh photo · {room} · {style} (the others already lead other boards)"})
    return {"template": t, "room_slots": len(rooms), "candidates": len(cands), "hero_ok": bool(hero), "fresh": len(fresh), "needs": out}


async def main():
    block = set()
    for f in BLOCK:
        block |= set(json.load(open(f)))
    hero_use, used = await usage()
    pal = {p["id"]: p.get("palette") or [] async for p in db.pictures.find({"palette": {"$exists": True}}, {"_id": 0, "id": 1, "palette": 1})}
    rows = []
    async for b in db.boards.find({"mb23": True, "mb23_status": "draft", "mb23_hold": {"$exists": True}}, {"_id": 0}).sort("code", 1):
        n = await needs_of(b, hero_use, used, block, pal)
        rows.append({"code": b["code"], "style": b["style"], "level": b.get("level"), "hero_room": b["hero_room"], "hold": b["mb23_hold"], **n, "computed_at": now_iso()})
    await db.mbr2_held.delete_many({})
    if rows:
        await db.mbr2_held.insert_many([dict(r, id=r["code"]) for r in rows])
    kinds = {}
    for r in rows:
        for x in r["needs"]:
            kinds[x["kind"]] = kinds.get(x["kind"], 0) + x["count"]
    print(json.dumps({"held": len(rows), "need_totals": kinds, "hero_missing": sum(not r["hero_ok"] for r in rows)}))


if __name__ == "__main__":
    asyncio.run(main())
