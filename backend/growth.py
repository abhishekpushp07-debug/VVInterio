"""Cycle 9A growth engine: per-family targets, Claude concept specs, count-once guard, GPT Image 2 concept images, review queue, waves with caps."""
import asyncio
import base64
import difflib
import io
import json
import logging
import os
import re
import time
import uuid
from datetime import datetime, timedelta, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, Header
from fastapi.concurrency import run_in_threadpool
from PIL import Image
from pydantic import BaseModel, Field

import paid_ai
from core import AppError, current_user, db, now_iso
from routes_studio import roles_only

log = logging.getLogger("growth")
router = APIRouter(prefix="/api/growth", tags=["Growth engine (cycle 9A)"])
owner = roles_only(["Owner"], "Only the owner can change growth settings")
designer = roles_only(["Owner", "Designer"], "Only the owner or a designer can run or review concepts")
LABEL, PRE = "AI concept — VV Interio", "Pre-approved — designer may reject"
PAUSED = "Paused — add Universal Key balance (Profile → Universal Key → Add balance)"
GOAL, STRETCH, BASELINE = 15360, 30720, 1536
LEVELS = {"minimal": "Minimal", "modern": "Modern", "royal": "Luxe"}
SRC_LEVEL = {"minimal": "Minimal", "modern": "Modern", "royal": "Royal"}
STOP = {"a", "an", "the", "and", "with", "of", "in", "on", "for", "to", "style", "design"}
TASKS = {}


class BalanceExhausted(Exception):
    pass


def norm(s):
    return " ".join(sorted(w for w in re.sub(r"[^a-z ]", " ", (s or "").lower()).split() if w not in STOP))


def signature(form, mechanism):
    return f"{norm(form)}|{norm(mechanism)}"


async def settings():
    return {"preapproval": True, "wave_cap": 20, "daily_image_cap": 60, **(await db.growth_settings.find_one({"id": "growth"}, {"_id": 0}) or {})}


def today():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


# ---------- targets ----------
async def approved_counts():
    out = {}
    async for c in db.concepts.find({"approved_levels.0": {"$exists": True}}, {"_id": 0, "family": 1}):
        out[c["family"]] = out.get(c["family"], 0) + 1
    return out


@router.get("/targets", summary="Per family: baseline, approved concepts, 10X / 20X targets and gap")
async def targets(user=Depends(current_user)):
    ap = await approved_counts()
    rows = []
    async for t in db.research_topics.find({"kind": "source family"}, {"_id": 0, "key": 1, "name": 1, "source_count": 1, "target10x": 1, "target20x": 1}).sort("key", 1):
        a = ap.get(t["key"], 0)
        rows.append({"family": t["key"], "name": t["name"], "baseline": t["source_count"], "approved": a, "target10x": t["target10x"], "target20x": t["target20x"],
                     "gap": max(0, t["target10x"] - t["source_count"] - a)})
    return {"families": rows}


# ---------- specs (Claude Sonnet 5.5) ----------
async def ask_claude(prompt, image_jpeg=None):
    await paid_ai.require("growth")
    from emergentintegrations.llm.chat import ImageContent, LlmChat, UserMessage
    from helper import MODEL
    chat = LlmChat(api_key=os.environ["EMERGENT_LLM_KEY"], session_id=uuid.uuid4().hex,
                   system_message="You are a senior furniture designer for an Indian interior studio. Reply with JSON only.").with_model(*MODEL).with_params(max_tokens=8000)
    msg = UserMessage(text=prompt, file_contents=[ImageContent(image_base64=base64.b64encode(image_jpeg).decode())] if image_jpeg else None)
    t = time.time()
    r = await chat.send_message(msg)
    await db.ai_calls.insert_one({"id": uuid.uuid4().hex, "kind": "growth_vision" if image_jpeg else "growth_spec", "model": MODEL[1], "at": now_iso(), "ms": int(1000 * (time.time() - t))})
    m = re.search(r"[\[{].*[\]}]", r or "", re.S)
    try:
        return json.loads(m.group(0)) if m else None
    except json.JSONDecodeError:
        return None


async def gen_specs(family, level, n, earlier):
    t = await db.research_topics.find_one({"key": family}, {"_id": 0}) or {}
    subs = [s["name"] async for s in db.research_topics.find({"parent": family}, {"_id": 0, "name": 1})]
    have = [f"{i['title']} ({i.get('form')})" async for i in db.items.find({"family": family}, {"_id": 0, "title": 1, "form": 1}).limit(60)]
    prompt = (f"Family: {t.get('name', family)}. Level: {LEVELS[level]} (brief: {(t.get('commissioning') or {}).get(SRC_LEVEL[level])}). "
              f"Commissioning ideas: {json.dumps(t.get('commissioning'))}. Research shot brief: {t.get('shot_brief')}. Required check: {t.get('required_check')}. "
              f"Sub-topics: {', '.join(subs[:12])}.\nExisting designs (do NOT repeat their form or mechanism): {'; '.join(have)}.\nEarlier concepts (do NOT repeat): {'; '.join(x[:90] for x in earlier[-90:])}.\n"
              f"Keep every field to one short sentence. Write {n} NEW, genuinely distinct designs for Indian apartments — each a different form or functional mechanism (never just a new colour, size, view or kit). "
              'Return a JSON array: [{"name","form","mechanism","materials":[..],"finish","dimensions_cm":{"w":0,"d":0,"h":0},"level":"' + level + '","rooms":[..]}]')
    out = await ask_claude(prompt)
    if not isinstance(out, list):
        out = await ask_claude(prompt + "\nReturn strictly valid JSON (escape inch marks; no trailing commas).")
    if not isinstance(out, list):
        raise AppError(502, "Concept specs could not be read — try the wave again")
    return [s for s in (out or []) if isinstance(s, dict) and s.get("name") and s.get("form")][:n]


