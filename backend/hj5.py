"""HJ5: Home Jewels to 2,000 premium pieces. Free-licence sources only (Unsplash, Pexels, Pixabay, Openverse / Wikimedia CC0 / BY / BY-SA) — never Pinterest.
Free gates first (extended words, short side ≥ 800 px (Pinterest 736), aspect 0.5–2, sha / pHash against EVERY hj_item incl. rejects, a free hero signal), then the
gemini-2.5-flash check with a premium prompt. Own ledger (ai_calls kind "hj5_judge"): ≤ ₹1,000, warning at ₹800; stops itself at the cap or 2,000 ready.
Everything collected is status "ready" (hj5: true) — nothing is approved without the CTO's reject list."""
import asyncio
import io
import json
import os
import re
import time
import uuid

from PIL import Image, ImageFilter, ImageStat
from starlette.concurrency import run_in_threadpool

import hj1
from core import db, now_iso
import bookfonts  # noqa: E402 — PDFX: bundled fonts

CAP5, WARN5, GOAL, PER_CAT, MIN_CAT = 1000.0, 800.0, 2000, 95, 50
MIN_SHORT5 = 800  # CTO: same as the VB2 gate (was 1,000); earlier rejects stay rejected — never re-checked
PAGES = 5
_DOWN = {}  # source → resting until (Openverse anonymous answers 429 after its small daily allowance)
MIN_DL = 720  # the downloaded copy we store (derived up to 1,600) must still be at least this on its short side
LEDGER = "hj5_judge"
BAD5 = re.compile(r"\b(logo|text|quote|poster|sale|price|offer|discount|mockup|mock-up|render|rendering|3d|illustration|vector|clipart|clip art|isolated|cutout|cut-out|"
                  r"transparent|png|template|resort|lobby|museum|temple|church|mosque|cathedral|exhibition|market|bazaar|store|showroom|mall|wedding|party|birthday|"
                  r"christmas|xmas|halloween|easter|diwali sale|cat|dog|puppy|kitten|pet|car|beach|garden|street|road|city|skyline|aerial|drone|antique shop|flea|ruins|abandoned|"
                  r"dirty|broken|cheap|plastic|kids|toy|cartoon|anime|meme|selfie|hand holding|hands)\b", re.I)
PREMIUM = ["luxury {t} indian home", "elegant {t} living room", "{t} premium interior styling", "designer {t} home decor", "{t} styled shelf neutral tones", "{t} warm minimal interior",
           "boutique hotel {t} decor", "villa {t} decor", "luxury apartment {t} decor", "{t} west elm style", "{t} anthropologie style", "{t} good earth india style",
           "brass {t} interior", "marble {t} interior", "handcrafted {t} home", "artisan {t} styling", "{t} natural materials decor", "{t} editorial interior photo"]
CRAFT = ["dhokra {t}", "bidri {t}", "blue pottery {t}", "marble inlay {t}", "channapatna {t}", "moradabad brass {t}", "jaipur block print {t}"]
PROMPT5 = hj1.PROMPT + """
PREMIUM (HJ5): this is for an upper-middle / upper-class Indian home catalogue. The {cat} item must be the hero, beautifully lit, styled like a premium
interiors magazine (Pinterest-quality), clean background. fit and beauty below 8 for anything ordinary, cheap-looking, cluttered or stock-catalogue-like.
Also add "rooms": the rooms of an Indian flat it suits, from ["Living room", "Dining", "Kitchen", "Master bedroom", "Bedroom 2", "Puja room", "Study", "Balcony"]."""


async def spent5():
    r = await db.ai_calls.aggregate([{"$match": {"kind": LEDGER}}, {"$group": {"_id": None, "inr": {"$sum": "$cost_inr"}}}]).to_list(1)
    return round(r[0]["inr"], 2) if r else 0.0


LET5 = re.compile(r"\b(hotels?|close-?ups?)\b", re.I)
PIN_OK = re.compile(r"\b(abstract|buddha|ganesh|god|goddess|statue|idol)\b", re.I)


def item_word(key, text):
    """Is the category's own item word (tray, bowl, vase …) in the title / tags?"""
    for k, n, base in hj1.CATS:
        if k == key:
            words = {w for t in [n, *base] for w in re.findall(r"[a-z]{4,}", t.lower())} - {"home", "decor", "interior", "living", "room", "wall", "table", "with"}
            return any(re.search(rf"\b{w}s?\b", text, re.I) for w in words)
    return False


