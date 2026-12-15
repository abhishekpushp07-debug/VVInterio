"""MB23 board library: coverage dashboard per style, "Needs images" queue, cut-out and CC0 material supply, library boards (read-only)."""
from typing import Optional

from fastapi import APIRouter, Depends

from core import db
from posters import studio

router = APIRouter(prefix="/api/mb23", tags=["MB23 board library"])
NEED = {"rooms": 12, "cutouts": 8, "materials": 8}


@router.get("/coverage", summary="Per-style supply (room photos / cut-outs / materials), board counts and the Needs-images queue")
async def coverage(user=Depends(studio)):
    cut = {c["asset_id"] async for c in db.board_cutouts.find({}, {"_id": 0, "asset_id": 1})}
    rows, heroes = {}, {}
    async for b in db.boards.find({"mb23": True}, {"_id": 0, "style": 1, "level": 1, "hero_room": 1, "mb23_status": 1, "poster_pool": 1, "images": 1,
                                                   "material_kit": 1, "cutout_kit": 1, "poster": 1}):
        r = rows.setdefault(b["style"], {"style": b["style"], "level": b["level"], "boards": 0, "approved": 0, "foci": set(), "rooms": set(), "cutouts": set(), "materials": set()})
        r["boards"] += 1
        r["approved"] += b.get("mb23_status") == "approved"
        r["foci"].add(b["hero_room"])
        r["rooms"].update(b.get("poster_pool") or [])
        imgs = [i["asset_id"] for i in b.get("images") or []]
        r["cutouts"].update([a for a in imgs if a in cut] + (b.get("cutout_kit") or []))
        r["materials"].update([a for a in imgs if a not in cut] + (b.get("material_kit") or []))
        h = ((b.get("poster") or {}).get("slots") or {}).get("hero")
        if h and b.get("mb23_status") == "approved":
            heroes[h] = heroes.get(h, 0) + 1
    out = []
    for r in sorted(rows.values(), key=lambda r: r["style"]):
        r = {**r, "foci": sorted(r["foci"]), **{k: len(r[k]) for k in NEED}}
        r["meets"] = all(r[k] >= n for k, n in NEED.items())
        out.append(r)
    needs = [x async for x in db.board_needs.find({}, {"_id": 0}).sort([("style", 1), ("focus", 1)])]
    return {"styles": out, "need": NEED, "meeting": sum(r["meets"] for r in out), "approved": sum(r["approved"] for r in out),
            "boards": sum(r["boards"] for r in out), "hero_max": max(heroes.values() or [0]), "needs_images": needs}


@router.get("/supply", summary="Cut-outs (transparent PNG, background removed locally) or CC0 materials, each with licence and credit")
async def supply(kind: str = "cutouts", user=Depends(studio)):
    coll = db.board_cutouts if kind == "cutouts" else db.board_materials
    return {"items": [x async for x in coll.find({}, {"_id": 0}).sort("id", 1)]}


@router.get("/boards", summary="Library boards MB-…: level, palette names, mood words, story, linked designs, status")
async def boards(style: Optional[str] = None, focus: Optional[str] = None, user=Depends(studio)):
    q = {"mb23": True, **({"style": style} if style else {}), **({"hero_room": focus} if focus else {})}
    f = {"_id": 0, "code": 1, "name": 1, "style": 1, "level": 1, "hero_room": 1, "roles": 1, "mood_words": 1, "story": 1, "linked_designs": 1, "mb23_status": 1,
         "collection": 1, "indian_touch": 1, "mb23_hold": 1}
    rows = [b async for b in db.boards.find(q, f).sort("code", 1)]
    latest = {}
    async for r in db.poster_renders.find({"board_code": {"$in": [b["code"] for b in rows]}}, {"_id": 0, "board_code": 1, "asset_id": 1, "rendered_at": 1}).sort("rendered_at", 1):
        latest[r["board_code"]] = r["asset_id"]
    return {"boards": [{**b, "render_asset": latest.get(b["code"])} for b in rows]}
