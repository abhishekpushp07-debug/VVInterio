"""INSP1 — Inspiration boards: the approved board library as a sorted, filtered gallery of poster images (staff only, read-only, no prices, no AI).
Reads the same posters a meeting shows (pres2.posters_all: MB_VISIBLE + each board's credited render). Additive: /api/library/boards is untouched."""
import colorsys
import time
from typing import Literal, Optional

from fastapi import APIRouter, Depends, Query

import cat1
from core import AppError, current_user, db
from pres2 import LEVELS, posters_all

router = APIRouter(prefix="/api", tags=["INSP1 inspiration boards"])
FAMILIES = ["Neutrals", "Charcoal & black", "Earth & terracotta", "Gold & mustard", "Greens", "Blues & teals", "Plums & purples", "Pinks & reds"]
_loved = {}


def colour_family(hex_):
    r, g, b = (int(hex_.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4))
    h, li, s = colorsys.rgb_to_hls(r, g, b)
    if li < 0.18:
        return "Charcoal & black"
    if s < 0.18 or (li > 0.85 and s < 0.5):
        return "Neutrals"
    d = h * 360
    for top, name in ((15, "Pinks & reds"), (40, "Earth & terracotta"), (65, "Gold & mustard"), (165, "Greens"), (255, "Blues & teals"), (320, "Plums & purples"), (361, "Pinks & reds")):
        if d < top:
            return name


def board_family(colours):
    """The board's colour family: its Accent colour, else its most colourful one."""
    acc = next((c for c in colours if (c.get("role") or "").lower() == "accent"), None)
    if not acc and colours:
        acc = max(colours, key=lambda c: colorsys.rgb_to_hls(*(int(c["hex"].lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)))[2])
    return colour_family(acc["hex"]) if acc else "Neutrals"


async def loved_counts():
    """Families' hearts on posters (Present / WoA, op insp_heart kind poster), counted per board code."""
    if _loved.get("t") and time.time() - _loved["t"] < 60:
        return _loved["c"]
    c = {}
    async for p in db.projects.find({"sels": {"$exists": True}}, {"_id": 0, "sels": 1}):
        for s in (p.get("sels") or {}).values():
            for k, v in (s.get("insp_hearts") or {}).items():
                if k.startswith("poster:"):
                    code = v["id"].split("-v")[0] if "-v" in v["id"] else v["id"]
                    c[code] = c.get(code, 0) + 1
    _loved.update({"t": time.time(), "c": c})
    return c


async def gallery_rows():
    ps = [p for p in await posters_all() if p.get("collection") == "Board library"]
    proj = {"_id": 0, "code": 1, "style": 1, "hero_room": 1, "level": 1, "story": 1, "subtitle": 1, "mood_words": 1, "created_at": 1, "mb23_review": 1, "mb23_credits": 1}
    meta = {b["code"]: b async for b in db.boards.find({"code": {"$in": [p["code"] for p in ps]}}, proj)}
    pics = {c: [x["picture_id"] for x in b.get("mb23_credits") or [] if x.get("picture_id")] for c, b in meta.items()}
    cat_of = await cat1.categories_of({p for v in pics.values() for p in v})  # CAT1: a board's categories = its pictures' category tags
    loved = await loved_counts()
    out = []
    for p in ps:
        b = meta.get(p["code"]) or {}
        lv = b.get("level") or (p["levels"] or ["modern"])[0]
        out.append({"code": p["code"], "render_id": p["id"], "title": p["title"], "style": b.get("style") or p["name"], "room": b.get("hero_room") or p["rooms"][0],
                    "level": lv, "level_label": LEVELS.get(lv, lv), "colour_family": board_family(p["colours"]), "palette": p["colours"], "story": b.get("story"),
                    "subtitle": b.get("subtitle"), "mood_words": b.get("mood_words") or [], "credits": p.get("credits") or [], "asset_id": p["asset_id"],
                    "thumb_url": f"/api/media/{p['asset_id']}/card", "large_url": f"/api/media/{p['asset_id']}/large",
                    "loved": loved.get(p["code"], 0), "added_at": (b.get("mb23_review") or {}).get("at") or b.get("created_at") or "",
                    "categories": sorted({t for pid in pics.get(p["code"], []) for t in cat_of.get(pid, ())})})
    return out


async def hearted_codes(fid):
    p = await db.projects.find_one({"id": fid}, {"_id": 0, "sels": 1}) or {}
    return {(v["id"].split("-v")[0] if "-v" in v["id"] else v["id"]) for s in (p.get("sels") or {}).values() for k, v in (s.get("insp_hearts") or {}).items() if k.startswith("poster:")}


def keep(x, room, style, level, colour, q, rooms=None, category=None):
    return ((not category or category in x.get("categories", ()))
            and (not room or x["room"] == room) and (not rooms or x["room"] in rooms) and (not style or x["style"] == style) and (not level or x["level"] == level) and (not colour or x["colour_family"] == colour)
            and (not q or q in f"{x['title']} {x['style']} {x['room']} {x['level_label']} {' '.join(x['mood_words'])}".lower()))


def facet(rows, key):
    c = {}
    for x in rows:
        for v in (x[key] if isinstance(x[key], list) else [x[key]]):  # CAT1: a board can carry several categories
            c[v] = c.get(v, 0) + 1
    return dict(sorted(c.items()))


