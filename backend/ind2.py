"""IND2 — InDesign restored + one-tap room hearts (REQ-2130..2154): the InDesign view setting (classic default, cards optional),
a VV model's "InDesign type" (auto-guessed from its spaces, editable) so VV flats get the classic InDesign content, and cover de-duplication."""
import re
from typing import Literal, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel

import mod1
import vv1
from core import AppError, current_user, db, now_iso, owner_only as _owner
from families import front

router = APIRouter(prefix="/api", tags=["IND2 InDesign restored"])
owner_only = _owner("Only the owner can change the InDesign view")
VIEWS = ("classic", "cards")
BED = re.compile(r"bed|master|kids|kid's|child|guest", re.I)
NOT_BED = re.compile(r"bath|wash|toilet|ensuite|balcon", re.I)


# ---------- InDesign view setting ----------
async def view_setting():
    s = await db.app_settings.find_one({"key": "indesign_view"}, {"_id": 0, "value": 1})
    return (s or {}).get("value") if (s or {}).get("value") in VIEWS else "classic"


class ViewIn(BaseModel):
    view: Literal["classic", "cards"]


@router.get("/studio/settings/indesign-view", summary="IND2: which InDesign Present shows — classic mood boards (default) or the card grid")
async def get_view(user=Depends(current_user)):
    return {"view": await view_setting(), "views": list(VIEWS), "can_edit": user["role"] == "Owner"}


@router.put("/studio/settings/indesign-view", summary="IND2: Owner sets the InDesign view (classic / cards); nothing is deleted either way")
async def put_view(b: ViewIn, user=Depends(owner_only)):
    await db.app_settings.update_one({"key": "indesign_view"}, {"$set": {"key": "indesign_view", "value": b.view, "at": now_iso(), "by": user["name"]}}, upsert=True)
    return {"view": b.view}


# ---------- a VV model's InDesign type ----------
def bedrooms(spaces):
    return sum(1 for s in spaces or [] if BED.search(s.get("name") or "") and not NOT_BED.search(s.get("name") or ""))


async def type_options():
    """Flat types that have InDesign looks ready (not test residue), most-used first."""
    ready = await db.packages.distinct("layout_id", {"active_rev": {"$ne": None}})
    rows = [x async for x in db.layouts.find({"id": {"$in": ready}, "variant_of": None, "archived": {"$ne": True}, "name": {"$not": re.compile(r"^(tscheck|TEST )", re.I)}},
                                            {"_id": 0, "id": 1, "name": 1, "bhk": 1, "code": 1, "site_id": 1})]
    used = {}
    async for c in db.units.aggregate([{"$match": {"layout_id": {"$in": [x["id"] for x in rows]}}}, {"$group": {"_id": "$layout_id", "n": {"$sum": 1}}}]):
        used[c["_id"]] = c["n"]
    sites = {s["id"]: s["name"] async for s in db.sites.find({"id": {"$in": list({x.get("site_id") for x in rows})}}, {"_id": 0, "id": 1, "name": 1})}
    for x in rows:
        x["n"] = int(re.match(r"\d+", x.get("bhk") or "0").group())
        x["label"] = f"{x['bhk']} · {x.get('code') or ''}".strip(" ·")
        x["site"] = sites.get(x.get("site_id")) or ""
    return sorted(rows, key=lambda x: (x["n"], -used.get(x["id"], 0), x.get("code") or ""))


async def guess(m, opts=None):
    opts = opts if opts is not None else await type_options()
    n = max(1, bedrooms(m.get("spaces")))
    best = min(opts, key=lambda x: (abs(x["n"] - n), x["n"] < n), default=None)  # same BHK, else the nearest (bigger on a tie)
    return best and {**best, "bedrooms": n}


async def type_of_model(m, opts=None):
    """→ (layout id, guessed?) — the model's saved InDesign type, else the guess."""
    if m.get("indesign_type"):
        return m["indesign_type"], False
    g = await guess(m, opts)
    return (g["id"], True) if g else (None, True)


