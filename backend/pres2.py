"""PRES2 — Mood posters in InDesign, World of Aesthetics = room scenes only, Mood boards = colours per room. Free: no AI call anywhere."""
import json
import re
import time
from typing import Optional

from fastapi import APIRouter, Depends

import selection as SEL
from core import MB_VISIBLE, AppError, db, now_iso
from families import front
from moods import ROOMS_FOR, board_out

router = APIRouter(prefix="/api", tags=["PRES2 posters + colours"])
LEVELS = {"minimal": "Minimal", "modern": "Modern", "royal": "Luxe"}
ROOMS = ["Living", "Dining", "Kitchen", "Bedroom", "Kids", "Study", "Bath", "Balcony", "Pooja", "Foyer"]
PIC_ROOM = {"living": "Living", "tv_wall": "Living", "drawing": "Living", "dining": "Dining", "bedroom": "Bedroom", "master_bedroom": "Bedroom", "wardrobe_wall": "Bedroom",
            "kids": "Kids", "study": "Study", "bath": "Bath", "bathroom": "Bath", "balcony": "Balcony", "pooja": "Pooja", "foyer": "Foyer", "kitchen": "Kitchen"}
REF_ROOM = {"Living": "Living", "Kitchen": "Kitchen", "Bedrooms": "Bedroom", "Bath": "Bath", "Kids": "Kids", "Study": "Study", "Ceilings": "Living", "Balcony": "Balcony",
            "Dining": "Dining", "Puja": "Pooja", "Foyer": "Foyer"}  # product areas (Sofa sets, Lighting, Wardrobes) and office scenes are left out: cut-outs, not homes
SCENE = re.compile(r"room|living|bedroom|kitchen|wall|corner|space|nook|suite|bath|balcony|dining|foyer|study|view|home|apartment|interior|lounge|window|loft|terrace|niche|alcove|area|shower|vanity|bed\b", re.I)  # a starter ref must describe a room, not one object
LABEL = "Colours for your home — your design sets the pieces, these boards set the colours"
INSPIRATION = "Inspiration — sized for your rooms by our designer"
_cache = {}


def room_of(x):
    x = (x or "").lower()
    return "Kitchen" if x.startswith("kitchen") else PIC_ROOM.get(x)


def area_room(area_type):
    a = (area_type or "").lower()
    return next((v for k, v in (("kitchen", "Kitchen"), ("dining", "Dining"), ("living", "Living"), ("kid", "Kids"), ("study", "Study"), ("bed", "Bedroom"), ("toilet", "Bath"),
                                 ("bath", "Bath"), ("balcony", "Balcony"), ("pooja", "Pooja"), ("puja", "Pooja"), ("foyer", "Foyer")) if k in a), None)


async def posters_all():
    """Finished Poster Studio boards: the newest render of every board, with its colours (named), level(s), rooms and the design it belongs to."""
    if _cache.get("p") and time.time() - _cache["p"][0] < 60:
        return _cache["p"][1]
    renders = [r async for r in db.poster_renders.aggregate([{"$match": {"asset_id": {"$ne": None}, "outdated": {"$ne": True}}}, {"$sort": {"version": -1}},
                                                             {"$group": {"_id": "$board_code", "r": {"$first": "$$ROOT"}}}, {"$replaceRoot": {"newRoot": "$r"}}])]
    boards = {b["code"]: b async for b in db.boards.find({"code": {"$in": [r["board_code"] for r in renders]}, **MB_VISIBLE}, {"_id": 0})}  # MB23R: only approved library boards reach a meeting
    styles, by_name = {}, {}
    async for s in db.indesign_styles.find({}, {"_id": 0, "id": 1, "anchor": 1, "theme": 1, "name": 1}):
        d = {"style_id": s["id"], "theme": s["theme"], "name": s["name"]}
        if s.get("anchor"):
            styles.setdefault(s["anchor"], []).append(d)
        by_name.setdefault((s["name"].lower(), s["theme"]), []).append(d)  # MIN-06 'Chalk Linen' is the poster of InDesign style minimal-6 'Chalk Linen' 
    out = []
    for r in sorted(renders, key=lambda r: r["board_code"]):
        b = boards.get(r["board_code"])
        if not b or (b.get("mb23") and r["id"] != b.get("mb23_credit_render")):  # 'hidden' only hides a board from the old gallery (REQ-818); a library board shows only the poster that was reviewed and credited (MB23R)
            continue
        bo = board_out({**b, "collection": b.get("collection") or ""})
        lv = [b["level"]] if b.get("type") == "editorial" and b.get("level") in LEVELS else [x for x in (b.get("approved_levels") or []) if x in LEVELS] or list(LEVELS)
        raw = [b.get("hero_room")] + list(b.get("secondary_rooms") or []) if b.get("type") == "editorial" else ROOMS_FOR.get(b.get("collection"), [])
        rooms = list(dict.fromkeys(x for x in (room_of(y) or area_room(y) for y in raw) if x)) or ["Living", "Bedroom", "Dining", "Kitchen"]  # a whole-home design poster suits every main room
        out.append({"code": b["code"], "id": r["id"], "name": b["name"], "title": r.get("title") or b["name"], "asset_id": r["asset_id"], "levels": lv, "rooms": rooms,
                    "colours": [{"name": (own or {}).get("name") or c["name"], "hex": c["hex"], "role": c.get("role")} for c, own in zip(bo["roles"], (b.get("roles") or []) + [None] * 9)],
                    "collection": b.get("collection"), "home": not raw, "credits": b.get("mb23_credits") or None,
                    "designs": styles.get(b["code"]) or [d for lv_ in lv for d in by_name.get((b["name"].lower(), lv_), [])]})
    _cache["p"] = (time.time(), out)
    return out


