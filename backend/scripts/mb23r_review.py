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

OUT = os.environ.get("MB_ROUNDS", "/app/memory/product/mb23r/rounds")  # MBR2 writes its rounds to mbr2/rounds


async def states():
    import posters
    out = {}
    async for b in db.boards.find({"mb23": True}, {"_id": 0}).sort("code", 1):
        if b.get("mb23_hold"):
            out[b["code"]] = ("held", b["mb23_hold"], None)
            continue
        s = await posters.summary(b)
        out[b["code"]] = (s["status"], ", ".join(m if isinstance(m, str) else m.get("slot", "") for m in s["missing"] or []), (s["latest"] or {}).get("id"))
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
        rev = {"decision": "rejected" if rej else "approved", "reason": rej, "round": rnd["round"], "by": "builder visual review", "at": now_iso(), **({"phase": rnd["phase"]} if rnd.get("phase") else {})}
        await db.boards.update_one({"code": c, "mb23": True}, {"$set": {"mb23_review": rev, "mb23_status": rev["decision"], "hidden": bool(rej)}})
    print("approved", len(codes) - len(rejects), "rejected", len(rejects))


async def credits():
    """M1.2: every approved board gets the credit of every picture its current poster uses, and the poster's own palette."""
    import posters
    n, short = 0, []
    only = {"code": {"$in": os.environ["MB_CODES"].split(",")}} if os.environ.get("MB_CODES") else {"mbr2": {"$exists": True}} if os.environ.get("MBR2_ONLY") else {"mbr3": {"$exists": True}} if os.environ.get("MBR3_ONLY") else {}  # MBR2 / MBR3: never rewrite earlier approvals
    async for b in db.boards.find({"mb23": True, "mb23_status": "approved", **only}, {"_id": 0}):
        r = await db.poster_renders.find_one({"board_code": b["code"], "outdated": {"$ne": True}}, {"_id": 0, "id": 1, "used": 1}, sort=[("rendered_at", -1)])
        rows, missing = [], []
        for slot, ref in sorted((r or {}).get("used", {}).items()):
            kind, pid = ref.split(":", 1)
            if kind == "asset":  # material textures (Poly Haven CC0) and VV cut-outs carry their rights on the asset
                a = await db.assets.find_one({"id": pid}, {"_id": 0, "source": 1, "rights": 1})
                if a and a.get("rights"):
                    rows.append({"slot": slot, "asset_id": pid, "source": a["source"], "name": a["rights"].split(" — ")[-1], "url": None, "licence": a["rights"], "licence_url": None})
                else:
                    missing.append(slot)
                continue
            p = await db.pictures.find_one({"id": pid}, {"_id": 0, "source": 1, "credit": 1, "licence": 1})
            if not p or not (p.get("credit") or {}).get("name") or not (p.get("licence") or {}).get("label"):
                missing.append(slot)
                continue
            rows.append({"slot": slot, "picture_id": pid, "source": p["source"], "name": p["credit"]["name"], "url": p["credit"].get("url"), "licence": p["licence"]["label"], "licence_url": p["licence"].get("url")})
        pal = [{"name": c["name"], "hex": c["hex"], "role": c.get("role")} for c in posters.poster_of(b).get("palette") or []]
        await db.boards.update_one({"code": b["code"]}, {"$set": {"mb23_credits": rows, "mb23_palette": pal, "mb23_credit_render": (r or {}).get("id")}})
        n += 1
        if missing or not pal:
            short.append({"code": b["code"], "uncredited_slots": missing, "palette": len(pal)})
    print(json.dumps({"boards": n, "short": short}))


if __name__ == "__main__":
    asyncio.run({"status": status, "render": render, "sheets": sheets, "credits": credits}[sys.argv[1]]() if sys.argv[1] != "decide" else decide(sys.argv[2]))
