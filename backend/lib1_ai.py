"""LIB1 paid pass (Owner switch lib1; LIB1 total hard cap ₹1,000, warning at ₹800; never in tests). The AI reads vibe boards (products with
category, room fit and crop box) and library photos (kind, category, rooms, style, material, tags). Resumable: every answer is written as soon
as it arrives; a restart skips what is done. Pauses for /tmp/lib1_pause and the HJ2 finisher window. Stops cleanly when the key runs dry."""
import asyncio
import base64
import io
import json
import os
import random
import re
import subprocess
import time
import uuid
from datetime import datetime, timedelta, timezone

from PIL import Image

import taxonomy as tx
from core import db, now_iso

CAP_INR, WARN_INR = 1000.0, 800.0
KINDS_AI = ["lib1_tag", "lib1_board"]
CATS = [k for k in tx.T if k != "other"]
ROOMS = sorted({r for v in tx.T.values() for r in v[3]})
PHOTO = """Classify this interior-design library image. Answer JSON only:
{{"kind": one of {kinds}, "category": one of {cats} or null (products only), "rooms": up to 2 of {rooms}, "style": short style or null,
"material": up to 2 materials (empty if unsure), "tags": up to 6 short lowercase tags, "confidence": 0..1}}
"technical" = construction drawings, CAD, spec sheets. "off_topic" = not a home interior (aircraft, food, shops, offices, greetings)."""
BOARD = """This is an interior-design mood board: a collage of room photos plus a colour palette. The board's own product list is:
{names}
Find each listed product INSIDE the photos (it is usually part of a room photo) and draw a tight box around that one product.
Also add any other clearly visible key product (sofa, chair, table, bed, lamp, chandelier, rug, cabinet...) up to 12 in total.
Answer JSON only: {{"products": [{{"name": the listed name when it matches, else a short name, "category": one of {cats},
"rooms": up to 3 of {rooms}, "box_2d": [ymin, xmin, ymax, xmax] on a 0-1000 scale of the whole board, "confidence": 0..1}}]}}
Never box the palette swatches, text or a whole collage tile when the product is only part of it."""


class Stop(Exception):
    pass


async def spent():
    r = await db.ai_calls.aggregate([{"$match": {"kind": {"$in": KINDS_AI}}}, {"$group": {"_id": None, "inr": {"$sum": "$cost_inr"}, "n": {"$sum": 1}}}]).to_list(1)
    return (round(r[0]["inr"], 2), r[0]["n"]) if r else (0.0, 0)


def busy():
    if os.path.exists("/tmp/lib1_pause"):
        return True
    now = datetime.now(timezone.utc)
    for w in subprocess.run(["pgrep", "-af", "hj2_finish.py"], capture_output=True, text=True).stdout.split():
        try:
            d = datetime.fromisoformat(w)
        except ValueError:
            continue
        if d - timedelta(minutes=15) <= now <= d + timedelta(minutes=90):
            return True
    return False