async def layout_for_unit(u):
    """IND2 resolution for a VV flat without its own flat type: flat → model → tower."""
    import present2
    p = await present2.unit_pack(u["id"])
    mid = ((p or {}).get("model") or {}).get("id")
    m = mid and await db.models.find_one({"id": mid, "deleted_at": None}, {"_id": 0, "indesign_type": 1, "spaces": 1})
    if m:
        return (await type_of_model(m))[0]
    t = u.get("tower_id") and await db.towers.find_one({"id": u["tower_id"]}, {"_id": 0, "indesign_type": 1})
    return (t or {}).get("indesign_type")


@router.get("/vv/models/{mid}/indesign-type", summary="IND2: the model's InDesign type (auto-guessed from its bedrooms until set) and the flat types to choose from")
async def get_type(mid: str, user=Depends(vv1.viewer)):
    m = await mod1.model(mid)
    opts = await type_options()
    lid, guessed = await type_of_model(m, opts)
    cur = next((x for x in opts if x["id"] == lid), None)
    return {"layout_id": lid, "label": cur and cur["label"], "guessed": guessed, "bedrooms": bedrooms(m.get("spaces")),
            "options": [{"id": x["id"], "label": x["label"], "name": f"{x['name']} · {x['site']}" if x["site"] else x["name"]} for x in opts], "can_edit": user["role"] in ("Owner", "Designer")}


class TypeIn(BaseModel):
    layout_id: Optional[str] = None


@router.put("/vv/models/{mid}/indesign-type", summary="IND2: set the model's InDesign type (empty = back to the automatic guess)")
async def put_type(mid: str, b: TypeIn, user=Depends(vv1.editor)):
    m = await mod1.model(mid)
    if b.layout_id and b.layout_id not in {x["id"] for x in await type_options()}:
        raise AppError(400, "Choose one of the flat types with designs", fields=["layout_id"])
    await mod1.touch(m, {"indesign_type": b.layout_id or None}, user, f"{m['name']}: InDesign type {'set' if b.layout_id else 'automatic'}")
    return await get_type(mid, user)


async def tv_heart(fid, uid, key, last):
    """TV ♥ chip: the heart of the item on screen; with nothing open, the ♥ just made."""
    if not key:
        return last
    import card1
    h = (await card1.state(fid, uid))["hearts"].get(key)
    return {"key": key, "chip": h["chip"]} if h else None


# ---------- covers ----------
def dedupe_covers(styles):
    """REQ-2133/2134: covers are our own renders or the design's board collage — a stock / library photo (Unsplash, Pixabay …)
    and a repeat on the same page both fall back to the collage."""
    seen = set()
    for s in styles:
        if s.get("hero") and s["hero"].get("source") != "vv":
            s["hero"], s["cover_fallback"] = None, "collage"
        h = s.get("hero")
        k = h and (h.get("asset_id") or h.get("id"))
        if k and k in seen:
            s["hero"], s["cover_fallback"] = None, "collage"
        elif k:
            seen.add(k)
        if not s.get("hero"):
            cov = next((r.get("cover") for r in s.get("rooms") or [] if r.get("cover")), None) or {}
            ck = cov.get("asset_id") or ("|".join(cov.get("products") or []) if cov.get("products") else None)
            if ck and ck in seen and len(s.get("rooms") or []) > 1:  # the next room's collage instead of a repeat
                alt = next((r.get("cover") for r in s["rooms"][1:] if r.get("cover") and (r["cover"].get("asset_id") or "|".join(r["cover"].get("products") or [])) not in seen), None)
                if alt:
                    s["rooms"] = [{**s["rooms"][0], "cover": alt}] + s["rooms"][1:]
                    ck = alt.get("asset_id") or "|".join(alt.get("products") or [])
            if ck:
                seen.add(ck)
    return styles


@router.get("/card1/{sid}/heart-rooms", summary="IND2: the room picker of the one-tap ♥ — this flat's rooms (model / flat order) + the family's ♥ state")
async def heart_rooms(sid: str, user=Depends(front)):
    import card1
    s, fid, uid = await card1.ctx(sid)
    sp = await card1.flat_spaces(fid, uid, user)
    return {"spaces": [{"id": x["id"], "name": x["name"]} for x in sp], "hearts": (await card1.state(fid, uid))["hearts"]}
