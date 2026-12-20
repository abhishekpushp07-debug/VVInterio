"""VB1 look-alikes — verify step (paid, Owner switch lib1, inside the LIB1 ₹1,000 cap; this step hard-stops at ₹60). For each named-tile board item,
one cheap vision call sees its top-3 free CLIP candidates (curation_env/vb1_la_cands.py) side by side, numbered, and answers per candidate whether
it is the same kind of product as the item name, matching its colour / material words. The best "yes" with confidence ≥ 0.8 is accepted as an
'ai_lookalike' (a library look-alike — never the board's own crop). → db.vb1_lookalikes, read by roomplan.board_pictures (SEL1 / VB1).
  pilot: 50 items, seed 5 → vb1/lookalike_sheet.png/.json        all: the rest        Never run by tests."""
import asyncio
import io
import json
import random
import sys
from datetime import datetime, timezone

from PIL import Image, ImageDraw, ImageFont

import lib1_ai
from core import db, now_iso

STEP_CAP, MIN_CONF = 60.0, 0.8
OUT = "/app/memory/product/vb1/"
PROMPT = """Three numbered product photos (1, 2, 3, left to right). The product we need is: "{name}".
For EACH photo: is it the same kind of product as "{name}", also matching any colour and material words in that name?
Answer JSON only: {{"answers": [{{"n": 1, "yes": true|false, "conf": 0.0-1.0}}, {{"n": 2, ...}}, {{"n": 3, ...}}]}}"""


def font(n):
    try:
        return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", n)
    except OSError:
        return ImageFont.load_default()


async def tile(aid, side=384):
    data = await lib1_ai.asset_bytes(aid)
    im = Image.open(io.BytesIO(data)).convert("RGB") if data else Image.new("RGB", (side, side), "#ddd")
    im.thumbnail((side, side))
    t = Image.new("RGB", (side, side), "white")
    t.paste(im, ((side - im.width) // 2, (side - im.height) // 2))
    return t


async def strip(cands):
    tiles = [await tile(c["asset_id"]) for c in cands]
    s = Image.new("RGB", (384 * len(tiles), 384), "white")
    d = ImageDraw.Draw(s)
    for i, t in enumerate(tiles):
        s.paste(t, (384 * i, 0))
        d.rectangle([384 * i + 6, 6, 384 * i + 52, 52], fill="#c0392b")
        d.text((384 * i + 18, 10), str(i + 1), fill="white", font=font(32))
    return s


async def verify(it):
    s = await strip(it["cands"])
    b = io.BytesIO()
    s.save(b, "JPEG", quality=85)
    got, inr = await lib1_ai.call("vb1_lookalike", PROMPT.format(name=it["name"]), b.getvalue(), side=768, max_tokens=120)
    ans = {int(a.get("n") or 0): a for a in (got.get("answers") or []) if isinstance(a, dict)}
    best = None
    for n, c in enumerate(it["cands"], 1):
        a = ans.get(n) or {}
        conf = float(a.get("conf") or 0)
        if a.get("yes") is True and conf >= MIN_CONF and (best is None or conf > best[1]):
            best = (c, conf)
    doc = {"key": it["key"], "name": it["name"], "category": it["category"], "boards": it["boards"], "cands": it["cands"], "answers": [ans.get(n) for n in (1, 2, 3)],
           "ok": bool(best), "asset_id": best[0]["asset_id"] if best else None, "lib_id": best[0]["lib_id"] if best else None, "conf": best[1] if best else None,
           "method": "ai_lookalike", "label": "look-alike (library)", "cost_inr": round(inr, 5), "at": now_iso()}
    await db.vb1_lookalikes.update_one({"key": it["key"]}, {"$set": doc}, upsert=True)
    return doc


async def sheet(docs, name):
    rows = []
    for d in docs:
        s = await strip(d["cands"])
        s = s.resize((s.width // 2, s.height // 2))
        r = Image.new("RGB", (560 + 192 * 3, 192), "white")
        dr = ImageDraw.Draw(r)
        dr.text((10, 20), d["name"][:46], fill="black", font=font(18))
        dr.text((10, 52), d["category"], fill="#666", font=font(14))
        dr.text((10, 80), " ".join(f"{i + 1}:{'Y' if (a or {}).get('yes') else 'n'}{(a or {}).get('conf', '')}" for i, a in enumerate(d["answers"])), fill="#333", font=font(14))
        dr.text((10, 120), "ACCEPTED" if d["ok"] else "name tile", fill="#1e8449" if d["ok"] else "#999", font=font(18))
        r.paste(s, (560, 0))
        if d["ok"]:
            i = next(i for i, c in enumerate(d["cands"]) if c["asset_id"] == d["asset_id"])
            dr.rectangle([560 + 192 * i, 0, 560 + 192 * i + 191, 191], outline="#1e8449", width=6)
        rows.append(r)
    for p in range(0, len(rows), 25):
        part = rows[p:p + 25]
        im = Image.new("RGB", (part[0].width, 192 * len(part)), "white")
        for i, r in enumerate(part):
            im.paste(r, (0, 192 * i))
        im.save(f"{OUT}{name}_{p // 25 + 1}.png", optimize=True)


async def run(mode):
    cands = json.load(open("/tmp/vb1_la_cands.json"))
    pilot = random.Random(5).sample(cands, min(50, len(cands)))
    todo = pilot if mode == "pilot" else [c for c in cands if c["key"] not in {p["key"] for p in pilot}]
    done = {d["key"] async for d in db.vb1_lookalikes.find({}, {"_id": 0, "key": 1})}
    spent, docs = 0.0, []
    for it in todo:
        if it["key"] in done:
            docs.append(await db.vb1_lookalikes.find_one({"key": it["key"]}, {"_id": 0}))
            continue
        if spent >= STEP_CAP - 0.5:
            print("step cap ₹60 reached — stopped")
            break
        try:
            d = await verify(it)
        except lib1_ai.Stop as e:
            print("stopped:", e)
            break
        spent += d["cost_inr"]
        docs.append(d)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
    rep = {"mode": mode, "items": len(docs), "accepted": sum(d["ok"] for d in docs), "spent_inr": round(spent, 3), "at": stamp,
           "changed": [{"key": d["key"], "ok": d["ok"], "asset_id": d["asset_id"]} for d in docs]}
    import os
    os.makedirs(OUT + "diffs", exist_ok=True)
    json.dump(rep, open(f"{OUT}diffs/{stamp}-lookalike-{mode}.json", "w"), indent=1)
    if mode == "pilot":
        json.dump([{k: d[k] for k in ("name", "category", "ok", "conf", "answers", "cands", "asset_id")} for d in docs], open(OUT + "lookalike_sheet.json", "w"), indent=1)
        await sheet(docs, "lookalike_sheet")
    print(json.dumps({k: v for k, v in rep.items() if k != "changed"}))


if __name__ == "__main__":
    asyncio.run(run(sys.argv[1] if len(sys.argv) > 1 else "pilot"))
