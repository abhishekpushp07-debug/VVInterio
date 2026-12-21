"""PDF2 Improve with AI (REQ-1754..1756): Claude Opus 5.5 on the Emergent LLM key, only when Owner/Designer taps Run.
Text-first (index + page words, prices removed); ≤ 512 px page thumbnails only for pages without usable text. Estimate first; hard cap $0.50 per PDF —
stops before a call that could pass it and keeps what it has. Ledger: ai_calls kind "pdf_ai" (cost_usd, job_id). Never under tests: the real call refuses
when VV_TESTS=1 (conftest also blocks the route); tests pass their own `call`."""
import asyncio
import base64
import io
import json
import os
import re
import time
import uuid

from starlette.concurrency import run_in_threadpool

from core import db, now_iso
from storage import get_object

MODEL, PROVIDER, KIND = "claude-opus-5-5", "anthropic", "pdf_ai"
CAP = 0.50
IN_USD, OUT_USD, SAFETY = 4 / 1e6, 20 / 1e6, 1.15  # Opus 5.5 list price per token; estimates run 15 % high so the cap is never passed
TEXT_BATCH, IMAGE_BATCH, THUMB = 12, 4, 512
SYSTEM = ("You sort pictures from an interior-design vendor catalogue into products. For each picture id return its product category "
          "(prefer one of the allowed categories; else a short singular name like 'Sofa'), a short product name if the page names it, and its size in cm "
          "(width, depth, height) only if written. Never return prices. Reply with JSON only: "
          '{"items":[{"id":"…","category":"…","name":"…"|null,"size_cm":[w,d,h]|null}]}')


def tokens(text):
    return len(text) / 3.5


def cost(in_tok, out_tok):
    return round((in_tok * IN_USD + out_tok * OUT_USD) * SAFETY, 5)


async def material(jid):
    """Pages with open candidates: text pages (words) and no-text pages (thumbnail path)."""
    pages = {p["page"]: p async for p in db.pdf2_pages.find({"job_id": jid}, {"_id": 0})}
    cands = {}
    async for c in db.pdf_candidates.find({"job_id": jid, "kind": "embedded", "status": "candidate"}, {"_id": 0, "id": 1, "page": 1, "pdf2": 1}):
        cands.setdefault(c["page"], []).append(c)
    page_img = {c["page"]: c["paths"]["thumb"] async for c in db.pdf_candidates.find({"job_id": jid, "kind": "page"}, {"_id": 0, "page": 1, "paths": 1})}
    index = " | ".join(p["words"][:700] for p in pages.values() if p.get("index"))[:1500]
    text = [(n, pages.get(n, {}).get("words", "")[:1200], cs) for n, cs in sorted(cands.items()) if pages.get(n, {}).get("has_text")]
    scans = [(n, page_img.get(n), cs) for n, cs in sorted(cands.items()) if not pages.get(n, {}).get("has_text")]
    return index, text, scans


def batches(index, text, scans, allowed):
    head = f"Allowed categories: {', '.join(allowed) or '(any)'}\nIndex pages: {index or '(none)'}\n"
    out = []
    for i in range(0, len(text), TEXT_BATCH):
        part = text[i:i + TEXT_BATCH]
        body = "\n".join(f"Page {n}: {w}\nPictures on page {n}: {', '.join(c['id'] for c in cs)}" for n, w, cs in part)
        out.append({"text": head + body, "images": [], "ids": [c["id"] for _, _, cs in part for c in cs]})
    for i in range(0, len(scans), IMAGE_BATCH):
        part = scans[i:i + IMAGE_BATCH]
        body = "\n".join(f"Page {n} (scanned, see image {k + 1}): pictures {', '.join(c['id'] for c in cs)}" for k, (n, _, cs) in enumerate(part))
        out.append({"text": head + body, "images": [p for _, p, _ in part if p], "ids": [c["id"] for _, _, cs in part for c in cs]})
    for b in out:
        b["est"] = cost(tokens(SYSTEM + b["text"]) + 400 * len(b["images"]), 40 * len(b["ids"]) + 60)
    return out


async def allowed_for(j):
    if (j.get("pdf2") or {}).get("drm1"):  # DRM1: a meeting upload reads into the LIB1 taxonomy
        import taxonomy
        return sorted(taxonomy.label(k) for k in taxonomy.T)
    m = await db.models.find_one({"id": j["pdf2"]["model_id"]}, {"_id": 0, "id": 1})
    return sorted({c["name"] async for c in db.vv_categories.find({"owner_kind": "model", "owner_id": m["id"], "deleted_at": None, "archived_at": None}, {"name": 1})}) if m else []


async def estimate(j):
    plan = batches(*await material(j["id"]), await allowed_for(j))
    spent = await spent_on(j["id"])
    return {"calls": len(plan), "dollars": round(sum(b["est"] for b in plan), 2), "text_batches": sum(1 for b in plan if not b["images"]),
            "pictures": sum(len(b["ids"]) for b in plan), "scanned_batches": sum(1 for b in plan if b["images"]), "cap": CAP, "spent": spent,
            "model": "Claude Opus 5.5"}


