"""MB23 QA gate (preview only): automated checks, coverage, 60-board review sheets, then approve QA-passed boards.
python scripts/mb23_qa.py qa|sheets|approve   (needs EMERGENT_STORAGE_KEY in env for sheets)"""
import asyncio
import io
import json
import os
import sys
from collections import Counter

from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".env"))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from core import db  # noqa: E402

OUT = "/app/test_reports/mb23"


async def latest(code):
    return await db.poster_renders.find_one({"board_code": code}, {"_id": 0}, sort=[("rendered_at", -1)])


async def qa():
    boards = [b async for b in db.boards.find({"mb23": True}, {"_id": 0}).sort("code", 1)]
    cuts = {c["asset_id"]: c for c in [c async for c in db.board_cutouts.find({}, {"_id": 0})]}
    mats = {m["asset_id"]: m for m in [m async for m in db.board_materials.find({}, {"_id": 0})]}
    rows, heroes, hashes = [], Counter(), Counter()
    for b in boards:
        r = await latest(b["code"])
        if r and not b.get("mb23_hold") and str(r.get("version")) == str(b["poster"].get("version", 1)):
            heroes[(r.get("used") or {}).get("hero")] += 1
            hashes[r.get("content_hash")] += 1
        rows.append((b, r))
    res, cov = [], {}
    for b, r in rows:
        f = []
        if b.get("mb23_hold"):
            f.append(b["mb23_hold"])
        if not r or str(r.get("version")) != str(b["poster"].get("version", 1)):
            f.append("not rendered")
        else:
            q = r.get("qa") or {}
            f += [f"render {k}" for k in ("overflow", "empty", "broken") if q.get(k)]
            if heroes[(r.get("used") or {}).get("hero")] > 3:
                f.append("hero reused >3")
            if hashes[r.get("content_hash")] > 1:
                f.append("duplicate poster")
            refs = list((r.get("used") or {}).values())
            if len(refs) != len(set(refs)):
                f.append("same picture twice")
        if len([x for x in b.get("roles") or [] if isinstance(x, dict) and x.get("hex")]) < 5:
            f.append("palette < 5")
        if len(b.get("mood_words") or []) < 3:
            f.append("mood words < 3")
        for k in ("story", "level", "hero_room", "indian_touch"):
            if not b.get(k):
                f.append(f"no {k}")
        if not b.get("linked_designs"):
            f.append("no linked designs")
        res.append({"code": b["code"], "style": b["style"], "focus": b["hero_room"], "level": b["level"], "render": r and r["id"], "flaws": f})
        c = cov.setdefault(b["style"], {"rooms": set(), "cutouts": set(), "materials": set(), "foci": set()})
        c["rooms"].update(b.get("poster_pool") or [])
        c["foci"].add(b["hero_room"])
        for i in b.get("images") or []:
            (c["cutouts"] if i["asset_id"] in cuts else c["materials"] if i["asset_id"] in mats else set()).add(i["asset_id"])
        c["materials"].update(b.get("material_kit") or [])
        c["cutouts"].update(b.get("cutout_kit") or [])
    cov = {s: {k: len(v) for k, v in c.items()} for s, c in cov.items()}
    short = {s: c for s, c in cov.items() if c["rooms"] < 12 or c["cutouts"] < 8 or c["materials"] < 8}
    json.dump({"boards": res, "hero_max_reuse": max(heroes.values() or [0]), "coverage": cov, "coverage_short": short}, open(f"{OUT}/qa.json", "w"), indent=1)
    bad = [x for x in res if x["flaws"]]
    print("boards", len(res), "auto-QA flaws", len(bad), Counter(f for x in bad for f in x["flaws"]).most_common(6), "hero max", max(heroes.values() or [0]),
          "styles", len(cov), "coverage short", len(short))


