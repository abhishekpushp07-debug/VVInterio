import re
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from core import AppError, current_user, db, now_iso
from families import display_name, front, get_family
from routes_studio import roles_only
from selection import ITEM_FIELDS, context, favourites_of, tag_item, write
from packages import specs, uid
import woa_lib1

router = APIRouter(prefix="/api", tags=["World of Aesthetics (cycle 6)"])
staff = Depends(current_user)
owner = roles_only(["Owner"], "Only the owner can see the Most favourited report")
PUBLIC_RIGHTS = ["Own photo", "CC0", "Licensed"]
FRONT_ROLES = ("Owner", "Consultant", "Front desk", "Designer")
SHARE_EXPIRED = "This favourites link has expired — ask the studio for a new one"


async def public_assets(ids):
    return {a["id"] async for a in db.assets.find({"id": {"$in": [i for i in ids if i]}, "audience": "Public", "rights": {"$in": PUBLIC_RIGHTS}}, {"id": 1})}


async def fits_of(family_id, unit_id=None):
    if not family_id:
        return None, set()
    c = await context(family_id, unit_id)
    ch = c["sel"].get("chosen")
    if not ch:
        return c, set()
    rev = await db.package_revs.find_one({"id": ch["rev_id"]}, {"_id": 0, "rooms": 1})
    live = {k for k, r in c["rooms"].items() if r["scope"] == "in"}
    return c, {f for r in rev["rooms"] if r["room_id"] in live for s in r["slots"] for f in s.get("families", [])}


async def favs_of(family_id, user):
    """The family's favourites (or the staff guest list); a flat without a type yet has none — never a 400 for a detail page."""
    if family_id:
        try:
            return {x["item_key"] for x in (await context(family_id))["sel"]["favourites"]}
        except AppError as e:
            if e.status != 400:
                raise
            return set()
    return {x["item_key"] for x in (await guest(user))["items"]}


def level_q(level):
    return {"approved_themes": level} if level else {"approved_themes": {"$exists": True, "$ne": []}}


CUSTOMER_BOARDS = {"test_only": {"$ne": True}, "name": {"$not": re.compile(r"^uitest", re.I)}}  # test-only / uitest boards never count for customers


@router.get("/woa/menu", summary="World of Aesthetics top menu: Shop by room · Shop by category · Mood boards & colours · Inspiration & films, with counts")
async def menu(level: Optional[str] = None, user=staff):
    base = {**level_q(level), "status": {"$ne": "draft"}}
    fams = {x["_id"]: x["n"] async for x in db.items.aggregate([{"$match": base}, {"$group": {"_id": "$family", "n": {"$sum": 1}}}])}
    names = {x["_id"]: x["name"] async for x in db.items.aggregate([{"$match": base}, {"$group": {"_id": "$family", "name": {"$first": "$family_name"}}}])}
    lib = [d for d in await woa_lib1.docs() if not level or level in d["approved_themes"]]  # LIB1-W: joins existing aisles / forms new ones
    for d in lib:
        fams[d["family"]] = fams.get(d["family"], 0) + 1
        names.setdefault(d["family"], d["family_name"])
    newin = {}
    for d in lib:
        for a in d["areas"] if d["new_aisle"] else []:
            newin[a] = newin.get(a, 0) + 1
    rooms = [{"code": a["code"], "name": a["name"], "count": sum(fams.get(f, 0) for f in a.get("families", [])) + newin.get(a["code"], 0)}
             async for a in db.area_types.find({}, {"_id": 0}).sort("order", 1)]
    cats = sorted([{"code": k, "name": names.get(k) or k, "count": v} for k, v in fams.items()], key=lambda x: x["name"])
    return {"entries": [{"key": "rooms", "label": "Shop by room"}, {"key": "categories", "label": "Shop by category"},
                        {"key": "moodboards", "label": "Mood boards & colours", "count": await db.boards.count_documents(CUSTOMER_BOARDS)},
                        {"key": "films", "label": "Inspiration & films", "count": await db.films.count_documents({"archived": False})}],
            "rooms": [r for r in rooms if r["count"]], "categories": cats, "total": sum(fams.values()), "level": level}