async def spent_on(jid):
    r = await db.ai_calls.aggregate([{"$match": {"kind": KIND, "job_id": jid, "ok": True, "mock": {"$ne": True}}}, {"$group": {"_id": None, "usd": {"$sum": "$cost_usd"}}}]).to_list(1)  # FIX1: real successful spend only
    return round(r[0]["usd"], 4) if r else 0.0


def jpeg512(data):
    from PIL import Image
    im = Image.open(io.BytesIO(data))
    im.thumbnail((THUMB, THUMB))
    b = io.BytesIO()
    im.convert("RGB").save(b, "JPEG", quality=70)
    return base64.b64encode(b.getvalue()).decode()


async def real_call(text, images):
    """One Opus 5.5 call; refuses under tests."""
    if os.environ.get("VV_TESTS") == "1":
        raise RuntimeError("PDF2 AI is never called from tests")
    from emergentintegrations.llm.chat import ImageContent, LlmChat, UserMessage
    chat = LlmChat(api_key=os.environ["EMERGENT_LLM_KEY"], session_id=f"pdf2-{uuid.uuid4().hex[:8]}", system_message=SYSTEM).with_model(PROVIDER, MODEL)
    files = [ImageContent(image_base64=b) for b in images]
    return await chat.send_message(UserMessage(text=text, file_contents=files) if files else UserMessage(text=text))


def why(err):
    """FIX1: one plain sentence per failure cause (the raw error stays in ai_calls.error)."""
    e = (err or "").lower()
    if "budget" in e or "balance" in e or "insufficient" in e or "credit" in e or "402" in e:
        return "AI balance is low — Profile → Universal Key → Add balance"
    if "emergent_llm_key" in e or "api key" in e or "401" in e or "unauthor" in e:
        return "The AI key is missing or not accepted — ask support to check the Universal Key"
    if "429" in e or "rate" in e:
        return "AI service is busy — try again in a minute"
    if "timeout" in e or "timed out" in e:
        return "AI service took too long — try again"
    return "AI service error — try again"


def parse(reply):
    m = re.search(r"\{.*\}", reply or "", re.S)
    try:
        return json.loads(m.group(0)).get("items", []) if m else []
    except Exception:  # noqa: BLE001
        return []


async def run(jid, user, call=None, cap=CAP):
    """Background run: batches in order; before each, stop if spent + its estimate would pass the cap. Results go to candidates' pdf2_ai."""
    call = call or real_call
    j = await db.pdf_jobs.find_one({"id": jid}, {"_id": 0})
    plan = batches(*await material(jid), await allowed_for(j))
    spent, calls, got = await spent_on(jid), 0, 0
    state = {"status": "running", "calls": 0, "spent": spent, "started_at": now_iso(), "by": user["name"], "message": None}
    await db.pdf_jobs.update_one({"id": jid}, {"$set": {"pdf2.ai": state}})
    try:
        for b in plan:
            if spent + b["est"] > cap:
                state.update(status="stopped", message=f"Stopped at ${cap:.2f} for this PDF")
                break
            imgs = [jpeg512((await run_in_threadpool(get_object, p))[0]) for p in b["images"]]
            t, ok, reply = time.time(), True, ""
            try:
                reply = await call(b["text"], imgs)
            except Exception as e:  # noqa: BLE001
                ok, reply = False, f"{type(e).__name__}: {e}"
            usd = min(b["est"], cost(tokens(SYSTEM + b["text"]) + 400 * len(imgs), tokens(reply)))
            await db.ai_calls.insert_one({"id": uuid.uuid4().hex, "kind": KIND, "model": MODEL, "ok": ok, "cost_usd": usd, "job_id": jid, "ms": int(1000 * (time.time() - t)),
                                          "detail": f"{len(b['ids'])} pictures, {len(imgs)} thumbnails"[:300], "at": now_iso(), **({} if ok else {"error": reply[:300]}), **({"mock": True} if call is not real_call else {})})
            spent, calls = round(spent + (usd if ok else 0), 4), calls + 1  # FIX1: a failed call never counts
            if not ok:
                state.update(status="failed", message=why(reply))
                break
            for it in parse(reply):
                if it.get("id") in b["ids"]:
                    size = it.get("size_cm") if isinstance(it.get("size_cm"), list) else None
                    ai = {"category": (it.get("category") or "")[:60] or None, "name": (it.get("name") or "")[:120] or None,
                          "size": dict(zip(("w", "d", "h"), [float(v) for v in size[:3] if isinstance(v, (int, float))])) if size else None}
                    got += (await db.pdf_candidates.update_one({"id": it["id"], "job_id": jid}, {"$set": {"pdf2_ai": ai}})).modified_count
            state.update(calls=calls, spent=spent, pictures=got)
            await db.pdf_jobs.update_one({"id": jid}, {"$set": {"pdf2.ai": state}})
            await asyncio.sleep(0)
        else:
            state["status"] = "done"
    finally:
        if state["status"] == "running":
            state.update(status="failed", message="AI stopped before it finished (the server restarted or a picture couldn't be read) — try again")
        state.update(calls=calls, spent=spent, pictures=got, finished_at=now_iso())
        await db.pdf_jobs.update_one({"id": jid}, {"$set": {"pdf2.ai": state}})
    return state
