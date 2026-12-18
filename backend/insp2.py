"""INSP2 — Inspiration chapter in Present: the one read the chapter needs beyond SPEC1 / INSP1 / WoA (which of this family's pictures are hearted)."""
from typing import Optional

from fastapi import APIRouter, Depends

import selection as SEL
from core import AppError
from families import front, get_family

router = APIRouter(prefix="/api/insp2", tags=["INSP2 inspiration chapter"])


@router.get("/families/{fid}/hearts", summary="INSP2: this family's hearted inspiration keys (kind:id, e.g. specific:sp-…) and the selection version a heart must send")
async def hearts(fid: str, unit_id: Optional[str] = None, user=Depends(front)):
    await get_family(fid)
    try:
        c = await SEL.context(fid, unit_id)
    except AppError:  # a guest meeting without a flat: nothing can be hearted yet
        return {"unit_id": None, "version": None, "keys": []}
    return {"unit_id": c["u"]["id"], "version": c["sel"]["version"], "keys": sorted((c["sel"].get("insp_hearts") or {}).keys())}
