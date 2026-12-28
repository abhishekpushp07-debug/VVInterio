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
import bookfonts  # noqa: E402 — PDFX: bundled fonts

CAP_INR, WARN_INR = 1000.0, 800.0
KINDS_AI = ["lib1_tag", "lib1_board", "vb1_lookalike"]  # VB1 look-alike verify counts toward the same ₹1,000 cap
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


BOARD3 = """This is an interior-design mood board. Its picture tiles are outlined in red and numbered T1, T2, … (the numbers are ours, not part of the board).
The board's own product list, numbered:
{names}
For EVERY listed product you can see — including small ones (lamps, pendants, vases, cushions, planters, art) — first pick the tile that shows it,
then draw a tight box around that one product inside the tile. You may also add up to 4 clearly visible key products that are not listed, as
"unlisted:<category>". Choose item ONLY from the listed numbers or "unlisted:<category>". Answer JSON only:
{{"items": [{{"item": <listed number> or "unlisted:<category from {cats}>", "tile": <tile number>, "box_2d": [ymin, xmin, ymax, xmax] on a 0-1000 scale of the WHOLE image, "confidence": 0..1}}]}}
Never box the palette swatches or text."""


TILE4 = """This is ONE picture tile cut from an interior-design mood board. The board's own product list, numbered:
{names}
Box EVERY listed product you can clearly see in this tile — including small ones (lamps, pendants, vases, cushions, planters, art) — and up to 4
other clearly visible key products as "unlisted:<category from {cats}>". Answer JSON only:
{{"items": [{{"item": <listed number> or "unlisted:<category>", "box_2d": [ymin, xmin, ymax, xmax] on a 0-1000 scale of THIS tile, "confidence": 0..1}}]}}
If nothing listed is visible, return only the unlisted ones (or an empty list)."""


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


async def call(kind, prompt, data, side=512, max_tokens=400, switch="lib1", cap_fn=None):
    """One vision call, costed from the real prompt / answer size. Raises Stop for the switch, the cap or an empty key."""
    from emergentintegrations.llm.chat import ImageContent, LlmChat, UserMessage
    import hj1
    import paid_ai
    import diskguard
    await diskguard.wait("LIB1 AI")
    if switch and not await paid_ai.is_on(switch):  # switch None = the Owner's explicit "Read now"
        raise Stop(paid_ai.paused_message(switch))
    if cap_fn:  # LIB1-LIVE: its own monthly cap
        if msg := await cap_fn():
            raise Stop(msg)
    elif (await spent())[0] >= CAP_INR - 2:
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
        got = json.loads(repair(m.group(0))) if m else {}
    except ValueError:
        got = {}
    if not got and out:
        got = {"_raw": out[:2000]}
    if kind.endswith("_board") and isinstance(got, dict):
        got["_text"] = (out or "")[:6000]
    return got, inr


def repair(t):
    """Gemini sometimes closes a box array with '}' — make it valid JSON again."""
    return re.sub(r"(\[\s*-?\d+\s*,\s*-?\d+\s*,\s*-?\d+\s*,\s*-?\d+\s*)\}", r"\1]", t)


def items3(got, names, w, h):
    prods = []
    for it in got.get("items") or []:
        if not isinstance(it, dict):
            continue
        ref = str(it.get("item") or "").strip()
        if ref.isdigit() and 1 <= int(ref) <= len(names):
            name, listed, cat = names[int(ref) - 1], True, tx.of(names[int(ref) - 1])
        elif ref.startswith("unlisted:") and ref[9:].strip() in tx.T:
            name, listed, cat = tx.label(ref[9:].strip()), False, ref[9:].strip()
        else:
            continue
        one = clean_board({"products": [{"name": name, "category": cat, "box_2d": it.get("box_2d"), "confidence": it.get("confidence")}]}, w, h)
        if one:
            prods.append({**one[0], "listed": listed, "item_no": int(ref) if listed else None, "tile": it.get("tile")})
    return prods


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
        try:
            y0, x0, y1, x1 = [max(0, min(1000, int(float(v)))) for v in b]
        except (TypeError, ValueError):  # a malformed box (e.g. "T2") is skipped, never a crash
            continue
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


