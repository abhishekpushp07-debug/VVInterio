"""EDIT1 — visible Edit / Delete everywhere staff upload a picture or paste a link. Delete reuses each item's existing archive (Undo 10 s →
restore; History / Archived → Restore for 30 days); this module only adds (1) "where is it used" before deleting and (2) removing a
walkthrough link (tower / project / model) with Undo from History. Confirmed versions and made PDFs keep their own frozen copies."""
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends

import vv1
from core import AppError, db, now_iso
from routes_studio import roles_only
from sites import uid

router = APIRouter(prefix="/api/vv", tags=["EDIT1 edit / delete"])
viewer = roles_only(["Owner", "Designer", "Consultant", "Front desk"], "Only studio staff can see this")
editor = roles_only(["Owner", "Designer"], "Only the Owner or a Designer can change this")
KEY = {"board": "hboard", "pattern": "pattern", "product": "product", "jewel": "jewel"}
FROZEN = "Confirmed versions and PDFs already made keep their own copy."


def fam(n):
    return f"{n} famil{'y' if n == 1 else 'ies'}"


@router.get("/usage/{kind}/{iid}", summary="EDIT1: where an item is used (hearted by families, a default, shared) — shown before Delete")
async def usage(kind: str, iid: str, user=Depends(viewer)):
    if kind not in KEY:
        raise AppError(404, "Unknown item")
    lines = []
    fams = await db.card1_selections.distinct("family_id", {"key": f"{KEY[kind]}:{iid}"})
    if kind == "jewel":
        x = await db.hj_items.find_one({"id": iid}, {"_id": 0, "title": 1, "name": 1})
        fams = list({*fams, *await db.card1_selections.distinct("family_id", {"key": f"hj:{iid}"})})
    else:
        x = await db.vv_items.find_one({"id": iid}, {"_id": 0})
    if not x:
        raise AppError(404, "That item isn't here any more")
    if fams:
        lines.append(f"Hearted by {fam(len(fams))} — their hearts stay; it stops showing in meetings")
    if kind == "pattern":
        if await db.models.count_documents({f"pattern_defaults.{x.get('space_id')}": iid}):
            lines.append("It is the In-walkthrough default for its space — the next pattern becomes the default")
        if x.get("owner_kind") in ("tower", "project"):
            lines.append(f"Shared with every model of this {x['owner_kind']}")
    if kind == "product":
        if await db.models.count_documents({f"product_defaults.{x.get('cat_id')}": iid}):
            lines.append("It is the package default for its category")
        if x.get("owner_kind") in ("tower", "project"):
            lines.append(f"Shared with every model of this {x['owner_kind']}")
    if (x.get("hidden_units") or []) and kind != "jewel":
        lines.append(f"Already hidden on {len(x['hidden_units'])} flat(s)")
    return {"name": x.get("title") or x.get("name") or kind.capitalize(), "in_use": bool(lines), "lines": lines, "frozen": FROZEN}


async def _target(kind, oid):
    if kind == "tower":
        t = await vv1.tower(oid)
        return t["site_id"], t["id"], t["name"]
    if kind == "project":
        s = await vv1.project(oid)
        return s["id"], None, "the project"
    m = await db.models.find_one({"id": oid}, {"_id": 0, "site_id": 1, "tower_id": 1, "name": 1})
    if not m:
        raise AppError(404, "That model isn't here any more")
    return m["site_id"], m.get("tower_id"), m["name"]


@router.delete("/{kind}s/{oid}/walkthrough", summary="EDIT1: remove the walkthrough link of a tower / project / model (Undo from History for 30 days)")
async def remove_walk(kind: str, oid: str, user=Depends(editor)):
    if kind not in ("tower", "project", "model"):
        raise AppError(404, "Unknown place")
    site, tower_id, name = await _target(kind, oid)
    ln = await db.tour_links.find_one({"kind": kind, "target_id": oid, "vv1": True}, {"_id": 0})
    if not ln:
        raise AppError(404, "There is no walkthrough link to delete")
    await db.tour_links.update_one({"id": ln["id"]}, {"$set": {"target_id": f"removed:{oid}", "removed_at": now_iso(), "removed_by": user["name"]}})
    prev = None
    if kind == "model":  # MOD1 keeps a copy on the model too
        prev = ((await db.models.find_one({"id": oid}, {"_id": 0, "walkthrough": 1})) or {}).get("walkthrough")
        await db.models.update_one({"id": oid}, {"$unset": {"walkthrough": ""}})
    cid = uid()
    await vv1.log(site, "walk_remove", f"Deleted the walkthrough link for {name}", user, tower_id, id=cid, link_id=ln["id"], target=oid, link_kind=kind, prev_walk=prev,
                  undo_until=(datetime.now(timezone.utc) + timedelta(days=vv1.UNDO_DAYS)).isoformat())
    return {"removed": True, "undo_id": cid}


async def _undo_walk(x, user):
    if await db.tour_links.find_one({"kind": x["link_kind"], "target_id": x["target"], "vv1": True}, {"_id": 1}):
        raise AppError(409, "A new walkthrough link was saved since — delete it first to bring the old one back")
    await db.tour_links.update_one({"id": x["link_id"]}, {"$set": {"target_id": x["target"]}, "$unset": {"removed_at": "", "removed_by": ""}})
    if x["link_kind"] == "model" and x.get("prev_walk"):
        await db.models.update_one({"id": x["target"]}, {"$set": {"walkthrough": x["prev_walk"]}})
    return {"message": "Walkthrough link restored"}


vv1.UNDO_HOOKS["walk_remove"] = _undo_walk


MEDIA = {"gallery": ("gallery_url", "gallery link"), "plan2d": ("plan2d", "2D plan"), "plan3d": ("plan3d", "3D plan")}


@router.delete("/models/{mid}/media/{what}", summary="EDIT1: remove a model's gallery link / 2D / 3D plan (the stored file is kept; Undo from History for 30 days)")
async def remove_media(mid: str, what: str, user=Depends(editor)):
    if what not in MEDIA:
        raise AppError(404, "Unknown item")
    field, label = MEDIA[what]
    m = await db.models.find_one({"id": mid}, {"_id": 0})
    if not m or not m.get(field):
        raise AppError(404, f"There is no {label} to delete")
    await db.models.update_one({"id": mid}, {"$set": {field: None, "updated_at": now_iso(), "updated_by": user["name"]}})
    cid = uid()
    await vv1.log(m["site_id"], "media_remove", f"{m['name']}: {label} deleted", user, m.get("tower_id"), id=cid, model_id=mid, field=field, prev=m[field],
                  undo_until=(datetime.now(timezone.utc) + timedelta(days=vv1.UNDO_DAYS)).isoformat())
    return {"removed": True, "undo_id": cid}


async def _undo_media(x, user):
    m = await db.models.find_one({"id": x["model_id"]}, {"_id": 0, x["field"]: 1})
    if m and m.get(x["field"]):
        raise AppError(409, "A new one was added since — delete it first to bring the old one back")
    await db.models.update_one({"id": x["model_id"]}, {"$set": {x["field"]: x["prev"]}})
    return {"message": "Restored"}


vv1.UNDO_HOOKS["media_remove"] = _undo_media