async def call(kind, prompt, data, side=512, max_tokens=400):
    """One vision call, costed from the real prompt / answer size. Raises Stop for the switch, the cap or an empty key."""
    from emergentintegrations.llm.chat import ImageContent, LlmChat, UserMessage
    import hj1
    import paid_ai
    import diskguard
    await diskguard.wait("LIB1 AI")
    if not await paid_ai.is_on("lib1"):
        raise Stop(paid_ai.paused_message("lib1"))
    if (await spent())[0] >= CAP_INR - 2:
        raise Stop("LIB1 AI cap reached (₹1,000)")
    small, im = io.BytesIO(), Image.open(io.BytesIO(data)).convert("RGB")
    im.thumbnail((side, side))
    im.save(small, "JPEG", quality=82)
    t = time.time()
    chat = LlmChat(api_key=os.environ["EMERGENT_LLM_KEY"], session_id=uuid.uuid4().hex, system_message="You are a careful catalogue editor. JSON only.").with_model("gemini", hj1.MODEL).with_params(max_tokens=max_tokens)
    try:
        out = await chat.send_message(UserMessage(text=prompt, file_contents=[ImageContent(base64.b64encode(small.getvalue()).decode())]))
    except Exception as e:  # noqa: BLE001
        msg = str(e).lower()
        if any(w in msg for w in ("budget", "balance", "insufficient", "quota", "402")):
            raise Stop("Universal Key balance ran out — everything done so far is kept")
        await db.ai_calls.insert_one({"id": uuid.uuid4().hex, "kind": kind, "model": hj1.MODEL, "ok": False, "cost_inr": 0.0, "error": str(e)[:200], "at": now_iso()})
        return {}, 0.0
    tiles = 258 * max(1, (im.width // 384 + 1) * (im.height // 384 + 1)) if side > 768 else 258
    inr = ((len(prompt) / 4 + tiles + 40) * hj1.PRICE_USD[0] + (len(out or "") / 3.5) * hj1.PRICE_USD[1]) / 1e6 * hj1.USD_INR
    await db.ai_calls.insert_one({"id": uuid.uuid4().hex, "kind": kind, "model": hj1.MODEL, "ok": bool(out), "cost_inr": round(inr, 5), "ms": int(1000 * (time.time() - t)), "at": now_iso()})
    m = re.search(r"\{.*\}", out or "", re.S)
    try:
        got = json.loads(m.group(0)) if m else {}
    except ValueError:
        got = {}
    if not got and out:
        got = {"_raw": out[:2000]}
    if kind == "lib1_board" and isinstance(got, dict):
        got["_text"] = (out or "")[:6000]
    return got, inr


def clean_photo(got):
    import lib1
    k = got.get("kind") if got.get("kind") in lib1.KINDS else None
    c = got.get("category") if got.get("category") in tx.T else None
    s = lambda v, n: [x.strip().lower() for x in v or [] if isinstance(x, str) and x.strip()][:n]  # noqa: E731
    return {"kind": k, "category": c if k == "product" else None, "rooms": [x for x in got.get("rooms") or [] if x in ROOMS][:2], "style": got.get("style"),
            "material": s(got.get("material"), 2), "tags": s(got.get("tags"), 6), "conf": float(got.get("confidence") or 0)}


def clean_board(got, w, h):
    out = []
    for p in got.get("products") or []:
        b = p.get("box_2d") or [] if isinstance(p, dict) else []
        if b and isinstance(b[0], list):  # Gemini sometimes nests the box
            b = b[0]
        if not isinstance(p, dict) or not p.get("name") or len(b) != 4:
            continue
        y0, x0, y1, x1 = [max(0, min(1000, int(v))) for v in b]
        if y1 - y0 < 30 or x1 - x0 < 30:
            continue
        cat = p.get("category") if p.get("category") in tx.T else tx.of(p["name"])
        out.append({"name": str(p["name"])[:60], "category": cat, "rooms": [r for r in p.get("rooms") or [] if r in ROOMS][:3] or (tx.rooms(cat)[:3] if cat else []),
                    "box": [x0 * w // 1000, y0 * h // 1000, x1 * w // 1000, y1 * h // 1000], "conf": float(p.get("confidence") or 0)})
    return out


async def board_sources():
    """Every board picture: latest poster render per board (Boards + Inspiration → Boards + newer subtabs) and each Home vibe board."""
    seen = {}
    async for a in db.assets.find({"source": "poster"}, {"_id": 0, "id": 1, "meta.poster": 1, "created_at": 1}).sort("created_at", 1):
        code = ((a.get("meta") or {}).get("poster") or {}).get("board")
        if code:
            seen[code] = {"board": code, "asset_id": a["id"], "source": "poster"}
    out = list(seen.values())
    async for v in db.vibe_boards.find({}, {"_id": 0, "id": 1, "render.asset_id": 1}):
        if (v.get("render") or {}).get("asset_id"):
            out.append({"board": v["id"].removeprefix("VB-"), "asset_id": v["render"]["asset_id"], "source": "vibe board"})
    tests = set(await db.boards.distinct("code", {"test_only": True}))
    return [s for s in out if s["board"] not in tests]


async def asset_bytes(aid):
    from storage import get_object
    a = await db.assets.find_one({"id": aid}, {"_id": 0, "variants": 1}) or {}
    v = a.get("variants") or {}
    p = (v.get("large") or v.get("original") or v.get("card") or {}).get("path")
    return get_object(p)[0] if p else None


async def read_board(s, pilot=False):
    try:
        data = await asset_bytes(s["asset_id"])
    except Exception:  # noqa: BLE001
        data = None
    if not data:
        return None
    b = await db.boards.find_one({"code": s["board"]}, {"_id": 0, "furniture": 1, "lighting": 1, "decor": 1, "name": 1, "title": 1}) or {}
    names = (b.get("furniture") or []) + (b.get("lighting") or []) + (b.get("decor") or [])
    w, h = Image.open(io.BytesIO(data)).size
    got, inr = await call("lib1_board", BOARD.format(cats=json.dumps(CATS), rooms=json.dumps(ROOMS), names="\n".join(f"- {n}" for n in names[:40]) or "(none)"), data, side=1280, max_tokens=6000)
    doc = {**s, "products": clean_board(got, w, h), "raw": got.get("_raw") or got.get("_text"), "w": w, "h": h, "board_items": names, "inr": round(inr, 5), "pilot": pilot, "v": 2, "at": now_iso()}
    await db.lib1_board_ai.update_one({"asset_id": s["asset_id"]}, {"$set": doc}, upsert=True)
    return doc


async def read_photo(r, pilot=False):
    from storage import get_object
    import lib1
    try:
        data = get_object(r["path"])[0]
    except Exception:  # noqa: BLE001  — the file is missing from both stores; skip it, never pay for it
        await db.lib1_ai_photos.update_one({"id": r["id"]}, {"$set": {"id": r["id"], "unreadable": True, "at": now_iso()}}, upsert=True)
        return None
    got, inr = await call("lib1_tag", PHOTO.format(kinds=json.dumps(lib1.KINDS), cats=json.dumps(CATS), rooms=json.dumps(ROOMS))
                          + f"\nIts current title (may be empty or wrong): {(r.get('title') or '')[:80]!r}", data)
    ai = clean_photo(got) if got and "_raw" not in got else None
    if ai:
        await db.lib1_ai_photos.update_one({"id": r["id"]}, {"$set": {"id": r["id"], "ai": ai, "inr": round(inr, 5), "pilot": pilot, "at": now_iso()}}, upsert=True)
    return ai


PHOTO_Q = {"owned": True, "ai": {"$exists": False}, "path": {"$nin": [None, ""]}, "w": {"$gte": 160}, "h": {"$gte": 160}, "sources": {"$nin": ["Board crop"]}, "test_only": {"$ne": True}}


async def pilot():
    """Seed 4: 100 library photos + 20 boards (≥ 5 newer subtabs, ≥ 5 Inspiration → Boards). Answers kept apart (lib1_ai_*, pilot) — nothing re-filed yet."""
    import paid_ai
    ids = [r["id"] async for r in db.lib1_inventory.find(PHOTO_Q, {"_id": 0, "id": 1}).sort("id", 1)]
    photos = random.Random(4).sample(ids, 100)
    src = sorted(await board_sources(), key=lambda s: (s["board"], s["source"]))
    insp = set(await db.boards.distinct("code", {"mb23_status": "approved", "hidden": {"$ne": True}}))
    newer = [s for s in src if not s["board"].startswith("MB-")]
    rnd = random.Random(4)
    pick = rnd.sample(newer, 6) + rnd.sample([s for s in src if s["board"] in insp and s["source"] == "poster"], 6)
    pick += rnd.sample([s for s in src if s not in pick], 20 - len(pick))
    json.dump({"photos": photos, "boards": [s["asset_id"] for s in pick]}, open("/app/memory/product/lib1/ai_pilot_pick.json", "w"))
    await db.paid_ai_switch.update_one({"id": "owner"}, {"$set": {"lib1": True}}, upsert=True)
    stop, nb, np_ = None, 0, 0
    try:
        for s in pick:
            if not await db.lib1_board_ai.find_one({"asset_id": s["asset_id"], "v": 2}):  # resumable (v2 prompt)
                nb += bool(await read_board(s, pilot=True))
        for i in photos:
            if await db.lib1_ai_photos.find_one({"id": i}):
                continue
            r = await db.lib1_inventory.find_one({"id": i}, {"_id": 0, "id": 1, "path": 1, "title": 1})
            np_ += bool(await read_photo(r, pilot=True))
    except Stop as e:
        stop = str(e)
    finally:
        await db.paid_ai_switch.update_one({"id": "owner"}, {"$set": {"lib1": False}}, upsert=True)
    return {"boards": nb, "photos": np_, "stopped": stop, "spent_inr": (await spent())[0], "switch_on": await paid_ai.is_on("lib1")}


async def board_pilot():
    """The same 20 boards again with the v2 prompt (known item names, find them inside the photos)."""
    import paid_ai
    pick = json.load(open("/app/memory/product/lib1/ai_pilot_pick.json"))["boards"]
    src = {s["asset_id"]: s for s in await board_sources()}
    await db.paid_ai_switch.update_one({"id": "owner"}, {"$set": {"lib1": True}}, upsert=True)
    stop, n = None, 0
    try:
        for aid in pick:
            if not await db.lib1_board_ai.find_one({"asset_id": aid, "v": 2, "products.0": {"$exists": True}}):
                n += bool(await read_board(src[aid], pilot=True))
    except Stop as e:
        stop = str(e)
    finally:
        await db.paid_ai_switch.update_one({"id": "owner"}, {"$set": {"lib1": False}}, upsert=True)
    return {"boards": n, "stopped": stop, "spent_inr": (await spent())[0], "switch_on": await paid_ai.is_on("lib1")}


if __name__ == "__main__":
    import sys
    print(asyncio.run({"pilot": pilot, "board_pilot": board_pilot}[sys.argv[1]]()), flush=True)
