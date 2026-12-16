import asyncio
import hashlib
import json
import os
import re
import time
from datetime import datetime, timedelta, timezone
from decimal import ROUND_HALF_UP, Decimal
from typing import Optional

from fastapi import APIRouter, Depends, Header
from pydantic import BaseModel

import paid_ai
from core import AppError, db, now_iso
from families import front, ist
from routes_studio import roles_only
from selection import chosen_rev, context, retained_match, uid

router = APIRouter(prefix="/api", tags=["Price bands & AI price analysis (cycle 7)"])
estimator = roles_only(["Owner", "Estimator"], "Only the owner or an estimator can manage price bands")
from pres4 import sales  # noqa: E402  PRES4: Owner / Sales Manager / Consultant only
pricing = roles_only(["Owner", "Consultant", "Estimator"], "Only sales staff can see prices")  # PRES4 REQ-855 (Estimator keeps the Price bands tool)
MODEL = ("anthropic", "claude-sonnet-5-5")
LEVELS = ("minimal", "modern", "royal")
LABEL = {"minimal": "Minimal", "modern": "Modern", "royal": "Luxe"}
UNAVAILABLE = "Detailed explanation unavailable — numbers are final"
JOBS = set()
SCALED = {"wardrobes", "loftwardrobes", "kitchenrun", "falseceiling", "media", "display", "builtinbench", "banquette", "smartstorage", "pantry", "shoe"}
# starter low–high in rupees at Minimal; Modern ×1.6, Luxe ×2.6 (flagged not reviewed)
STARTER = {"sofas": (35000, 60000), "beds": (28000, 48000), "bframe": (22000, 40000), "wardrobes": (60000, 110000), "loftwardrobes": (18000, 32000), "kitchenrun": (180000, 300000),
           "dining": (30000, 55000), "coffee": (8000, 16000), "media": (25000, 45000), "consoles": (12000, 22000), "chair": (9000, 18000), "display": (20000, 38000),
           "falseceiling": (35000, 65000), "mattresses": (15000, 30000), "bedside": (6000, 12000), "dresser": (15000, 28000), "desk": (12000, 24000), "studychair": (6000, 12000),
           "shoe": (10000, 20000), "benches": (8000, 16000), "mandir": (18000, 35000), "bathvanity": (22000, 40000), "balcony": (6000, 14000), "headboard": (10000, 20000)}
DEFAULT = (5000, 12000)


def paise(rupees):
    return int(rupees) * 100


async def bands_doc():
    d = await db.price_bands.find_one({}, {"_id": 0}, sort=[("version", -1)])
    if d:
        return d
    fams = await db.items.distinct("family")
    bands = {}
    for f in fams:
        lo, hi = STARTER.get(f, DEFAULT)
        bands[f] = {lv: {"low": paise(round(lo * m, -2)), "high": paise(round(hi * m, -2))} for lv, m in (("minimal", 1), ("modern", 1.6), ("royal", 2.6))}
    d = {"version": 1, "reviewed": False, "note": "Starter bands — not reviewed by the owner", "bands": bands, "created_at": now_iso()}
    await db.price_bands.insert_one(dict(d))
    return d


async def rb_version():
    return (await db.rate_meta.find_one({"id": "rates"}, {"_id": 0}) or {}).get("current")


async def ai_log(kind, ok, ms, actor, ref=None, detail=None):
    await db.ai_calls.insert_one({"id": uid(), "kind": kind, "ok": ok, "ms": ms, "actor": actor, "ref": ref, "detail": detail, "model": MODEL[1], "at": now_iso()})


async def llm(system, prompt, session, timeout=20, fail=False):
    if fail:
        raise RuntimeError("forced AI failure (test hook)")
    from emergentintegrations.llm.chat import LlmChat, StreamDone, TextDelta, UserMessage
    chat = LlmChat(api_key=os.environ["EMERGENT_LLM_KEY"], session_id=session, system_message=system).with_model(*MODEL).with_params(max_tokens=2000)

    async def run():
        out = []
        async for ev in chat.stream_message(UserMessage(text=prompt)):
            if isinstance(ev, TextDelta):
                out.append(ev.content)
            elif isinstance(ev, StreamDone):
                full = getattr(ev, "content", None)
                return full if isinstance(full, str) and len(full) >= len("".join(out)) else "".join(out)
        return "".join(out)
    return await asyncio.wait_for(run(), timeout)