async def lib_rows(room, category, level, q, public_safe):
    lib = await woa_lib1.docs()
    if not lib:
        return []
    fams = set((await db.area_types.find_one({"code": room}, {"_id": 0, "families": 1}) or {}).get("families", [])) if room else set()
    ql = q.lower()[:80]
    return [d for d in lib if (not room or d["family"] in fams or (d["new_aisle"] and room in d["areas"])) and (not category or d["family"] == category)
            and (not level or level in d["approved_themes"]) and (not ql or ql in d["search_text"]) and (not public_safe or d["public_safe"])]


@router.get("/woa/items", summary="Product grid (48 per page): filter by room / category / level / search / colour / material; Public-safe mode; 'Fits your flat' when a family is open")
async def items(room: Optional[str] = None, category: Optional[str] = None, level: Optional[str] = None, q: str = "", colour: str = "", material: str = "",
                public_safe: bool = False, family_id: Optional[str] = None, sort: str = "name", offset: int = 0, limit: int = 48, user=staff):
    if family_id and user["role"] not in FRONT_ROLES:
        raise AppError(403, "Only the owner, consultants, designers or front desk can open a family")
    query = {**level_q(level), "status": {"$ne": "draft"}, "category_retired": {"$ne": True}}
    if room:
        a = await db.area_types.find_one({"code": room}, {"_id": 0, "families": 1})
        query["family"] = {"$in": (a or {}).get("families", [])}
    if category:
        query["family"] = category
    if q:
        query["search_text"] = {"$regex": re.escape(q.lower()[:80]), "$options": "i"}
    rows = [i async for i in db.items.find(query, ITEM_FIELDS).sort("title" if sort == "name" else "key", 1)]
    if public_safe:
        ok = await public_assets(i.get("hero_asset") for i in rows)
        rows = [i for i in rows if i.get("hero_asset") in ok]
    rows += await lib_rows(room, category, level, q, public_safe)  # LIB1-W: after the curated members, best first
    sp = await specs(i["key"] for i in rows) if (colour or material) else {}
    rows = [tag_item(i, sp.get(i["key"])) for i in rows]
    rows = [i for i in rows if (not colour or colour in i["colours"]) and (not material or material in i["materials"])]
    note = None
    try:
        c, fits = await fits_of(family_id)
    except AppError as e:  # a family whose flat has no type yet: the grid still loads, without the family-specific "fits" filter
        if e.status != 400:
            raise
        c, fits, note = None, set(), "This flat has no type yet — showing all rooms"
    favs = {x["item_key"] for x in c["sel"]["favourites"]} if c else {x["item_key"] for x in (await guest(user))["items"]}
    page = rows[offset:offset + limit]
    return {"items": [{**{k: i.get(k) for k in ("key", "title", "hero_asset", "family", "family_name", "approved_themes", "colours", "materials")},
                       **({"credit": i.get("credit"), "source": i["source"]} if woa_lib1.is_lib(i["key"]) else {}),
                       "image": next(({"w": x["w"], "h": x["h"]} for x in i.get("images", []) if x["asset_id"] == i.get("hero_asset")), None),
                       "fits": i["family"] in fits, "favourite": i["key"] in favs} for i in page],
            "count": len(rows), "offset": offset, "limit": limit, **({"message": "No matching items"} if not rows else {}), **({"note": note} if note else {})}


