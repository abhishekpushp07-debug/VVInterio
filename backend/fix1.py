import re
"""FIX1 — Studio trust fixes: soft Delete / Undo / restore for patterns and products (refused when a family hearted it or it sits in a
confirmed version), and Studio → Settings → AI (Owner): every paid feature with switch, cap, month spend and the last 20 calls."""
import json
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends

import vv1
from core import AppError, current_user, db, now_iso

router = APIRouter(prefix="/api", tags=["FIX1 Studio trust fixes"])
DAYS = 30


async def users_of_item(x):
    """Families that hearted the item, plus families with a confirmed version that includes it."""
    fams = set(await db.card1_selections.distinct("family_id", {"key": f"{'hboard' if x['kind'] == 'board' else x['kind']}:{x['id']}"}))
    units = await db.units.distinct("id", {"site_id": x["site_id"]})
    async for v in db.pre5_versions.find({"unit_id": {"$in": units}}, {"_id": 0, "family_id": 1, "snapshot": 1}):
        if x["id"] in json.dumps(v.get("snapshot") or {}):
            fams.add(v["family_id"])
    return fams


async def live_item(iid):
    x = await db.vv_items.find_one({"id": iid, "kind": {"$in": ["pattern", "product", "board"]}}, {"_id": 0})  # EDIT1: + Home ♥ boards
    if not x:
        raise AppError(404, "Not found")
    return x


@router.delete("/vv/items/{iid}", summary="FIX1: delete a pattern / product / Home ♥ board (soft, Undo, restorable 30 days); in use → 409 unless force "
               "(EDIT1: the staff saw the in-use warning); confirmed versions + made PDFs keep their frozen copies")
async def delete_item(iid: str, force: bool = False, user=Depends(vv1.editor)):
    x = await live_item(iid)
    if x.get("deleted_at"):
        raise AppError(409, "Already deleted")
    n = len(await users_of_item(x))
    if n and not force:
        raise AppError(409, f"Used by {n} famil{'ies' if n != 1 else 'y'} — archive instead", code="in_use")
    await db.vv_items.update_one({"id": iid}, {"$set": {"deleted_at": now_iso(), "deleted_by": user["name"]}})
    await vv1.log(x["site_id"], x["kind"] + "s", f"{x['kind'].title()} deleted{' (' + (x.get('title') or x.get('name')) + ')' if x.get('title') or x.get('name') else ''}{f' · was used by {n} famil' + ('ies' if n != 1 else 'y') if n else ''}",
                  user, x.get("tower_id"), item_ids=[iid], undo_until=(datetime.now(timezone.utc) + timedelta(days=DAYS)).isoformat(), undo="delete")
    return {"id": iid, "deleted": True, "message": "Deleted · Undo"}


@router.post("/vv/items/{iid}/restore", summary="FIX1: bring back a deleted pattern / product (within 30 days)")
async def restore_item(iid: str, user=Depends(vv1.editor)):
    x = await live_item(iid)
    if not x.get("deleted_at"):
        return {"id": iid, "deleted": False}
    if x["deleted_at"] < (datetime.now(timezone.utc) - timedelta(days=DAYS)).isoformat():
        raise AppError(409, "Deleted more than 30 days ago")
    await db.vv_items.update_one({"id": iid}, {"$set": {"deleted_at": None, "deleted_by": None}})
    await vv1.log(x["site_id"], x["kind"], f"{x['kind'].title()} restored", user, x.get("tower_id"), item_ids=[iid])
    return {"id": iid, "deleted": False}


@router.get("/vv/models/{mid}/deleted", summary="FIX1: patterns / products of a model deleted in the last 30 days (restorable)")
async def deleted_items(mid: str, user=Depends(vv1.viewer)):
    since = (datetime.now(timezone.utc) - timedelta(days=DAYS)).isoformat()
    rows = await db.vv_items.find({"owner_kind": "model", "owner_id": mid, "deleted_at": {"$gt": since, "$lte": now_iso()}},
                                  {"_id": 0, "id": 1, "kind": 1, "title": 1, "name": 1, "asset_id": 1, "deleted_at": 1, "deleted_by": 1, "space_id": 1}).sort("deleted_at", -1).to_list(200)
    return {"items": [{**r, "img": f"/api/media/{r['asset_id']}/thumb" if r.get("asset_id") else None} for r in rows]}


# ---------- Studio → Settings → AI ----------
EXTRA = {"pdf2": ("Improve PDF with AI (Claude, per PDF)", 0.5, "$"), "hj": ("Home Jewels picture checks", 1000.0, "₹")}


def month_start():
    n = datetime.now(timezone.utc)
    return n.replace(day=1, hour=0, minute=0, second=0, microsecond=0).isoformat()


def feature_of(kind):
    import paid_ai
    k = (kind or "").lower()
    if k.startswith("pdf_ai"):
        return "pdf2"
    return max((f for f in paid_ai.FEATURES if k.startswith(f)), key=len, default=k.split("_")[0])


def label_cap(label):
    m = re.search(r"₹([\d,]+)", label or "")
    return float(m.group(1).replace(",", "")) if m else None


@router.get("/paid-ai/overview", summary="FIX1: Owner — every paid AI feature: switch, cap, spend this month and the last 20 calls")
async def overview(user=Depends(current_user)):
    import paid_ai
    if user["role"] != "Owner":
        raise AppError(403, "Only the Owner can see AI spend")
    sw = await paid_ai.switches()
    feats = {k: {"key": k, "label": v, "cap": label_cap(v), "unit": "₹"} for k, v in paid_ai.FEATURES.items()}
    for k, (label, cap, unit) in EXTRA.items():
        feats[k] = {**feats.get(k, {"key": k}), "label": label, "cap": cap, "unit": unit}
    since = month_start()
    for c in await db.ai_calls.find({"at": {"$gte": since}}, {"_id": 0, "kind": 1, "cost_inr": 1, "cost_usd": 1, "dollars": 1, "mock": 1, "ok": 1}).to_list(50000):
        f = feats.get(feature_of(c.get("kind")))
        if f and not c.get("mock") and c.get("ok", True):
            inr, usd = c.get("cost_inr"), c.get("cost_usd") or c.get("dollars") or 0
            if inr is not None:
                f["month_inr"] = round(f.get("month_inr", 0) + inr, 4)
            else:
                f["month_usd"] = round(f.get("month_usd", 0) + usd, 4)
    last = await db.ai_calls.find({}, {"_id": 0, "at": 1, "kind": 1, "ok": 1, "mock": 1, "cost_inr": 1, "cost_usd": 1, "dollars": 1, "error": 1, "model": 1}).sort("at", -1).to_list(20)
    return {"features": [{**f, "on": bool(sw.get(k)), "month_inr": f.get("month_inr", 0), "month_usd": f.get("month_usd", 0),
                          "month": f.get("month_usd" if f["unit"] == "$" else "month_inr", 0)} for k, f in feats.items()],
            "last": [{"at": c.get("at"), "feature": feature_of(c.get("kind")), "kind": c.get("kind"), "model": c.get("model"),
                      "result": "test" if c.get("mock") else ("ok" if c.get("ok", True) else "failed"), "error": c.get("error"),
                      "cost": c.get("cost_inr") if c.get("cost_inr") is not None else (c.get("cost_usd") or c.get("dollars") or 0),
                      "unit": "₹" if c.get("cost_inr") is not None else "$"} for c in last]}
