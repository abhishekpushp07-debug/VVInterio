"""MBR3 M3.0–M3.2: AI-made photos for the open needs of held Pooja / Kitchen / Kids room / Study boards, through mbr3_ai (switch, QA1 block, ₹1,500 cap, ledger).
python scripts/mbr3_gen.py poc            → 8 Candidates (2 per room) + memory/product/mbr3/poc_sheet.jpg
python scripts/mbr3_gen.py bulk           → exactly the remaining open needs, Pooja → Kitchen → Kids room → Study (stops at "Budget reached")
python scripts/mbr3_gen.py sheet NAME     → contact sheet of the un-reviewed mbr3 Candidates (index → id in NAME.json)
python scripts/mbr3_gen.py apply FILE     → {"sheet": NAME, "reject": {"idx": "reason"}}: the rest of the sheet is approved"""
import asyncio
import io
import json
import os
import sys
import uuid

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
from PIL import Image, ImageDraw  # noqa: E402

import mbr3_ai as A  # noqa: E402
import pictures_quality as Q  # noqa: E402
from core import db, now_iso  # noqa: E402
from media import make_asset  # noqa: E402

OUT = "/app/memory/product/mbr3"
ROOMS = ["Pooja", "Kitchen", "Kids room", "Study"]
KITCHENS = ["kitchen_l", "kitchen_parallel", "kitchen_straight", "kitchen_u"]
SCENE = {
    "Pooja": ("pooja", "a compact pooja room / mandir unit in a city apartment: carved wooden or marble mandir cabinet with jaali panels, brass diya and bell, "
              "soft warm niche lighting, a low seat. Any deity is small, far back and softly lit — never a close-up face"),
    "Kitchen": (None, "a modular Indian apartment kitchen: quartz or granite counter, built-in hob with a chimney hood, steel sink, tall pantry units, "
                "a few brass and steel utensils, a window with daylight"),
    "Kids room": ("kids", "a child's bedroom in an Indian apartment: single or bunk bed, study desk with chair, open shelves and wardrobe, a soft rug, "
                  "tidy and playful, plain toys"),
    "Study": ("study", "a home study in an Indian apartment: work desk with a task chair, bookshelves with plain-spined books, a reading chair and lamp, "
              "daylight from a window"),
}
AVOID = ("No people, no hands, no pets. No text, letters, numbers, posters with words, logos or brand names anywhere. No festival decorations, "
         "no rangoli, no garlands, no diya rows, no fairy lights. Straight, undistorted furniture and lines. Not a render look: a real photograph.")


def prompt(b, room):
    roles = ", ".join(f"{r['name']} {r['hex']} ({r['role'].lower()})" for r in b.get("roles") or [] if isinstance(r, dict) and r.get("hex"))
    return (f"Photoreal interior photograph, landscape 4:3, eye-level wide view, natural light. {SCENE[room][1]}. Style: {b['style']} ({b.get('level') or 'modern'} finish). "
            f"Colour palette (keep it dominant): {roles}. A real home in India. {AVOID}")


async def store(data, b, room, batch, i, text):
    img = Q.load(data)
    m = Q.metrics(img)
    big = img.convert("RGB")
    if max(big.size) < 1600:  # composer slots want ≥ 1024 px at 0.8 tolerance; a little LANCZOS headroom
        k = 1600 / max(big.size)
        big = big.resize((round(big.size[0] * k), round(big.size[1] * k)), Image.LANCZOS)
    buf = io.BytesIO()
    big.save(buf, "JPEG", quality=90)
    asset = await asyncio.to_thread(make_asset, "pictures/ai", f"pictures/ai/{uuid.uuid4().hex}", buf.getvalue(), "image/jpeg", {"picture": {"kind": "ai", "board": b["code"]}})
    asset.update({"audience": "Private", "rights": "VV-owned (AI-generated)", "classification": "vv ai"})
    await db.assets.replace_one({"id": asset["id"]}, asset, upsert=True)
    rc = SCENE[room][0] or KITCHENS[i % len(KITCHENS)]
    hexes = [r["hex"] for r in b.get("roles") or [] if isinstance(r, dict) and r.get("hex")]
    w, h = big.size
    doc = {"id": uuid.uuid4().hex[:12], "source": A.SOURCE, "source_id": asset["id"], "asset_id": asset["id"], "title": f"AI-made {room.lower()} · {b['style']}", "width": w, "height": h,
           "stored": {"w": w, "h": h}, "room_class": rc, "room_conf": 1.0, "style": None, "style_tags": [b["style"]], "level_fit": [b.get("level")] if b.get("level") else [],
           "kind": "ai", "palette": m["palette"], "focal": m["focal"], "phash": m["phash"], "size_class": Q.size_class(w, h), "angle": "wide",
           "licence": A.LICENCE, "credit": A.CREDIT, "status": "Candidate", "rank": 5, "batch_id": batch, "mbr3_board": b["code"], "mbr3_room": room,
           "mbr3_prompt": text, "mbr3_cost_inr": A.per_image(), "mbr3_pal_d": round(Q.palette_distance(m["palette"], hexes), 3) if hexes else None, "created_at": now_iso()}
    await db.pictures.insert_one(dict(doc))
    return doc


async def make(b, room, batch, i):
    text = prompt(b, room)
    try:
        data = await A.gen(text, f"{batch} {b['code']} {room}")
    except Exception as e:  # noqa: BLE001
        return {"board": b["code"], "error": str(e)[:200]}
    d = await store(data, b, room, batch, i, text)
    return {"board": b["code"], "room": room, "id": d["id"], "pal_d": d["mbr3_pal_d"], "inr": d["mbr3_cost_inr"]}