def terms_for(key, name, base):
    """Pinterest-style premium phrasing around the category's own search terms (Pinterest itself is never searched)."""
    seeds = list(dict.fromkeys([base[0], *(hj1.HJ2_FRESH.get(key) or [])[:2], *base[1:3]]))
    return [p.format(t=s) for s in seeds for p in PREMIUM] + [c.format(t=base[0]) for c in CRAFT]


def steps(key, name, base):
    """(query, page) — every query's page 1 first, then pages 2–5."""
    return [(q, pg) for pg in range(1, PAGES + 1) for q in terms_for(key, name, base)]


def hero(img: Image.Image):
    """Free composition signal: the middle of the frame carries more detail than its border (one item is the hero), and it isn't flat."""
    g = img.convert("L").resize((128, 128))
    e = g.filter(ImageFilter.FIND_EDGES)
    mid = ImageStat.Stat(e.crop((26, 26, 102, 102))).mean[0]
    ring = (ImageStat.Stat(e).sum[0] - ImageStat.Stat(e.crop((26, 26, 102, 102))).sum[0]) / (128 * 128 - 76 * 76)
    flat = ImageStat.Stat(g.crop((26, 26, 102, 102))).stddev[0]
    return {"mid": round(mid, 1), "ring": round(ring, 1), "ok": mid >= 1.05 * ring and flat >= 22}


def gate(row, img, title, known_sha, known_ph, sha, ph):
    """Every free gate in order → reject reason or None."""
    from pdf1_filters import dist
    w, h = img.size
    pin = row.get("source") == "pinterest"  # Pinterest serves 736 / 1200 px: its own floor (the Owner's agreement)
    floor, floor_dl = (736, 736) if pin else (MIN_SHORT5, MIN_DL)
    ow, oh = row.get("width") or w, row.get("height") or h  # the source original (Pixabay serves ≤ 1,280 px; the original is larger)
    if min(ow, oh) < floor or min(w, h) < floor_dl:
        return "small"
    if not 0.5 <= ow / oh <= 2.0:
        return "prefilter"
    t5 = LET5.sub(" ", title)  # CTO: "hotel" and "closeup" no longer reject in HJ5 (the premium check is the guard)
    if pin:
        t5 = PIN_OK.sub(" ", t5)  # CEO: deity gate off for Pinterest; these title words no longer block a pin (free sources keep the full list)
    food = hj1.FOOD.search(t5) and not item_word(row.get("hj_category"), t5)  # food words pass when the item itself (tray, bowl…) is tagged
    if hj1.BAD_WORDS.search(t5) or BAD5.search(t5) or food:
        return "prefilter"
    if sha in known_sha or any(dist(ph, x) <= 6 for x in known_ph):
        return "duplicate"
    why = hj1.prefilter(img, t5, (floor, floor) if pin else (hj1.MIN_LONG, hj1.MIN_SHORT))
    if why:
        return why
    return None if pin or hero(img)["ok"] else "no_item"  # CEO: Pinterest skips the free hero gate (the sheet review is the final step)


async def known():
    """sha + pHash of EVERY Home Jewel ever seen (approved, ready, uploads, rejects) — never download-and-pay twice."""
    sha, ph, seen = set(), [], set()
    async for i in db.hj_items.find({}, {"_id": 0, "sha256": 1, "phash": 1, "source": 1, "source_id": 1}):
        if i.get("sha256"):
            sha.add(i["sha256"])
        if i.get("phash"):
            ph.append(i["phash"])
        seen.add(f"{i.get('source')}:{i.get('source_id')}")
    return sha, ph, seen


