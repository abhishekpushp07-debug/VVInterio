"""VB1 — Vibe Board. Pocket 2: the LIB1 taxonomy hook (category → room kinds, space name → room kinds). Pocket 3: one source-merged,
deduplicated list of vibe boards (curated + Inspirational + colour palettes) with section / style. Read only; the boards are never altered."""
import re
import time

from fastapi import APIRouter, Depends

import taxonomy as tx
from core import db
from families import front

router = APIRouter(prefix="/api/vb1", tags=["VB1 Vibe Board"])

# space name → taxonomy room kinds (the kinds tx.rooms() uses). Order matters: the first rule that matches wins.
SPACE_RULES = [
    (r"washroom|toilet|bath|powder", ["Bathroom"]),
    (r"walk.?in|wardrobe", ["Master bedroom", "Bedroom"]),
    (r"servant|maid", ["Bedroom"]),
    (r"master", ["Master bedroom", "Bedroom"]),
    (r"\bkid|child|nursery", ["Kids room", "Bedroom"]),
    (r"bed ?room|guest|parent", ["Bedroom"]),
    (r"living|drawing|family|lounge|great", ["Living"]),
    (r"dining", ["Dining"]),
    (r"kitchen|pantry|utility", ["Kitchen"]),
    (r"balcon|terrace|deck|patio|sit.?out", ["Balcony"]),
    (r"foyer|entrance|entry|lobby|passage", ["Foyer"]),
    (r"study|office|work|library", ["Study"]),
    (r"puja|pooja|mandir|prayer", ["Puja"]),
]


def space_kinds(name):
    """'Bedroom 2' → ['Bedroom'];  'Living & Dining' → ['Living', 'Dining'] (every part counts);  unknown → []."""
    n = (name or "").lower()
    out = []
    for part in re.split(r"\s*(?:&|\+|/|\band\b|,)\s*", n) or [n]:
        for rx, kinds in SPACE_RULES:
            if re.search(rx, part):
                out += [k for k in kinds if k not in out]
                break
    return out


def fits(category, space_name):
    """Room fit: does this taxonomy category belong in that space? (bed → every bedroom; sofa → living; vanity → washrooms)."""
    return bool(set(tx.rooms(category)) & set(space_kinds(space_name))) if category in tx.T else False


def room_fit_table():
    return {k: tx.rooms(k) for k in tx.T}


# ---------- pocket 3: source merge ----------
PALETTE_SECTION = "Colour palettes"
_cache = {"at": 0, "v": None}


def _hidden(b):
    return str(b.get("hidden")).lower() in ("true", "1", "yes")


def _source(b):
    if b.get("collection") == "Board library":
        return "inspirational"
    if b.get("collection") == "Editorial" or b.get("type") == "design" or not b.get("collection"):
        return "curated"
    return "palette"


def _colours(b):
    roles = b.get("roles") or []
    return [r.get("hex") for r in roles if isinstance(r, dict) and r.get("hex")]


async def merged(force=False):
    """[{code, source, section, style, level, title, colours, boards:[{code, room, picture}], dupes:[codes]}] — Inspirational = whatever this environment shows
    (never a fixed 41); curated + palettes when approved / visible; deduplicated by (title, colours): the first source wins, others become dupes."""
    if _cache["v"] is not None and not force and time.time() - _cache["at"] < 120:
        return _cache["v"]
    import insp1
    rows = []
    for g in await insp1.gallery_rows():
        rows.append({"code": g["code"], "source": "inspirational", "section": g.get("level_label") or g["level"], "style": g.get("style"), "level": g["level"],
                     "title": g.get("title"), "room": g.get("room"), "colours": [c.get("hex") if isinstance(c, dict) else c for c in g.get("palette") or []], "picture": g.get("render_id")})
    seen_codes = {r["code"] for r in rows}
    async for b in db.boards.find({"code": {"$nin": list(seen_codes)}}, {"_id": 0}):
        src = _source(b)
        if src == "inspirational" or _hidden(b) or str(b.get("status") or "").lower() not in ("approved", "concept"):
            continue
        if src == "curated" and str(b.get("status") or "").lower() != "approved":
            continue
        rows.append({"code": b["code"], "source": src, "section": PALETTE_SECTION if src == "palette" else (b.get("collection") or "Designs"),
                     "style": b.get("name"), "level": str(b.get("level") or (b.get("approved_levels") or ["modern"])[0]).lower(), "title": b.get("name"),
                     "room": b.get("hero_room"), "colours": _colours(b), "picture": None, "colours_only": src == "palette"})
    # one vibe = same title + same colours; its boards are its room boards (a room board beats Whole home). A second board for the SAME room with the SAME item list in
    # the same vibe — or an exact repeat across sources — is a duplicate and collapses into the first (kept in `dupes`, never deleted).
    sig = {}
    async for b in db.boards.find({"code": {"$in": [r["code"] for r in rows]}}, {"_id": 0, "code": 1, "furniture": 1, "lighting": 1, "decor": 1}):
        names = sorted(str(i.get("name") if isinstance(i, dict) else i).strip().lower() for f in ("furniture", "lighting", "decor") for i in b.get(f) or [])
        sig[b["code"]] = "|".join(names)
    out, by = [], {}
    for r in rows:
        k = ((r["title"] or "").strip().lower(), tuple(str(c).lower() for c in r["colours"] if c))
        v = by.get(k) if k[0] else None
        if v is None:
            v = by[k] = {**{f: r[f] for f in ("code", "source", "section", "style", "level", "title", "colours")}, "colours_only": r.get("colours_only", False),
                         "boards": [], "dupes": []}
            out.append(v)
        room = (r.get("room") or "Whole home").strip()
        if any(x["room"].lower() == room.lower() and sig.get(x["code"]) == sig.get(r["code"]) for x in v["boards"]) or (r["source"] != v["source"] and v["boards"]):
            v["dupes"].append(r["code"])
        else:
            v["boards"].append({"code": r["code"], "room": room, "picture": r.get("picture")})
    _cache.update(at=time.time(), v=out)
    return out


@router.get("/room-fit", summary="VB1: the LIB1 room-fit table (category → room kinds) and a space-name matcher check")
async def get_room_fit(space: str = "", category: str = "", user=Depends(front)):
    return {"table": room_fit_table(), **({"space": space, "kinds": space_kinds(space)} if space else {}),
            **({"fits": fits(category, space)} if space and category else {})}


@router.get("/boards", summary="VB1: every vibe board this environment has — curated + Inspirational + colour palettes, deduplicated, by section")
async def get_boards(user=Depends(front)):
    rows = await merged()
    secs = {}
    for r in rows:
        secs.setdefault(r["section"], []).append(r)
    return {"count": len(rows), "room_boards": sum(len(r["boards"]) for r in rows), "by_source": {s: sum(r["source"] == s for r in rows) for s in ("curated", "inspirational", "palette")},
            "dupes_collapsed": sum(len(r["dupes"]) for r in rows), "sections": [{"name": k, "count": len(v), "boards": v} for k, v in secs.items()]}
