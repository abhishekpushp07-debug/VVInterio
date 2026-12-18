"""BC2c (CTO): portrait / square AI photos for room-board needs on the mbr6b switch/ledger/cap (₹800). Never under tests.
  python scripts/mbr6b_gen.py batch N NAME          → N images for the open needs (fillable boards, fewest needs first) → mbr6/NAME.json
  python scripts/mbr6b_gen.py sheet NAME            → review sheets at slot crop size → /tmp/m6b_NAME_*.jpg
  python scripts/mbr6b_gen.py decide NAME '{"i": "reason"}'  → listed = Rejected, the rest of the batch = Approved"""
import asyncio
import base64
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import vibe2_ai_gen as G  # noqa: E402
import mbr6b_ai as A  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

G.A = A  # store(): source / credit / licence / ledger kind of mbr6b
OUT = "/app/memory/product/mbr6"
ROOM = {"Living room": "Living"}
SHAPE = {"portrait": ((1024, 1536), "portrait 2:3 (vertical)"), "square": ((1024, 1024), "square 1:1"), "landscape": ((1536, 1024), "landscape 3:2")}
TRUTH = ("Exactly one WC if a toilet is shown, exactly one TV if a TV is shown, exactly one bed (or one bunk bed) — no duplicated fixtures. "
         "No exposed brick, no stone walls, no attic or sloped ceiling, no loft; a child's bed is a normal single bed or a bunk bed, never a loft bed. "
         "Fill the whole attached blank canvas edge to edge with the photograph and keep its exact shape.")


def shape(need):
    w, h = (int(v) for v in need.replace(" px", "").split("×"))
    a = w / h
    return "portrait" if a < 0.85 else "square" if a < 1.2 else "landscape"


def canvas(sh):
    buf = io.BytesIO()
    Image.new("RGB", SHAPE[sh][0], (236, 234, 230)).save(buf, "PNG")
    return base64.b64encode(buf.getvalue()).decode()


async def jobs(n):
    rows = json.load(open(f"{OUT}/needs.json"))["rows"]
    served = {p["mbr6b_need"] async for p in G.db.pictures.find({"mbr6b_need": {"$exists": True}, "status": {"$in": ["Approved", "Candidate"]}}, {"mbr6b_need": 1})}
    per = {}
    for r in rows:
        per.setdefault(r["board"], []).append(r)
    ok = [(c, rs) for c, rs in per.items() if all(r.get("kind", "room") in ("room", "flatlay") and r["need"] != "compose" and ROOM.get(r["room"], r["room"]) in G.SCENE for r in rs)]
    out = []
    for c, rs in sorted(ok, key=lambda kv: (len(kv[1]), kv[0])):
        out += [r for r in rs if f"{c}:{r['slot']}" not in served]
    return out[:n]


async def make(r, batch, k):
    b = await G.db.boards.find_one({"code": r["board"]}, {"_id": 0})
    room, sh = ROOM.get(r["room"], r["room"]), shape(r["need"])
    vb = await G.db.vibe_boards.find_one({"source_code": b["code"]}, {"_id": 0, "styles": 1}) or {}
    text = G.prompt(b, room, r["level"], None, k).replace("landscape 16:9", SHAPE[sh][1]) + " " + TRUTH
    try:
        data = await A.gen(text, f"{batch} {b['code']} {room} {r['slot']} {sh}", canvas(sh))
    except Exception as e:  # noqa: BLE001
        return {"board": b["code"], "slot": r["slot"], "error": str(e)[:200]}
    d = await G.store(data, b, room, r["level"], (vb.get("styles") or [None])[0], batch, text)
    await G.db.pictures.update_one({"id": d["id"]}, {"$set": {"mbr6b_need": f"{b['code']}:{r['slot']}", "mbr6b_shape": sh, "mbr6b_slot_need": r["need"], "phase": "mbr6b"}})
    return {"board": b["code"], "slot": r["slot"], "need": r["need"], "shape": sh, "picture_id": d["id"], "w": d["width"], "h": d["height"], "inr": d["vibe2_cost_inr"]}


async def batch(n, name):
    js = await jobs(n)
    await A.switch(True)
    out = []
    try:
        for k in range(0, len(js), 4):
            out += await asyncio.gather(*(make(r, name, k + j) for j, r in enumerate(js[k:k + 4])))
            print(json.dumps({"done": len(out), "last": out[-1]}), flush=True)
            if any("Budget reached" in x.get("error", "") for x in out):
                break
    finally:
        await A.switch(False)  # OFF when the batch ends, whatever happened
    json.dump({"made": out, "spend": await A.spend(), "at": G.now_iso()}, open(f"{OUT}/{name}.json", "w"), indent=1)
    print(json.dumps({"made": sum(1 for x in out if x.get("picture_id")), "errors": sum(1 for x in out if x.get("error")), **await A.spend()}))


async def sheet(name):
    from vibe1_review import fetch
    import vibe1_render as R
    made = [x for x in json.load(open(f"{OUT}/{name}.json"))["made"] if x.get("picture_id")]
    tiles = []
    for i, x in enumerate(made):
        p = await G.db.pictures.find_one({"id": x["picture_id"]}, {"_id": 0, "asset_id": 1, "focal": 1})
        w, h = (int(v) // 2 for v in x["need"].replace(" px", "").split("×"))
        k = 420 / max(w, h)
        im = R.crop(fetch(p["asset_id"]), round(w * k), round(h * k), p.get("focal"))
        ImageDraw.Draw(im).text((6, 6), f"{i} {x['board']} {x['slot']}", fill=(255, 0, 0))
        tiles.append(im)
    for s in range(0, len(tiles), 8):
        c = Image.new("RGB", (4 * 430, 2 * 430), "white")
        for j, im in enumerate(tiles[s:s + 8]):
            c.paste(im, ((j % 4) * 430, (j // 4) * 430))
        c.save(f"/tmp/m6b_{name}_{s // 8}.jpg", quality=75)
    print(json.dumps({"sheets": (len(tiles) + 7) // 8, "images": len(tiles), "dims": sorted({(x["w"], x["h"]) for x in made})}))


async def decide(name, rej):
    made = [x for x in json.load(open(f"{OUT}/{name}.json"))["made"] if x.get("picture_id")]
    for i, x in enumerate(made):
        why = rej.get(str(i))
        await G.db.pictures.update_one({"id": x["picture_id"]}, {"$set": {"status": "Rejected" if why else "Approved", "reject_reason": why, "mbr6b_review": "slot-crop review BC2c",
                                                                          "reviewed_at": G.now_iso()}})
    print(json.dumps({"batch": name, "passed": len(made) - len(rej), "rejected": len(rej)}))


if __name__ == "__main__":
    c = sys.argv[1]
    if c == "batch":
        asyncio.run(batch(int(sys.argv[2]), sys.argv[3]))
    elif c == "sheet":
        asyncio.run(sheet(sys.argv[2]))
    elif c == "decide":
        asyncio.run(decide(sys.argv[2], json.loads(sys.argv[3])))