PIC = {"_id": 0, "id": 1, "source": 1, "display": 1, "asset_id": 1, "alt": 1, "credit": 1, "licence": 1, "tone": 1, "provider": 1, "landing_url": 1, "room_class": 1, "level_fit": 1}


async def scenes(theme=None, room=None):
    """World of Aesthetics (REQ-820): room scenes only — Poster Studio boards, approved room pictures, free starter library room scenes. No product cut-outs."""
    posters = [{"kind": "poster", "id": p["code"], "title": p["title"], "asset_id": p["asset_id"], "source": "Poster Studio", "room": p["rooms"][0], "rooms": p["rooms"], "levels": p["levels"]}
               for p in await posters_all()]
    pics = []
    async for p in db.pictures.find({"status": "Approved", "angle": {"$ne": "detail"}}, PIC).sort("id", 1):  # close-up detail shots are not room scenes
        r = room_of(p.get("room_class"))
        if r:
            pics.append({"kind": "picture", "id": p["id"], "title": p.get("alt") or f"{r} idea", "picture": {k: v for k, v in p.items() if k not in ("room_class", "level_fit")},
                         "source": "Approved pictures", "room": r, "rooms": [r], "levels": p.get("level_fit") or []})
    refs = [{"kind": "starter", "id": x["code"], "title": x.get("name"), "asset_id": x["asset_id"], "source": "Free starter library", "room": REF_ROOM[x["area"]], "rooms": [REF_ROOM[x["area"]]], "levels": list(LEVELS)}
            async for x in db.free_refs.find({"kind": "room", "asset_id": {"$ne": None}}, {"_id": 0, "code": 1, "name": 1, "asset_id": 1, "area": 1}).sort("code", 1)
            if x.get("area") in REF_ROOM and not re.search(r"backdrop|isolated|cut-?out|white background", x.get("name") or "", re.I) and SCENE.search(x.get("name") or "")]
    keep = lambda c: (not theme or theme in c["levels"]) and (not room or room in c["rooms"])  # noqa: E731
    feeds = [[c for c in f if keep(c)] for f in (posters, pics, refs)]
    mixed = []
    for i in range(max([len(x) for x in feeds] + [0])):
        mixed += [x[i] for x in feeds if i < len(x)]
    return mixed, {"Poster Studio": len(feeds[0]), "Approved pictures": len(feeds[1]), "Free starter library": len(feeds[2])}


async def inspiration(theme, page=0, per=24, room=None, level=None):
    """level None → the meeting's level; level "all" → every level."""
    level = theme if level is None else (None if level in ("", "all") else level)
    mixed, counts = await scenes(level, room)
    return {"label": INSPIRATION, "total": len(mixed), "page": page, "cards": mixed[page * per:(page + 1) * per], "counts": counts, "rooms": ROOMS, "room": room, "level": level or "all"}


@router.get("/families/{fid}/posters", summary="InDesign 'Mood posters': every finished Poster Studio board by level and room, with the design it belongs to")
async def family_posters(fid: str, unit_id: Optional[str] = None, user=Depends(front)):
    from families import get_family
    await get_family(fid)
    ps = await posters_all()
    try:
        c = await SEL.context(fid, unit_id)
        hearts, ver = sorted((c["sel"].get("insp_hearts") or {}).keys()), c["sel"]["version"]
    except AppError:  # guest meeting without a flat: posters still show, hearts need the flat
        hearts, ver = [], None
    return {"posters": ps, "total": len(ps), "levels": LEVELS, "rooms": [r for r in ROOMS if any(r in p["rooms"] for p in ps)], "hearts": hearts, "version": ver}


# ---------- hearts on posters / inspiration (REQ-822) ----------
async def op_insp_heart(b, c, sel, user):
    try:
        v = json.loads(b.value or "{}")
    except ValueError:
        raise AppError(400, "Bad heart")
    if v.get("kind") not in ("poster", "picture", "starter", "specific") or not v.get("id"):  # INSP2: + specific (SPEC1 item)
        raise AppError(400, "Heart a poster or an inspiration picture")
    h = sel.setdefault("insp_hearts", {})
    key = f"{v['kind']}:{v['id']}"
    if b.note == "off":
        h.pop(key, None)
        return f"Un-hearted {v.get('title') or 'inspiration'}"
    h[key] = {"kind": v["kind"], "id": v["id"], "title": (v.get("title") or "")[:120], "asset_id": v.get("asset_id"), "picture_id": v.get("picture_id"), "img": v.get("img") if str(v.get("img") or "").startswith("https://") else None, "at": now_iso(), "by": user["name"]}
    return f"Loved {v.get('title') or 'inspiration'}"