async def judge5(data, cat):
    from emergentintegrations.llm.chat import ImageContent, LlmChat, UserMessage
    import base64
    import paid_ai
    if not await paid_ai.is_on("hj5"):
        raise RuntimeError("AI switch off")
    if await spent5() >= CAP5 - 1:
        raise RuntimeError("cap")
    small, im = io.BytesIO(), Image.open(io.BytesIO(data)).convert("RGB")
    im.thumbnail((640, 640), Image.LANCZOS)
    im.save(small, "JPEG", quality=80)
    t = time.time()
    chat = LlmChat(api_key=os.environ["EMERGENT_LLM_KEY"], session_id=uuid.uuid4().hex, system_message="You are a strict photo editor. JSON only.").with_model("gemini", hj1.MODEL).with_params(max_tokens=400)
    hint = next((h for k, n, _ in hj1.CATS if n == cat for h in [hj1.HINTS.get(k)] if h), "")
    out = await chat.send_message(UserMessage(text=PROMPT5.format(cat=cat, hint=hint and hint + "\n"), file_contents=[ImageContent(base64.b64encode(small.getvalue()).decode())]))
    inr = (760 * hj1.PRICE_USD[0] + 120 * hj1.PRICE_USD[1]) / 1e6 * hj1.USD_INR
    await db.ai_calls.insert_one({"id": uuid.uuid4().hex, "kind": LEDGER, "model": hj1.MODEL, "ok": bool(out), "cost_inr": round(inr, 4), "ms": int(1000 * (time.time() - t)), "detail": cat, "at": now_iso()})
    m = re.search(r"\{.*\}", out or "", re.S)
    return json.loads(m.group(0)) if m else {}


def verdict5(j, pin=False):
    if pin:  # CEO: Pinterest relaxes no_item + deity (brass decor with a figurine is fine); text/watermark stay
        j = {**j, "room_overview": False, "deity_or_statue": False, "decor_item": True, "hero_fully_visible": True}
    why = hj1.verdict(j)
    if why:
        return why
    return "beauty" if (j.get("fit") or 0) < 8 or (j.get("beauty") or 0) < 8 else None


async def _rows(key, name, base, n):
    import pictures_sources as ps
    out = []
    for q, pg in steps(key, name, base)[n:n + 1]:
        for fn, kw in ((ps.pixabay, {"per_page": 60, "page": pg}), (ps.openverse, {"page": pg, "licence": "cc0,by,by-sa"}), *(((ps.pexels, {"page": pg}),) if ps.enabled()["pexels"] else ()),
                       *(((hj1._unsplash, {"page": pg}),) if time.time() > hj1._UNSPLASH["until"] else ())):
            if time.time() < _DOWN.get(fn.__name__, 0):
                continue
            try:
                out += (await run_in_threadpool(fn, q, **kw))[0]
            except Exception:  # noqa: BLE001 — one source down never stops the run; a 429 / error rests that source for an hour
                _DOWN[fn.__name__] = time.time() + 3600
            await asyncio.sleep(0.7)
    return out


async def dry_run(per_cat=20):
    """P1: free gates only on up to `per_cat` new candidates per category. No AI, no writes; staging bytes stay in memory."""
    import pictures_sources as ps
    sha, ph, seen = await known()
    rep = {}
    for key, name, base in hj1.CATS:
        c, n, tried = {"tried": 0, "pass": 0, "rejects": {}}, 0, set()
        while c["tried"] < per_cat and n < len(steps(key, name, base)):
            for row in await _rows(key, name, base, n):
                if c["tried"] >= per_cat:
                    break
                k = f"{row['source']}:{row['source_id']}"
                if k in seen or k in tried or not ps.licence_ok(row):
                    continue
                tried.add(k)
                c["tried"] += 1
                title = f"{row.get('title', '')} {' '.join(row.get('tags') or [])}"
                data = await run_in_threadpool(hj1._download, row)
                if not data:
                    c["rejects"]["fetch"] = c["rejects"].get("fetch", 0) + 1
                    continue
                s, p, img = await run_in_threadpool(hj1._hash, data)
                why = await run_in_threadpool(gate, {**row, "hj_category": key}, img, title, sha, ph, s, p)
                if why:
                    c["rejects"][why] = c["rejects"].get(why, 0) + 1
                else:
                    c["pass"] += 1
            n += 1
        rep[key] = c
    return rep


