"""MBR4 M4.3: AI-made photos for the remaining held boards (any room, worst-covered first) through mbr3_ai with phase "mbr4"
(Owner switch "mbr4", QA1 block, ₹1,500 cap shared with MBR3, ledger). Same model, credit, bans and store as MBR3.
python scripts/mbr4_gen.py poc                 → 2 Candidates each for Kids room, Balcony, Foyer, Bath
python scripts/mbr4_gen.py bulk ROOM,ROOM [CODES] → the open needs of those rooms' held boards (optionally only CODES), in order (stops at "Budget reached")
python scripts/mbr4_gen.py topup CODES N       → N more photos for each listed held board
python scripts/mbr4_gen.py view NAME [QUERY]   → full-size review pages, two pictures per page (index → id in NAME.json)
python scripts/mbr4_gen.py apply FILE          → {"sheet": NAME, "reject": {"idx": "reason"}}: the rest is approved"""
import asyncio
import io
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mbr3_gen as G  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

import mbr3_ai as A  # noqa: E402
from core import now_iso  # noqa: E402

PHASE = os.environ.get("MBR_PHASE", "mbr4")  # MBR5 reuses this script unchanged: MBR_PHASE=mbr5 (switch, ledger kind, batch ids, output folder)
OUT = f"/app/memory/product/{PHASE}"
G.SCENE.update({
    "Kids room": ("kids", "clearly a child's bedroom (age 5 to 10) in an Indian apartment: a small single or bunk bed with bright playful bedding, a child-height study desk "
                          "and chair, low open shelves with plain toys and picture books, a soft rug, cheerful wall colour, plain walls with no drawings, charts or calendars — unmistakably a kid's room, not an adult bedroom"),
    "Balcony": ("balcony", "an Indian apartment balcony: railing with a city or garden view, potted plants and a terracotta tulsi planter, a small cane or metal "
                           "bistro set or a swing, outdoor floor tiles, daylight"),
    "Foyer": ("foyer", "the entrance foyer of an Indian apartment just inside the main door: a shoe cabinet or console with a mirror above, a small bench, an urli bowl "
                       "with flowers, wall lights, a clean floor — the entrance only, no living room in view"),
    "Bath": ("bath", "a bathroom in an Indian apartment: wall-hung WC, vanity with basin and mirror, glass shower partition, anti-skid floor tiles, a towel rail, "
                     "a copper lota, daylight from a ventilator; plain unbranded sanitaryware"),
    "Master bedroom": ("master_bedroom", "a master bedroom in an Indian apartment: a double bed with headboard and block-print bedcover, side tables with lamps, "
                                         "a wardrobe, curtains, a calm grown-up room"),
    "Dining": ("dining", "a dining area in an Indian apartment: a four or six seater dining table with chairs, a pendant light above, a crockery unit, a brass thali set"),
    "Living room": ("living", "a living room in an Indian apartment: sofa with cushions, a coffee table, a TV wall unit with no screen content, a rug, curtains, daylight"),
})


async def make(b, room, batch, i):
    text = G.prompt(b, room)
    try:
        data = await A.gen(text, f"{batch} {b['code']} {room}", phase=PHASE)
    except Exception as e:  # noqa: BLE001
        return {"board": b["code"], "error": str(e)[:200]}
    d = await G.store(data, b, room, batch, i, text)
    return {"board": b["code"], "room": room, "id": d["id"], "pal_d": d["mbr3_pal_d"], "inr": d["mbr3_cost_inr"]}


async def run(jobs, batch, name):
    out = []
    for k in range(0, len(jobs), 4):
        res = await asyncio.gather(*(make(b, room, batch, i) for b, room, i in jobs[k:k + 4]))
        out += res
        print(json.dumps({"done": len(out), "last": res[-1]}), flush=True)
        if any("Budget reached" in x.get("error", "") for x in res):
            break
    json.dump({"made": out, "spend": await A.spend(), "at": now_iso()}, open(f"{OUT}/{name}_{now_iso()[:16].replace(':', '')}.json", "w"), indent=1)
    print(json.dumps({"made": sum(1 for x in out if x.get("id")), "errors": sum(1 for x in out if x.get("error")), **await A.spend()}))


