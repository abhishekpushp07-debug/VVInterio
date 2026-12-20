"""SEL1 — one room plan per room (read-only resolver): the vibe, the pattern and one product per category (several where allowed).
Order per category: hearted → Items & swaps (older families, read only) → the vibe's own products (untickable) → defaults. Never writes projects.sels."""
import hashlib
import json
import re
import time

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

import card1
import present2
from book1 import clean_title
from core import AppError, db, now_iso
from families import front
from pre4 import AISLES

router = APIRouter(prefix="/api/roomplan", tags=["SEL1 room plan"])
LOOKS = ("board", "vibe", "palette", "gallery_vibe", "design", "poster")
PRODUCTS = ("product", "specific", "item")
LABEL = {"hearted": "You chose ♥", "swapped": "Your swap", "vibe": "From your vibe", "default": "Suggested", "off": "Not included", "skipped": "Not included"}


def norm(name):
    """One key for catalogue, VV and WoA category names (the INSP5 aisle synonyms); unknown names keep their own key."""
    t = set(re.findall(r"[a-z0-9]+", (name or "").lower()))
    t |= {"coffee"} if t & {"centre", "center"} and "table" in t else set()  # Indian "centre table" = coffee table
    for key, words in AISLES:
        if t & words or (" " in key and set(key.split()) <= t):
            return key
    return " ".join(sorted(t)) or "other"


def entry(cat, source, title, asset_id=None, item_ref=None, **kw):
    return {"category": cat, "source": source, "label": LABEL[source], "title": clean_title(title), "asset_id": asset_id, "item_ref": item_ref, **kw}


async def _items(keys):
    return {i["key"]: i async for i in db.items.find({"key": {"$in": list(keys)}}, {"_id": 0, "key": 1, "title": 1, "name": 1, "asset_id": 1, "images": 1})}


def _asset(i):
    if not i:
        return None
    im = next(iter(i.get("images") or []), None)
    return i.get("asset_id") or (im.get("asset_id") if isinstance(im, dict) else None)


async def _rev_rooms(rev_id=None, layout_id=None, style_id=None):
    """A design package revision's rooms → {norm(room name): [(slot name, item_key)]}."""
    if not rev_id and layout_id and style_id:
        p = await db.packages.find_one({"layout_id": layout_id, "style_id": style_id}, {"_id": 0, "id": 1, "active_rev": 1})
        r = p and await db.package_revs.find_one({"package_id": p["id"], "rev": int(p["active_rev"] or 0)}, {"_id": 0, "rooms": 1})
    else:
        r = rev_id and await db.package_revs.find_one({"id": rev_id}, {"_id": 0, "rooms": 1})
    out = {}
    for rm in (r or {}).get("rooms") or []:  # by room id (older families: the same revision) and by room name (another layout's rooms)
        slots = [(s["name"], (s.get("included") or {}).get("item_key")) for s in rm.get("slots") or [] if (s.get("included") or {}).get("item_key")]
        out[f"id:{rm.get('room_id')}"] = slots
        out.setdefault(norm_room(rm["name"]), slots)
    return out


def norm_room(n):
    return re.sub(r"[^a-z]", "", (n or "").lower().replace("master", "m"))


async def _vibe_products(vibe, room, layout_id):
    """The vibe's own products for this room: a design → its package room slots; a board → its style's package or its furniture / lighting / decor list."""
    if not vibe:
        return []
    kind, ref = vibe["kind"], vibe["key"].split(":", 1)[-1]
    slots = []
    if kind == "design":
        slots = (await _rev_rooms(layout_id=layout_id, style_id=ref)).get(norm_room(room), [])
    elif kind == "board":
        b = await db.boards.find_one({"$or": [{"code": ref}, {"id": ref}]}, {"_id": 0, "code": 1, "style_id": 1, "furniture": 1, "lighting": 1, "decor": 1, "room_items": 1})
        if b and b.get("style_id"):
            slots = (await _rev_rooms(layout_id=layout_id, style_id=b["style_id"])).get(norm_room(room), [])
        if b and not slots:
            texts = ((b.get("room_items") or {}).get(room) or (b.get("furniture") or []) + (b.get("lighting") or []))
            return [entry(norm(t), "vibe", t, None, f"{kind}:{ref}:{i}") for i, t in enumerate(texts)]
    its = await _items(k for _, k in slots)
    return [entry(norm(s), "vibe", (its.get(k) or {}).get("title") or (its.get(k) or {}).get("name") or s, _asset(its.get(k)), f"item:{k}") for s, k in slots]


