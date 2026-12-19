"""FIX1 PDF power-up, AI vision tier (REQ-2071/2072): only on an explicit "Improve with AI" tap, after the estimate is shown.
Each page image goes to Gemini 3 Flash vision on the Emergent LLM key and comes back as products with a crop box, name, category, size, material,
code and confidence. A page whose confidence stays below 0.6 is read again with Claude Opus 5.5. Hard cap $0.50 per PDF counting real spend only
(pdf2_ai.spent_on); the run stops before a call that could pass it. Tests pass their own `call` — the real one refuses when VV_TESTS=1."""
import asyncio
import base64
import io
import json
import os
import re
import time
import uuid

from starlette.concurrency import run_in_threadpool

import pdf2_ai
from core import db, now_iso
from storage import get_object

MODELS = {"flash": ("gemini", "gemini-3-flash-preview", "Gemini 3 Flash", 0.5 / 1e6, 3 / 1e6),
          "opus": ("anthropic", "claude-opus-5-5", "Claude Opus 5.5", 4 / 1e6, 20 / 1e6)}
SIDE, IMG_TOKENS, OUT_TOKENS, SAFETY, LOW, ESCALATE_SHARE = 768, 1120, 450, 1.15, 0.6, 0.2
SYSTEM = ("You read one page image of an interior-design vendor catalogue and list every distinct product photo on it. Ignore logos, page numbers, "
          "body text and whole-room scenes without one clear product. For each product return its box on the image as [x0,y0,x1,y1] in 0-1000 of the "
          "image width/height, a short name if printed, a singular category (prefer the allowed ones), size in cm [w,d,h] only if printed, "
          "material/finish if printed, product code if printed, and your confidence 0-1. Never return prices. Reply with JSON only: "
          '{"products":[{"box":[0,0,0,0],"name":null,"category":"…","size_cm":null,"material":null,"code":null,"confidence":0.0}]}')


def cost(model, in_tok, out_tok):
    _, _, _, i, o = MODELS[model]
    return round((in_tok * i + out_tok * o) * SAFETY, 5)


def prompt(allowed, n):
    return f"Allowed categories: {', '.join(allowed) or '(any)'}\nPage {n}."


def page_est(model, text):
    return cost(model, IMG_TOKENS + pdf2_ai.tokens(SYSTEM + text), OUT_TOKENS)


async def pages_of(jid):
    """Pages that have pictures: (page n, the page render's paths, its open pictures)."""
    renders = {c["page"]: c async for c in db.pdf_candidates.find({"job_id": jid, "kind": "page"}, {"_id": 0, "page": 1, "paths": 1, "w": 1, "h": 1, "phash": 1})}
    pics = {}
    async for c in db.pdf_candidates.find({"job_id": jid, "kind": "embedded", "status": {"$in": ["candidate", "filtered"]}}, {"_id": 0}):
        pics.setdefault(c["page"], []).append(c)
    return [(n, renders[n], pics.get(n, [])) for n in sorted(renders) if pics.get(n)]


async def estimate(j):
    allowed = await pdf2_ai.allowed_for(j)
    pages = await pages_of(j["id"])
    flash = sum(page_est("flash", prompt(allowed, n)) for n, _, _ in pages)
    reserve = round(ESCALATE_SHARE * sum(page_est("opus", prompt(allowed, n)) for n, _, _ in pages), 4)
    spent = await pdf2_ai.spent_on(j["id"])
    n = len(pages)
    return {"calls": n, "pages": n, "dollars": round(flash, 2), "up_to": round(min(pdf2_ai.CAP, flash + reserve), 2), "per_100_pages": round(100 * flash / n, 2) if n else 0,
            "pictures": sum(len(p) for _, _, p in pages), "scanned_batches": n, "text_batches": 0, "cap": pdf2_ai.CAP, "spent": spent,
            "model": "Gemini 3 Flash vision", "escalate": "Claude Opus 5.5 for pages below 60 % confidence"}


def jpeg(data):
    from PIL import Image
    im = Image.open(io.BytesIO(data))
    im.thumbnail((SIDE, SIDE))
    b = io.BytesIO()
    im.convert("RGB").save(b, "JPEG", quality=80)
    return base64.b64encode(b.getvalue()).decode()


