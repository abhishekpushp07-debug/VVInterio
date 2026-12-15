"""FM2b-R — minimum alternatives from FREE tiers only. Owner coverage per flat-type category (counts by tier, gap to target)
and the 'approved pictures in meetings' switch. Paid generation stays OFF: nothing here queues or calls AI."""
from fastapi import APIRouter, Depends
from pydantic import BaseModel

import eng0_fit as F
from core import AppError, db, owner_only as _owner_only
from fit import SIMILAR, VV_LABEL, fit_of, fit_rooms_view

owner_only = _owner_only("Only the owner can see picture coverage")
router = APIRouter(prefix="/api/fm2br", tags=["FM2b-R free-tier coverage"])
TIERS = [("database", "Exact fit"), ("shared", "Rooms like yours"), (VV_LABEL, "Approved VV visualisation"), (SIMILAR, "Similar look"), (None, "To-scale sketch")]


class SwitchIn(BaseModel):
    on: bool


@router.get("/status", summary="Owner: review counts, approved-pictures switch and the (unchanged) paid switches")
async def status(user=Depends(owner_only)):
    st = await db.fm2b_settings.find_one({"id": "main"}, {"_id": 0}) or {}
    counts = {}
    async for x in db.fm2b_review.find({}, {"_id": 0, "kind": 1, "verdict": 1}):
        counts[f"{x['kind']}:{x['verdict']}"] = counts.get(f"{x['kind']}:{x['verdict']}", 0) + 1
    return {"approved_on": bool(st.get("approved_on", True)), "auto_fill": bool(st.get("auto_fill")), "meeting_on": bool(st.get("meeting_on")), "review": counts,
            "parked_jobs": await db.fm2b_jobs.count_documents({"status": "parked"})}


@router.post("/approved", summary="Owner: show only reviewed-and-approved pictures in meetings (does not enable paid generation)")
async def switch(b: SwitchIn, user=Depends(owner_only)):
    await db.fm2b_settings.update_one({"id": "main"}, {"$set": {"approved_on": b.on}}, upsert=True)
    return await status(user)


@router.get("/layouts", summary="Owner: flat types with fitted options")
async def layouts(user=Depends(owner_only)):
    ids = [x["layout_id"] async for x in db.fit_layouts.find({}, {"_id": 0, "layout_id": 1}) if x.get("layout_id")]
    return {"layouts": [{"id": x["id"], "name": x.get("name"), "code": x.get("code") or x.get("key")} async for x in db.layouts.find({"id": {"$in": ids}}, {"_id": 0, "id": 1, "name": 1, "code": 1, "key": 1}).sort("name", 1)]}


@router.get("/coverage/{lid}", summary="Owner: per room category — options by tier (meeting view), target and gap. A report, never padding")
async def coverage(lid: str, user=Depends(owner_only)):
    lay = await db.layouts.find_one({"id": lid}, {"_id": 0, "name": 1})
    if not lay:
        raise AppError(404, "No such flat type")
    rooms = await fit_rooms_view(await fit_of(lid), staff=False, layout_id=lid, meeting=True)
    rows = []
    for r in rooms:
        for c in r["categories"]:
            by = {label: sum(1 for o in c["options"] if (o["source"] if o["picture"] else None) == key) for key, label in TIERS}
            target = F.minimum(r["kind"], c["category"])
            pics = sum(v for k, v in by.items() if k != "To-scale sketch")
            rows.append({"room": r["name"], "size": r["size"], "category": c["label"], "target": target, "tiers": by, "pictures": pics, "options": len(c["options"]),
                         "gap": max(0, (target or 0) - pics), "why": c.get("why")})
    return {"flat_type": {"id": lid, "name": lay["name"]}, "tiers": [t[1] for t in TIERS], "rows": rows,
            "totals": {"pictures": sum(x["pictures"] for x in rows), "gap": sum(x["gap"] for x in rows)}}