async def held(room):
    rows = {r["code"]: r async for r in db.mbr2_held.find({"hero_room": room}, {"_id": 0})}
    return [(b, rows[b["code"]]) async for b in db.boards.find({"code": {"$in": list(rows)}, "mb23_hold": {"$exists": True}}, {"_id": 0}).sort("code", 1)]


async def poc():
    out = []
    for room in ROOMS:
        for i, (b, _) in enumerate((await held(room))[:2]):
            out.append(await make(b, room, "mbr3_poc", i))
            print(json.dumps(out[-1]), flush=True)
    json.dump(out, open(f"{OUT}/poc.json", "w"), indent=1)
    print(json.dumps(await A.spend()))


async def bulk():
    out, stop = [], None
    for room in ROOMS:
        jobs = []
        for b, r in await held(room):
            want = sum(n["count"] for n in r["needs"] if n["kind"] in ("hero photo", "room photo"))
            have = await db.pictures.count_documents({"mbr3_board": b["code"], "status": {"$in": ["Candidate", "Approved"]}})
            jobs += [(b, k) for k in range(have, want)]
        for k in range(0, len(jobs), 4):
            res = await asyncio.gather(*(make(b, room, "mbr3", i) for b, i in jobs[k:k + 4]))
            out += res
            stop = next((x["error"] for x in res if "Budget reached" in x.get("error", "")), None)
            print(json.dumps({"room": room, "done": len(out), "last": res[-1]}), flush=True)
            if stop:
                break
        if stop:
            break
    json.dump({"made": out, "stopped": stop, "spend": await A.spend(), "at": now_iso()}, open(f"{OUT}/bulk_{now_iso()[:16].replace(':', '')}.json", "w"), indent=1)
    print(json.dumps({"made": sum(1 for x in out if x.get("id")), "errors": sum(1 for x in out if x.get("error")), "stopped": stop, **await A.spend()}))


async def topup(codes, n):
    """M3.2 top-up: n more photos for held boards the dry-run rescue could not fill (the needs count assumed fewer distinct photos than the overlap rule wants)."""
    out = []
    jobs = [(b, k) async for b in db.boards.find({"code": {"$in": codes}, "mb23_hold": {"$exists": True}}, {"_id": 0}).sort("code", 1) for k in range(n)]
    for k in range(0, len(jobs), 4):
        res = await asyncio.gather(*(make(b, b["hero_room"], "mbr3", i + 1) for b, i in jobs[k:k + 4]))
        out += res
        if any("Budget reached" in x.get("error", "") for x in res):
            break
    json.dump({"topup": codes, "made": out, "spend": await A.spend(), "at": now_iso()}, open(f"{OUT}/topup_{now_iso()[:16].replace(':', '')}.json", "w"), indent=1)
    print(json.dumps({"made": sum(1 for x in out if x.get("id")), "errors": sum(1 for x in out if x.get("error")), **await A.spend()}))


def sheet(name, q=None):
    from pymongo import MongoClient

    from storage import get_object
    d = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    rows = list(d.pictures.find(q or {"batch_id": {"$regex": "^mbr3"}, "status": "Candidate"}, {"_id": 0, "id": 1, "asset_id": 1, "mbr3_board": 1, "mbr3_room": 1, "mbr3_pal_d": 1}).sort("created_at", 1))
    cell, cols = 360, 6
    im = Image.new("RGB", (cols * cell, ((len(rows) + cols - 1) // cols) * (cell * 3 // 4 + 28)), "white")
    dr, idx = ImageDraw.Draw(im), {}
    for n, r in enumerate(rows):
        a = d.assets.find_one({"id": r["asset_id"]}, {"_id": 0, "variants": 1})
        t = Image.open(io.BytesIO(get_object(a["variants"]["card"]["path"])[0])).convert("RGB")
        t.thumbnail((cell - 6, cell * 3 // 4 - 6))
        x, y = (n % cols) * cell, (n // cols) * (cell * 3 // 4 + 28)
        im.paste(t, (x + 3, y + 3))
        dr.text((x + 4, y + cell * 3 // 4 + 4), f"{n} {r['mbr3_board']} {r['mbr3_room']} d={r['mbr3_pal_d']}", fill="black")
        idx[str(n)] = r["id"]
    im.save(f"{OUT}/{name}.jpg", quality=80)
    json.dump(idx, open(f"{OUT}/{name}.json", "w"))
    print(json.dumps({"sheet": name, "pictures": len(rows)}))


def apply(f):
    from pymongo import MongoClient
    d = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    dec = json.load(open(f))
    idx = json.load(open(f"{OUT}/{dec['sheet']}.json"))
    ok = rej = 0
    for i, pid in idx.items():
        why = dec.get("reject", {}).get(i)
        d.pictures.update_one({"id": pid}, {"$set": {"status": "Rejected" if why else "Approved", "mbr3_review": {"decision": "rejected" if why else "approved", "reason": why,
                                                                                                                    "sheet": dec["sheet"], "at": now_iso()}}})
        ok, rej = ok + (not why), rej + bool(why)
    print(json.dumps({"sheet": dec["sheet"], "approved": ok, "rejected": rej}))


if __name__ == "__main__":
    a = sys.argv[1]
    if a in ("poc", "bulk"):
        asyncio.run({"poc": poc, "bulk": bulk}[a]())
    elif a == "topup":
        asyncio.run(topup(sys.argv[2].split(","), int(sys.argv[3])))
    else:
        {"sheet": sheet, "apply": apply}[a](sys.argv[2])