def sample(res):
    r1 = set(json.load(open(f"{OUT}/review_sample_round1.json"))) if os.path.exists(f"{OUT}/review_sample_round1.json") else set()
    ok = [x for x in res if not x["flaws"] and x["code"] not in r1]  # round 2: a fresh 60, none seen in round 1
    pick, seen = [], set()
    for i, x in enumerate(ok):  # one per style, focus rotating, then Pooja / Foyer / Kids, then spread
        if x["style"] not in seen and (x["focus"] == ["Living room", "Master bedroom", "Dining", "Kitchen", "Kids room", "Study", "Foyer", "Pooja", "Bath", "Balcony"][len(seen) % 10] or i % 9 == 0):
            seen.add(x["style"])
            pick.append(x)
    for foc in ("Pooja", "Foyer", "Kids room"):
        pick += [x for x in ok if x["focus"] == foc and x not in pick][:4]
    pick += [x for x in ok[::7] if x not in pick]
    return pick[:60]


async def sheets():
    from PIL import Image, ImageDraw
    import storage
    res = json.load(open(f"{OUT}/qa.json"))["boards"]
    pick = sample(res)
    W, H, C = 360, 450, 4
    for s in range(0, len(pick), 12):
        part = pick[s:s + 12]
        sheet = Image.new("RGB", (C * W + 20, ((len(part) + C - 1) // C) * (H + 34) + 10), "white")
        d = ImageDraw.Draw(sheet)
        for i, x in enumerate(part):
            r = await db.poster_renders.find_one({"id": x["render"]}, {"_id": 0, "asset_id": 1})
            a = await db.assets.find_one({"id": r["asset_id"]}, {"_id": 0, "variants": 1})
            v = a["variants"].get("medium") or a["variants"].get("thumb") or a["variants"]["original"]
            im = Image.open(io.BytesIO(storage.get_object(v["path"])[0])).convert("RGB")
            im.thumbnail((W - 10, H - 10))
            px, py = 10 + (i % C) * W, 10 + (i // C) * (H + 34)
            sheet.paste(im, (px, py))
            d.text((px, py + H - 4), f"{x['code']}  {x['style'][:24]} · {x['focus']}", fill="black")
        sheet.save(f"{OUT}/review_sheet_{s // 12 + 1:02d}.jpg", quality=80)
    json.dump([x["code"] for x in pick], open(f"{OUT}/review_sample.json", "w"))
    print("sheets", (len(pick) + 11) // 12, "boards", len(pick))


async def approve():
    res = json.load(open(f"{OUT}/qa.json"))["boards"]
    flags = json.load(open(f"{OUT}/visual_flags.json"))
    ok = [x["code"] for x in res if not x["flaws"] and x["code"] not in flags]
    from mb23_boards import hexd
    rooms = {"Living room": ["living"], "Master bedroom": ["master_bedroom", "bedroom"], "Dining": ["dining"], "Kitchen": ["kitchen"], "Kids room": ["kids"],
             "Study": ["study"], "Foyer": ["foyer"], "Pooja": ["pooja"], "Bath": ["bathroom"], "Balcony": ["balcony"]}
    fams = [x async for x in db.boards.find({"type": {"$nin": ["editorial", "library", "design"]}, "collection": {"$ne": None}}, {"_id": 0, "collection": 1, "roles": 1})]
    async for b in db.boards.find({"mb23": True}, {"_id": 0, "code": 1, "roles": 1, "hero_room": 1}):
        hx = [r["hex"] for r in b["roles"]]
        fam = min(fams, key=lambda f: sum(min(hexd(h, r["hex"]) for r in f["roles"] if r.get("hex")) for h in hx))["collection"]
        on = b["code"] in ok
        await db.boards.update_one({"code": b["code"]}, {"$set": {"mb23_status": "approved" if on else "draft", "hidden": not on, "collection": fam, "rooms": rooms[b["hero_room"]]}})
    await db.board_needs.delete_many({})
    needs = json.load(open(f"{OUT}/needs_images.json"))
    needs += [{"style": b["style"], "focus": b["hero_room"], "why": b["mb23_hold"]} async for b in db.boards.find({"mb23": True, "mb23_hold": {"$exists": True}}, {"_id": 0})]
    if needs:
        await db.board_needs.insert_many([dict(x) for x in needs])
    await db.board_cutouts.update_many({"licence": {"$exists": False}}, {"$set": {"licence": "VV Interio own library photo"}})
    print("approved", len(ok), "kept draft", len(res) - len(ok))


if __name__ == "__main__":
    asyncio.run({"qa": qa, "sheets": sheets, "approve": approve}[sys.argv[1]]())