async def guard(family, spec):
    """Count-once: same family, same form + mechanism signature, or near-identical text → duplicate."""
    sig = signature(spec.get("form"), spec.get("mechanism"))
    if await db.concepts.find_one({"family": family, "signature": sig}, {"_id": 1}):
        return "Duplicate — count once (same form + mechanism as an earlier concept)"
    txt = norm(f"{spec['name']} {spec.get('form')} {spec.get('mechanism')}")
    async for c in db.concepts.find({"family": family, "archived": {"$ne": True}}, {"_id": 0, "name": 1, "form": 1, "mechanism": 1}):
        if difflib.SequenceMatcher(None, txt, norm(f"{c['name']} {c['form']} {c['mechanism']}")).ratio() >= 0.85:
            return f"Duplicate — count once (near-identical to {c['name']})"
    async for i in db.items.find({"family": family}, {"_id": 0, "title": 1}):
        if difflib.SequenceMatcher(None, norm(spec["name"]), norm(i["title"])).ratio() >= 0.9:
            return f"Duplicate — count once (matches existing design {i['title']})"
    return await semantic_dup(family, spec, txt)


async def semantic_dup(family, spec, txt):
    words = set(txt.split())
    near = []
    async for c in db.concepts.find({"family": family, "status": {"$in": ["approved", "review"]}}, {"_id": 0, "name": 1, "form": 1, "mechanism": 1}):
        w2 = set(norm(f"{c['name']} {c['form']} {c['mechanism']}").split())
        j = len(words & w2) / max(1, len(words | w2))
        if j >= 0.12:
            near.append((j, c))
    near = [c for _, c in sorted(near, key=lambda x: -x[0])[:12]]
    if not near:
        return None
    lst = "\n".join(f"{k + 1}. {c['name']}: {c['form']} / {c['mechanism']}" for k, c in enumerate(near))
    try:
        out = await ask_claude(f"Candidate: {spec['name']}: {spec.get('form')} / {spec.get('mechanism')}\nEarlier designs:\n{lst}\n"
                               'Would a buyer see the candidate as essentially the SAME product (same overall form AND same functional mechanism) as one earlier design? '
                               'Reply {"same_as": <number or null>}')
        k = (out or {}).get("same_as") if isinstance(out, dict) else None
        if isinstance(k, int) and 1 <= k <= len(near):
            return f"Duplicate — count once (same form + mechanism as {near[k - 1]['name']})"
    except Exception as e:  # noqa: BLE001
        log.warning("semantic guard skipped: %s", str(e)[:120])
    return None


# ---------- images ----------
def dhash(data):
    im = Image.open(io.BytesIO(data)).convert("L").resize((9, 8), Image.LANCZOS)
    px = list(im.getdata())
    return "".join("1" if px[r * 9 + c] > px[r * 9 + c + 1] else "0" for r in range(8) for c in range(8))


def collage_score(data):
    import numpy as np
    im = np.asarray(Image.open(io.BytesIO(data)).convert("L").resize((256, 256)), dtype=float)
    return max(float((np.abs(np.diff(a, axis=0)) > 18).mean(axis=1)[25:230].max()) for a in (im, im.T))


def ham(a, b):
    return sum(x != y for x, y in zip(a, b))


def prompts(spec, family_name):
    d = spec.get("dimensions_cm") or {}
    size = f"about {d.get('w')} × {d.get('d')} × {d.get('h')} cm" if d.get("w") else ""
    base = f"{spec['name']} — {spec.get('form')}; mechanism: {spec.get('mechanism')}; materials: {', '.join(spec.get('materials') or [])}; finish: {spec.get('finish')}; {size}"
    nt = "no people, no text, no letters, no logos, no watermark"
    return {"product": f"Studio product photograph of a single {family_name} design: {base}. Isolated on a seamless warm off-white background, soft shadow, three-quarter view, realistic proportions, {nt}.",
            "room": f"Photorealistic interior photograph of a modern Indian apartment {', '.join(spec.get('rooms') or ['living room'])} featuring {base}. Natural daylight, realistic proportions, editorial architectural photography, {nt}."}


async def count_image():
    s = await settings()
    u = await db.growth_usage.find_one_and_update({"date": today()}, {"$inc": {"images": 1}}, upsert=True, return_document=True)
    if u["images"] > s["daily_image_cap"]:
        await db.growth_usage.update_one({"date": today()}, {"$inc": {"images": -1}})
        raise AppError(429, "Daily image cap reached")


def classify(e):
    if re.search(r"budget|balance|insufficient|quota|credit|spend limit|limit reached", str(e), re.I):
        return "balance"
    if re.search(r"429|rate.?limit|too many|overloaded|503", str(e), re.I):
        return "rate"
    return None


