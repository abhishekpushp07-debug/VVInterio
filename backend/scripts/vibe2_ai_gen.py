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
import vibe3_ai  # noqa: E402

if len(sys.argv) > 4 and sys.argv[4] == "mbr6":  # BC2 (REQ-1584): `batch N NAME mbr6` makes room-board needs on the mbr6 switch/ledger/cap
    import mbr6_ai
    A = mbr6_ai
if len(sys.argv) > 4 and sys.argv[4] == "vibe3":  # BC1c (REQ-1546): `batch N NAME vibe3` spends on the vibe3 switch/ledger/cap
    A = vibe3_ai
from core import db, now_iso  # noqa: E402
from media import make_asset  # noqa: E402

OUT = "/app/memory/product/vibe2"
LEVEL = {"royal": "luxurious, high-end finish", "modern": "modern, crisp contemporary finish", "minimal": "minimal, calm and uncluttered finish"}
SCENE = {
    "Kids room": ("kids", "a child's bedroom (age 6 to 10) in an Indian city apartment, unmistakably a child's room at a child's scale: a normal single bed on the floor (or a bunk bed) — never a loft bed or a bed raised over a desk — "
                          "with playful but refined bedding, a child-height study desk with a small chair and a desk lamp, low open shelves with wooden toys, a toy box, "
                          "wooden blocks, wooden vehicles and stacking toys only (no soft toys, plush animals, teddy bears or dolls of any kind), {kid_extra}, a soft play rug — refined, not an adult bedroom"),
    "Kitchen": ("kitchen_l", "a modular L-shaped kitchen in an Indian city apartment: counter with a built-in hob and chimney hood, a sink under a window, tall units, "
                             "a few brass and steel utensils, daylight — the kitchen only"),
    "Dining": ("dining", "the dining area of an Indian city apartment: a six-seater dining table with chairs, a pendant light above, a crockery unit, daylight"),
    "Living": ("living", "the living room of an Indian city apartment: {living_extra}, a coffee table, a TV wall unit with a blank screen, a rug, curtains, daylight"),
    "Master bedroom": ("master_bedroom", "the master bedroom of an Indian city apartment: a double bed with headboard, side tables with lamps, a wardrobe, curtains, calm"),
    "Bath": ("bath", "the bathroom of an Indian city apartment: a vanity with a counter basin and a plain mirror, a glass-partitioned shower with a health faucet beside the WC, "
                     "a high ventilator window or an exhaust fan, anti-skid floor tiles, a copper lota and a folded cotton towel; no bathtub, no towel radiator, no hotel toiletry trays or labelled bottles"),
    "Foyer": ("foyer", "the entrance foyer of an Indian city apartment: the main door with a digital lock, a shoe cabinet with a seat, a console with a bowl, a plain mirror, an urli with flowers"),
    "Study": ("study", "a home study in an Indian city apartment: a desk with a task lamp and an ergonomic chair, closed storage units and a few plain boxes, curtains, daylight"),
    "Balcony": ("balcony", "the balcony of a high-rise Indian city apartment: a railing with residential towers and the city skyline beyond, two compact chairs, a small table, potted plants"),
}
AVOID = ("No people, faces, hands or pets. No deities, idols, figurines, statues or sculptures of people or animals. No text, letters, numbers, posters with words, "
         "book titles, logos or brand names anywhere. No figurative art: plain abstract art or none. "
         "An apartment on the 20th floor or higher in an Indian city: any window shows only other tall residential towers and sky (the ground, trees below and any low buildings are not visible), or has sheer curtains drawn — "
         "never a garden, lawn, palms, sea, beach, hills, forest, fields, low-rise houses or a street close below; no pitched, tiled or red roofs anywhere in the view, no European buildings. Not a villa, hotel, showroom or café; no swimming pool. "
         "No radiators, towel heaters, panel heaters, fireplaces, chimney breasts, wood-burning stoves or flue pipes. No photographer, camera, person or office reflected in windows, mirrors or glass. No European (Schuko) round sockets — Indian modular switches and sockets only. Not a hotel: no toiletry trays, amenity bottles or stacked hotel towels. Exactly one of each fixture: one WC, one TV, one bed per bedroom — never duplicated or merged furniture. No red-brick European terraced houses in the view. No exposed brick or stone walls, no loft, no sloped attic ceiling, no exposed beams, "
         "no European casement or sash windows, no tiled roofs in the view; not European, Nordic or New York loft architecture. "
         "No books on shelves, no books with titles, magazines, cookbooks, brochures or papers; no dolls or toys with faces; no product labels or brand logos on bottles, hoods or appliances. "
         "Straight, undistorted lines. Not a render look: a real photograph.")


LIVING_EXTRA = ["an L-shaped sofa in a muted rust fabric", "a three-seater sofa in olive green with two accent chairs", "a low deep-blue sofa facing a pair of armchairs",
                "a cream boucle sofa with a terracotta lounge chair", "a charcoal sectional sofa in a corner layout", "a mustard sofa with a cane armchair"]
KID_EXTRA = ["a window-seat reading nook with cushions", "a small climbing wall with wooden holds", "a bunk bed with a guard rail and a short ladder", "a low art table with crayons in jars",
             "a canopy over the bed", "a wall of cubby shelves with baskets"]
VIEWS = ["eye-level wide view from the doorway", "corner view across the room toward the window", "symmetrical straight-on view", "view along the room with the window to one side"]