GALLERY = ("INSP1 Room boards gallery: approved library boards (credited poster, thumbnail + large URLs) with room / style / level / colour / search filters, "
           "counts per filter value (given the other filters), sort room_style · newest · loved, paged. Staff only; no prices.")


@router.get("/inspiration/boards", summary=GALLERY)
async def inspiration_boards(room: Optional[str] = None, style: Optional[str] = None, level: Optional[Literal["minimal", "modern", "royal"]] = None,
                             colour: Optional[str] = None, q: Optional[str] = None, sort: Literal["room_style", "newest", "loved"] = "room_style",
                             category: Optional[str] = Query(None, description="CAT1: a category tag id (live list); boards whose pictures carry it"),
                             rooms: Optional[str] = Query(None, description="Comma list of rooms (Present: the family's rooms)"),
                             family_id: Optional[str] = None, hearted_only: bool = False,
                             page: int = Query(0, ge=0), per: int = Query(24, ge=1, le=120), user=Depends(current_user)):
    rows = await gallery_rows()
    if family_id:  # the open WoA family: mark its hearted boards (and optionally show only those)
        hc = await hearted_codes(family_id)
        rows = [{**x, "hearted": x["code"] in hc} for x in rows if not hearted_only or x["code"] in hc]
    q = (q or "").strip().lower() or None
    f = {"room": room, "style": style, "level": level, "colour": colour, "q": q, "rooms": [r for r in (rooms or "").split(",") if r] or None, "category": category}
    hit = [x for x in rows if keep(x, **f)]
    keys = {"room_style": lambda x: (x["room"], x["style"], x["code"]), "newest": lambda x: (x["added_at"], x["code"]), "loved": lambda x: (-x["loved"], x["room"], x["style"], x["code"])}
    hit.sort(key=keys[sort], reverse=sort == "newest")
    counts = {"room": facet([x for x in rows if keep(x, **{**f, "room": None})], "room"), "style": facet([x for x in rows if keep(x, **{**f, "style": None})], "style"),
              "level": facet([x for x in rows if keep(x, **{**f, "level": None})], "level"), "colour": facet([x for x in rows if keep(x, **{**f, "colour": None})], "colour_family"),
              "category": facet([x for x in rows if keep(x, **{**f, "category": None})], "categories")}
    return {"total": len(hit), "all": len(rows), "page": page, "per": per, "sort": sort, "boards": hit[page * per:(page + 1) * per], "order": [x["code"] for x in hit],
            "counts": counts, "levels": LEVELS, "colour_families": FAMILIES,
            "live": {"room": await cat1.live("rooms", list(counts["room"])), "style": await cat1.live("styles", list(counts["style"])),
                     "category": await cat1.live_tags("categories")}}  # CAT1: Owner's order and names; every live category, new ones at once


@router.get("/inspiration/boards/{code}", summary="INSP1 one gallery board (full-screen viewer): poster URLs, style, room, level, palette, story, credits. 404 if not approved.")
async def inspiration_board(code: str, family_id: Optional[str] = None, user=Depends(current_user)):
    x = next((x for x in await gallery_rows() if x["code"] == code), None)
    if not x:
        raise AppError(404, "Board not found")
    return {**x, "hearted": code in await hearted_codes(family_id)} if family_id else x


PRES_ROOM = {"Living": "Living room", "Bedroom": "Master bedroom", "Kids": "Kids room", "Dining": "Dining", "Kitchen": "Kitchen", "Study": "Study", "Bath": "Bath",
             "Balcony": "Balcony", "Pooja": "Pooja", "Foyer": "Foyer"}


@router.get("/inspiration/present/{fid}", summary="INSP1 Present: the gallery's starting filter for this family — its rooms (board room names) and its chosen design's level / style")
async def present_preset(fid: str, unit_id: Optional[str] = None, user=Depends(current_user)):
    import selection as SEL
    from pres2 import area_room
    try:
        c = await SEL.context(fid, unit_id)
    except AppError:  # guest meeting or no flat yet: start from everything
        return {"rooms": [], "level": None, "style": None, "design": None}
    rooms = list(dict.fromkeys(PRES_ROOM[r] for r in (area_room(x.get("area_type")) for x in c["flat"]["rooms"] if x.get("scope") != "out") if r in PRES_ROOM))
    ch = c["sel"].get("chosen") or {}
    st = ch.get("style_id") and await db.indesign_styles.find_one({"id": ch["style_id"]}, {"_id": 0, "name": 1, "code": 1, "theme": 1})
    style = None
    if st and st.get("code"):
        names = [b["style"] async for b in db.boards.find({"linked_designs": st["code"], "mb23_status": "approved"}, {"_id": 0, "style": 1}) if b.get("style")]
        style = max(set(names), key=names.count) if names else None
    return {"rooms": rooms, "level": (st or {}).get("theme") or ch.get("theme"), "style": style, "design": st and st["name"]}


async def tv_board(code):
    """REQ-1285: the board the tablet opened, for the TV — poster, title, room, level, palette; no prices, credits editing or staff controls."""
    x = next((x for x in await gallery_rows() if x["code"] == code), None)
    return x and {k: x[k] for k in ("code", "title", "style", "room", "level_label", "palette", "asset_id", "story")}