async def real_call(model, text, image):
    if os.environ.get("VV_TESTS") == "1":
        raise RuntimeError("PDF AI vision is never called from tests")
    from emergentintegrations.llm.chat import ImageContent, LlmChat, UserMessage
    provider, name = MODELS[model][:2]
    chat = LlmChat(api_key=os.environ["EMERGENT_LLM_KEY"], session_id=f"pdf3-{uuid.uuid4().hex[:8]}", system_message=SYSTEM).with_model(provider, name)
    return await chat.send_message(UserMessage(text=text, file_contents=[ImageContent(image_base64=image)]))


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def parse(reply):
    """→ [{box (fractions), name, category, size, material, code, confidence}] — anything malformed is dropped."""
    m = re.search(r"\{.*\}", reply or "", re.S)
    try:
        rows = json.loads(m.group(0)).get("products", []) if m else []
    except Exception:  # noqa: BLE001
        return []
    out = []
    for r in rows if isinstance(rows, list) else []:
        b = r.get("box") if isinstance(r, dict) else None
        if not (isinstance(b, list) and len(b) == 4 and all(num(v) is not None for v in b)):
            continue
        x0, y0, x1, y1 = (max(0.0, min(1.0, num(v) / 1000)) for v in b)
        if x1 - x0 < 0.03 or y1 - y0 < 0.03:
            continue
        size = r.get("size_cm") if isinstance(r.get("size_cm"), list) else None
        size = dict(zip(("w", "d", "h"), [num(v) for v in size[:3]])) if size and all(num(v) is not None for v in size[:3]) else None
        txt = lambda k, n: (str(r.get(k)).strip()[:n] or None) if r.get(k) not in (None, "", "null") else None  # noqa: E731
        cat = txt("category", 60)
        out.append({"box": [round(v, 4) for v in (x0, y0, x1, y1)], "name": txt("name", 120), "category": cat and cat[0].upper() + cat[1:], "size": size,
                    "material": txt("material", 60), "code": txt("code", 30), "confidence": max(0.0, min(1.0, num(r.get("confidence")) or 0.0))})
    return out


def iou(a, b):
    ix, iy = max(0, min(a[2], b[2]) - max(a[0], b[0])), max(0, min(a[3], b[3]) - max(a[1], b[1]))
    u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - ix * iy
    return ix * iy / u if u else 0


def inside(small, big):
    ix, iy = max(0, min(small[2], big[2]) - max(small[0], big[0])), max(0, min(small[3], big[3]) - max(small[1], big[1]))
    return ix * iy >= 0.8 * (small[2] - small[0]) * (small[3] - small[1])


def page_conf(found):
    return round(sum(p["confidence"] for p in found) / len(found), 3) if found else 0.0


async def merge(jid, n, render, pics, found, model):
    """AI products → the page's pictures: a matching box gets the AI fields; a picture holding ≥ 2 AI products is set aside; every other AI product
    becomes a new picture cut from the page image (crop = its box). → number of pictures touched."""
    pool = [c for c in pics if c.get("pbox") and c["status"] == "candidate"]
    touched = 0
    for c in pics:
        if c.get("pbox") and c["status"] == "candidate" and sum(inside(p["box"], c["pbox"]) for p in found) >= 2:
            await db.pdf_candidates.update_one({"id": c["id"]}, {"$set": {"status": "filtered", "reason": "AI found several products in this picture — each is its own picture now"}})
            pool.remove(c)
    for k, p in enumerate(found):
        ai = {**{x: p[x] for x in ("name", "category", "size", "material", "code", "confidence", "box")}, "model": model}
        best = max(pool, key=lambda c: iou(c["pbox"], p["box"]), default=None)
        if best and iou(best["pbox"], p["box"]) >= 0.4:
            pool.remove(best)
            await db.pdf_candidates.update_one({"id": best["id"]}, {"$set": {"pdf2_ai": ai}})
        else:
            x0, y0, x1, y1 = p["box"]
            await db.pdf_candidates.insert_one({"id": f"pc-{uuid.uuid4().hex[:12]}", "job_id": jid, "page": n, "kind": "embedded", "xref": None, "order": 300 + k,
                                                "w": int((x1 - x0) * (render.get("w") or 1240)), "h": int((y1 - y0) * (render.get("h") or 1754)), "phash": render.get("phash"),
                                                "paths": render["paths"], "status": "candidate", "reason": None, "crop": {"x": x0, "y": y0, "w": x1 - x0, "h": y1 - y0},
                                                "item_id": None, "pbox": p["box"], "source": "ai", "pdf2_ai": ai,
                                                "pdf2": {**{x: p[x] for x in ("name", "category", "size", "code", "material", "confidence")}, "from": "ai"}})
        touched += 1
    return touched