async def with_backoff(fn, force_balance=False):
    if force_balance:
        raise BalanceExhausted("forced (test hook)")
    for k in range(4):
        try:
            return await fn()
        except BalanceExhausted:
            raise
        except Exception as e:  # noqa: BLE001
            kind = classify(e)
            if kind == "balance":
                raise BalanceExhausted(str(e)[:200])
            if kind != "rate" or k == 3:
                raise
            await asyncio.sleep(15 * (k + 1))


async def make_image(prompt, force_balance=False):
    from editorial import generate_bytes
    await paid_ai.require("growth")
    return await with_backoff(lambda: generate_bytes(prompt, "growth"), force_balance)


def jpeg_bytes(data, cap=1024):
    im = Image.open(io.BytesIO(data)).convert("RGB")
    im.thumbnail((cap, cap))
    b = io.BytesIO()
    im.save(b, "JPEG", quality=88)
    return b.getvalue()


async def room_edit(product, spec, force_balance=False):
    """In-room shot as an EDIT of the product shot (Gemini Nano Banana Pro with the product as reference image)."""
    await paid_ai.require("growth")
    from emergentintegrations.llm.chat import ImageContent, LlmChat, UserMessage
    ref = await run_in_threadpool(jpeg_bytes, product)
    rooms = ", ".join(spec.get("rooms") or ["living room"])

    async def go():
        chat = LlmChat(api_key=os.environ["EMERGENT_LLM_KEY"], session_id=uuid.uuid4().hex, system_message="You place an exact product photo into a realistic room scene.").with_model(
            "gemini", "gemini-3-pro-image-preview").with_params(modalities=["image", "text"])
        _, ims = await chat.send_message_multimodal_response(UserMessage(
            text=f"Place this exact {spec['name']} — identical colour, legs, cushions, proportions and mechanism, unchanged — in a photorealistic modern Indian apartment {rooms} "
                 "with natural daylight and realistic scale. Keep the product identical. ONE single photograph from one camera angle — never a collage, grid, split-screen or multiple panels. No people, no text, no letters, no logos, no watermark.",
            file_contents=[ImageContent(image_base64=base64.b64encode(ref).decode())]))
        if not ims:
            raise RuntimeError("No edited image returned")
        return base64.b64decode(ims[0]["data"])
    return await with_backoff(go, force_balance)


async def match_check(product, room, spec):
    await paid_ai.require("growth")
    if await run_in_threadpool(collage_score, room) >= 0.95:
        return False, "Room shot is a collage / multi-panel image"
    from emergentintegrations.llm.chat import ImageContent
    a, b = await run_in_threadpool(jpeg_bytes, product, 768), await run_in_threadpool(jpeg_bytes, room, 768)
    from emergentintegrations.llm.chat import LlmChat, UserMessage
    from helper import MODEL
    chat = LlmChat(api_key=os.environ["EMERGENT_LLM_KEY"], session_id=uuid.uuid4().hex, system_message="Reply with JSON only.").with_model(*MODEL).with_params(max_tokens=400)
    r = await chat.send_message(UserMessage(text=f"Image 1 is a product shot of '{spec['name']}', image 2 a room shot. Is the SAME product in image 2 (same colour family, form and mechanism), AND is image 2 one single photograph (not a collage, grid or multi-panel image)? "
                                                 'Reply {"match": true|false, "single_photo": true|false, "reason": "short"}', file_contents=[ImageContent(image_base64=base64.b64encode(a).decode()), ImageContent(image_base64=base64.b64encode(b).decode())]))
    await db.ai_calls.insert_one({"id": uuid.uuid4().hex, "kind": "growth_match", "model": MODEL[1], "at": now_iso()})
    m = re.search(r"\{.*\}", r or "", re.S)
    try:
        j = json.loads(m.group(0)) if m else {}
    except json.JSONDecodeError:
        j = {}
    if j.get("single_photo") is False:
        return False, "Room shot is a collage / multi-panel image"
    return bool(j.get("match")), j.get("reason", "No answer")


async def store_img(c, kind, data, h, dup, seconds, attempts, extra=None):
    from media import make_asset
    asset = await run_in_threadpool(make_asset, "concept", f"concept/{c['id']}/{kind}/{uuid.uuid4().hex[:6]}", data, "image/png", {"concept": c["id"], "label": LABEL})
    asset.update({"audience": "Private", "rights": "AI concept", "review": {"provider": "VV Interio (AI)", "licence": "AI generated — VV Interio", "landingURL": "AI generated — VV Interio",
                                                                         "authorisationEvidence": f"Generated for concept {c['id']}", "permittedUses": "studio concept review"}})
    await db.assets.replace_one({"id": asset["id"]}, asset, upsert=True)
    return {"kind": kind, "asset_id": asset["id"], "dhash": h, "status": "Needs new view" if dup else "ok", "label": LABEL, "seconds": seconds, "attempts": attempts, **(extra or {})}


