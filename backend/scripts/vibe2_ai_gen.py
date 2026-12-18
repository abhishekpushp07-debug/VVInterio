"""VIBE2 V2.3/V2.4: AI-made photos for the remaining gap targets, through vibe2_ai (switch "vibe2" turned ON for the batch and OFF when it ends,
₹1,500 own cap, ledger kind vibe2_image, never under tests). Same model/path as MBR5; credit "AI-made for VV Interio"; tagged AI-made.
  python scripts/vibe2_ai_gen.py poc            → 10 images on the top remaining targets (one each) → vibe2/ai_poc.json (review with vibe2_free.py sheets/decide … ai_poc)
  python scripts/vibe2_ai_gen.py batch N NAME   → N more images over the remaining targets (V2.4, only after root's go)"""
import asyncio
import io
import json
import os
import sys
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(os.path.dirname(HERE), ".env"))
from PIL import Image  # noqa: E402

import pictures_quality as Q  # noqa: E402
import vibe2_ai as A  # noqa: E402
from core import db, now_iso  # noqa: E402
from media import make_asset  # noqa: E402

OUT = "/app/memory/product/vibe2"
LEVEL = {"royal": "luxurious, high-end finish", "modern": "modern, crisp contemporary finish", "minimal": "minimal, calm and uncluttered finish"}
SCENE = {
    "Kids room": ("kids", "a child's bedroom (age 5 to 10) in an Indian city apartment: a single or bunk bed with playful bedding, a child-height study desk and chair, "
                          "low open shelves with plain toys and plain-spined picture books, a soft rug, plain walls — unmistakably a kid's room, not an adult bedroom"),
    "Kitchen": ("kitchen_l", "a modular L-shaped kitchen in an Indian city apartment: counter with a built-in hob and chimney hood, a sink under a window, tall units, "
                             "a few brass and steel utensils, daylight — the kitchen only"),
    "Dining": ("dining", "the dining area of an Indian city apartment: a six-seater dining table with chairs, a pendant light above, a crockery unit, daylight"),
    "Living": ("living", "the living room of an Indian city apartment: sofa with cushions, a coffee table, a TV wall unit with a blank screen, a rug, curtains, daylight"),
    "Master bedroom": ("master_bedroom", "the master bedroom of an Indian city apartment: a double bed with headboard, side tables with lamps, a wardrobe, curtains, calm"),
}
AVOID = ("No people, faces, hands or pets. No deities, idols or religious objects. No text, letters, numbers, posters with words, logos or brand names anywhere. "
         "No figurative art: plain abstract art or none. Inside an apartment — not a villa, hotel, showroom or café; no swimming pool. "
         "Straight, undistorted lines. Not a render look: a real photograph.")


def prompt(b, room, level):
    roles = ", ".join(f"{r['name']} {r['hex']}" for r in (b.get("mb23_palette") or b.get("roles") or []) if isinstance(r, dict) and r.get("hex"))
    mats = ", ".join((b.get("materials") or [])[:5])
    return (f"Photoreal interior photograph, landscape 16:9, eye-level wide view, natural light. {SCENE[room][1]}. Style: {b.get('name')} — {LEVEL[level]}. "
            f"Materials to show clearly: {mats}. Colour palette (keep it dominant): {roles}. A real home in India. {AVOID}")


