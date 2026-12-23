"""HJ3 — Home Jewels store (Present chapter `jewels`) + the Room complete moment. Only APPROVED hj_items ever reach families, the TV or share.
Hearts are CARD1 selections of kind `jewel` (several per room). Owner settings: "Home Jewels chapter" and "Room complete moment" (both default on)."""
import io
import time
from typing import Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from starlette.concurrency import run_in_threadpool

import hj1
from core import db, now_iso
from families import front
from routes_studio import roles_only

router = APIRouter(prefix="/api/hj3", tags=["HJ3 Home Jewels store"])
owner = roles_only(["Owner"], "Only the Owner can change Home Jewels settings")
DEFAULTS = {"chapter": True, "moment": True}
ORDER = [k for k, _, _ in hj1.CATS]  # the calm fixed aisle order
NAMES = {k: n for k, n, _ in hj1.CATS}
ROOMS = [("puja", "Puja room"), ("pooja", "Puja room"), ("mandir", "Puja room"), ("living", "Living room"), ("dining", "Dining"), ("kitchen", "Kitchen"),
         ("master", "Master bedroom"), ("kid", "Guest/Child room"), ("child", "Guest/Child room"), ("guest", "Guest/Child room"), ("bedroom", "Bedroom 2"),
         ("study", "Study"), ("office", "Study"), ("balcon", "Balconies"), ("foyer", "Living room"), ("entr", "Living room")]
CAT_ROOMS = {"lamps": ["Living room", "Master bedroom", "Bedroom 2", "Study"], "mirrors": ["Living room", "Master bedroom", "Bedroom 2"],
             "brass_urli": ["Living room", "Puja room"], "vases": ["Living room", "Dining"], "sculptures": ["Living room", "Study"],
             "clocks": ["Living room", "Kitchen", "Study"], "wall_art": ["Living room", "Dining", "Master bedroom"], "candles": ["Living room", "Dining", "Puja room"],
             "trays": ["Living room", "Dining"], "baskets": ["Living room", "Bedroom 2"]}  # REL3: rooms for a jewel with no room tags (Pinterest pins carry none)
MOMENT_S = 4
_CACHE = {"at": 0, "rows": []}


async def settings():
    s = await db.settings.find_one({"id": "hj3"}, {"_id": 0}) or {}
    return {k: s.get(k, v) for k, v in DEFAULTS.items()}


class SettingsIn(BaseModel):
    chapter: Optional[bool] = None
    moment: Optional[bool] = None


@router.get("/settings", summary="HJ3: the Owner settings (Home Jewels chapter, Room complete moment) + whether the chapter shows")
async def get_settings(user=Depends(front)):
    s = await settings()
    return {**s, "show_chapter": s["chapter"] and bool(await approved())}


@router.put("/settings", summary="HJ3 (Owner): turn the chapter / the Room complete moment on or off (hearts are never deleted)")
async def put_settings(b: SettingsIn, user=Depends(owner)):
    await db.settings.update_one({"id": "hj3"}, {"$set": {**b.model_dump(exclude_none=True), "updated_by": user["name"], "updated_at": now_iso()}}, upsert=True)
    return await get_settings(user)


async def approved():
    if time.time() - _CACHE["at"] > 15:
        hide_pin = (await db.settings.find_one({"id": "pinterest"}, {"_id": 0, "show": 1}) or {}).get("show") is False  # HJ5: Owner switch "Show Pinterest jewels"
        _CACHE["rows"] = await db.hj_items.find({"status": "approved", "asset_id": {"$ne": None}, **({"source": {"$ne": "pinterest"}} if hide_pin else {})}, {"_id": 0, "id": 1, "category": 1, "tags": 1, "jewel_title": 1, "description": 1,
                                                                                                    "author": 1, "licence": 1, "asset_id": 1, "score": 1, "uitest": 1, "source": 1, "approved_at": 1, "created_at": 1}).to_list(5000)
        _CACHE["at"] = time.time()
    import supa1
    if supa1.ENVF.get() == "local":  # local API tests still see the uitest fixture jewels
        return _CACHE["rows"]
    return [r for r in _CACHE["rows"] if not r.get("uitest")]  # evening release: a meeting never shows a test jewel


def room_tag(name):
    n = (name or "").lower()
    return next((t for k, t in ROOMS if k in n), None)


def licence_label(lic):
    return (lic or {}).get("label") if isinstance(lic, dict) else lic or ""