# ---------- colours per room (REQ-823..830) ----------
def chosen_level(sel):
    return (sel.get("chosen") or {}).get("theme")


async def colours_view(c, theme=None, public=False):
    sel = c["sel"]
    lvl = chosen_level(sel) or theme
    ps = await posters_all()
    pal = sel.get("palettes") or {}
    rows = []
    for rid, r in c["rooms"].items():
        if r["scope"] != "in":
            continue
        kind = area_room(r.get("area_type")) or area_room(r["name"])
        suit = [p for p in ps if not lvl or lvl in p["levels"]]
        suit.sort(key=lambda p: (kind not in p["rooms"], p["rooms"].index(kind) if kind in p["rooms"] else 9, p["code"]))
        row = {"room_id": rid, "room": r["name"], "palette": pal.get(rid)}
        if not public:
            row["boards"] = [{k: p[k] for k in ("code", "name", "title", "asset_id", "colours", "levels")} for p in suit[:12]]
        rows.append(row)
    out = {"label": LABEL, "level": lvl, "chosen": bool(sel.get("chosen")), "rooms": rows}
    if not public and not sel.get("chosen"):
        out["hint"] = "Choose a design to match colours to it"
    return out


@router.get("/families/{fid}/colours", summary="Mood boards chapter: per room in scope a row of Poster Studio boards for the chosen level, and the room's palette")
async def family_colours(fid: str, unit_id: Optional[str] = None, theme: Optional[str] = None, user=Depends(front)):
    c = await SEL.context(fid, unit_id, model_type=True)  # IND2: VV flats via the model's InDesign type
    return {**await colours_view(c, theme), "version": c["sel"]["version"], "unit_id": c["u"]["id"]}


async def op_palette_pick(b, c, sel, user):
    """One tap: the board's 4–6 named colours become this room's palette (and the room's mood board)."""
    from moods import get_board, in_scope
    in_scope(c, b.room_id)
    p = next((x for x in await posters_all() if x["code"] == b.value), None)
    if not p:
        raise AppError(404, "Board not found")
    await get_board(b.value)
    sel["boards"][b.room_id] = {"code": b.value, "at": now_iso(), "by": user["name"]}  # the room's board follows its colours (no board-undo entry: palettes and boards stay in step)
    sel.setdefault("palettes", {})[b.room_id] = {"board": p["code"], "board_name": p["name"], "colours": p["colours"][:6], "at": now_iso(), "by": user["name"]}
    return f"Colours for {c['rooms'][b.room_id]['name']}: {p['name']}"


async def op_palette_edit(b, c, sel, user):
    """Fine-tune: remove a colour, or add one from the board (1–6 colours)."""
    from moods import in_scope
    in_scope(c, b.room_id)
    cur = (sel.get("palettes") or {}).get(b.room_id)
    if not cur:
        raise AppError(400, "Pick a board for this room first")
    hexv = (b.value or "").upper()
    cols = cur["colours"]
    if b.note == "remove":
        if all(x["hex"].upper() != hexv for x in cols):
            raise AppError(400, "That colour is not in this room's palette")
        if len(cols) <= 1:
            raise AppError(400, "Keep at least one colour")
        cur["colours"] = [x for x in cols if x["hex"].upper() != hexv]
    elif b.note == "add":
        p = next((x for x in await posters_all() if x["code"] == (b.target_id or cur["board"])), None)
        col = p and next((x for x in p["colours"] if x["hex"].upper() == hexv), None)
        if not col:
            raise AppError(400, "Add a colour from the board")
        if len(cols) >= 6:
            raise AppError(400, "Up to 6 colours per room")
        if all(x["hex"].upper() != hexv for x in cols):
            order = [x["hex"].upper() for x in p["colours"]]
            cur["colours"] = sorted(cols + [col], key=lambda x: order.index(x["hex"].upper()) if x["hex"].upper() in order else 99)  # keep the board's order
    else:
        raise AppError(400, "Remove or add a colour")
    cur.update(at=now_iso(), by=user["name"])
    return f"Colours for {c['rooms'][b.room_id]['name']} fine-tuned"


SEL.EXTRA_OPS.update({"palette_pick": op_palette_pick, "palette_edit": op_palette_edit, "insp_heart": op_insp_heart})


async def tv_colours(c, focus):
    v = await colours_view(c, focus.get("theme"), public=True)
    b = focus.get("board") and next((p for p in await posters_all() if p["code"] == focus["board"]), None)
    return {**v, "board": b and {k: b[k] for k in ("code", "name", "asset_id", "colours")}, "focus_room": focus.get("room_id")}