async def concept_images(c, family_name, force_balance=False):
    others = [h async for x in db.concepts.find({"family": c["family"], "id": {"$ne": c["id"]}, "archived": {"$ne": True}}, {"_id": 0, "images": 1}) for h in (i.get("dhash") for i in x.get("images", [])) if h]
    p = prompts(c, family_name)["product"]
    t0 = time.time()
    for attempt in (1, 2):
        await count_image()
        try:
            prod = await make_image(p, force_balance)
        except Exception:
            await db.growth_usage.update_one({"date": today()}, {"$inc": {"images": -1}})
            raise
        h = await run_in_threadpool(dhash, prod)
        dup = any(ham(h, o) <= 5 for o in others)
        if not dup:
            break
    imgs = [await store_img(c, "product", prod, h, dup, round(time.time() - t0, 1), attempt)]
    t1 = time.time()
    for attempt in (1, 2):
        await count_image()
        try:
            room = await room_edit(prod, c, force_balance)
        except Exception:
            await db.growth_usage.update_one({"date": today()}, {"$inc": {"images": -1}})
            raise
        ok, why = await match_check(prod, room, c)
        if ok:
            break
    imgs.append(await store_img(c, "room", room, await run_in_threadpool(dhash, room), False, round(time.time() - t1, 1), attempt, {"match": {"pass": ok, "reason": why}, "method": "edit of product shot"}))
    return imgs


async def vision_check(c):
    from media import _serve
    data, _ = await _serve(next(i["asset_id"] for i in c["images"] if i["kind"] == "product"), "card")
    im = Image.open(io.BytesIO(data)).convert("RGB")
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=85)
    spec = {k: c.get(k) for k in ("name", "form", "mechanism", "materials", "finish", "dimensions_cm")}
    r = await ask_claude(f"Does this product image match the spec {json.dumps(spec)} with realistic, undistorted furniture and no visible text or watermark? "
                         'Reply {"pass": true|false, "reason": "short"}', buf.getvalue())
    return bool(r and r.get("pass")), (r or {}).get("reason", "No answer")


# ---------- publish approved concepts as library items (level-only) ----------
async def publish(cid):
    c = await db.concepts.find_one({"id": cid}, {"_id": 0})
    key = f"concept-{cid[:12]}"
    if not c or not c.get("approved_levels"):
        await db.items.update_one({"key": key, "source": "concept"}, {"$set": {"status": "draft", "withdrawn": True, "withdrawn_at": now_iso()}})
        return None
    fam = await db.families.find_one({"key": c["family"]}, {"_id": 0, "name": 1}) or await db.research_topics.find_one({"key": c["family"]}, {"_id": 0, "name": 1}) or {"name": c["family"]}
    first = await db.items.find_one({"family": c["family"]}, {"_id": 0, "family_order": 1}) or {}
    d = c.get("dimensions_cm") or {}
    dims = {a["id"]: a async for a in db.assets.find({"id": {"$in": [i["asset_id"] for i in c["images"]]}}, {"_id": 0, "id": 1, "width": 1, "height": 1})}
    imgs = [{"asset_id": i["asset_id"], "role": "Concept product" if i["kind"] == "product" else "Concept in room", "label": LABEL,
             "w": dims.get(i["asset_id"], {}).get("width", 1024), "h": dims.get(i["asset_id"], {}).get("height", 1024)} for i in c["images"]]
    doc = {"key": key, "id": key, "string_id": key, "title": c["name"], "family": c["family"], "family_name": fam.get("name"), "family_order": first.get("family_order", 99),
           "form": c.get("form"), "finish": c.get("finish"), "rooms": [r for r in (c.get("rooms") or []) if isinstance(r, str)], "theme": ",".join(c["approved_levels"]), "approved_themes": c["approved_levels"],
           "status": "approved", "audience": "private", "source": "concept", "source_label": LABEL, "hero_asset": imgs[0]["asset_id"], "images": imgs, "image_count": len(imgs),
           "dimension_text": f"{d.get('w')} × {d.get('d')} × {d.get('h')} cm (indicative)" if d.get("w") else "", "concept_id": cid,
           "search_text": f"{c['name']} {c.get('form')} {c.get('mechanism')} {fam.get('name')}".lower(), "created_at": c.get("created_at")}
    await db.items.update_one({"key": key}, {"$set": doc}, upsert=True)
    return key


class FitIn(BaseModel):
    key: str
    room_l_ft: float = Field(gt=0, le=60)
    room_w_ft: float = Field(gt=0, le=60)