def parse_json(text):
    m = re.search(r"\{.*\}", text or "", re.S)
    return json.loads(m.group(0)) if m else None


# ---------- product banding ----------
async def classify_item(key, actor, fail=False):
    """Place one product in its family's Minimal / Modern / Luxe band. Never re-calls for a banded product."""
    have = await db.item_bands.find_one({"item_key": key}, {"_id": 0})
    if have:
        return have, False
    i = await db.items.find_one({"key": key}, {"_id": 0, "key": 1, "title": 1, "family": 1, "family_name": 1, "finish": 1, "form": 1, "approved_themes": 1})
    if not i:
        raise AppError(404, "Item not found")
    bd = (await bands_doc())["bands"].get(i["family"]) or {}
    ranges = {LABEL[lv]: f"₹{bd[lv]['low'] // 100:,}–₹{bd[lv]['high'] // 100:,}" for lv in LEVELS if lv in bd}
    prompt = (f"Product: {i['title']}\nCategory: {i.get('family_name')}\nForm: {i.get('form') or '-'}\nFinish: {i.get('finish') or '-'}\n"
              f"Approved for levels: {', '.join(LABEL[x] for x in i.get('approved_themes', []) if x in LABEL) or '-'}\nBands for this category: {json.dumps(ranges)}\n"
              'Reply ONLY with JSON {"level": "Minimal|Modern|Luxe", "confidence": 0..1, "reason": "one short sentence"}')
    t = time.monotonic()
    try:
        out = parse_json(await llm("You place Indian home-interior products into price bands by their look, materials and finish. Be honest about uncertainty.", prompt, f"band-{key}-{uid()[:8]}", 30, fail))
        lv = {v: k for k, v in LABEL.items()}.get((out or {}).get("level"))
        if not lv:
            raise ValueError("unparseable band")
        conf = max(0.0, min(1.0, float(out.get("confidence", 0))))
        doc = {"item_key": key, "level": lv, "confidence": round(conf, 2), "reason": str(out.get("reason", ""))[:300], "source": "ai", "locked": False, "at": now_iso(), "by": actor,
               "review": conf < 0.6}
        await db.item_bands.update_one({"item_key": key}, {"$setOnInsert": doc}, upsert=True)
        await ai_log("band", True, int((time.monotonic() - t) * 1000), actor, key, f"{lv} {conf:.2f}")
        return doc, True
    except Exception as e:  # noqa: BLE001
        if not fail:  # the test hook fails before any AI call: nothing to log
            await ai_log("band", False, int((time.monotonic() - t) * 1000), actor, key, str(e)[:120])
        raise AppError(502, "AI could not place this product — try again or set the band by hand")


@router.post("/bands/items/{key:path}/classify", summary="Place one product in a band with Claude Sonnet 5.5 (cached — never re-calls for a banded product)")
async def classify_one(key: str, user=Depends(estimator), x_vv_force_ai_failure: Optional[str] = Header(default=None)):
    doc, called = await classify_item(key, user["name"], fail=bool(x_vv_force_ai_failure))
    return {**doc, "ai_called": called}


class Override(BaseModel):
    level: str
    reason: str = ""


@router.patch("/bands/items/{key:path}", summary="Estimator override: set a product's band and lock it against AI")
async def override(key: str, b: Override, user=Depends(estimator)):
    if b.level not in LEVELS:
        raise AppError(400, "Choose minimal, modern or royal (Luxe)")
    old = await db.item_bands.find_one({"item_key": key}, {"_id": 0})
    doc = {"item_key": key, "level": b.level, "confidence": 1.0, "reason": b.reason or "Set by estimator", "source": "override", "locked": True, "review": False, "at": now_iso(), "by": user["name"]}
    await db.item_bands.update_one({"item_key": key}, {"$set": doc}, upsert=True)
    await db.band_audit.insert_one({"id": uid(), "item_key": key, "from": old and old["level"], "to": b.level, "actor": user["name"], "at": now_iso(), "reason": doc["reason"]})
    return doc


