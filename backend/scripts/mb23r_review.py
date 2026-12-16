"""MB23R review (preview only, no paid AI): render state, contact sheets in rounds of 60, decisions with reasons, visibility.
python scripts/mb23r_review.py status|render|sheets|decide <round.json>"""
import asyncio
import io
import json
import os
import sys
from collections import Counter

from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".env"))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from core import db, now_iso  # noqa: E402

OUT = "/app/memory/product/mb23r/rounds"


async def states():
    import posters
    out = {}
    async for b in db.boards.find({"mb23": True}, {"_id": 0}).sort("code", 1):
        if b.get("mb23_hold"):
            out[b["code"]] = ("held", b["mb23_hold"], None)
            continue
        s = await posters.summary(b)
        out[b["code"]] = (s["status"], ", ".join(s["missing"] or []), (s["latest"] or {}).get("id"))
    return out


async def status():
    s = await states()
    print(json.dumps(Counter(v[0] for v in s.values())))


async def render():
    import posters
    n = 0
    for code, (st, _, _) in (await states()).items():
        if st in ("Outdated", "Not rendered", "failed"):
            b = await db.boards.find_one({"code": code}, {"_id": 0})
            await posters.enqueue(b, posters.poster_of(b), "MB23R review render")
            n += 1
    print("queued", n)


async def sheets():
    """Rounds of 60 over every Ready, not-yet-decided board; 30 per sheet."""
    from PIL import Image, ImageDraw
    import storage
    os.makedirs(OUT, exist_ok=True)
    s = await states()
    done = {b["code"] async for b in db.boards.find({"mb23": True, "mb23_review": {"$exists": True}}, {"_id": 0, "code": 1})}
    todo = [(c, v[2]) for c, v in s.items() if v[0] == "Ready" and c not in done]
    start = len([f for f in os.listdir(OUT) if f.startswith("round_") and f.endswith(".json")]) + 1
    W, H, C = 300, 375, 6
    for k in range(0, len(todo), 60):
        rnd = start + k // 60
        part = todo[k:k + 60]
        json.dump([c for c, _ in part], open(f"{OUT}/round_{rnd:02d}.json", "w"))
        for h in range(0, len(part), 30):
            half = part[h:h + 30]
            sheet = Image.new("RGB", (C * W + 10, ((len(half) + C - 1) // C) * (H + 22) + 10), "white")
            d = ImageDraw.Draw(sheet)
            for i, (code, rid) in enumerate(half):
                r = await db.poster_renders.find_one({"id": rid}, {"_id": 0, "asset_id": 1})
                a = await db.assets.find_one({"id": r["asset_id"]}, {"_id": 0, "variants": 1})
                v = a["variants"].get("medium") or a["variants"].get("thumb") or a["variants"]["original"]
                im = Image.open(io.BytesIO(storage.get_object(v["path"])[0])).convert("RGB")
                im.thumbnail((W - 8, H - 8))
                px, py = 6 + (i % C) * W, 6 + (i // C) * (H + 22)
                sheet.paste(im, (px, py))
                b = await db.boards.find_one({"code": code}, {"_id": 0, "style": 1, "hero_room": 1})
                d.text((px, py + H - 6), f"{code} {b['style'][:20]} · {b['hero_room']}", fill="black")
            sheet.save(f"{OUT}/round_{rnd:02d}_{h // 30 + 1}.jpg", quality=78)
    print("rounds", (len(todo) + 59) // 60, "boards", len(todo), "from round", start)


async def decide(path):
    """round file → {code: reason} rejects; every other board in the round is approved. Reasons are kept on the board."""
    rnd = json.load(open(path))
    codes, rejects = rnd["codes"], rnd["rejects"]
    for c in codes:
        rej = rejects.get(c)
        rev = {"decision": "rejected" if rej else "approved", "reason": rej, "round": rnd["round"], "by": "builder visual review", "at": now_iso()}
        await db.boards.update_one({"code": c, "mb23": True}, {"$set": {"mb23_review": rev, "mb23_status": rev["decision"], "hidden": bool(rej)}})
    print("approved", len(codes) - len(rejects), "rejected", len(rejects))


if __name__ == "__main__":
    asyncio.run({"status": status, "render": render, "sheets": sheets}[sys.argv[1]]() if sys.argv[1] != "decide" else decide(sys.argv[2]))