@router.post("/check-fit", summary="Check fit — planning only: concept/bed indicative dimensions vs the room, using bed sizing + bench spec fit data")
async def check_fit(b: FitIn, user=Depends(current_user)):
    it = await db.items.find_one({"key": b.key}, {"_id": 0, "title": 1, "family": 1, "concept_id": 1, "dimension_text": 1})
    if not it:
        raise AppError(404, "Item not found")
    c = it.get("concept_id") and await db.concepts.find_one({"id": it["concept_id"]}, {"_id": 0, "dimensions_cm": 1})
    d = (c or {}).get("dimensions_cm") or {}
    w, dp, src = d.get("w"), d.get("d"), "concept indicative dimensions"
    if it["family"] == "beds" and not (w and dp):
        beds = (await db.fit_data.find_one({"id": "beds"}, {"_id": 0}) or {}).get("mattress_cm", {})
        txt = f"{it['title']} {it.get('dimension_text') or ''}".lower()
        m = re.search(r"default (cal-king|king|queen|double|single|oversized)", txt)
        size = m.group(1) if m else next((k for k in ("cal-king", "king", "queen", "double", "single") if re.search(rf"\b{k}\b", txt)), "queen")
        if beds.get(size):
            w, dp, src = beds[size][0] + 20, beds[size][1] + 15, f"bed sizing ({size} mattress + frame allowance)"
    note = None
    if it["family"] in ("benches", "builtinbench", "dbench"):
        spec = (await db.fit_data.find_one({"id": "bench_spec"}, {"_id": 0}) or {}).get("spec", {})
        m = re.search(r"(\d{2})$", b.key)
        note = (spec.get(m.group(1)) if m else None) or next(iter(spec.values()), None)
        note = note and f"Measure: {note['measure']}. Hardware: {note['hardware']}"
    if not (w and dp):
        if note:
            return {"verdict": "Measure on site", "label": "Planning only", "footprint_cm": [], "clearance_cm": None, "basis": "bench spec", "note": note}
        raise AppError(400, "No indicative dimensions for this item")
    L, W = b.room_l_ft * 30.48, b.room_w_ft * 30.48
    opts = [Wf - d2 for Lf, Wf in ((L, W), (W, L)) for w2, d2 in ((w, dp),) if Lf >= w2]
    clear = max(opts) if opts else -1
    verdict = "Fits" if clear >= 75 else "Tight" if clear >= 45 else "Does not fit"
    return {"verdict": verdict, "label": "Planning only", "footprint_cm": [w, dp], "clearance_cm": round(clear), "basis": src, "note": note}


# ---------- concept run ----------
async def run_family(wave, family, level, n):
    if wave.get("force_balance"):  # test hook: the balance is exhausted before the first AI call, so a test wave never spends credit
        raise BalanceExhausted("forced (test hook)")
    t = await db.research_topics.find_one({"key": family}, {"_id": 0, "name": 1})
    earlier = [f"{c['name']} ({c['form']}; {c['mechanism']})" async for c in db.concepts.find({"family": family, "archived": {"$ne": True}}, {"_id": 0, "name": 1, "form": 1, "mechanism": 1})]
    t0 = time.time()
    specs = []
    while len(specs) < n:
        got = await gen_specs(family, level, min(5, n - len(specs)), earlier + [x["name"] for x in specs])
        if not got:
            break
        specs += got
    spec_s = round(time.time() - t0, 1)
    s = await settings()
    for spec in specs:
        dup = await guard(family, spec)
        if dup:
            await db.concept_log.insert_one({"id": uuid.uuid4().hex, "wave": wave["id"], "family": family, "spec": spec, "result": dup, "at": now_iso()})
            await db.growth_waves.update_one({"id": wave["id"]}, {"$inc": {"duplicates": 1}})
            continue
        c = {"id": uuid.uuid4().hex, "family": family, "level": level, "wave": wave["id"], **{k: spec.get(k) for k in ("name", "form", "mechanism", "materials", "finish", "dimensions_cm", "rooms")},
             "signature": signature(spec.get("form"), spec.get("mechanism")), "status": "generating", "approved_levels": [], "label": LABEL, "created_at": now_iso(), "spec_seconds": spec_s}
        await db.concepts.insert_one(dict(c))
        t1 = time.time()
        c["images"] = await concept_images(c, t["name"], wave.get("force_balance"))
        upd = {"images": c["images"], "status": "review", "image_seconds": round(time.time() - t1, 1)}
        matched = c["images"][-1].get("match", {}).get("pass")
        if not matched:
            upd["hold"] = "Room shot does not match the product — designer review"
        if s["preapproval"] and matched:
            ok, why = await vision_check(c)
            upd["vision"] = {"pass": ok, "reason": why}
            if ok:
                upd.update(status="approved", approved_levels=[level], approval_label=PRE, approved_by="Studio pre-approval")
        await db.concepts.update_one({"id": c["id"]}, {"$set": upd})
        await publish(c["id"])
        if upd.get("status") == "approved":
            await qc_bump()
        await db.growth_waves.update_one({"id": wave["id"]}, {"$inc": {"designs": 1, "images": len(c["images"])}, "$set": {"updated_at": now_iso()}})