async def store(data, b, room, level, style, batch, text):
    img = Q.load(data)
    m = Q.metrics(img)
    big = img.convert("RGB")
    if max(big.size) < 1600:
        k = 1600 / max(big.size)
        big = big.resize((round(big.size[0] * k), round(big.size[1] * k)), Image.LANCZOS)
    buf = io.BytesIO()
    big.save(buf, "JPEG", quality=90)
    asset = await asyncio.to_thread(make_asset, "pictures/ai", f"pictures/ai/{uuid.uuid4().hex}", buf.getvalue(), "image/jpeg", {"picture": {"kind": "ai", "board": b["code"], "phase": "vibe2"}})
    asset.update({"audience": "Private", "rights": "VV-owned (AI-generated)", "classification": "vv ai"})
    await db.assets.replace_one({"id": asset["id"]}, asset, upsert=True)
    w, h = big.size
    doc = {"id": uuid.uuid4().hex[:12], "source": A.SOURCE, "source_id": asset["id"], "asset_id": asset["id"],
           "title": f"AI-made {room.lower()} · {b.get('name')} · {', '.join((b.get('materials') or [])[:4])}", "width": w, "height": h, "stored": {"w": w, "h": h},
           "room_class": SCENE[room][0], "room_conf": 1.0, "style": style, "style_tags": [style], "level_fit": [level], "materials": (b.get("materials") or [])[:5],
           "tags": ["AI-made"], "ai_made": True, "kind": "ai", "palette": m["palette"], "focal": m["focal"], "phash": m["phash"], "size_class": Q.size_class(w, h), "angle": "wide",
           "licence": A.LICENCE, "credit": A.CREDIT, "status": "Candidate", "rank": 5, "batch_id": batch, "vibe2": "ai", "vibe2_board": b["code"], "vibe2_room": room,
           "vibe2_prompt": text, "vibe2_cost_inr": A.per_image(), "created_at": now_iso()}
    await db.pictures.insert_one(dict(doc))
    return doc


def targets(n):
    d = json.load(open(f"{OUT}/targets_now.json" if os.path.exists(f"{OUT}/targets_now.json") else f"{OUT}/targets.json"))
    need = {b["board"]: b["need"] for b in d["boards"]}
    out = [r for r in d["targets"] if r["room"] in SCENE][:n]
    for r in out:
        r["boards"].sort(key=lambda c: need.get(c, 9))  # prompt from a board that needs just this one room
    return out


async def make(r, batch):
    b = await db.boards.find_one({"code": r["boards"][0]}, {"_id": 0})
    vb = await db.vibe_boards.find_one({"source_code": b["code"]}, {"_id": 0, "styles": 1}) or {}
    style = next((s for s in r["styles"] if s in (vb.get("styles") or [])), (vb.get("styles") or r["styles"] or [None])[0])
    text = prompt(b, r["room"], r["level"])
    try:
        data = await A.gen(text, f"{batch} {b['code']} {r['room']}")
    except Exception as e:  # noqa: BLE001
        return {"target": r["rank"], "board": b["code"], "error": str(e)[:200]}
    d = await store(data, b, r["room"], r["level"], style, batch, text)
    return {"target": r["rank"], "board": b["code"], "room": r["room"], "picture_id": d["id"], "inr": d["vibe2_cost_inr"]}


async def run(jobs, batch, name):
    await A.switch(True)
    out = []
    try:
        for k in range(0, len(jobs), 4):
            out += await asyncio.gather(*(make(r, batch) for r in jobs[k:k + 4]))
            print(json.dumps({"done": len(out), "last": out[-1]}), flush=True)
            if any("Budget reached" in x.get("error", "") for x in out):
                break
    finally:
        await A.switch(False)  # REQ-1534: OFF when the batch ends, whatever happened
    man = [{"picture_id": x["picture_id"], "room": x["room"], "boards": [f"VB-{x['board']}"]} for x in out if x.get("picture_id")]
    json.dump({"picked": man, "made": out, "spend": await A.spend(), "at": now_iso()}, open(f"{OUT}/{name}.json", "w"), indent=1)
    print(json.dumps({"made": len(man), "errors": sum(1 for x in out if x.get("error")), **await A.spend()}))


if __name__ == "__main__":
    c = sys.argv[1]
    if c == "poc":
        asyncio.run(run(targets(10), "vibe2_poc", "ai_poc"))
    elif c == "batch":
        asyncio.run(run(targets(int(sys.argv[2])), f"vibe2_{sys.argv[3]}", sys.argv[3]))
