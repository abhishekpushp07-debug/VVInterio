"""Owner switch for paid-AI features (Emergent LLM key). Paused features default OFF (no LLM call until the Owner turns them on); DEFAULT_ON features run unless switched off."""
from typing import Dict

from fastapi import APIRouter, Depends

from core import AppError, db, now_iso
from routes_studio import roles_only

router = APIRouter(prefix="/api/paid-ai", tags=["Paid AI switch (Owner)"])
owner = roles_only(["Owner"], "Only the owner can switch paid AI features")
FEATURES = {"growth": "Growth concepts (AI specs, vision checks, images)", "price_narrative": "AI price explanation",
            "image_generation": "AI editorial image generation", "pitch_coach": "Pitch coach", "room_visualisation": "Room visualisation", "vv_original": "Make a VV original",
            "eng0_proof": "ENG0 proof — fit & render engine sample (capped ₹1,500)", "mbr3": "MBR3 — AI-made photos for held mood boards (capped ₹1,500)",
            "mbr4": "MBR4 — AI-made photos for the remaining held boards (shares MBR3's ₹1,500 cap)",
            "mbr5": "MBR5 — AI-made photos for the 29 held Master bedroom / Living / Dining / Kitchen boards (shared ₹2,100 cap)",
            "vibe2": "VIBE2 — AI-made photos for the Home vibe gap (own ₹1,500 cap; turns itself off after each batch)",
            "vibe3": "VIBE3 — AI-made photos for Home vibe rows, AI-only rule (own ₹1,500 cap; turns itself off after each batch)",
            "mbr6": "MBR6 — AI-made photos to replace flawed room-board pictures (own ₹800 cap; turns itself off after each batch)",
            "mbr6b": "MBR6b — portrait / square AI photos for room-board slots (own ₹800 cap; turns itself off after each batch)",
            "hj": "HJ1/HJ2 — Home Jewels picture checks (₹1,000 cap shared; turns itself off after each run)",
            "hj5": "HJ5 — Home Jewels premium check toward 2,000 (own ₹1,000 cap, warning at ₹800; turns itself off when the run stops)",
            "lib1": "LIB1 — AI reading of vibe boards and library images the free passes couldn't file (hard cap ₹1,000, warning at ₹800; turns itself off after the run)",
            "lib1_live": "LIB1 live — AI reading of new boards and images added on live (₹200 per calendar month IST, warning at ₹160; queues past the cap, never drops)",
            "pdf2": "Improve PDF with AI (Claude; max $0.50 per PDF; runs only when staff tap Run)"}
DEFAULT_ON = {"price_narrative", "pdf2"}  # user-triggered Selection-flow feature: on unless the Owner turns it off


def paused_message(feature):
    return f"{FEATURES[feature]} is paused by the Owner — no AI call was made"


async def switches():
    s = await db.paid_ai_switch.find_one({"id": "owner"}, {"_id": 0}) or {}
    import supa1
    imported = supa1.HOME_ENV == "live" and bool(await db.settings.find_one({"id": "lib1_bundle_imported"}, {"_id": 1}))
    on = DEFAULT_ON | ({"lib1_live"} if imported else set())  # LIB1-LIVE: OFF until the preview bundle is imported on live (or the Owner turns it on); OFF in preview
    return {k: bool(s.get(k, k in on)) for k in FEATURES}


async def is_on(feature):
    return (await switches())[feature]


async def require(feature):
    if not await is_on(feature):
        raise AppError(423, paused_message(feature))


@router.get("", summary="Owner: which paid-AI features are switched on (paused ones default off; price narrative defaults on)")
async def get_switches(user=Depends(owner)):
    return {"switches": await switches(), "labels": FEATURES}


@router.patch("", summary="Owner: switch paid-AI features on or off, e.g. {\"growth\": true}")
async def set_switches(b: Dict[str, bool], user=Depends(owner)):
    bad = set(b) - set(FEATURES)
    if bad:
        raise AppError(400, "Unknown feature: " + ", ".join(sorted(bad)))
    await db.paid_ai_switch.update_one({"id": "owner"}, {"$set": {**b, "id": "owner", "updated_by": user["name"], "updated_at": now_iso()}}, upsert=True)
    return {"switches": await switches(), "labels": FEATURES}