async def rooms_of(fid, uid):
    """VV: the model's spaces; older families: the chosen look's rooms (else the layout's rooms)."""
    p = await present2.unit_pack(uid)
    lst = ((p or {}).get("spaces") or {}).get("list") or []
    if lst:
        return "vv", [{"id": s["id"], "name": s["name"], "categories": s.get("categories") or [], "patterns": s.get("patterns") or []} for s in lst], None
    f = await db.projects.find_one({"id": fid}, {"_id": 0, f"sels.{uid}": 1, "flats": 1})
    sel = ((f or {}).get("sels") or {}).get(uid) or {}
    try:  # the same layout rooms Heart shows for this flat
        lay = [{"id": x["id"], "name": x["name"], "categories": [], "patterns": []} for x in await card1.flat_spaces(fid, uid, None)]
    except Exception:  # noqa: BLE001
        lay = []
    if lay:
        return "older", lay, sel
    rev = (sel.get("chosen") or {}).get("rev_id")
    r = rev and await db.package_revs.find_one({"id": rev}, {"_id": 0, "rooms.room_id": 1, "rooms.name": 1})
    return "older", [{"id": rm["room_id"], "name": rm["name"], "categories": [], "patterns": []} for rm in (r or {}).get("rooms") or []], sel


async def plan(fid, uid):
    t0 = time.perf_counter()
    kind, rooms, sel = await rooms_of(fid, uid)
    rows = [r async for r in db.card1_selections.find({"family_id": fid, "unit_id": uid}, {"_id": 0}).sort("at", 1)]
    if kind == "older" and not rooms:  # no layout and no look: the rooms the family hearted in
        seen = {}
        for r in rows:
            if r.get("room_id"):
                seen.setdefault(r["room_id"], r.get("room") or r["room_id"])
        rooms = [{"id": k, "name": v, "categories": [], "patterns": []} for k, v in seen.items()]
    skips = {(s["room_id"], s["category"]) async for s in db.card1_vibe_skips.find({"family_id": fid, "unit_id": uid}, {"_id": 0, "room_id": 1, "category": 1})}
    u = await db.units.find_one({"id": uid}, {"_id": 0, "layout_id": 1})
    layout_id = (u or {}).get("layout_id")
    whole = next((r for r in reversed(rows) if r["kind"] in LOOKS and not r.get("room_id")), None)
    chosen = (sel or {}).get("chosen") or {}
    look_rooms = await _rev_rooms(rev_id=chosen.get("rev_id")) if chosen.get("rev_id") else {}
    look_items = await _items(k for v in look_rooms.values() for _, k in v)
    pk = chosen.get("package_id") and await db.packages.find_one({"id": chosen["package_id"]}, {"_id": 0, "name": 1})
    swaps, dropped = (sel or {}).get("swaps") or {}, set((sel or {}).get("dropped") or [])
    swap_items = await _items(v.get("item_key") for v in swaps.values() if isinstance(v, dict))
    out = []
    for rm in rooms:
        mine = [r for r in rows if r.get("room_id") == rm["id"]]
        vibe = next((r for r in reversed(mine) if r["kind"] in LOOKS), None) or whole
        cats = {c["id"]: c for c in rm["categories"]}
        several = {norm(c["name"]) for c in rm["categories"] if c.get("allow_several")}
        pat = next((r for r in reversed(mine) if r["kind"] == "pattern"), None)
        dp = next((x for x in rm["patterns"] if x.get("default")), None)
        by = {}
        if kind == "older" and not vibe and chosen:
            vibe = {"kind": "look", "key": f"look:{chosen.get('style_id')}", "title": (pk or {}).get("name") or chosen.get("style_id"), "source": "Items & swaps"}
        vp = await _vibe_products(vibe, rm["name"], layout_id) if vibe and vibe.get("kind") != "look" else []
        if kind == "older":  # the chosen look's room items are this family's vibe products (read only)
            vp = vp or [entry(norm(s), "vibe", (look_items.get(k) or {}).get("title") or s, _asset(look_items.get(k)), f"item:{k}", slot=s) for s, k in look_rooms.get(f"id:{rm['id']}", [])]
        vibe_by = {}
        for e in vp:
            vibe_by.setdefault(e["category"], e)
        for r in mine:
            if r["kind"] in PRODUCTS:
                c = norm((cats.get(r.get("category_id")) or {}).get("name") or r.get("category") or r.get("title"))
                by.setdefault(c, []).append(entry(c, "hearted", r.get("title"), r.get("asset_id"), r["key"], replaces=(vibe_by.get(c) or {}).get("title"), at=r.get("at")))
        if kind == "older":
            room_slots = {norm(s): s for s, _ in look_rooms.get(f"id:{rm['id']}", [])}
            for sk, v in swaps.items():
                rid, slot = (sk.split(":", 1) + [""])[:2]
                c = norm(slot)
                if rid == rm["id"] and c not in by and isinstance(v, dict):
                    by[c] = [entry(c, "swapped", (swap_items.get(v.get("item_key")) or {}).get("title") or v.get("item_key"), _asset(swap_items.get(v.get("item_key"))), f"item:{v.get('item_key')}")]
            for d in dropped:
                rid, slot = (d.split(":", 1) + [""])[:2]
                if rid == rm["id"] and norm(slot) not in by:
                    by[norm(slot)] = [entry(norm(slot), "off", room_slots.get(norm(slot), slot), item_ref=d)]
        for c, e in vibe_by.items():
            if c in by and c not in several:
                continue
            if c in several and any(x["source"] == "hearted" for x in by.get(c, [])):
                continue
            by[c] = [entry(c, "skipped", e["title"], e["asset_id"], e["item_ref"], unticked=True)] if (rm["id"], c) in skips else [{**e, "unticked": False}]
        for c in rm["categories"]:
            k = norm(c["name"])
            dflt = next((x for x in c.get("products") or [] if x.get("default")), None)
            if k not in by and dflt:
                by[k] = [entry(k, "default", dflt.get("name") or dflt.get("title"), dflt.get("asset_id"), f"default:{dflt.get('id')}")]
        out.append({"id": rm["id"], "name": rm["name"], "vibe": vibe and {"kind": vibe["kind"], "key": vibe["key"], "title": clean_title(vibe.get("title")), "asset_id": vibe.get("asset_id"),
                                                                       "whole_home": vibe is whole},
                    "pattern": ({"title": pat.get("title"), "asset_id": pat.get("asset_id"), "source": "hearted"} if pat else
                                {"title": dp.get("name"), "asset_id": dp.get("asset_id"), "source": "default"} if dp else None),
                    "products": [x for c in sorted(by) for x in by[c]],
                    "missing": [c["name"] for c in rm["categories"] if norm(c["name"]) not in by and not c.get("optional")]})
    return {"family_id": fid, "unit_id": uid, "kind": kind, "rooms": out, "ms": round((time.perf_counter() - t0) * 1000, 1)}