async def read_board(s, pilot=False, kind="lib1_board", **ck):
    try:
        data = await asset_bytes(s["asset_id"])
    except Exception:  # noqa: BLE001
        data = None
    if not data:
        return None
    b = await db.boards.find_one({"code": s["board"]}, {"_id": 0, "furniture": 1, "lighting": 1, "decor": 1, "name": 1, "title": 1}) or {}
    names = (b.get("furniture") or []) + (b.get("lighting") or []) + (b.get("decor") or [])
    w, h = Image.open(io.BytesIO(data)).size
    got, inr = await call(kind, BOARD.format(cats=json.dumps(CATS), rooms=json.dumps(ROOMS), names="\n".join(f"- {n}" for n in names[:40]) or "(none)"), data, side=1280, max_tokens=6000, **ck)
    doc = {**s, "products": clean_board(got, w, h), "raw": got.get("_raw") or got.get("_text"), "w": w, "h": h, "board_items": names, "inr": round(inr, 5), "pilot": pilot, "v": 2, "at": now_iso()}
    await db.lib1_board_ai.update_one({"asset_id": s["asset_id"]}, {"$set": doc}, upsert=True)
    return doc


def tiles_of(im):
    """Free tile detection: connected regions that differ from the paper colour (photos on a cream/white board), kept when ≥ 2 % of the
    board and mostly filled (a photo, not text). Pure numpy + PIL (no scipy in the app)."""
    import numpy as np
    from PIL import ImageFilter
    sc = 200 / max(im.size)
    g = im.convert("L").resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))))
    a = np.asarray(g).astype(int)
    edge = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]])
    m = np.abs(a - int(np.median(edge))) > 12
    m = np.asarray(Image.fromarray((m * 255).astype("uint8")).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(3))) > 0
    H, W = m.shape
    seen = np.zeros_like(m)
    out = []
    for y0 in range(H):
        for x0 in range(W):
            if not m[y0, x0] or seen[y0, x0]:
                continue
            st, xs, ys, cnt = [(y0, x0)], [], [], 0
            seen[y0, x0] = True
            while st:
                y, x = st.pop()
                xs.append(x)
                ys.append(y)
                cnt += 1
                for yy, xx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                    if 0 <= yy < H and 0 <= xx < W and m[yy, xx] and not seen[yy, xx]:
                        seen[yy, xx] = True
                        st.append((yy, xx))
            bx = (min(xs), min(ys), max(xs) + 1, max(ys) + 1)
            area = (bx[2] - bx[0]) * (bx[3] - bx[1])
            if area >= 0.02 * H * W and cnt >= 0.6 * area:
                out.append(tuple(int(v / sc) for v in bx))
    return sorted(out, key=lambda b: (b[1] // 40, b[0]))[:24]


def marks(data):
    """Set-of-marks: FIX1 tile detection (free), thin red numbered outlines on the copy we send. → (jpeg bytes, tiles, w, h)."""
    from PIL import ImageDraw, ImageFont
    im = Image.open(io.BytesIO(data)).convert("RGB")
    tiles = tiles_of(im) or [(0, 0, im.width, im.height)]
    d = ImageDraw.Draw(im)
    f = bookfonts.pil("DejaVuSans-Bold.ttf", max(14, im.width // 45))
    for i, (x0, y0, x1, y1) in enumerate(tiles):
        d.rectangle([x0, y0, x1, y1], outline=(230, 30, 30), width=max(2, im.width // 600))
        d.rectangle([x0, y0, x0 + 4 * f.size, y0 + int(1.3 * f.size)], fill=(230, 30, 30))
        d.text((x0 + 4, y0 + 2), f"T{i + 1}", font=f, fill="white")
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=88)
    return buf.getvalue(), tiles, im.width, im.height


async def read_board3(s, pilot=True):
    data = await asset_bytes(s["asset_id"])
    b = await db.boards.find_one({"code": s["board"]}, {"_id": 0, "furniture": 1, "lighting": 1, "decor": 1}) or {}
    names = ((b.get("furniture") or []) + (b.get("lighting") or []) + (b.get("decor") or []))[:40]
    sent, tiles, w, h = await asyncio.to_thread(marks, data)
    got, inr = await call("lib1_board", BOARD3.format(names="\n".join(f"{i + 1}. {n}" for i, n in enumerate(names)) or "(none)", cats=json.dumps(CATS)), sent, side=1280, max_tokens=6000)
    prods = items3(got, names, w, h)
    await db.lib1_board_ai.update_one({"asset_id": s["asset_id"]}, {"$set": {"v3": {"products": prods, "tiles": tiles, "names": names, "w": w, "h": h, "inr": round(inr, 5),
                                                                                   "raw": got.get("_text", "")[:6000], "at": now_iso()}}}, upsert=True)
    return prods


async def read_board4(s):
    """Per-tile reading at full tile resolution; boxes mapped back to the original board pixels."""
    data = await asset_bytes(s["asset_id"])
    a = await db.assets.find_one({"id": s["asset_id"]}, {"_id": 0, "variants.original.path": 1})
    from storage import get_object
    orig = Image.open(io.BytesIO(await asyncio.to_thread(lambda: get_object(a["variants"]["original"]["path"])[0]))).convert("RGB")
    small = Image.open(io.BytesIO(data)).convert("RGB")
    b = await db.boards.find_one({"code": s["board"]}, {"_id": 0, "furniture": 1, "lighting": 1, "decor": 1}) or {}
    names = ((b.get("furniture") or []) + (b.get("lighting") or []) + (b.get("decor") or []))[:40]
    k = orig.width / small.width
    prods, inr_t = [], 0.0
    for ti, (x0, y0, x1, y1) in enumerate(await asyncio.to_thread(tiles_of, small)):
        X0, Y0, X1, Y1 = int(x0 * k), int(y0 * k), int(x1 * k), int(y1 * k)
        tile = orig.crop((X0, Y0, X1, Y1))
        buf = io.BytesIO()
        tile.save(buf, "JPEG", quality=88)
        got, inr = await call("lib1_board", TILE4.format(names="\n".join(f"{i + 1}. {n}" for i, n in enumerate(names)) or "(none)", cats=json.dumps(CATS)), buf.getvalue(), side=1024, max_tokens=4000)
        inr_t += inr
        for p in items3(got, names, tile.width, tile.height):
            bx = p["box"]
            prods.append({**p, "tile": ti + 1, "box": [bx[0] + X0, bx[1] + Y0, bx[2] + X0, bx[3] + Y0]})
    await db.lib1_board_ai.update_one({"asset_id": s["asset_id"]}, {"$set": {"v4": {"products": prods, "names": names, "w": orig.width, "h": orig.height, "inr": round(inr_t, 5), "at": now_iso()}}}, upsert=True)
    return prods


async def board_pilot4():
    import paid_ai
    pick = json.load(open("/app/memory/product/lib1/ai_pilot_pick.json"))["boards"]
    src = {s["asset_id"]: s for s in await board_sources()}
    await db.paid_ai_switch.update_one({"id": "owner"}, {"$set": {"lib1": True}}, upsert=True)
    stop, n = None, 0
    try:
        for aid in pick:
            if not await db.lib1_board_ai.find_one({"asset_id": aid, "v4": {"$exists": True}}):
                await read_board4(src[aid])
                n += 1
    except Stop as e:
        stop = str(e)
    finally:
        await db.paid_ai_switch.update_one({"id": "owner"}, {"$set": {"lib1": False}}, upsert=True)
    return {"boards": n, "stopped": stop, "spent_inr": (await spent())[0], "switch_on": await paid_ai.is_on("lib1")}


async def board_full():
    """FULL board run with prompt v3 (set-of-marks, numbered items). Unique pictures only (SHA + pHash ≤ 6 collapse), resumable, LIB1 cap ₹1,000,
    warning at ₹800, disk guard. Crops are NOT stored or filed here — the free gates + the 60-crop sheet come first."""
    import paid_ai
    from pictures_quality import phash
    src = await board_sources()
    seen, uniq = [], []
    for s in src:
        doc = await db.lib1_board_ai.find_one({"asset_id": s["asset_id"]}, {"_id": 0, "phash": 1})
        ph = (doc or {}).get("phash")
        if not ph:
            try:
                ph = phash(Image.open(io.BytesIO(await asset_bytes(s["asset_id"]))).convert("RGB"))
            except Exception:  # noqa: BLE001
                continue
            await db.lib1_board_ai.update_one({"asset_id": s["asset_id"]}, {"$set": {**s, "phash": ph}}, upsert=True)
        dup = next((u for u, h in seen if bin(int(h, 16) ^ int(ph, 16)).count("1") <= 6), None)
        if dup:
            await db.lib1_board_ai.update_one({"asset_id": s["asset_id"]}, {"$set": {"dup_of": dup}})
            continue
        seen.append((s["asset_id"], ph))
        uniq.append(s)
    await db.supa1_state.update_one({"id": "lib1_board_run"}, {"$set": {"unique": len(uniq), "sources": len(src), "started_at": now_iso()}}, upsert=True)
    await db.paid_ai_switch.update_one({"id": "owner"}, {"$set": {"lib1": True}}, upsert=True)
    stop, n, warned = None, 0, False
    try:
        for s in uniq:
            if await db.lib1_board_ai.find_one({"asset_id": s["asset_id"], "v3": {"$exists": True}}):
                continue
            try:
                await read_board3(s)
            except Stop:
                raise
            except Exception as e:  # noqa: BLE001 — one bad board never stops the run
                await db.lib1_board_ai.update_one({"asset_id": s["asset_id"]}, {"$set": {"v3_error": str(e)[:200]}})
                continue
            n += 1
            inr = (await spent())[0]
            if inr >= WARN_INR and not warned:
                warned = True
                await db.supa1_state.update_one({"id": "lib1_board_run"}, {"$set": {"warned_800_at": now_iso()}})
            await db.supa1_state.update_one({"id": "lib1_board_run"}, {"$set": {"done": n, "spent_inr": inr, "at": now_iso()}})
    except Stop as e:
        stop = str(e)
    finally:
        await db.paid_ai_switch.update_one({"id": "owner"}, {"$set": {"lib1": False}}, upsert=True)
    out = {"read_now": n, "unique": len(uniq), "sources": len(src), "stopped": stop, "spent_inr": (await spent())[0], "switch_on": await paid_ai.is_on("lib1")}
    await db.supa1_state.update_one({"id": "lib1_board_run"}, {"$set": {"finished": out, "finished_at": now_iso()}})
    return out


async def board_pilot3():
    import paid_ai
    pick = json.load(open("/app/memory/product/lib1/ai_pilot_pick.json"))["boards"]
    src = {s["asset_id"]: s for s in await board_sources()}
    await db.paid_ai_switch.update_one({"id": "owner"}, {"$set": {"lib1": True}}, upsert=True)
    stop, n = None, 0
    try:
        for aid in pick:
            if not await db.lib1_board_ai.find_one({"asset_id": aid, "v3": {"$exists": True}}):
                await read_board3(src[aid])
                n += 1
    except Stop as e:
        stop = str(e)
    finally:
        await db.paid_ai_switch.update_one({"id": "owner"}, {"$set": {"lib1": False}}, upsert=True)
    return {"boards": n, "stopped": stop, "spent_inr": (await spent())[0], "switch_on": await paid_ai.is_on("lib1")}


async def read_photo(r, pilot=False, kind="lib1_tag", **ck):
    from storage import get_object
    import lib1
    try:
        data = get_object(r["path"])[0]
    except Exception:  # noqa: BLE001  — the file is missing from both stores; skip it, never pay for it
        await db.lib1_ai_photos.update_one({"id": r["id"]}, {"$set": {"id": r["id"], "unreadable": True, "at": now_iso()}}, upsert=True)
        return None
    got, inr = await call(kind, PHOTO.format(kinds=json.dumps(lib1.KINDS), cats=json.dumps(CATS), rooms=json.dumps(ROOMS))
                          + f"\nIts current title (may be empty or wrong): {(r.get('title') or '')[:80]!r}", data, **ck)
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
    print(asyncio.run({"pilot": pilot, "board_pilot": board_pilot, "board_pilot3": board_pilot3, "board_pilot4": board_pilot4, "board_full": board_full}[sys.argv[1]]()), flush=True)