@router.get("/bands/queue", summary="Estimator review queue: AI placements below 0.6 confidence, not yet overridden")
async def queue(user=Depends(estimator)):
    rows = [x async for x in db.item_bands.find({"review": True, "locked": False}, {"_id": 0}).sort("at", -1).limit(200)]
    t = {i["key"]: i async for i in db.items.find({"key": {"$in": [r["item_key"] for r in rows]}}, {"_id": 0, "key": 1, "title": 1, "family_name": 1, "hero_asset": 1})}
    return {"items": [{**r, **t.get(r["item_key"], {}), "ist": ist(r["at"])} for r in rows]}


@router.get("/bands", summary="Price bands per catalogue family × level (paise), version, reviewed flag, unbanded count, AI log and override audit")
async def bands(user=Depends(estimator)):
    d = await bands_doc()
    live = await db.items.distinct("key", {"status": {"$ne": "draft"}, "category_retired": {"$ne": True}})
    total = len(live)
    banded = await db.item_bands.count_documents({"item_key": {"$in": live}})
    names = {x["_id"]: x["n"] async for x in db.items.aggregate([{"$group": {"_id": "$family", "n": {"$first": "$family_name"}}}])}
    logs = [{**x, "ist": ist(x["at"])} async for x in db.ai_calls.find({}, {"_id": 0}).sort("at", -1).limit(30)]
    audit = [{**x, "ist": ist(x["at"])} async for x in db.band_audit.find({}, {"_id": 0}).sort("at", -1).limit(30)]
    job = await db.band_jobs.find_one({}, {"_id": 0}, sort=[("at", -1)])
    return {**d, "family_names": names, "rate_book_version": await rb_version(), "items_total": total, "banded": banded, "unbanded": max(0, total - banded), "ai_calls": logs, "audit": audit, "job": job}


class ClassifyIn(BaseModel):
    limit: int = 20
    keys: Optional[list] = None


async def run_job(jid, keys, actor):
    for k in keys:
        try:
            await classify_item(k, actor)
            await db.band_jobs.update_one({"id": jid}, {"$inc": {"done": 1}, "$set": {"updated_at": now_iso()}})
        except Exception:  # noqa: BLE001
            await db.band_jobs.update_one({"id": jid}, {"$inc": {"done": 1, "failed": 1}, "$set": {"updated_at": now_iso()}})
    await db.band_jobs.update_one({"id": jid}, {"$set": {"status": "Finished", "finished_at": now_iso()}})


@router.post("/bands/classify", summary="Classify catalogue in the background (unbanded products only; locked overrides skipped); poll GET /api/bands/jobs/{id}")
async def classify(b: ClassifyIn, user=Depends(estimator)):
    stale = (datetime.now(timezone.utc) - timedelta(minutes=15)).isoformat()
    await db.band_jobs.update_many({"status": "Running", "$or": [{"updated_at": {"$lt": stale}}, {"updated_at": {"$exists": False}, "at": {"$lt": stale}}]}, {"$set": {"status": "Stopped (timed out)"}})
    if await db.band_jobs.find_one({"status": "Running"}):
        raise AppError(409, "A classification is already running")
    done = set(await db.item_bands.distinct("item_key"))
    pool = await db.items.distinct("key", {"status": {"$ne": "draft"}, "category_retired": {"$ne": True}, **({"key": {"$in": b.keys}} if b.keys else {})})
    skipped = [k for k in pool if k in done]
    keys = [k for k in pool if k not in done][:max(1, min(b.limit, 200))]
    jid = uid()
    await db.band_jobs.insert_one({"id": jid, "total": len(keys), "done": 0, "failed": 0, "status": "Running", "at": now_iso(), "updated_at": now_iso(), "by": user["name"]})
    t = asyncio.create_task(run_job(jid, keys, user["name"]))
    JOBS.add(t)
    t.add_done_callback(JOBS.discard)
    return {"id": jid, "total": len(keys), "skipped_banded_or_locked": len(skipped)}


@router.get("/bands/families", summary="Families with a chosen look (for the Estimator breakdown view)")
async def band_families(user=Depends(estimator)):
    rows = [{"id": f["id"], "ref": f["ref"], "name": f["name"]} async for f in db.projects.find({"kind": "family", "archived": {"$ne": True}, "sels": {"$exists": True}}, {"_id": 0, "id": 1, "ref": 1, "name": 1}).sort("ref", -1).limit(100)]
    return {"families": rows}