def card(i):
    t = i.get("tags") or {}
    a = i["asset_id"]
    return {"key": f"jewel:{i['id']}", "kind": "jewel", "id": i["id"], "title": i.get("jewel_title") or NAMES.get(i["category"], "Home Jewel"), "description": i.get("description") or "",
            "credit": f"Photo: {i.get('author') or 'Unknown'} · {licence_label(i.get('licence'))}", "asset_id": a, "img": f"/api/media/{a}/card", "large": f"/api/media/{a}/large",
            "category": i["category"], "category_name": NAMES.get(i["category"], i["category"]), "style": t.get("style"), "material": t.get("material") or [],
            "placement": t.get("placement"), "size": t.get("size"), "colours": [p["name"] for p in t.get("palette") or []], "rooms": t.get("room") or CAT_ROOMS.get(i["category"], ["Living room"]), "score": i.get("score") or 0,
            "tier": 1 if i.get("source") in FREE else 0, "at": i.get("approved_at") or i.get("created_at") or ""}


FREE = {"unsplash", "pixabay", "wikimedia"}  # LIVE3: Pinterest-reviewed and Owner uploads come before these


def best_first(items):  # LIVE3 REQ-2741: reviewed/own first, then score, then newest
    return sorted(sorted(items, key=lambda c: (c["at"], c["id"]), reverse=True), key=lambda c: (c["tier"], -c["score"]))


async def palette_of(aid):
    if not aid:
        return []
    c = await db.hj3_palettes.find_one({"asset_id": aid}, {"_id": 0, "names": 1})
    if c:
        return c["names"]
    import hj2
    import media
    from PIL import Image
    try:
        data, _ = await media._serve(aid, "card")
        names = [p["name"] for p in await run_in_threadpool(lambda: hj2.palette(Image.open(io.BytesIO(data))))]
    except Exception:  # noqa: BLE001 — an unservable pattern image just ranks by fit
        names = []
    await db.hj3_palettes.update_one({"asset_id": aid}, {"$set": {"names": names}}, upsert=True)
    return names


async def pattern_of(fid, uid, sp, rows):
    """The room's hearted pattern, else its default pattern (VV) → (asset id, style)."""
    mine = [r for r in rows if r.get("room_id") == sp["id"] and r.get("kind") == "pattern"]
    if mine:
        return mine[-1].get("asset_id"), None
    d = next((x for x in sp.get("patterns") or [] if x.get("default")), None)
    return (d or {}).get("asset_id"), (d or {}).get("style")


def rank(items, pal, style):
    def goes(c):
        return len(set(c["colours"]) & set(pal)) * 2 + (2 if style and c.get("style") == style else 0)
    out = sorted(items, key=lambda c: (-goes(c), -c["score"], c["id"]))
    return out, [c["key"] for c in out if goes(c) >= 2][:12]


async def store_data(fid, uid, room=None):
    import card1
    import hrt1
    vv, lst = await hrt1.rooms_of(fid, uid)
    jewels = [card(i) for i in await approved()]
    live = {c["key"] for c in jewels}
    st = await card1.state(fid, uid)
    import cont1
    jewels = cont1.keep(jewels, {r["key"] for r in st["selections"] if r.get("kind") == "jewel"}, *await cont1.hidden())  # CONT1: CEO-hidden free jewels (hearted stay for that family)
    rows = [r for r in st["selections"] if r.get("kind") != "jewel" or r["key"] in live]
    rooms = [{"id": sp["id"], "name": sp["name"]} for sp in lst]
    cur = next((sp for sp in lst if sp["id"] == room), None) if room != "whole" else None
    if room != "whole" and not cur and lst:
        cur = lst[0]
    if cur:
        tag = room_tag(cur["name"])
        items = [c for c in jewels if tag and tag in c["rooms"]]
        aid, style = await pattern_of(fid, uid, cur, rows)
        items, goes = rank(items, await palette_of(aid), style)
    else:
        items, goes = best_first(jewels), []
    aisles = [{"key": k, "name": NAMES[k], "keys": [c["key"] for c in best_first(items) if c["category"] == k]} for k in ORDER]
    rid = cur["id"] if cur else None
    mine = [r["key"] for r in rows if r.get("kind") == "jewel" and r.get("room_id") == rid]
    hearts = {k: v for k, v in st["hearts"].items() if not k.startswith("jewel:") or k in live}
    return {"vv": vv, "rooms": rooms, "room": rid, "room_name": cur["name"] if cur else "Whole home", "items": items, "goes": goes,
            "aisles": [a for a in aisles if a["keys"]], "hero": items[0] if items else None, "mine": mine, "hearts": hearts}