async def wave_loop(wid):
    w = await db.growth_waves.find_one({"id": wid}, {"_id": 0})
    plan = w.get("plan") or [[f, w["level"], w["per_family"]] for f in w["families"]]
    done = set(w.get("done_tasks") or [])
    sem = asyncio.Semaphore(w.get("concurrency", 1))
    stop = {"err": None}

    async def task(i, fam, level, n):
        async with sem:
            if stop["err"] or i in done:
                return
            cur = await db.growth_waves.find_one({"id": wid}, {"_id": 0, "designs": 1, "cap": 1, "status": 1})
            if cur["status"] != "running" or cur["designs"] >= cur["cap"]:
                return
            try:
                await run_family(cur | {"id": wid, "force_balance": w.get("force_balance")}, fam, level, min(n, cur["cap"] - cur["designs"]))
                await db.growth_waves.update_one({"id": wid}, {"$addToSet": {"done_tasks": i}, "$inc": {"cursor": 1}, "$set": {"retry_n": 0}})
            except AppError as e:
                if e.status == 502:
                    await db.growth_waves.update_one({"id": wid}, {"$inc": {"task_errors": 1}, "$push": {"errors": {"$each": [f"{fam}/{level}: {e.message}"], "$slice": -20}}})
                else:
                    stop["err"] = stop["err"] or e
            except BalanceExhausted as e:
                stop["err"] = stop["err"] or e
            except Exception as e:  # noqa: BLE001
                if classify(e) == "balance":
                    stop["err"] = stop["err"] or BalanceExhausted(str(e)[:200])
                    return
                log.warning("wave task %s/%s failed: %s", fam, level, str(e)[:200])
                await db.growth_waves.update_one({"id": wid}, {"$inc": {"task_errors": 1}, "$push": {"errors": {"$each": [f"{fam}/{level}: {str(e)[:120]}"], "$slice": -20}}})
    for _ in range(2):
        rank, order, fams, lvl = {}, [], {}, list(LEVELS)
        for i, t in enumerate(plan):
            rank[(t[0], t[1])] = rank.get((t[0], t[1]), -1) + 1
            fams.setdefault(t[0], len(fams))
            order.append((rank[(t[0], t[1])], fams[t[0]], lvl.index(t[1]) if t[1] in lvl else 0, i, t))
        await asyncio.gather(*[task(o[3], *o[4]) for o in sorted(order)])
        done = set((await db.growth_waves.find_one({"id": wid}, {"done_tasks": 1})).get("done_tasks") or [])
        if stop["err"] or len(done) >= len(plan):
            break
    if (await db.growth_waves.find_one({"id": wid}, {"pause_kind": 1}) or {}).get("pause_kind") == "owner":
        return
    e = stop["err"]
    if isinstance(e, BalanceExhausted) and w.get("force_balance"):
        await db.growth_waves.update_one({"id": wid}, {"$set": {"status": "paused", "message": PAUSED, "error": str(e)}})
    elif isinstance(e, BalanceExhausted):
        await pause_auto(wid, "daily_limit" if DAILY.search(str(e)) else "balance", str(e))
    elif isinstance(e, AppError) and e.status == 429:
        await pause_auto(wid, "image_cap", e.message)
    elif isinstance(e, AppError):
        await db.growth_waves.update_one({"id": wid}, {"$set": {"status": "paused", "message": f"Paused — {e.message}"}})
    else:
        await db.growth_waves.update_one({"id": wid, "status": "running"}, {"$set": {"status": "done", "finished_at": now_iso()}})
    if e:
        await db.concepts.update_many({"wave": wid, "status": "generating"}, {"$set": {"status": "interrupted", "archived": True, "interrupted_at": now_iso()}})


async def wave1_plan(total):
    rows = [t async for t in db.research_topics.find({"kind": "source family"}, {"_id": 0, "key": 1, "source_count": 1, "target10x": 1})]
    ap = await approved_counts()
    gaps = {r["key"]: max(1, r["target10x"] - r["source_count"] - ap.get(r["key"], 0)) for r in rows}
    g = sum(gaps.values())
    plan = []
    for k, v in sorted(gaps.items(), key=lambda x: -x[1]):
        n = max(3, round(total * v / g))
        for j, lv in enumerate(LEVELS):
            m = n // 3 + (1 if j < n % 3 else 0)
            while m > 0:
                plan.append([k, lv, min(5, m)])
                m -= 5
    return plan


DAILY = re.compile(r"daily.?(spend.?)?limit|daily_limit", re.I)
AUTO_MSG = {"daily_limit": "Paused — daily AI limit; auto-resumes", "balance": PAUSED + " · auto-retries slowly",
            "image_cap": "Paused — Owner daily image cap reached; auto-resumes tomorrow"}


OWNER_PAUSED = "Paused by Owner — resume anytime"


async def pause_auto(wid, kind, err):
    w = await db.growth_waves.find_one({"id": wid}, {"_id": 0, "retry_n": 1, "pause_kind": 1})
    if (w or {}).get("pause_kind") == "owner":
        return
    n = (w or {}).get("retry_n", 0)
    now = datetime.now(timezone.utc)
    if kind == "image_cap":
        at = (now + timedelta(days=1)).replace(hour=0, minute=5, second=0, microsecond=0)
    else:
        mins = min(180, 60 + 30 * n) if kind == "daily_limit" else min(360, 180 * (n + 1))
        at = now + timedelta(minutes=mins)
    await db.growth_waves.update_one({"id": wid}, {"$set": {"status": "paused", "message": AUTO_MSG[kind], "pause_kind": kind, "error": err[:200],
                                                           "auto_resume_at": at.isoformat(), "retry_n": n + 1}})


async def auto_tick():
    """Resume waves whose automatic retry time has come (honours caps: a wave that fails again simply re-pauses with backoff)."""
    out = []
    if not await paid_ai.is_on("growth"):  # Owner pause: no automatic resume / retries
        return out
    async for w in db.growth_waves.find({"status": "paused", "pause_kind": {"$ne": "owner"}, "auto_resume_at": {"$lte": now_iso()}}, {"_id": 0, "id": 1}):
        await db.growth_waves.update_one({"id": w["id"], "status": "paused"}, {"$set": {"status": "running", "message": None, "auto_resumed_at": now_iso()}, "$unset": {"auto_resume_at": ""}})
        start(w["id"])
        out.append(w["id"])
    return out


async def auto_loop():
    while True:
        try:
            await auto_tick()
        except Exception as e:  # noqa: BLE001
            log.warning("auto-resume tick failed: %s", str(e)[:200])
        await asyncio.sleep(60)