async def take(row, key, name, run_id, sha, ph):
    """One candidate: free gates → paid premium check (HJ5 cap) → stored as ready. → "ready" | "rejected" | "fetch" | stop reason."""
    import diskguard
    import media
    import supa1
    title = f"{row.get('title', '')} {' '.join(row.get('tags') or [])}"
    b = {"id": uuid.uuid4().hex, "category": key, "source": row["source"], "source_id": str(row["source_id"]), "source_url": row.get("landing_url"), "image_url": row.get("store_url"), "title": row.get("title", ""),
         "author": (row.get("credit") or {}).get("name"), "credit": row.get("credit"), "licence": row.get("licence"), "created_at": now_iso(), "hj5": True, "hj5_run": run_id}
    data = await run_in_threadpool(hj1._download, row)
    if not data:
        return "fetch"
    s, p, img = await run_in_threadpool(hj1._hash, data)
    row = {**row, "hj_category": key}
    why = await run_in_threadpool(gate, row, img, title, sha, ph, s, p)
    sha.add(s)
    ph.append(p)
    if why:
        await db.hj_items.insert_one({**b, "status": "rejected", "reason": why, "reason_label": hj1.REASONS.get(why, why), "sha256": s, "phash": p})
        return "rejected"
    try:
        j = await judge5(data, name)
    except RuntimeError as e:
        return str(e)
    why = verdict5(j, row.get("source") == "pinterest")
    if why:
        await db.hj_items.insert_one({**b, "status": "rejected", "reason": why, "reason_label": hj1.REASONS.get(why, why), "sha256": s, "phash": p, "ai": j})
        return "rejected"
    await diskguard.wait("HJ5 collect")
    mime = "image/jpeg" if data[:3] == b"\xff\xd8\xff" else "image/png"
    asset = await run_in_threadpool(media.make_asset, "hj", f"hj:{row['source']}:{row['source_id']}", data, mime, {"title": b["title"], "credit": row.get("credit")}, supa1.asset_put("hj"), 1600)
    if not await db.assets.find_one({"id": asset["id"]}, {"_id": 1}):
        await db.assets.insert_one(asset)
    await db.hj_items.insert_one({**b, "status": "ready", "sha256": s, "phash": p, "asset_id": asset["id"], "width": img.size[0], "height": img.size[1], "ai": j,
                                  "fit": j.get("fit"), "fit_score": round((j.get("fit") or 0) / 10, 2), "beauty": j.get("beauty"), "score": (j.get("fit") or 0) + (j.get("beauty") or 0),
                                  "food_checked": "collect", "check_tags": True})
    return "ready"


# ---------- P2: the collector (background script scripts/hj5_run.py) ----------
async def ready5(key=None):
    return await db.hj_items.count_documents({"hj5": True, "status": "ready", **({"category": key} if key else {})})


async def live_total():
    """Pieces toward 2,000: approved (non-test, non-upload) + HJ5 ready."""
    a = await db.hj_items.count_documents({"status": "approved", "uitest": {"$exists": False}, "source": {"$ne": "upload"}})
    return a + await ready5()


async def stop_reason():
    if await spent5() >= CAP5 - 0.5:
        return f"cap ₹{CAP5:.0f} reached"
    if await live_total() >= GOAL:
        return f"{GOAL} ready"
    if os.path.exists("/tmp/hj5.stop"):
        return "stopped by hand"
    if not (await db.settings.find_one({"id": "hj5_run"}) or {}).get("on"):  # fail-safe: /tmp is wiped on restart, so OFF unless the DB says ON
        return "off (fail-safe: no durable ON setting)"
    if (await db.settings.find_one({"id": "jobs_pause"}) or {}).get("hj5"):
        return "deploy pause"
    return None


async def collect(run_id, per_query=40):
    """Round-robin over categories, premium queries; free gates, then the paid check; stores only what passes (Supabase-first)."""
    import pictures_sources as ps
    sha, ph, seen = await known()
    rnd = 0
    while True:
        moved = False
        for key, name, base in hj1.CATS:
            why = await stop_reason()
            if why:
                await db.hj_runs.update_one({"id": run_id}, {"$set": {"state": "stopped", "stopped": why, "at_end": now_iso(), "spent_inr": await spent5(), "ready": await ready5()}})
                return why
            if await ready5(key) >= PER_CAT or rnd >= len(steps(key, name, base)):
                continue
            moved = True
            fresh = [r for r in await _rows(key, name, base, rnd) if f"{r['source']}:{r['source_id']}" not in seen and ps.licence_ok(r)]
            for row in fresh[:per_query]:  # the cap applies to NEW candidates (was cutting Unsplash off behind 60 already-seen Pixabay rows)
                seen.add(f"{row['source']}:{row['source_id']}")
                r = await take(row, key, name, run_id, sha, ph)
                if r not in ("ready", "rejected", "fetch"):
                    await db.hj_runs.update_one({"id": run_id}, {"$set": {"state": "stopped", "stopped": r, "at_end": now_iso()}})
                    return r
            sp = await spent5()
            await db.hj_runs.update_one({"id": run_id}, {"$set": {"spent_inr": sp, "ready": await ready5(), "warn": sp >= WARN5, "round": rnd, "last": key, "updated_at": now_iso()}})
        rnd += 1
        if not moved:
            await db.hj_runs.update_one({"id": run_id}, {"$set": {"state": "stopped", "stopped": "queries used up", "at_end": now_iso()}})
            return "queries used up"