def sig(plan_doc):
    """What the vibe adds and what was left out, per room — part of 'Changed since vN' (the CARD1 hearts are hashed by PRE5 as before)."""
    rows = sorted((r["id"], p["category"], p["source"], p.get("item_ref") or "") for r in plan_doc["rooms"] for p in r["products"] if p["source"] in ("vibe", "skipped"))
    return hashlib.sha256(json.dumps(rows).encode()).hexdigest()


def filled(plan_doc):
    """{room_id: categories the vibe fills (ticked) or the family left out (unticked)} — these are never 'to choose'."""
    return {r["id"]: {p["category"] for p in r["products"] if p["source"] in ("vibe", "skipped")} for r in plan_doc["rooms"]}


@router.get("/{sid}", summary="SEL1: this meeting's room plan (vibe, pattern, products with source labels; no prices)")
async def get_plan(sid: str, user=Depends(front)):
    _, fid, uid = await card1.ctx(sid)
    return await plan(fid, uid)


class SkipIn(BaseModel):
    room_id: str = Field(..., max_length=40)
    category: str = Field(..., max_length=80)
    item_ref: str = Field("", max_length=200)


async def edited(fid, uid):
    await db.roomplan_edits.update_one({"family_id": fid, "unit_id": uid}, {"$set": {"at": now_iso()}}, upsert=True)


@router.post("/{sid}/skip", summary="SEL1: untick a vibe product (that category shows 'Not included'; Undo = /tick). Only a vibe product of a room of this flat")
async def skip(sid: str, b: SkipIn, user=Depends(front)):
    _, fid, uid = await card1.ctx(sid)
    rm = next((r for r in (await plan(fid, uid))["rooms"] if r["id"] == b.room_id), None)
    if not rm:
        raise AppError(404, "That room isn't part of this flat")
    if not any(p["category"] == b.category and p["source"] in ("vibe", "skipped") for p in rm["products"]):
        raise AppError(400, "Nothing from the vibe to leave out there")
    await db.card1_vibe_skips.update_one({"family_id": fid, "unit_id": uid, "room_id": b.room_id, "category": b.category},
                                         {"$set": {"item_ref": b.item_ref, "at": now_iso(), "by": user["name"], "session_id": sid}}, upsert=True)
    await edited(fid, uid)
    return await plan(fid, uid)


@router.post("/{sid}/tick", summary="SEL1: tick a vibe product back (also the Undo of an untick)")
async def tick(sid: str, b: SkipIn, user=Depends(front)):
    _, fid, uid = await card1.ctx(sid)
    if b.room_id not in {r["id"] for r in (await rooms_of(fid, uid))[1]} and not await db.card1_vibe_skips.find_one({"family_id": fid, "unit_id": uid, "room_id": b.room_id}):
        raise AppError(404, "That room isn't part of this flat")
    if (await db.card1_vibe_skips.delete_one({"family_id": fid, "unit_id": uid, "room_id": b.room_id, "category": b.category})).deleted_count:
        await edited(fid, uid)
    return await plan(fid, uid)