@router.get("/woa/items/{key:path}", summary="Product detail (deep link): all image views with native sizes, spec, similar products; records recently viewed")
async def item(key: str, public_safe: bool = False, family_id: Optional[str] = None, user=staff):
    if family_id and user["role"] not in FRONT_ROLES:
        raise AppError(403, "Only the owner, consultants, designers or front desk can open a family")
    if woa_lib1.is_lib(key):
        return await lib_item(key, public_safe, family_id, user)
    i = await db.items.find_one({"key": key}, ITEM_FIELDS | {"form": 1, "rooms": 1, "dimension_text": 1})
    if not i:
        raise AppError(404, "Item not found")
    if public_safe and i.get("hero_asset") not in await public_assets([i.get("hero_asset")]):
        raise AppError(404, "This item is not Public")
    sp = (await specs([key])).get(key)
    if family_id and user["role"] not in FRONT_ROLES:
        raise AppError(403, "Only the owner, consultants, designers or front desk can open a family")
    favs = await favs_of(family_id, user)
    sim = [x async for x in db.items.find({"family": i["family"], "key": {"$ne": key}, "approved_themes": {"$in": i.get("approved_themes") or ["-"]},
                                           "status": {"$ne": "draft"}, "category_retired": {"$ne": True}},
                                          {"_id": 0, "key": 1, "title": 1, "hero_asset": 1}).limit(8)]
    await db.users.update_one({"id": user["id"]}, {"$pull": {"recent_items": key}})
    await db.users.update_one({"id": user["id"]}, {"$push": {"recent_items": {"$each": [key], "$position": 0, "$slice": 12}}})
    return {**tag_item(i, sp), "spec": sp, "similar": sim, "favourite": key in favs}


async def lib_item(key, public_safe, family_id, user):
    d = (await woa_lib1.by_keys([key])).get(key)
    if not d:
        raise AppError(404, "Item not found")
    if public_safe and not d["public_safe"]:
        raise AppError(404, "This item is not Public")
    favs = await favs_of(family_id, user)
    sim = [{k: x.get(k) for k in ("key", "title", "hero_asset")} for x in await woa_lib1.docs() if x["family"] == d["family"] and x["key"] != key][:8]
    await db.users.update_one({"id": user["id"]}, {"$pull": {"recent_items": key}})
    await db.users.update_one({"id": user["id"]}, {"$push": {"recent_items": {"$each": [key], "$position": 0, "$slice": 12}}})
    return {**tag_item(d), "spec": None, "similar": sim, "favourite": key in favs}


@router.get("/woa/recent", summary="Recently viewed products (this staff member)")
async def recent(user=staff):
    keys = (await db.users.find_one({"id": user["id"]}, {"recent_items": 1}) or {}).get("recent_items", [])
    got = {x["key"]: x async for x in db.items.find({"key": {"$in": keys}}, {"_id": 0, "key": 1, "title": 1, "hero_asset": 1})}
    got.update(await woa_lib1.by_keys(keys, {"_id": 0, "key": 1, "title": 1, "hero_asset": 1}))
    return {"items": [got[k] for k in keys if k in got]}


# ---------- guest board ----------
async def guest(user):
    return await db.guest_boards.find_one({"user_id": user["id"]}, {"_id": 0}) or {"user_id": user["id"], "items": []}


class GuestIn(BaseModel):
    item_key: str
    room: Optional[str] = None


@router.get("/woa/guest", summary="Guest board (hearts saved with no family open)")
async def guest_board(user=staff):
    g = await guest(user)
    got = {x["key"]: x async for x in db.items.find({"key": {"$in": [i["item_key"] for i in g["items"]]}}, {"_id": 0, "key": 1, "title": 1, "hero_asset": 1, "family_name": 1})}
    got.update(await woa_lib1.by_keys([i["item_key"] for i in g["items"]], {"_id": 0, "key": 1, "title": 1, "hero_asset": 1, "family_name": 1}))
    return {"items": [{**i, **got.get(i["item_key"], {})} for i in g["items"]]}


@router.post("/woa/guest", summary="Heart an item onto the guest board (toggle)")
async def guest_toggle(b: GuestIn, user=staff):
    if not await db.items.find_one({"key": b.item_key}, {"_id": 1}) and not await woa_lib1.by_keys([b.item_key]):
        raise AppError(404, "Item not found")
    g = await guest(user)
    on = not any(i["item_key"] == b.item_key for i in g["items"])
    g["items"] = [i for i in g["items"] if i["item_key"] != b.item_key] + ([{"item_key": b.item_key, "room": b.room, "at": now_iso()}] if on else [])
    await db.guest_boards.update_one({"user_id": user["id"]}, {"$set": g}, upsert=True)
    return {"favourite": on, "count": len(g["items"])}


class AttachIn(BaseModel):
    family_id: str
    unit_id: Optional[str] = None