@router.get("/bands/jobs/{jid}", summary="Classify-catalogue progress")
async def job(jid: str, user=Depends(estimator)):
    j = await db.band_jobs.find_one({"id": jid}, {"_id": 0})
    if not j:
        raise AppError(404, "Job not found")
    return j


# ---------- engine ----------
def size_factor(room, defaults):
    d = defaults.get(room.get("area_type"))
    if not d or not room.get("L") or not room.get("W"):
        return Decimal("1.00")
    f = (Decimal(str(room["L"])) * Decimal(str(room["W"])) / (Decimal(d[0]) * Decimal(d[1]))).sqrt()
    return max(Decimal("0.85"), min(Decimal("1.25"), f)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def money(band, qty, factor):
    return {k: int((Decimal(band[k]) * qty * factor).quantize(Decimal("1"), rounding=ROUND_HALF_UP)) for k in ("low", "high")}


def add(a, b, sign=1):
    return {k: a[k] + sign * b[k] for k in ("low", "high")}


ZERO = {"low": 0, "high": 0}


async def engine(c):
    """Every number in whole paise. Slot = band(item family × item level) × qty × size factor."""
    from societies import AREA_TYPES
    defaults = {a[0]: a[3] for a in AREA_TYPES}
    sel = c["sel"]
    rev = await chosen_rev(sel)
    if not rev:
        return None
    bd = await bands_doc()
    keys = {(s.get("included") or {}).get("item_key") for r in rev["rooms"] for s in r["slots"]} | {x["item_key"] for x in sel["swaps"].values()}
    keys |= {e["item_key"] for ex in sel["extras"].values() for e in ex}
    import pres3
    off = sel.get("off") or {}  # PRES3 REQ-838: items switched off are left out of the totals
    touches = await pres3.all_touches(c, rev)
    keys |= {t["item_key"] for ts in touches.values() for t in ts}
    items = await pres3.lib_items(keys, {"_id": 0, "key": 1, "title": 1, "family": 1, "family_name": 1})
    ib = {x["item_key"]: x async for x in db.item_bands.find({"item_key": {"$in": list(items)}}, {"_id": 0})}

    def band_of(key):
        i = items[key]
        b = ib.get(key)
        lv = b["level"] if b else rev["theme"]
        rng = (bd["bands"].get(i["family"]) or {}).get(lv) or {"low": paise(DEFAULT[0]), "high": paise(DEFAULT[1])}
        return rng, {"level": lv, "source": b["source"] if b else "look level (unbanded)", "confidence": b["confidence"] if b else None}

    lines, base_total, total = [], dict(ZERO), dict(ZERO)
    for r in rev["rooms"]:
        room = c["rooms"].get(r["room_id"])
        if not room or room["scope"] != "in":
            continue
        f = size_factor(room, defaults)
        for s in r["slots"]:
            inc = (s.get("included") or {}).get("item_key")
            if not inc or s.get("empty_extra") or inc not in items or f"{r['room_id']}:{s['id']}" in off:
                continue
            qty = Decimal(s.get("count") or 1)
            fac = f if (set(s.get("families", [])) & SCALED) else Decimal("1.00")
            sw = sel["swaps"].get(f"{r['room_id']}:{s['id']}")
            cur = sw["item_key"] if sw and sw["item_key"] in items else inc
            retained = retained_match(room, s)
            b0, m0 = band_of(inc)
            b1, m1 = band_of(cur)
            base_amt = ZERO if retained else money(b0, qty, fac)
            amt = ZERO if retained else money(b1, qty, fac)
            lines.append({"room_id": r["room_id"], "room": room["name"], "slot": s["name"], "category": items[cur]["family_name"], "item": items[cur]["title"],
                          "style_item": items[inc]["title"], "qty": int(qty), "factor": str(fac), "kind": "retained" if retained else "swap" if cur != inc else "style",
                          "band": b1, "band_meta": m1, "base": base_amt, "amount": amt, "change": add(amt, base_amt, -1)})
            base_total, total = add(base_total, base_amt), add(total, amt)
        adds = [(e["item_key"], "Extra", "extra") for e in sel["extras"].get(r["room_id"], []) if e["id"] not in off]
        adds += [(t["item_key"], f"Finishing touch · {t['item']['family_name']}", "touch") for t in touches.get(r["room_id"], []) if t["key"] not in off]
        for key, slot, kind in adds:
            if key not in items:
                continue
            b1, m1 = band_of(key)
            amt = money(b1, Decimal(1), Decimal("1.00"))
            lines.append({"room_id": r["room_id"], "room": room["name"], "slot": slot, "category": items[key]["family_name"], "item": items[key]["title"],
                          "style_item": None, "qty": 1, "factor": "1.00", "kind": kind, "band": b1, "band_meta": m1, "base": amt if kind == "touch" else dict(ZERO),
                          "amount": amt, "change": dict(ZERO) if kind == "touch" else amt})
            total = add(total, amt)
            if kind == "touch":  # finishing touches are part of the design's proposal, not a change
                base_total = add(base_total, amt)
    rb = await db.rate_books.find_one({"version": await rb_version()}, {"_id": 0, "data.round_to_paise": 1})
    step = Decimal((rb or {}).get("data", {}).get("round_to_paise", 100000))
    rnd = lambda v: {k: int((Decimal(v[k]) / step).quantize(Decimal("1"), rounding=ROUND_HALF_UP) * step) for k in ("low", "high")}  # noqa: E731
    by_room, by_cat = {}, {}
    for x in lines:
        by_room[x["room"]] = add(by_room.get(x["room"], dict(ZERO)), x["amount"])
        by_cat[x["category"]] = add(by_cat.get(x["category"], dict(ZERO)), x["amount"])
    return {"lines": lines, "subtotal": total, "total": rnd(total), "base_subtotal": base_total, "base_total": rnd(base_total), "change": add(total, base_total, -1),
            "by_room": by_room, "by_category": by_cat, "label": "GST extra", "rate_book_version": await rb_version(), "bands_version": bd["version"],
            "bands_reviewed": bd["reviewed"], "unbanded": sorted({x["item"] for x in lines if x["band_meta"]["source"].startswith("look level")})}


def public_view(e):
    if not e:
        return e
    hide = lambda x: {k: v for k, v in x.items() if k not in ("band", "band_meta")}  # noqa: E731
    return {**{k: v for k, v in e.items() if k != "unbanded"}, "lines": [hide(x) for x in e["lines"]]}


@router.get("/families/{fid}/price", summary="Engine price analysis of the effective selection (paise; range GST extra). Estimator / Owner get bands, confidence and source")
async def price(fid: str, unit_id: Optional[str] = None, user=Depends(pricing)):
    t = time.monotonic()
    e = await engine(await context(fid, unit_id))
    if not e:
        return {"chosen": None, "message": "Choose an InDesign style first"}
    out = e if user["role"] in ("Owner", "Estimator") else public_view(e)
    return {**out, "ms": int((time.monotonic() - t) * 1000)}


# ---------- narrative ----------
def rupees(p):
    v = p // 100
    s = str(v)
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        head = re.sub(r"(\d)(?=(\d\d)+$)", r"\1,", head)
        s = f"{head},{tail}"
    return f"₹{s}"


def facts(e):
    top = sorted(e["lines"], key=lambda x: -x["amount"]["high"])[:6]
    changed = [x for x in e["lines"] if x["kind"] in ("swap", "extra")]
    amounts = {rupees(e["total"]["low"]), rupees(e["total"]["high"]), rupees(abs(e["change"]["low"])), rupees(abs(e["change"]["high"]))}
    rows = []
    for x in top + changed:
        amounts |= {rupees(x["amount"]["low"]), rupees(x["amount"]["high"]), rupees(abs(x["change"]["low"])), rupees(abs(x["change"]["high"]))}
        rows.append({"room": x["room"], "item": x["item"], "kind": x["kind"], "range": f"{rupees(x['amount']['low'])}–{rupees(x['amount']['high'])}",
                     **({"vs_style": f"{rupees(x['change']['low'])}–{rupees(x['change']['high'])}"} if x["kind"] != "style" else {})})
    for k, v in e["by_room"].items():
        amounts |= {rupees(v["low"]), rupees(v["high"])}
    return {"total": f"{rupees(e['total']['low'])}–{rupees(e['total']['high'])}", "change_vs_style": f"{rupees(e['change']['low'])}–{rupees(e['change']['high'])}",
            "rooms": {k: f"{rupees(v['low'])}–{rupees(v['high'])}" for k, v in e["by_room"].items()}, "lines": rows}, amounts


def engine_summary(e):
    top = sorted(e["lines"], key=lambda x: -x["amount"]["high"])[:3]
    return (f"Total {rupees(e['total']['low'])}–{rupees(e['total']['high'])} (GST extra). Biggest items: " + "; ".join(f"{x['item']} ({x['room']})" for x in top) +
            (f". Changes vs the style: {rupees(e['change']['low'])}–{rupees(e['change']['high'])}." if any(x["kind"] != "style" for x in e["lines"]) else "."))


def complete(text):
    t = text.strip()
    if not re.search(r"[.!?।]$", t):
        return False
    n = len([x for x in re.split(r"(?<=[.!?।])\s+", t) if x.strip()])
    return 3 <= n <= 4


async def validate(text, e, amounts):
    if not complete(text):
        return False
    found = set(re.findall(r"₹\s?\d[\d,]*\d|₹\s?\d", text))
    if any(a.replace(" ", "") not in amounts for a in found):
        return False
    titles = await db.items.distinct("title")
    allowed = {x["item"] for x in e["lines"]} | {x["style_item"] for x in e["lines"] if x["style_item"]}
    low = text.lower()
    return not any(t.lower() in low for t in titles if len(t) > 6 and t not in allowed)


@router.post("/families/{fid}/price/narrative", summary="Short AI narrative of cost drivers and savings ideas from engine numbers only; validated; 20 s timeout → engine-only summary. Header X-VV-Force-AI-Failure: 1 = test hook")
async def narrative(fid: str, unit_id: Optional[str] = None, user=Depends(sales), x_vv_force_ai_failure: Optional[str] = Header(default=None)):
    c = await context(fid, unit_id)
    e = await engine(c)
    if not e:
        raise AppError(400, "Choose an InDesign style first")
    fx, amounts = facts(e)
    h = hashlib.sha256(json.dumps(fx, sort_keys=True).encode()).hexdigest()[:16]
    cache = await db.narratives.find_one({"hash": h, "ok": True}, {"_id": 0})
    if cache and not x_vv_force_ai_failure and complete(cache["text"]):
        return {"text": cache["text"], "source": "ai", "cached": True, "summary": engine_summary(e)}
    if not x_vv_force_ai_failure and not await paid_ai.is_on("price_narrative"):  # Owner pause: engine summary, no AI call
        return {"text": None, "source": "engine", "message": UNAVAILABLE, "paused": paid_ai.paused_message("price_narrative"), "summary": engine_summary(e)}
    t = time.monotonic()
    try:
        ok, text = False, ""
        for attempt in range(2):
            raw = await llm("You explain an interior-design price estimate to an Indian family. Use ONLY the items and rupee amounts given. Write EXACTLY 3 complete sentences, under 75 words in total: sentence 1 the total and the biggest cost driver, sentence 2 the next driver, sentence 3 one savings idea (e.g. keep the style item instead of a swap or extra). End with a full stop. Quote any rupee amount exactly as written in the data (copy it, never round, never say roughly); mention at most 4 amounts. No new numbers, no GST maths.",
                        json.dumps(fx, ensure_ascii=False), f"narr-{fid}-{uid()[:8]}", max(1.0, 20 - (time.monotonic() - t)), bool(x_vv_force_ai_failure))
            text = (raw or "").strip()
            ok = bool(text) and await validate(text, e, amounts)
            if ok or time.monotonic() - t > 14:
                break
        await ai_log("narrative", ok, int((time.monotonic() - t) * 1000), user["name"], fid, None if ok else "discarded (incomplete sentences or items/amounts not in engine output) — " + text[:400])
        if ok:
            await db.narratives.update_one({"hash": h}, {"$set": {"hash": h, "text": text, "ok": True, "at": now_iso()}}, upsert=True)
            return {"text": text, "source": "ai", "cached": False, "summary": engine_summary(e)}
        return {"text": None, "source": "engine", "message": "Engine summary shown — the AI text didn't match the numbers", "summary": engine_summary(e)}
    except Exception as ex:  # noqa: BLE001
        if not x_vv_force_ai_failure:  # the test hook fails before any AI call: nothing to log
            await ai_log("narrative", False, int((time.monotonic() - t) * 1000), user["name"], fid, str(ex)[:120])
        return {"text": None, "source": "engine", "message": UNAVAILABLE, "summary": engine_summary(e)}
