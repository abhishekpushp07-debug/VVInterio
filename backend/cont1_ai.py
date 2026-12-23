"""CONT1 paid AI (Universal Key), its own ledger (ai_calls kind cont1_*), cap ₹1,500 for all of CONT1. Never used by automated tests."""
import asyncio
import base64
import io
import json
import os
import re
import time
import uuid

from PIL import Image

from core import db, now_iso

CAP = 2100.0  # CTO: +₹600 for the CONT1 gap fill (23 Dec)
USD_INR = 88.0
SCREEN_INR = (700 * 0.30 + 120 * 2.50) / 1e6 * USD_INR  # gemini-2.5-flash vision, per picture (estimate)
IMG_INR = {"gpt-image": 0.06 * USD_INR, "gemini-3.1-flash-image-preview": 0.07 * USD_INR}
LABEL = "AI concept — VV Interio"


async def spent():
    r = await db.ai_calls.aggregate([{"$match": {"kind": {"$regex": "^cont1_"}}}, {"$group": {"_id": None, "inr": {"$sum": "$cost_inr"}}}]).to_list(1)
    return round(r[0]["inr"], 2) if r else 0.0


async def guard(inr):
    if await spent() + inr > CAP:  # REQ-2760
        raise RuntimeError(f"CONT1 cap ₹{CAP:.0f} reached (spent ₹{await spent()})")


async def log(kind, model, ok, inr, t, detail=""):
    await db.ai_calls.insert_one({"id": uuid.uuid4().hex, "kind": kind, "model": model, "ok": ok, "cost_inr": round(inr, 4), "ms": int(1000 * (time.time() - t)), "detail": detail[:300], "at": now_iso()})


def jpeg(data, side=640):
    im = Image.open(io.BytesIO(data)).convert("RGB")
    im.thumbnail((side, side), Image.LANCZOS)
    b = io.BytesIO()
    im.save(b, "JPEG", quality=82)
    return base64.b64encode(b.getvalue()).decode()


async def look(data, prompt, kind="cont1_screen"):
    """Gemini Flash vision → JSON (screening + generated-image checks)."""
    from emergentintegrations.llm.chat import ImageContent, LlmChat, UserMessage
    await guard(SCREEN_INR)
    t = time.time()
    chat = LlmChat(api_key=os.environ["EMERGENT_LLM_KEY"], session_id=uuid.uuid4().hex, system_message="You are a strict luxury-interiors photo editor. JSON only.").with_model("gemini", "gemini-2.5-flash").with_params(max_tokens=400)
    try:
        out = await chat.send_message(UserMessage(text=prompt, file_contents=[ImageContent(jpeg(data))]))
        await log(kind, "gemini-2.5-flash", True, SCREEN_INR, t)
    except Exception as e:
        await log(kind, "gemini-2.5-flash", False, SCREEN_INR, t, str(e))
        raise
    m = re.search(r"\{.*\}", out or "", re.S)
    return json.loads(m.group(0)) if m else {}


OPENAI = ["gpt-image-2", "gpt-image-1.5"]


def _openai(prompt, model):
    import litellm
    import requests
    from emergentintegrations.llm.utils import get_integration_proxy_url
    r = litellm.image_generation(model=f"openai/{model}", prompt=prompt, api_key=os.environ["EMERGENT_LLM_KEY"], api_base=get_integration_proxy_url() + "/llm", size="1536x1024", quality="high")
    d = r.data[0]
    return base64.b64decode(d.b64_json) if getattr(d, "b64_json", None) else requests.get(d.url, timeout=60).content


async def gen(prompt, model):
    t = time.time()
    inr = IMG_INR["gpt-image" if model.startswith("gpt") else model] * (2.5 if model.startswith("gpt") else 1)  # high quality ≈ 2.5× medium
    await guard(inr)
    try:
        if model.startswith("gpt"):
            out = await asyncio.to_thread(_openai, prompt, model)
        else:
            from emergentintegrations.llm.chat import LlmChat, UserMessage
            chat = LlmChat(api_key=os.environ["EMERGENT_LLM_KEY"], session_id=uuid.uuid4().hex, system_message="You render photoreal interior photographs.").with_model("gemini", model).with_params(modalities=["image", "text"])
            _, imgs = await chat.send_message_multimodal_response(UserMessage(text=prompt))
            if not imgs:
                raise RuntimeError("no image returned")
            out = base64.b64decode(imgs[0]["data"])
        await log("cont1_image", model, True, inr, t)
        return out
    except Exception as e:
        await log("cont1_image", model, False, 0, t, str(e))
        raise