def prompt(b, room, level, t=None, k=0):
    roles = ", ".join(f"{r['name']} {r['hex']}" for r in (b.get("mb23_palette") or b.get("roles") or []) if isinstance(r, dict) and r.get("hex"))
    mats = ", ".join((b.get("materials") or [])[:5])
    scene = SCENE[room][1].replace("{kid_extra}", KID_EXTRA[k % len(KID_EXTRA)]).replace("{living_extra}", LIVING_EXTRA[k % len(LIVING_EXTRA)])
    fam = f" The look is {t['palette_family']} with {t['material_family']} as the hero material — do not default to ivory, gold and navy." if t else ""
    return (f"Photoreal interior photograph, landscape 16:9, {VIEWS[k % len(VIEWS)]}, natural light. {scene}. Style: {b.get('name')} — {LEVEL[level]}. "
            f"Materials to show clearly: {mats}. Colour palette (keep it dominant, in these exact colours): {roles}.{fam} A real home in India. {AVOID}")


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
           "vibe2_prompt": text, "vibe2_cost_inr": A.per_image(), "ai_ledger": A.KIND, "created_at": now_iso()}
    await db.pictures.insert_one(dict(doc))
    return doc


def targets(n):
    d = json.load(open(f"{OUT}/targets_now.json" if os.path.exists(f"{OUT}/targets_now.json") else f"{OUT}/targets.json"))
    need = {b["board"]: b["need"] for b in d["boards"]}
    dropped = set()
    for f, k in (("v27_boards.json", "dropped"), ("v28_boards.json", "dropped_v28")):
        if os.path.exists(f"{OUT}/{f}"):
            dropped |= {x.replace("VB-", "") for x in json.load(open(f"{OUT}/{f}")).get(k, [])}
    order = {"Kids room": 0, "Dining": 1, "Kitchen": 2}
    ts = sorted([r for r in d["targets"] if r["room"] in SCENE],  # V2.4 cont.: boards dropped in V2.7/V2.8 first, then Luxe, Kids, Dining, Kitchen; by boards unlocked
                key=lambda r: (-r["score"], r["level"] != "royal", order.get(r["room"], 3)) if A.KIND == "vibe3_image"  # BC1c: by boards unlocked under the AI-only rule
                else (-sum(1 for c in r["boards"] if c in dropped), r["level"] != "royal", order.get(r["room"], 3), -r["score"]))
    out = []
    for r in ts:
        r["boards"].sort(key=lambda c: need.get(c, 9))  # prompt from a board that needs just this one room
        for j in range(min(3, max(1, round(r["score"] / 5)))):  # an AI photo serves ≤ 6 boards: big targets get up to 3 photos, each from a different board
            out.append({**r, "boards": r["boards"][j % len(r["boards"]):] + r["boards"][:j % len(r["boards"])]})
    return out[:n]


def mbr6_jobs(n):
    """BC2: room-board needs — held boards with the fewest missing pictures first (each image unlocks the most boards); the board's own palette and materials."""
    rows = json.load(open("/app/memory/product/mbr6/needs.json"))["rows"]
    per = {}
    for r in rows:
        per.setdefault(r["board"], []).append(r)
    room = {"Living room": "Living"}

    def fill(r):  # a 1600×893 AI photo can fill the slot (≤ 25 % upscale, crop allowed)
        if r["need"] == "compose" or room.get(r["room"], r["room"]) not in SCENE:
            return False
        w, h = (int(x) for x in r["need"].replace(" px", "").split("×"))
        return h * 0.8 <= 893 and w * 0.8 <= min(1600, 893 * w / h)
    out = []
    for code, rs in sorted(((c, rs) for c, rs in per.items() if all(fill(r) for r in rs)), key=lambda kv: (len(kv[1]), kv[0])):
        for r in rs:
            rm = room.get(r["room"], r["room"])
            if rm not in SCENE:
                continue
            out.append({"rank": len(out) + 1, "level": r["level"], "room": rm, "palette_family": "exactly the board palette above",
                        "material_family": "the first listed material", "styles": [], "boards": [code], "slot": r["slot"]})
    return out[:n]


def vibe3_jobs(n):
    """BC1c: board bundles — boards closest to unlocking (fewest rooms short, own source row OK) get each missing room made from their own palette/materials."""
    import vibe2_targets as T
    d = json.load(open(f"{OUT}/targets_now.json"))
    fam = {c: (t["palette_family"], t["material_family"]) for t in d["targets"] for c in t["boards"]}
    order = {"Kids room": 0, "Dining": 1, "Kitchen": 2, "Living": 3, "Master bedroom": 4}
    bs = sorted([b for b in d["boards"] if b["source_ok"] and 1 <= b["need"] <= 3], key=lambda b: (b["need"], b["level"] != "royal", b["board"]))
    out = []
    for b in bs:
        rooms = sorted([r for r in b["missing"] if r in SCENE and r in T.ROOM_CLASS], key=lambda r: order.get(r, 9))[:b["need"]]
        if len(rooms) < b["need"]:
            continue
        pf, mf = fam.get(b["board"], ("light neutral", "plain"))
        out += [{"rank": len(out) + 1, "level": b["level"], "room": r, "palette_family": pf, "material_family": mf, "styles": [], "boards": [b["board"]]} for r in rooms]
    return out[:n]


async def make(r, batch, k=0):
    b = await db.boards.find_one({"code": r["boards"][0]}, {"_id": 0})
    vb = await db.vibe_boards.find_one({"source_code": b["code"]}, {"_id": 0, "styles": 1}) or {}
    style = next((s for s in r["styles"] if s in (vb.get("styles") or [])), (vb.get("styles") or r["styles"] or [None])[0])
    text = prompt(b, r["room"], r["level"], r, k)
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
            out += await asyncio.gather(*(make(r, batch, k + j) for j, r in enumerate(jobs[k:k + 4])))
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
        asyncio.run(run({"vibe3_image": vibe3_jobs, "mbr6_image": mbr6_jobs}.get(A.KIND, targets)(int(sys.argv[2])), f"vibe2_{sys.argv[3]}", sys.argv[3]))
