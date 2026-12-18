"""VIBE2 V2.3/V2.4: AI-made photos for the Home vibe gap (REQ-1534..1537, 1540). Own Owner switch "vibe2" (default OFF), own ledger kind
"vibe2_image", own hard cap ₹1,500 — separate from the MBR cap. Every call: never under tests (even with VV_ALLOW_PAID_TESTS), switch on,
next call stays under the cap (else refuse + switch OFF). Only scripts/vibe2_ai_gen.py calls gen(); no API route can spend."""
import base64
import os
import sys
import time
import uuid

import paid_ai
from core import AppError, db, now_iso

CAP_INR, USD_INR, IMG_USD = 1500.0, 88.0, 0.07  # same per-image estimate as MBR3/4/5
MODEL = "gemini-3.1-flash-image-preview"  # same model and path as MBR5
KIND, SWITCH = "vibe2_image", "vibe2"
CREDIT = {"name": "AI-made for VV Interio", "url": None, "text": "AI-made for VV Interio"}
LICENCE = {"code": "vv-ai", "label": "VV-owned (AI-generated)", "url": None}
SOURCE = "AI (Gemini)"


def per_image():
    return round(IMG_USD * USD_INR, 2)


async def spend(kind=KIND, cap=CAP_INR):
    r = await db.ai_calls.aggregate([{"$match": {"kind": kind}}, {"$group": {"_id": None, "inr": {"$sum": "$cost_inr"}, "n": {"$sum": 1}, "ok": {"$sum": {"$cond": ["$ok", 1, 0]}}}}]).to_list(1)
    r = r[0] if r else {"inr": 0.0, "n": 0, "ok": 0}
    return {"spent_inr": round(r["inr"], 2), "cap_inr": cap, "calls": r["n"], "images": r["ok"], "per_image_inr": per_image()}


async def switch(on, name=SWITCH):
    await db.paid_ai_switch.update_one({"id": "owner"}, {"$set": {name: bool(on), "id": "owner", "updated_by": f"{name.upper()} batch", "updated_at": now_iso()}}, upsert=True)


async def guard(kind=KIND, name=SWITCH, cap=CAP_INR):
    if "pytest" in sys.modules or os.environ.get("PYTEST_CURRENT_TEST") or os.environ.get("VV_TESTS"):
        raise AppError(423, f"{name.upper()}: AI images are never made under tests — no call made")
    await paid_ai.require(name)
    s = (await spend(kind, cap))["spent_inr"]
    if s + per_image() > cap:
        await switch(False, name)
        raise AppError(402, f"Budget reached: ₹{s:.0f} spent, the next image would pass the ₹{cap:.0f} {name.upper()} cap — no call made, {name} switched OFF")


async def gen(prompt, tag, kind=KIND, name=SWITCH, cap=CAP_INR, canvas=None):
    """One image (bytes). A failed call is logged at the same ₹ estimate (the provider may still bill it)."""
    from emergentintegrations.llm.chat import ImageContent, LlmChat, UserMessage
    await guard(kind, name, cap)
    t, inr = time.time(), per_image()
    try:
        chat = LlmChat(api_key=os.environ["EMERGENT_LLM_KEY"], session_id=uuid.uuid4().hex,
                       system_message="You make photoreal interior photographs of Indian apartments.").with_model("gemini", MODEL).with_params(modalities=["image", "text"])
        msg = UserMessage(text=prompt, file_contents=[ImageContent(canvas)]) if canvas else UserMessage(text=prompt)  # BC2c: a blank canvas sets the output shape
        _, imgs = await chat.send_message_multimodal_response(msg)
        if not imgs:
            raise RuntimeError("no image returned")
        await db.ai_calls.insert_one({"id": uuid.uuid4().hex, "kind": kind, "model": MODEL, "ok": True, "cost_inr": inr, "ms": int(1000 * (time.time() - t)), "detail": tag[:300], "at": now_iso()})
        return base64.b64decode(imgs[0]["data"])
    except Exception as e:
        await db.ai_calls.insert_one({"id": uuid.uuid4().hex, "kind": kind, "model": MODEL, "ok": False, "cost_inr": inr, "ms": int(1000 * (time.time() - t)), "detail": f"{tag}: {e}"[:300], "at": now_iso()})
        raise