@router.post("/woa/guest/attach", summary="Attach the guest board to a family: favourites move to that family's selection; the board empties")
async def attach(b: AttachIn, user=Depends(front)):
    g = await guest(user)
    c = await context(b.family_id, b.unit_id)
    sel = c["sel"]
    have = {x["item_key"] for x in sel["favourites"]}
    room_by_area = {r.get("area_type"): rid for rid, r in c["rooms"].items() if r["scope"] == "in"}
    n = 0
    for i in g["items"]:
        if i["item_key"] not in have:
            sel["favourites"].append({"id": uid()[:8], "item_key": i["item_key"], "room_id": room_by_area.get(i.get("room")), "slot_key": None, "final": False, "at": now_iso(), "by": user["name"]})
            n += 1
    await write(b.family_id, c["u"]["id"], sel["version"], sel)
    await db.guest_boards.update_one({"user_id": user["id"]}, {"$set": {"items": []}})
    return {"moved": n, "family": display_name(c["f"]["family"]["name"])}


# ---------- share ----------
@router.post("/families/{fid}/favourites/share", summary="Create an expiring (7 days) read-only favourites link — no prices, no internal fields")
async def share(fid: str, unit_id: Optional[str] = None, user=Depends(front)):
    await get_family(fid)
    tok = secrets.token_urlsafe(18)
    exp = (datetime.now(timezone.utc) + timedelta(days=7)).isoformat()
    await db.fav_shares.insert_one({"token": tok, "family_id": fid, "unit_id": unit_id, "expires_at": exp, "revoked": False, "by": user["name"], "at": now_iso()})
    return {"token": tok, "path": f"/share/favourites/{tok}", "expires_at": exp}


@router.delete("/families/{fid}/favourites/share/{token}", summary="Revoke a favourites link")
async def revoke(fid: str, token: str, user=Depends(front)):
    if not (await db.fav_shares.update_one({"token": token, "family_id": fid}, {"$set": {"revoked": True}})).matched_count:
        raise AppError(404, "Share link not found")
    return {"revoked": True}


@router.get("/public/favourites/{token}", summary="Public read-only favourites list (titles, category, room; images only when Public with rights)")
async def shared(token: str):
    s = await db.fav_shares.find_one({"token": token}, {"_id": 0})
    if not s or s["revoked"] or s["expires_at"] < datetime.now(timezone.utc).isoformat():
        raise AppError(410, SHARE_EXPIRED)
    v = await favourites_of(s["family_id"], s.get("unit_id"), public=True)
    ok = await public_assets(r.get("hero_asset") for rows in v["by_room"].values() for r in rows)
    clean = lambda r: {"title": r["title"], "category": r["category"], "room": r["room"], "final": r["final"], **({"image": r["hero_asset"]} if r.get("hero_asset") in ok else {})}  # noqa: E731
    return {"family": v["family"], "count": v["count"], "by_room": {k: [clean(r) for r in rows] for k, rows in v["by_room"].items()}, "expires_at": s["expires_at"]}


# ---------- report ----------
@router.get("/woa/report/most-favourited", summary="Owner: most favourited products across families and guest boards")
async def report(user=Depends(owner)):
    n = {}
    import demo
    async for f in db.projects.find({"kind": "family", "sels": {"$exists": True}, **(await demo.real_filter())}, {"_id": 0, "sels": 1}):
        for sel in (f.get("sels") or {}).values():
            for k in {x["item_key"] for x in sel.get("favourites", [])}:
                n.setdefault(k, [0, 0])[0] += 1
    async for g in db.guest_boards.find({}, {"_id": 0, "items": 1}):
        for i in g.get("items", []):
            n.setdefault(i["item_key"], [0, 0])[1] += 1
    got = {x["key"]: x async for x in db.items.find({"key": {"$in": list(n)}}, {"_id": 0, "key": 1, "title": 1, "family_name": 1, "hero_asset": 1})}
    got.update(await woa_lib1.by_keys(list(n), {"_id": 0, "key": 1, "title": 1, "family_name": 1, "hero_asset": 1}))
    rows = sorted([{**got.get(k, {"key": k}), "families": v[0], "guest": v[1], "total": v[0] + v[1]} for k, v in n.items()], key=lambda x: (-x["total"], x.get("title") or ""))
    return {"items": rows[:50]}