async def poc():
    rooms, n = (("Master bedroom", "Living room", "Dining", "Kitchen"), 1) if PHASE == "mbr5" else (("Kids room", "Balcony", "Foyer", "Bath"), 2)
    jobs = [(b, room, i) for room in rooms for i, (b, _) in enumerate((await G.held(room))[:n])]
    await run(jobs, f"{PHASE}_poc", "poc")


async def bulk(rooms, only=None):
    jobs = []
    for room in rooms:
        for b, r in await G.held(room):
            if only and b["code"] not in only:
                continue
            want = sum(n["count"] for n in r["needs"] if n["kind"] in ("hero photo", "room photo"))
            have = await G.db.pictures.count_documents({"mbr3_board": b["code"], "status": {"$in": ["Candidate", "Approved"]}})
            jobs += [(b, room, k) for k in range(have, want)]
    await run(jobs, PHASE, "bulk")


async def topup(codes, n):
    jobs = [(b, b["hero_room"], k + 1) async for b in G.db.boards.find({"code": {"$in": codes}, "mb23_hold": {"$exists": True}}, {"_id": 0}).sort("code", 1) for k in range(n)]
    await run(jobs, PHASE, "topup")


def view(name, q=None):
    from pymongo import MongoClient

    from storage import get_object
    d = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    rows = list(d.pictures.find(q or {"batch_id": {"$regex": f"^{PHASE}"}, "status": "Candidate"}, {"_id": 0, "id": 1, "asset_id": 1, "mbr3_board": 1, "mbr3_room": 1}).sort("created_at", 1))
    per = int(os.environ.get("VIEW_PER", "2"))  # VIEW_PER=4: 2×2 pages, each picture at 640 px
    idx, W = {}, 1024 if per == 2 else 640
    for p in range(0, len(rows), per):
        ims = []
        for n, r in enumerate(rows[p:p + per], p):
            a = d.assets.find_one({"id": r["asset_id"]}, {"_id": 0, "variants": 1, "path": 1})
            src = (a.get("variants") or {}).get("large", {}).get("path") or a.get("path")
            t = Image.open(io.BytesIO(get_object(src)[0])).convert("RGB")
            t = t.resize((W, round(t.size[1] * W / t.size[0])))
            c = Image.new("RGB", (W, t.size[1] + 22), "white")
            c.paste(t, (0, 22))
            ImageDraw.Draw(c).text((4, 4), f"{n} {r['mbr3_board']} {r['mbr3_room']}", fill="black")
            ims.append(c)
            idx[str(n)] = r["id"]
        if per == 2:
            page = Image.new("RGB", (W, sum(i.size[1] for i in ims)), "white")
            y = 0
            for i in ims:
                page.paste(i, (0, y))
                y += i.size[1]
        else:
            h = max(i.size[1] for i in ims)
            page = Image.new("RGB", (2 * W, 2 * h), "white")
            for k, i in enumerate(ims):
                page.paste(i, ((k % 2) * W, (k // 2) * h))
        page.save(f"{OUT}/{name}_{p // per:02d}.jpg", quality=85)
    json.dump(idx, open(f"{OUT}/{name}.json", "w"))
    print(json.dumps({"sheet": name, "pictures": len(rows), "pages": -(-len(rows) // per)}))


def apply(f):
    G.OUT = OUT
    G.apply(f)


if __name__ == "__main__":
    a = sys.argv[1]
    if a == "poc":
        asyncio.run(poc())
    elif a == "bulk":
        asyncio.run(bulk(sys.argv[2].split(","), sys.argv[3].split(",") if len(sys.argv) > 3 else None))
    elif a == "topup":
        asyncio.run(topup(sys.argv[2].split(","), int(sys.argv[3])))
    elif a == "view":
        view(sys.argv[2], json.loads(sys.argv[3]) if len(sys.argv) > 3 else None)
    else:
        apply(sys.argv[2])