@router.post("/auto-resume/tick", summary="Owner / test hook: run the auto-resume check now (normally every 60 s)")
async def auto_tick_now(user=Depends(owner)):
    return {"resumed": await auto_tick()}


async def qc_bump():
    r = await db.growth_settings.find_one_and_update({"id": "qc"}, {"$inc": {"since": 1}}, upsert=True, return_document=True)
    if (r or {}).get("since", 0) >= 100:
        await db.growth_settings.update_one({"id": "qc"}, {"$set": {"since": 0}})
        asyncio.create_task(qc_run())


async def qc_run(n=20):
    """Sampled-quality guard: AI-vision re-check of 20 recent pre-approvals; failures are held for designer review."""
    from storage import get_object
    last = (await db.growth_qc.find_one({}, {"_id": 0, "at": 1}, sort=[("at", -1)]) or {}).get("at", "")
    pool = [c async for c in db.concepts.aggregate([{"$match": {"status": "approved", "approved_by": "Studio pre-approval", "created_at": {"$gt": last}}}, {"$sample": {"size": n}}])]
    held, errors = [], 0
    for c in pool:
        try:
            imgs = {}
            for i in c["images"][:2]:
                a = await db.assets.find_one({"id": i["asset_id"]}, {"_id": 0, "variants": 1})
                imgs[i["kind"]] = (await run_in_threadpool(get_object, a["variants"]["original"]["path"]))[0]
            ok, why = await match_check(imgs["product"], imgs["room"], c)
        except Exception as e:  # noqa: BLE001
            errors += 1
            ok, why = True, str(e)[:80]
        if not ok:
            held.append(c["id"])
            await db.concepts.update_one({"id": c["id"]}, {"$set": {"status": "review", "approved_levels": [], "approval_label": None, "hold": f"Sampled re-check: {why}"}})
            await publish(c["id"])
    doc = {"id": uuid.uuid4().hex, "at": now_iso(), "checked": len(pool), "held": held, "errors": errors}
    await db.growth_qc.insert_one(dict(doc))
    return doc


def start(wid):
    if TASKS.get(wid) and not TASKS[wid].done():
        return
    TASKS[wid] = asyncio.create_task(wave_loop(wid))


async def resume_on_startup():
    await db.concepts.update_many({"status": "generating"}, {"$set": {"status": "interrupted", "archived": True, "interrupted_at": now_iso()}})
    async for w in db.growth_waves.find({"status": "running"}, {"_id": 0, "id": 1}):
        if await paid_ai.is_on("growth"):
            start(w["id"])
    TASKS["_auto"] = asyncio.create_task(auto_loop())


class WaveIn(BaseModel):
    families: List[str] = Field(default_factory=list, max_length=60)
    level: str = "modern"
    plan: Optional[str] = None
    concurrency: int = Field(default=1, ge=1, le=6)
    per_family: int = Field(default=1, ge=1, le=5)
    cap: Optional[int] = Field(default=None, ge=1)


@router.post("/waves", summary="Start a resumable wave (per-wave design cap, Owner daily image cap). Test hook: X-VV-Force-Balance-Exhausted")
async def new_wave(b: WaveIn, user=Depends(designer), x_vv_force_balance_exhausted: Optional[str] = Header(default=None)):
    if b.level not in LEVELS:
        raise AppError(400, "Level is minimal, modern or royal")
    await paid_ai.require("growth")
    if not b.plan and not b.families:
        raise AppError(400, "Choose at least one family")
    known = {t["key"] async for t in db.research_topics.find({"kind": "source family"}, {"_id": 0, "key": 1})}
    if set(b.families) - known:
        raise AppError(400, "Unknown family: " + ", ".join(sorted(set(b.families) - known)))
    s = await settings()
    w = {"id": uuid.uuid4().hex, "status": "running", "families": b.families, "level": b.level, "per_family": b.per_family, "cap": min(b.cap or s["wave_cap"], s["wave_cap"], *([] if b.plan else [b.per_family * len(b.families)])),
         "designs": 0, "images": 0, "duplicates": 0, "cursor": 0, "by": user["name"], "started_at": now_iso(), "force_balance": bool(x_vv_force_balance_exhausted), "concurrency": b.concurrency}
    if b.plan == "wave1":
        w.update(plan=await wave1_plan(w["cap"]), name="Wave 1", families=["(wave 1 — all source families)"])
    await db.growth_waves.insert_one(dict(w))
    start(w["id"])
    return w


@router.post("/waves/{wid}/owner-pause", summary="Owner: pause a wave — no retries, no AI calls, auto-resume off until the Owner resumes; all data and the cursor are kept")
async def owner_pause(wid: str, user=Depends(owner)):
    w = await db.growth_waves.find_one({"id": wid}, {"_id": 0, "status": 1})
    if not w:
        raise AppError(404, "Wave not found")
    if w["status"] == "done":
        raise AppError(400, "This wave is finished")
    t = TASKS.pop(wid, None)
    if t and not t.done():
        t.cancel()
    await db.growth_waves.update_one({"id": wid}, {"$set": {"status": "paused", "pause_kind": "owner", "message": OWNER_PAUSED, "owner_paused_at": now_iso(), "owner_paused_by": user["name"]},
                                                   "$unset": {"auto_resume_at": ""}})
    await db.concepts.update_many({"wave": wid, "status": "generating"}, {"$set": {"status": "interrupted", "archived": True, "interrupted_at": now_iso()}})
    return {"ok": True, "message": OWNER_PAUSED}


