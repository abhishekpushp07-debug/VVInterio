"""MBR3: AI-made photos for held mood boards (Owner approved, ₹1,500 cap). Every call: Owner switch "mbr3" on, not under automatic tests (QA1),
next call stays under the cap (REQ-1240..1243), and a line in ai_calls with its ₹ estimate. Only scripts/mbr3_gen.py calls gen(); no API route can spend."""
import base64
import os
import sys
import time
import uuid

import paid_ai
from core import AppError, db, now_iso

CAP_INR, USD_INR, IMG_USD = 1500.0, 88.0, 0.07  # Gemini image: same per-image estimate as ENG0
MODEL = "gemini-3.1-flash-image-preview"
KIND = "mbr3_image"
CREDIT = {"name": "AI-made picture · VV Interio", "url": None, "text": "AI-made picture · VV Interio"}
LICENCE = {"code": "vv-ai", "label": "VV-owned (AI-generated)", "url": None}
SOURCE = "AI (Gemini)"


def per_image():
    return round(IMG_USD * USD_INR, 2)


async def spend():
    r = await db.ai_calls.aggregate([{"$match": {"kind": KIND}}, {"$group": {"_id": None, "inr": {"$sum": "$cost_inr"}, "n": {"$sum": 1}, "ok": {"$sum": {"$cond": ["$ok", 1, 0]}}}}]).to_list(1)
    r = r[0] if r else {"inr": 0.0, "n": 0, "ok": 0}
    return {"spent_inr": round(r["inr"], 2), "cap_inr": CAP_INR, "calls": r["n"], "images": r["ok"], "per_image_inr": per_image()}


async def guard():
    if "pytest" in sys.modules or os.environ.get("PYTEST_CURRENT_TEST"):
        raise AppError(423, "QA1: paid AI is blocked during automatic tests — no call made")
    await paid_ai.require("mbr3")
    s = (await spend())["spent_inr"]
    if s + per_image() > CAP_INR:
        raise AppError(402, f"Budget reached: ₹{s:.0f} spent, the next image would pass the ₹{CAP_INR:.0f} cap — no call made")


async def gen(prompt, tag):
    """One image (bytes). A failed call is logged at the same ₹ estimate (the provider may still bill it)."""
    from emergentintegrations.llm.chat import LlmChat, UserMessage
    await guard()
    t, inr = time.time(), per_image()
    try:
        chat = LlmChat(api_key=os.environ["EMERGENT_LLM_KEY"], session_id=uuid.uuid4().hex,
                       system_message="You make photoreal interior photographs of Indian homes.").with_model("gemini", MODEL).with_params(modalities=["image", "text"])
        _, imgs = await chat.send_message_multimodal_response(UserMessage(text=prompt))
        if not imgs:
            raise RuntimeError("no image returned")
        await db.ai_calls.insert_one({"id": uuid.uuid4().hex, "kind": KIND, "model": MODEL, "ok": True, "cost_inr": inr, "ms": int(1000 * (time.time() - t)), "detail": tag[:300], "at": now_iso()})
        return base64.b64decode(imgs[0]["data"])
    except Exception as e:
        await db.ai_calls.insert_one({"id": uuid.uuid4().hex, "kind": KIND, "model": MODEL, "ok": False, "cost_inr": inr, "ms": int(1000 * (time.time() - t)), "detail": f"{tag}: {e}"[:300], "at": now_iso()})
        raise