@router.get("/{sid}/store", summary="HJ3: Home Jewels for one room of this meeting's flat (approved only, no prices): hero, aisles, 'Goes with your pattern', hearts")
async def store(sid: str, room: Optional[str] = None, user=Depends(front)):
    import card1
    s, fid, uid = await card1.ctx(sid)
    return await store_data(fid, uid, room)


async def jewel_rows(rows):
    """Selections of kind `jewel` whose item is still approved (others are hidden from families)."""
    live = {f"jewel:{i['id']}" for i in await approved()}
    return [r for r in rows if r.get("kind") == "jewel" and r["key"] in live]


# ---------- Room complete moment ----------
async def room_status(fid, uid):
    import hrt1
    import pre5
    if not await pre5.is_vv(uid):
        return None
    h = await hrt1.heart_data(fid, uid)
    return {sp["id"]: {"to_choose": sp["to_choose"], "n": sp["n"], "name": sp["name"]} for sp in h["rooms"]}


async def check_moment(sid, fid, uid, before):
    """A family action brought a room with ≥ 1 heart to 0 'to choose' → once per room per meeting, if the Owner setting is on."""
    if not before or not (await settings())["moment"]:
        return None
    after = await room_status(fid, uid) or {}
    s = await db.present_sessions.find_one({"id": sid}, {"_id": 0, "completed_rooms": 1})
    done = set((s or {}).get("completed_rooms") or [])
    for rid, a in after.items():
        b = before.get(rid)
        if b and b["to_choose"] > 0 and a["to_choose"] == 0 and a["n"] >= 1 and rid not in done:
            d = await store_data(fid, uid, rid)
            m = {"room_id": rid, "room": a["name"], "asset_id": (d["hero"] or {}).get("asset_id"), "at": now_iso(), "seconds": MOMENT_S}
            await db.present_sessions.update_one({"id": sid}, {"$addToSet": {"completed_rooms": rid}, "$set": {"moment": m}, "$inc": {"seq": 1}})
            return {"room_id": rid, "room": a["name"], "message": f"{a['name']} is complete — see Home Jewels for {a['name']}"}
    return None


async def tv_moment(link, s):
    from datetime import datetime, timezone
    m = s.get("moment")
    if not m or (datetime.now(timezone.utc) - datetime.fromisoformat(m["at"])).total_seconds() > m.get("seconds", MOMENT_S):
        return None
    if m.get("asset_id"):
        await db.tv_links.update_one({"token": link["token"]}, {"$addToSet": {"assets": m["asset_id"]}})
    return {"room": m["room"], "asset_id": m.get("asset_id"), "at": m["at"], "text": f"{m['room']} is complete"}


async def tv_jewels(link, s):
    import present2
    fo = s.get("focus") or {}
    uid = await present2.unit_of(s["id"])
    if not s.get("family_id") or not uid:
        return None
    d = await store_data(s["family_id"], uid, fo.get("jewel_room"))
    aisle = next((a for a in d["aisles"] if a["key"] == fo.get("jewel_aisle")), None)
    by = {c["key"]: c for c in d["items"]}
    keys = aisle["keys"] if aisle else d["goes"] or [c["key"] for c in d["items"]]
    pick = lambda x: {k: by[x][k] for k in ("key", "title", "asset_id", "category_name")}  # noqa: E731
    cards = [pick(x) for x in keys[:12 if fo.get("jewel_all") else 8]]
    # LIVE3 REQ-2745: the same rows as the tablet (read-only): the aisle in view, else the first rows; "all" = the tablet's Show all grid
    rows = [{"key": a["key"], "name": a["name"], "n": len(a["keys"]), "cards": [pick(x) for x in a["keys"][:9]]} for a in ([aisle] if aisle else d["aisles"][:2])]
    ids = sorted({c["asset_id"] for c in cards} | {c["asset_id"] for r in rows for c in r["cards"]} | ({d["hero"]["asset_id"]} if d["hero"] else set()))
    await db.tv_links.update_one({"token": link["token"]}, {"$addToSet": {"assets": {"$each": ids}}})
    return {"room": d["room_name"], "aisle": aisle["name"] if aisle else ("Goes with your pattern" if d["goes"] else None), "hero": d["hero"] and d["hero"]["asset_id"],
            "line": f"Little things that make {d['room_name']} yours" if d["room"] else "Little things that make your home yours", "cards": cards, "rows": rows, "all": bool(aisle and fo.get("jewel_all")), "n": aisle and len(aisle["keys"]), "mine": len(d["mine"])}
