"""HJ5: Home Jewels to 2,000 premium pieces. Free-licence sources only (Unsplash, Pexels, Pixabay, Openverse / Wikimedia CC0 / BY / BY-SA) — never Pinterest.
Free gates first (extended words, short side ≥ 1,000 px, aspect 0.5–2, sha / pHash against EVERY hj_item incl. rejects, a free hero signal), then the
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

CAP5, WARN5, GOAL, PER_CAT, MIN_CAT = 1000.0, 800.0, 2000, 95, 50
MIN_SHORT5 = 1000
LEDGER = "hj5_judge"
BAD5 = re.compile(r"\b(logo|text|quote|poster|sale|price|offer|discount|mockup|mock-up|render|rendering|3d|illustration|vector|clipart|clip art|isolated|cutout|cut-out|"
                  r"transparent|png|template|hotel|resort|lobby|museum|temple|church|mosque|cathedral|exhibition|market|bazaar|store|showroom|mall|wedding|party|birthday|"
                  r"christmas|xmas|halloween|easter|diwali sale|cat|dog|puppy|kitten|pet|car|beach|garden|street|road|city|skyline|aerial|drone|antique shop|flea|ruins|abandoned|"
                  r"dirty|broken|cheap|plastic|kids|toy|cartoon|anime|meme|selfie|hand holding|hands)\b", re.I)
PREMIUM = ["luxury {t} indian home", "elegant {t} living room", "{t} premium interior styling", "designer {t} home decor", "{t} styled shelf neutral tones", "{t} warm minimal interior"]
PROMPT5 = hj1.PROMPT + """
PREMIUM (HJ5): this is for an upper-middle / upper-class Indian home catalogue. The {cat} item must be the hero, beautifully lit, styled like a premium
interiors magazine (Pinterest-quality), clean background. fit and beauty below 8 for anything ordinary, cheap-looking, cluttered or stock-catalogue-like."""


async def spent5():
    r = await db.ai_calls.aggregate([{"$match": {"kind": LEDGER}}, {"$group": {"_id": None, "inr": {"$sum": "$cost_inr"}}}]).to_list(1)
    return round(r[0]["inr"], 2) if r else 0.0


def terms_for(key, name, base):
    """Pinterest-style premium phrasing around the category's own search terms (Pinterest itself is never searched)."""
    seeds = list(dict.fromkeys([base[0], *(hj1.HJ2_FRESH.get(key) or [])[:2], *base[1:3]]))
    return [p.format(t=s) for s in seeds for p in PREMIUM]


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
    if min(w, h) < MIN_SHORT5:
        return "small"
    if not 0.5 <= w / h <= 2.0:
        return "prefilter"
    if hj1.BAD_WORDS.search(title) or BAD5.search(title) or hj1.FOOD.search(title):
        return "prefilter"
    if sha in known_sha or any(dist(ph, x) <= 6 for x in known_ph):
        return "duplicate"
    why = hj1.prefilter(img, title)
    if why:
        return why
    return None if hero(img)["ok"] else "no_item"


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
    if not await paid_ai.is_on("hj"):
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


def verdict5(j):
    why = hj1.verdict(j)
    if why:
        return why
    return "beauty" if (j.get("fit") or 0) < 8 or (j.get("beauty") or 0) < 8 else None


async def _rows(key, name, base, n):
    import pictures_sources as ps
    out = []
    for q in terms_for(key, name, base)[n:n + 1]:
        for fn, kw in ((ps.pixabay, {"per_page": 60, "page": 1}), (ps.openverse, {"page": 1, "licence": "cc0,by,by-sa"}), *(((ps.pexels, {"page": 1}),) if ps.enabled()["pexels"] else ()),
                       *(((hj1._unsplash, {"page": 1}),) if time.time() > hj1._UNSPLASH["until"] else ())):
            try:
                out += (await run_in_threadpool(fn, q, **kw))[0]
            except Exception:  # noqa: BLE001 — one source down never stops the run
                pass
            await asyncio.sleep(0.7)
    return out


async def dry_run(per_cat=20):
    """P1: free gates only on up to `per_cat` new candidates per category. No AI, no writes; staging bytes stay in memory."""
    import pictures_sources as ps
    sha, ph, seen = await known()
    rep = {}
    for key, name, base in hj1.CATS:
        c, n, tried = {"tried": 0, "pass": 0, "rejects": {}}, 0, set()
        while c["tried"] < per_cat and n < 6:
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
                why = await run_in_threadpool(gate, row, img, title, sha, ph, s, p)
                if why:
                    c["rejects"][why] = c["rejects"].get(why, 0) + 1
                else:
                    c["pass"] += 1
            n += 1
        rep[key] = c
    return rep
