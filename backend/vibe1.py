"""VIBE1 API — read-only over db.vibe_boards (written by vibe1_worker.py). VB1: coverage (Needs more rooms) and counts."""
from fastapi import APIRouter, Depends

from core import db
from families import front

router = APIRouter(prefix="/api/vibe", tags=["VIBE1 home vibe boards"])


@router.get("/coverage", summary="VIBE1: Vibe coverage — counts by status and the 'Needs more rooms' list with the missing rooms named (these stay unpublished)")
async def coverage(user=Depends(front)):
    counts = {}
    async for r in db.vibe_boards.aggregate([{"$group": {"_id": "$status", "n": {"$sum": 1}}}]):
        counts[r["_id"]] = r["n"]
    proj = {"_id": 0, "id": 1, "source_code": 1, "title": 1, "level": 1, "source_room": 1, "rooms": 1, "missing_rooms": 1}
    needs = [x async for x in db.vibe_boards.find({"status": "needs_more_rooms"}, proj).sort("source_code", 1)]
    return {"counts": counts, "total": sum(counts.values()), "needs_more_rooms": needs}