@router.post("/waves/{wid}/resume", summary="Resume a paused wave")
async def resume(wid: str, user=Depends(designer)):
    w = await db.growth_waves.find_one({"id": wid}, {"_id": 0})
    if not w:
        raise AppError(404, "Wave not found")
    if w.get("pause_kind") == "owner" and user["role"] != "Owner":
        raise AppError(403, "Only the owner can resume a wave the owner paused")
    await paid_ai.require("growth")
    await db.growth_waves.update_one({"id": wid}, {"$set": {"status": "running", "message": None, "force_balance": False}, "$unset": {"auto_resume_at": "", "pause_kind": ""}})
    start(wid)
    return {"ok": True}


@router.get("/waves", summary="Waves (latest first)")
async def waves(user=Depends(current_user)):
    ws = [w async for w in db.growth_waves.find({}, {"_id": 0, "plan": 0, "done_tasks": 0}).sort("started_at", -1).limit(30)]
    agg = {}
    async for r in db.concepts.aggregate([{"$match": {"wave": {"$in": [w["id"] for w in ws]}}}, {"$group": {"_id": {"w": "$wave", "s": "$status"}, "n": {"$sum": 1}}}]):
        agg.setdefault(r["_id"]["w"], {})[r["_id"]["s"]] = r["n"]
    for w in ws:
        w["report"] = {k: agg.get(w["id"], {}).get(k, 0) for k in ("approved", "review", "rejected")} | {"generated": w["designs"], "duplicates": w["duplicates"], "images": w["images"]}
    return {"waves": ws}


class SettingsIn(BaseModel):
    preapproval: Optional[bool] = None
    wave_cap: Optional[int] = Field(default=None, ge=1, le=2000)
    daily_image_cap: Optional[int] = Field(default=None, ge=0, le=5000)


@router.patch("/settings", summary="Owner: Studio pre-approval switch, per-wave design cap, daily image cap")
async def patch_settings(b: SettingsIn, user=Depends(owner)):
    await db.growth_settings.update_one({"id": "growth"}, {"$set": {**b.model_dump(exclude_none=True), "id": "growth", "updated_by": user["name"], "updated_at": now_iso()}}, upsert=True)
    return await settings()


@router.get("/settings", summary="Growth settings")
async def get_settings(user=Depends(current_user)):
    return {**await settings(), "images_today": (await db.growth_usage.find_one({"date": today()}) or {}).get("images", 0)}


# ---------- review ----------
def concept_out(c):
    return {k: v for k, v in c.items() if k not in ("signature",)}


@router.get("/queue", summary="Concept review queue (Designer/Owner): status review | approved | rejected")
async def queue(status: Optional[str] = None, family: Optional[str] = None, user=Depends(designer)):
    q = {**({"status": status} if status else {}), **({"family": family} if family else {})}
    return {"concepts": [concept_out(c) async for c in db.concepts.find(q, {"_id": 0}).sort("created_at", -1).limit(200)]}


class ReviewIn(BaseModel):
    level: str
    approved: bool


@router.patch("/concepts/{cid}", summary="Designer approves a concept for a level (available for that level only) or rejects it")
async def review(cid: str, b: ReviewIn, user=Depends(designer)):
    c = await db.concepts.find_one({"id": cid}, {"_id": 0})
    if not c:
        raise AppError(404, "Concept not found")
    if c["status"] == "generating":
        raise AppError(409, "This concept is still generating — review it once both images are ready")
    if b.level not in LEVELS:
        raise AppError(400, "Level is minimal, modern or royal")
    lv = [x for x in c["approved_levels"] if x != b.level] + ([b.level] if b.approved else [])
    upd = {"approved_levels": lv, "status": "approved" if lv else "rejected", "approved_by": user["name"], "approval_label": None, "reviewed_at": now_iso()}
    await db.concepts.update_one({"id": cid}, {"$set": upd})
    await publish(cid)
    return concept_out(await db.concepts.find_one({"id": cid}, {"_id": 0}))


@router.get("/dashboard", summary="Growth dashboard: approved vs 15,360 / 30,720, per-family progress, waves, images, rejects, duplicates")
async def dashboard(user=Depends(current_user)):
    t = (await targets(user))["families"]
    approved = sum(r["approved"] for r in t) + await db.concepts.count_documents({"approved_levels.0": {"$exists": True}, "family": {"$nin": [r["family"] for r in t]}})
    imgs = next(iter([r["n"] async for r in db.concepts.aggregate([{"$group": {"_id": None, "n": {"$sum": {"$size": {"$ifNull": ["$images", []]}}}}}])]), 0)
    return {"baseline": BASELINE, "approved_concepts": approved, "total_unique": BASELINE + approved, "goal10x": GOAL, "stretch20x": STRETCH,
            "families": t, "waves": (await waves(user))["waves"][:5], "images_generated": imgs, "rejects": await db.concepts.count_documents({"status": "rejected"}),
            "duplicates_caught": await db.concept_log.count_documents({}), "in_review": await db.concepts.count_documents({"status": "review"}), "settings": await get_settings(user)}
