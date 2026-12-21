"""INSP6: the Owner switch "False ceiling swap" (default ON; Inspiration chapter only) and the main-items-first order of WoA aisles."""
import re

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from core import current_user, db, now_iso, owner_only

owner = owner_only("Only the Owner can change the False ceiling swap")

router = APIRouter(prefix="/api/insp6", tags=["insp6"])

# Sofa, TV unit, Bed, Headboard, False ceiling, Kitchen, Wardrobe, Dining, Pooja, Study, Crockery, Shoe rack — then the rest in today's order
MAIN = [("sofa", {"sofa", "sofas", "couch", "couches", "sectional", "sectionals"}), ("tv", {"tv", "television"}), ("bed", {"bed", "beds"}),
        ("headboard", {"headboard", "headboards"}), ("ceiling", {"ceiling", "ceilings"}), ("kitchen", {"kitchen", "kitchens"}),
        ("wardrobe", {"wardrobe", "wardrobes", "almirah", "almirahs"}), ("dining", {"dining"}), ("pooja", {"pooja", "puja", "mandir", "mandirs"}),
        ("study", {"study", "desk", "desks"}), ("crockery", {"crockery"}), ("shoe", {"shoe", "shoes"})]


def main_rank(name):
    t = set(re.findall(r"[a-z0-9]+", (name or "").lower()))
    return next((i for i, (_, w) in enumerate(MAIN) if t & w), len(MAIN))


async def fc_swap_on():
    s = await db.settings.find_one({"id": "insp6"}, {"_id": 0, "fc_swap": 1})
    return (s or {}).get("fc_swap", True)


class SetIn(BaseModel):
    fc_swap: bool


@router.get("/settings", summary="INSP6: 'False ceiling swap' (default ON) — Inspirational ↔ World of Aesthetics False ceiling in the meeting's Inspiration chapter")
async def get_settings(user=Depends(current_user)):
    return {"fc_swap": await fc_swap_on()}


@router.patch("/settings", summary="INSP6 (Owner): turn 'False ceiling swap' on or off — a display rule only, no record moves")
async def set_settings(b: SetIn, user=Depends(owner)):
    await db.settings.update_one({"id": "insp6"}, {"$set": {"fc_swap": b.fc_swap, "by": user["name"], "at": now_iso()}}, upsert=True)
    return {"fc_swap": b.fc_swap}