async def run(jid, user, call=None, cap=None, only=None, model="flash"):
    """Background run, page by page; before each call stop if spent + its estimate would pass the cap. Partial results are kept.
    `only` limits the pages and `model` picks the first reader (capped verification runs)."""
    call, cap = call or real_call, cap or pdf2_ai.CAP
    mock = call is not real_call
    j = await db.pdf_jobs.find_one({"id": jid}, {"_id": 0})
    allowed = await pdf2_ai.allowed_for(j)
    pages = [p for p in await pages_of(jid) if not only or p[0] in only]
    spent, calls, got, low = await pdf2_ai.spent_on(jid), 0, 0, []
    state = {"status": "running", "calls": 0, "spent": spent, "pages": len(pages), "escalated": 0, "started_at": now_iso(), "by": user["name"], "message": None}
    await db.pdf_jobs.update_one({"id": jid}, {"$set": {"pdf2.ai": state}})

    async def ask(model, n, render):
        nonlocal spent, calls
        text = prompt(allowed, n)
        est = page_est(model, text)
        if spent + est > cap:
            state.update(status="stopped", message=f"Stopped at ${cap:.2f} for this PDF")
            return None
        img = jpeg((await run_in_threadpool(get_object, render["paths"]["card"]))[0])
        t, ok = time.time(), True
        try:
            reply = await call(model, text, img)
        except Exception as e:  # noqa: BLE001
            ok, reply = False, f"{type(e).__name__}: {e}"
        usd = min(est, cost(model, IMG_TOKENS + pdf2_ai.tokens(SYSTEM + text), pdf2_ai.tokens(reply))) if ok else 0
        await db.ai_calls.insert_one({"id": uuid.uuid4().hex, "kind": pdf2_ai.KIND, "model": MODELS[model][1], "ok": ok, "cost_usd": usd, "job_id": jid, "page": n,
                                      "ms": int(1000 * (time.time() - t)), "detail": f"vision page {n}", "at": now_iso(), **({} if ok else {"error": reply[:300]}),
                                      **({"mock": True} if mock else {})})
        spent, calls = round(spent + usd, 4), calls + 1
        if not ok:
            state.update(status="failed", message=pdf2_ai.why(reply))
            return None
        return parse(reply)

    try:
        for n, render, pics in pages:
            found = await ask(model, n, render)
            if found is None:
                break
            if page_conf(found) < LOW and model == "flash":
                low.append((n, render, pics, found))
                continue
            got += await merge(jid, n, render, pics, found, MODELS[model][2])
            state.update(calls=calls, spent=spent, pictures=got)
            await db.pdf_jobs.update_one({"id": jid}, {"$set": {"pdf2.ai": state}})
            await asyncio.sleep(0)
        for n, render, pics, found in low:  # REQ-2072: low-confidence pages → Claude Opus 5.5, within the same cap
            better = await ask("opus", n, render) if state["status"] == "running" else None
            state["escalated"] += better is not None
            use, model = (better, "Claude Opus 5.5") if better and page_conf(better) >= page_conf(found) else (found, "Gemini 3 Flash")
            got += await merge(jid, n, render, [c async for c in db.pdf_candidates.find({"job_id": jid, "page": n, "kind": "embedded"}, {"_id": 0})], use, model)
        if state["status"] == "running":
            state["status"] = "done"
    finally:
        if state["status"] == "running":
            state.update(status="failed", message="AI stopped before it finished (the server restarted or a page couldn't be read) — try again")
        state.update(calls=calls, spent=spent, pictures=got, finished_at=now_iso())
        await db.pdf_jobs.update_one({"id": jid}, {"$set": {"pdf2.ai": state}})
    return state