# ---------- P3: review sheets (48 numbered tiles) ----------
def sheet(rows, path):
    """rows: [(n, jpeg bytes, label)] → one PNG of 48 numbered tiles (8 × 6)."""
    from PIL import ImageDraw, ImageFont
    T, C = 240, 8
    im = Image.new("RGB", (C * T, ((len(rows) + C - 1) // C) * (T + 28)), (250, 248, 244))
    d = ImageDraw.Draw(im)
    f = bookfonts.pil("DejaVuSans-Bold.ttf", 16)
    for i, (n, data, label) in enumerate(rows):
        x, y = (i % C) * T, (i // C) * (T + 28)
        t = Image.open(io.BytesIO(data)).convert("RGB")
        t.thumbnail((T - 8, T - 8))
        im.paste(t, (x + (T - t.width) // 2, y + 4 + (T - 8 - t.height) // 2))
        d.rectangle([x + 6, y + 6, x + 44, y + 30], fill=(0, 0, 0))
        d.text((x + 10, y + 8), str(n), fill=(255, 255, 255), font=f)
        d.text((x + 6, y + T), label[:28], fill=(40, 40, 40), font=bookfonts.pil("DejaVuSans.ttf", 12))
    im.save(path, optimize=True)


async def make_sheets(out="/app/memory/product/hj5"):
    """Every HJ5 ready jewel not yet on a sheet → review_<cat>_<n>.png + .json {tile: item id}."""
    from storage import get_object
    made = []
    for key, _, _ in hj1.CATS:
        rows = await db.hj_items.find({"hj5": True, "status": "ready", "category": key, "hj5_sheet": None}, {"_id": 0, "id": 1, "asset_id": 1, "title": 1}).sort("score", -1).to_list(2000)
        for s in range(0, len(rows), 48):
            part = rows[s:s + 48]
            n = await db.hj_runs.count_documents({"kind": "hj5_sheet", "category": key}) + 1
            tiles = []
            for i, r in enumerate(part, 1):
                a = await db.assets.find_one({"id": r["asset_id"]}, {"_id": 0, "variants": 1})
                data, _ = await run_in_threadpool(get_object, a["variants"]["card"]["path"])
                tiles.append((i, data, r.get("title") or ""))
            name = f"review_{key}_{n}"
            await run_in_threadpool(sheet, tiles, f"{out}/{name}.png")
            json.dump({str(i): r["id"] for i, r in enumerate(part, 1)}, open(f"{out}/{name}.json", "w"), indent=1)
            await db.hj_items.update_many({"id": {"$in": [r["id"] for r in part]}}, {"$set": {"hj5_sheet": name}})
            await db.hj_runs.insert_one({"id": uuid.uuid4().hex, "kind": "hj5_sheet", "category": key, "name": name, "n": len(part), "at": now_iso()})
            made.append({"sheet": name, "tiles": len(part)})
    return made


# ---------- P4: approve a sheet from the CTO's reject list (Undo-able, audited) ----------
async def approve_sheet(name, reject_tiles, by="CTO list"):
    import hj2
    import hj3
    m = json.load(open(f"/app/memory/product/hj5/{name}.json"))
    bad = {m[str(t)] for t in reject_tiles if str(t) in m}
    good = [i for t, i in m.items() if i not in bad]
    user = {"name": by, "role": "Owner"}
    ids = [i["id"] for i in await db.hj_items.find({"id": {"$in": list(m.values())}, "status": "ready", "hj5": True}, {"id": 1}).to_list(100)]
    _, uid = await hj2._snapshot(ids)
    at = now_iso()
    await hj2._audit(ids, "hj5_review", user, {"sheet": name, "approved": len(good), "rejected": len(bad)}, uid)
    await db.hj_items.update_many({"id": {"$in": [i for i in good if i in ids]}}, {"$set": {"status": "approved", "approved_by": by, "approved_at": at}})
    await db.hj_items.update_many({"id": {"$in": [i for i in bad if i in ids]}}, {"$set": {"status": "rejected", "reason": "reviewer", "reason_label": "Rejected in review"}})
    hj3._CACHE["at"] = 0
    return {"approved": len([i for i in good if i in ids]), "rejected": len([i for i in bad if i in ids]), "undo": uid}


async def apply_pin_review(name, approve, recat, reject, by="CEO review, Pinterest sheet 1"):
    """CEO's sheet review overrides gates: one reversible batch (hj2 snapshot → Undo) + audit. approve=[tile], recat={tile: cat}, reject={tile: reason}."""
    import diskguard
    import hj2
    import hj3
    import media
    import pinterest_src as ps
    import supa1
    tiles = {t["tile"]: t for t in json.load(open(f"/app/memory/product/hj5/{name}.json"))}
    need = {tiles[t]["pin"] for t in approve if not (tiles[t].get("item_id") and (await db.hj_items.find_one({"id": tiles[t]["item_id"]}, {"asset_id": 1}) or {}).get("asset_id"))}
    pins = {}
    for b in await ps.boards():
        for p in await ps.pins(b):
            if p["id"] in need:
                pins[p["id"]] = (p, b["category"])
    for t in approve:  # placeholders first so Undo returns every tile to "not in meetings"
        x = tiles[t]
        if not x.get("item_id"):
            x["item_id"] = uuid.uuid4().hex
            r = ps.row_of(*pins[x["pin"]])
            await db.hj_items.insert_one({"id": x["item_id"], "category": x["category"], "source": "pinterest", "source_id": x["pin"], "source_url": x["link"], "title": r["title"],
                                          "author": "Pinterest", "credit": r["credit"], "licence": r["licence"], "created_at": now_iso(), "hj5": True, "status": "rejected", "reason": "small",
                                          "reason_label": hj1.REASONS["small"]})
    at, sets = now_iso(), {}
    for t in approve:  # prepare (downloads + assets) before any status change
        x, cat = tiles[t], recat.get(t) or tiles[t]["category"]
        sets[x["item_id"]] = {"status": "approved", "approved_by": by, "approved_at": at, "category": cat, "hj_category": cat, "review_override": True}
        if x.get("suggested_rooms"):  # HJ5 sheet 2+: the sheet's suggested rooms (+ a moved pin's new category rooms) become its room tags
            import hj3 as _h
            sets[x["item_id"]]["tags.room"] = list(dict.fromkeys({"Balcony": "Balconies"}.get(r, r) for r in [*x["suggested_rooms"], *(_h.CAT_ROOMS.get(cat, []) if cat != x["category"] else [])]))
        if x["pin"] in pins:
            data = await run_in_threadpool(hj1._download, ps.row_of(*pins[x["pin"]]))
            await diskguard.wait("HJ5 review")
            _, _, img = await run_in_threadpool(hj1._hash, data)
            mime = "image/jpeg" if data[:3] == b"\xff\xd8\xff" else "image/png"
            a = await run_in_threadpool(media.make_asset, "hj", f"hj:pinterest:{x['pin']}", data, mime, {"title": x["board"], "credit": {"name": "Pinterest", "url": x["link"]}}, supa1.asset_put("hj"), 1600)
            if not await db.assets.find_one({"id": a["id"]}, {"_id": 1}):
                await db.assets.insert_one(a)
            sets[x["item_id"]].update(asset_id=a["id"], width=img.size[0], height=img.size[1])
    ids = [tiles[t]["item_id"] for t in [*approve, *reject] if tiles[t].get("item_id")]
    _, uid = await hj2._snapshot(ids)  # undo row + audit FIRST, then the status changes
    await hj2._audit(ids, "hj5_review", {"name": by, "role": "Owner"}, {"sheet": name, "approved": len(approve), "rejected": len(reject), "recategorised": {str(k): v for k, v in recat.items()}}, uid)
    for i, s in sets.items():
        await db.hj_items.update_one({"id": i}, {"$set": s, "$unset": {"reason": "", "reason_label": ""}})
    for t, why in reject.items():
        if tiles[t].get("item_id"):
            await db.hj_items.update_one({"id": tiles[t]["item_id"]}, {"$set": {"status": "rejected", "reason": "reviewer", "reason_label": f"Rejected in review: {why}"}})
    hj3._CACHE["at"] = 0
    return {"approved": len(approve), "rejected": len(reject), "undo": uid}
