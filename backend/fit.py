"""FIT1 — "Fits my rooms": fitted options for every flat type with room sizes (REQ-801..807), stricter picture matching (REQ-799/800),
design ranking "Made for your flat" (REQ-804) and the meeting / TV views (REQ-808..815). Free: no paid AI call anywhere in this module."""
import asyncio
import logging
import re
import time
from typing import List, Optional

from fastapi import APIRouter, Depends, File, UploadFile
from fastapi.responses import Response

import eng0_fit as F
from core import AppError, db, now_iso
from families import front as front_dep
from routes_studio import editor, roles_only

router = APIRouter(prefix="/api", tags=["FIT1 fits my rooms"])
pub = APIRouter(prefix="/api/fit", tags=["FIT1 fits my rooms"])
log = logging.getLogger("fit")
PLAN_V = "fm2b-1"  # bump when the option planner changes (groups rebuild lazily, first ten options stay as built)
_bg = set()
LIKE = 4  # inches: rooms within ±4″ on each side (length / width may swap) share options and pictures
STD_NOTE = "Door and window positions assumed (standard): the flat type has none. "
OWNER_CODE = "OWNER-3BHK"
BAND = "SML"
ROOM_NAME = {"living": "Living room", "bedroom": "Bedroom", "master_bedroom": "Master bedroom", "dining": "Dining", "kitchen_l": "Kitchen", "kitchen_u": "Kitchen", "kitchen_island": "Kitchen",
             "kitchen_straight": "Kitchen", "kitchen_parallel": "Kitchen", "tv_wall": "TV wall", "ceiling": "Ceiling", "foyer": "Foyer", "study": "Study", "kids": "Kids room",
             "wardrobe_wall": "Wardrobe", "balcony": "Balcony", "bath": "Bathroom", "utility": "Utility", "pooja": "Pooja room"}
MAX_DROP = 40 * 1024 * 1024
INSPIRATION = "Inspiration — sized for your rooms by our designer"
VV_LABEL = "VV visualisation"
_tasks, _locks, _cells = set(), {}, {}


def ft(x):
    return F.ft(x)


# ---------- rooms like yours ----------
def std_room(cid, kind, L, W, dining_room):
    a, b = max(L, W) - LIKE / 12, min(L, W) - LIKE / 12  # built 4″ smaller each way: every room in the group fits
    ops = {"bedroom": [{"wall": "S", "at": 0.5, "width": 3.0, "kind": "door", "swing": "in", "name": "door"},
                       {"wall": "N", "at": round((a - min(5.0, a * 0.4)) / 2, 2), "width": round(min(5.0, a * 0.4), 2), "kind": "window", "name": "window"}],
           "living": [{"wall": "W", "at": 0.5, "width": 3.5, "kind": "door", "swing": "in", "name": "main entrance"},
                      {"wall": "E", "at": 0.5, "width": 3.0, "kind": "opening", "name": "passage"},
                      {"wall": "N", "at": round((a - min(6.0, a * 0.4)) / 2, 2), "width": round(min(6.0, a * 0.4), 2), "kind": "window", "name": "window"}],
           "dining": [{"wall": "W", "at": round(max(b / 2 - 2, 0.5), 2), "width": 4.0, "kind": "opening", "name": "opening to living"},
                      {"wall": "N", "at": round((a - min(4.0, a * 0.35)) / 2, 2), "width": round(min(4.0, a * 0.35), 2), "kind": "window", "name": "window"}],
           "kitchen": [{"wall": "S", "at": 0.5, "width": 3.0, "kind": "opening", "name": "door"},
                       {"wall": "N", "at": round((a - 3.0) / 2, 2), "width": 3.0, "kind": "window", "name": "window"}]}.get(kind, [{"wall": "S", "at": 0.5, "width": 2.5, "kind": "door", "swing": "in", "name": "door"}])
    return {"id": cid, "name": {"bedroom": "Bedroom", "living": "Living", "dining": "Dining", "kitchen": "Kitchen"}[kind], "area_type": kind, "L": round(a, 3), "W": round(b, 3),
            "voids": [], "openings": ops, "dining_room": dining_room, "assumed": True, "source_note": STD_NOTE,
            "unclear": f"Drawn {ft(LIKE / 12)} smaller each way so every room within ±4″ of {ft(max(L, W))} × {ft(min(L, W))} fits."}


def inches(L, W):
    return round(max(L, W) * 12), round(min(L, W) * 12)


def like(a, b, a2, b2):
    return abs(a - a2) <= LIKE and abs(b - b2) <= LIKE


async def owner_rooms(lay):
    site = await db.sites.find_one({"id": lay.get("site_id")}, {"_id": 0, "name": 1}) or {}
    if lay.get("code") != OWNER_CODE or not (lay.get("owner_plan") or site.get("name", "").startswith("VV Proof — Owner plan")):  # production: library copy from prod_pack
        return None
    from eng0_owner_plan import ROOMS
    return {r["name"]: r for r in ROOMS}


async def group_for(kind, L, W, dining_room, plan=None):
    """The 'rooms like yours' group of a room: the nearest existing group within ±4″, else a new one. Plan rooms (real doors) keep their own group."""
    if plan:
        gid = f"plan-{plan['id']}"
        rd = {**plan, "voids": [tuple(v) for v in plan["voids"]]}
        await db.fit_rooms.update_one({"id": gid}, {"$setOnInsert": {"id": gid, "kind": kind, "sig": f"plan:{plan['id']}", "a_in": inches(L, W)[0], "b_in": inches(L, W)[1],
                                                                     "room_def": {**rd, "voids": [list(v) for v in rd["voids"]]}, "created_at": now_iso()}}, upsert=True)
        return gid
    sig = f"std:{kind}" + (":dining-room" if kind == "living" and dining_room else "")
    a, b = inches(L, W)
    near = [g async for g in db.fit_rooms.find({"sig": sig, "a_in": {"$gte": a - LIKE, "$lte": a + LIKE}, "b_in": {"$gte": b - LIKE, "$lte": b + LIKE}}, {"_id": 0, "id": 1, "a_in": 1, "b_in": 1})]
    if near:
        return min(near, key=lambda g: (max(abs(g["a_in"] - a), abs(g["b_in"] - b)), abs(g["a_in"] - a) + abs(g["b_in"] - b), g["id"]))["id"]  # the closest room like yours
    gid = f"fr-{kind}{'-d' if sig.endswith('dining-room') else ''}-{a}x{b}"
    await db.fit_rooms.update_one({"id": gid}, {"$setOnInsert": {"id": gid, "kind": kind, "sig": sig, "a_in": a, "b_in": b, "room_def": std_room(gid, kind, a / 12, b / 12, dining_room),
                                                                 "created_at": now_iso()}}, upsert=True)
    return gid


def _plan(rd):
    rd = {**rd, "voids": [tuple(v) for v in rd.get("voids", [])]}
    return F.plan([rd])


def slim(cells):
    return [{k: c[k] for k in ("room_id", "category", "kind", "L", "W")} | {"options": c["options"]} for c in cells]


async def build_group(gid, force=False):
    lock = _locks.setdefault(gid, asyncio.Lock())
    async with lock:
        g = await db.fit_rooms.find_one({"id": gid}, {"_id": 0})
        if not g or "room_def" not in g:  # REL3: a group removed / half-written mid-build (a test fixture going) is skipped, never a boot traceback
            return g
        if g.get("cells") is not None and not force and g.get("plan_v") == PLAN_V:
            return g
        t0 = time.perf_counter()
        cells = await asyncio.to_thread(_plan, g["room_def"])
        sec = round(time.perf_counter() - t0, 2)
        await db.fit_rooms.update_one({"id": gid}, {"$set": {"cells": slim(cells), "built_at": now_iso(), "seconds": sec, "plan_v": PLAN_V,
                                                             "breaks": sum(len(o["walkway_violations"]) for c in cells for o in c["options"])}})
        _cells.pop(gid, None)
        return await db.fit_rooms.find_one({"id": gid}, {"_id": 0})


async def group_cells(gid):
    """Cells of a group with the room definition attached (sketches / prompts need it); cached per build."""
    g = await db.fit_rooms.find_one({"id": gid}, {"_id": 0, "built_at": 1})
    k = (gid, (g or {}).get("built_at"))
    if k not in _cells:
        g = await db.fit_rooms.find_one({"id": gid}, {"_id": 0})
        if not g or g.get("cells") is None:
            g = await build_group(gid)
        elif g.get("plan_v") != PLAN_V:  # FM2b minimums: serve the stored options now, rebuild in the background (never block a meeting)
            t = asyncio.create_task(build_group(gid))
            _bg.add(t)
            t.add_done_callback(_bg.discard)
        if not g or "room_def" not in g or g.get("cells") is None:  # REL3: the group is gone (removed mid-build) — no cells, no traceback
            return []
        rd = {**g["room_def"], "voids": [tuple(v) for v in g["room_def"].get("voids", [])]}
        _cells[k] = [{**c, "room": rd["name"], "area_type": rd["area_type"], "room_def": rd} for c in g["cells"]]
    return _cells[k]


# ---------- flat types ----------
def kind_of(area_type):
    return F.room_kind(area_type)


async def layout_rooms(lay, lr):
    plan = await owner_rooms(lay)
    rooms = [r for r in (lr or {}).get("rooms", []) if (r.get("size") or {}).get("L") and (r.get("size") or {}).get("W") and kind_of(r.get("area_type"))]
    dining_room = any(kind_of(r.get("area_type")) == "dining" for r in rooms)
    out = []
    for r in sorted(rooms, key=lambda x: x.get("tour_order", 99)):
        L, W, k = float(r["size"]["L"]), float(r["size"]["W"]), kind_of(r["area_type"])
        p = (plan or {}).get(r["name"])
        gid = await group_for(k, L, W, dining_room, p)
        out.append({"room_id": r["id"], "name": r.get("display_name") or r["name"], "area_type": r["area_type"], "kind": k, "L": L, "W": W, "group_id": gid, "assumed": not p})
    return out


def rooms_sig(lr):
    return "|".join(f"{r.get('id')}:{r.get('area_type')}:{(r.get('size') or {}).get('L')}x{(r.get('size') or {}).get('W')}" for r in (lr or {}).get("rooms", []))


async def current_sig(layout_id):
    lay = await db.layouts.find_one({"id": layout_id}, {"_id": 0, "current_rev": 1})
    lr = lay and await db.layout_revs.find_one({"layout_id": layout_id, "rev": lay.get("current_rev")}, {"_id": 0, "rooms": 1})
    return lay and lay.get("current_rev"), rooms_sig(lr)


RANK_V = 3  # SIM2: misses name the replacement + misses_at per room/slot


async def stale(layout_id, d=None):
    d = d if d is not None else await db.fit_layouts.find_one({"layout_id": layout_id}, {"_id": 0, "rev": 1, "sig": 1, "ranking": 1, "rank_v": 1})
    rev, sig = await current_sig(layout_id)
    if not d or d.get("rev") != rev or d.get("sig") != sig:
        return True
    # built before (all) its designs were committed: "Made for your flat" would be empty / partial — rebuild when the set changes
    if "ranking" not in d:
        return False
    if d.get("rank_v") != RANK_V:
        return True
    ranked = sum(len(v) for v in (d["ranking"] or {}).values())
    return ranked != await db.packages.count_documents({"layout_id": layout_id, "active_rev": {"$ne": None}})


async def build_layout(layout_id, force=False):
    t0 = time.perf_counter()
    lay = await db.layouts.find_one({"id": layout_id}, {"_id": 0})
    if not lay:
        return None
    lr = await db.layout_revs.find_one({"layout_id": layout_id, "rev": lay.get("current_rev")}, {"_id": 0})
    rooms = await layout_rooms(lay, lr)
    for gid in dict.fromkeys(r["group_id"] for r in rooms):
        await build_group(gid, force)
    rank = await rank_designs(lay, lr, rooms)
    doc = {"layout_id": layout_id, "rev": lay.get("current_rev"), "sig": rooms_sig(lr), "rooms": rooms, "ranking": rank, "rank_v": RANK_V, "built_at": now_iso(), "seconds": round(time.perf_counter() - t0, 2),
           "has_sizes": bool(rooms)}
    await db.fit_layouts.replace_one({"layout_id": layout_id}, doc, upsert=True)
    await prune()
    import fm2b
    await fm2b.on_layout_built(layout_id)
    return doc


async def prune():
    """Mark 'rooms like yours' groups no flat type uses any more (older than 10 minutes, so a build in progress keeps its new group).
    Add-only: nothing is deleted at boot — unused groups are only flagged (and un-flagged when a flat type uses them again)."""
    used = list(set(await db.fit_layouts.distinct("rooms.group_id")))
    old = time.strftime("%Y-%m-%dT%H:%M", time.gmtime(time.time() - 600))
    r = await db.fit_rooms.update_many({"id": {"$nin": used}, "created_at": {"$lt": old}, "unused": {"$ne": True}}, {"$set": {"unused": True, "unused_at": now_iso()}})
    await db.fit_rooms.update_many({"id": {"$in": used}, "unused": True}, {"$unset": {"unused": "", "unused_at": ""}})
    return r.modified_count


async def fit_of(layout_id):
    """The flat type's fitted options; built (once) when missing or when the rooms changed."""
    d = await db.fit_layouts.find_one({"layout_id": layout_id}, {"_id": 0})
    if d and not await stale(layout_id, {k: d[k] for k in ("rev", "sig") if k in d}) and await stale(layout_id, d):
        if layout_id not in _reranking:
            _reranking.add(layout_id)
            build_soon(layout_id, done=lambda: _reranking.discard(layout_id))  # only the design ranking is behind (designs still being committed): serve now, re-rank in the background
        return d
    if await stale(layout_id, d):
        d = await build_layout(layout_id)
    return d


_reranking = set()


def build_soon(layout_id, force=False, done=None):
    """REQ-803: flat type created / rooms changed → (re)build in the background, free; looks and chosen designs untouched."""
    async def go():
        try:
            if force or await stale(layout_id):
                await build_layout(layout_id, force)
        except Exception:
            log.exception("Fit build failed for %s", layout_id)
        if done:
            done()
        from mas1 import drop_orphans
        await drop_orphans(layout_id)
    t = asyncio.create_task(go())
    _tasks.add(t)
    t.add_done_callback(_tasks.discard)


async def build_all():
    t0, n = time.perf_counter(), 0
    await db.fit_rooms.create_index("id", unique=True)
    await db.fit_layouts.create_index("layout_id", unique=True)
    async for lay in db.layouts.find({}, {"_id": 0, "id": 1, "current_rev": 1}):
        if not await stale(lay["id"]):
            continue
        try:
            await build_layout(lay["id"])
            n += 1
        except Exception:
            log.exception("Fit build failed for %s", lay["id"])
    cards = await all_cards()
    async for g in db.fit_rooms.find({}, {"_id": 0, "id": 1}):  # matching rules or cards changed → stored fills refreshed (free, local)
        await group_fill(g["id"], cards)
    return f"{n} flat types fitted · {await db.fit_rooms.count_documents({})} room groups · fills current · {round(time.perf_counter() - t0, 1)}s"


# ---------- stricter matching (REQ-799 / 800) ----------
def room_band(L, W):
    a = L * W
    return "S" if a <= 120 else "M" if a <= 182 else "L"


def base_type(o):
    return (o.get("variant_of") or o["type"]).split(" · ")[0]


# per category: card tag, minimum confidence, minimum margin over the runner-up, presence key, minimum presence
RULES = {"Beds": ("bed_type", 0.6, 0.25, "bed", 0.85), "Sofa": ("sofa_type", 0.55, 0.2, "sofa", 0.85), "Kitchen": ("kitchen_shape", 0.99, 0.0, None, 0),
         "False ceiling": ("ceiling_type", 0.6, 0.3, "ceiling_feature", 0.9), "Storage:bedroom": ("storage_type", 0.6, 0.3, "wardrobe", 0.9),
         "Storage:living": ("storage_type", 0.55, 0.25, "tv_unit", 0.85), "Storage:dining": ("storage_type", 0.55, 0.25, "crockery", 0.85)}
WANT = {"3+2 set": "3-seater + 2 armchairs", "storage bed": None, "2-seater + 2 armchairs": None, "loft storage": None, "bed-bridge loft": None, "loft over the door": None,
        "TV wall unit with closed storage": "TV wall unit", "floor-to-ceiling TV wall": None, "floating TV console + wall shelves": None,
        "low credenza + panel": "sideboard", "shoe + console by the door": None, "wall-hung crockery + sideboard": "sideboard", "bar + crockery unit": "crockery unit"}
MATCH_V = "m8"  # m8: size checks use the group's smallest room; m7: FM4-A visually reviewed cards; bump when the matching rules change (cached fills are rebuilt)
ROOMS_OK = {"bedroom": {"bedroom"}, "living": {"living"}, "dining": {"dining"}, "kitchen": {"kitchen"}}


REVIEWED_CAT = {"Beds": {"BED"}, "False ceiling": {"FC"}, "Kitchen": {"KIT"}, "Storage:bedroom": {"WR"}, "Storage:living": {"TV", "CR"}, "Storage:dining": {"CR"},
                "Sofa": {"SOF"}, "Dining": {"DIN"}, "Study": {"STU"}, "Pooja": {"POO"}}  # FM4-B: + sofa, dining, study, pooja
REVIEWED_ROOMS = {"CR": {"living", "dining"}, "DIN": {"living", "dining"}, "STU": {"bedroom", "study"}, "POO": {"living", "pooja"}}


def match_reviewed(cell, o, rv, L, W):
    """FM4-A: a visually reviewed picture fits only its own category, option type, level and room, and only rooms at least as big as the size it shows."""
    kind, cat = cell["kind"], cell["category"]
    if rv["cat"] not in REVIEWED_CAT.get(cat, REVIEWED_CAT.get(f"{cat}:{kind}", set())):
        return None
    rooms = {kind, "ceiling"} if cat == "False ceiling" else REVIEWED_ROOMS.get(rv["cat"], {kind})
    if rv["room"] not in rooms or rv["level"] != o["level"] or rv["type"] != base_type(o) or BAND.index(rv["band"]) > BAND.index(room_band(L, W)):
        return None
    return 1.0, f"{rv['room']} picture · {rv['type']} (visual review) · {F.LEVEL_LABEL[o['level']]} · size band {rv['band']} ≤ room {room_band(L, W)}"


def match(cell, o, cd, L, W):
    """A picture fits an option only when room, category, furniture type and level all agree with a clear margin, and it does not look bigger than the room."""
    if cd.get("reviewed"):
        return match_reviewed(cell, o, cd["reviewed"], L, W)
    kind, cat = cell["kind"], cell["category"]
    rule = RULES.get(cat) or RULES.get(f"{cat}:{kind}")
    if not rule:
        return None
    tag, pmin, margin, pres, pres_min = rule
    rooms = {"ceiling"} if cat == "False ceiling" else ROOMS_OK[kind]  # ceilings only from dedicated ceiling pictures (FIT1 hand-check)
    if cd.get("room") not in rooms or cd.get("levels") != [o["level"]] or cd.get("kind") == "vv" or (cd.get("aspect") or 0) < 1.2:
        return None  # one curated level only, landscape only (portrait crops hide the layout)
    lc = cd.get("level_clip") or {}
    if lc.get("v") != o["level"] or lc.get("p", 0) < 0.7 or lc.get("p", 0) - lc.get("p2", 0) < 0.5:
        return None  # the local model must see the same level the curator gave it
    if BAND.index(cd.get("size_band") or "L") > BAND.index(room_band(L, W)) or float(cd.get("dated") or 0) >= 0.3:
        return None
    t = base_type(o)
    want = WANT.get(t, t.replace(" with breakfast counter", ""))
    v = cd.get(tag) or {}
    if not want or v.get("v") != want or v.get("p", 0) < pmin or v.get("p", 0) - v.get("p2", 0) < margin:
        return None
    if cat == "Kitchen" and ((cd.get("kitchen_clip") or {}).get("v") != want or (cd.get("kitchen_clip") or {}).get("p", 0) < 0.6):
        return None  # curated kitchen shape AND the local model must agree
    seen = (cd.get("presence") or {}).get(pres, 0) if pres else 1.0
    if seen < pres_min:
        return None
    return round(v["p"] * seen, 3), f"{cd['room']} picture · {want} (model {v['p']:.0%}, next {v.get('v2')} {v.get('p2', 0):.0%}, visible {seen:.0%}) · {F.LEVEL_LABEL[o['level']]} · size band {cd['size_band']} ≤ room {room_band(L, W)}"


CARD_SKIP = {"_id": 0, "a112": 0, "quality_parts": 0, "by": 0, "carded_at": 0, "licence": 0, "colours": 0, "materials": 0, "lighting": 0, "public_allowed": 0}  # REL2: matching never reads these


async def all_cards(full=False):
    return [c async for c in db.fit_cards.find({"kind": "db", "status": {"$in": ["Approved", "Pre-approved"]}}, {"_id": 0} if full else CARD_SKIP)]


def fill_group(cells, cards, L, W):
    """Best picture per option, each picture used once per group; an empty slot beats a wrong picture."""
    out, used = {}, set()
    order = [(c, o) for c in cells for o in c["options"]]
    order.sort(key=lambda co: not (co[0]["category"] in F.FIT1_CATS and co[1]["n"] <= 10))  # stable: FIT1 options keep their pictures
    for c, o in order:
        if True:
            best = None
            for cd in cards:
                if cd["id"] in used:
                    continue
                m = match(c, o, cd, L, W)
                if m and (not best or m[0] > best[1]):
                    best = (cd, m[0], m[1])
            if best:
                used.add(best[0]["id"])
                out[o["id"]] = {"picture_id": best[0]["id"], "score": best[1], "reason": best[2]}
    return out


async def vv_for(option_ids):
    """Judge-passed VV originals (ENG0 / uploads) for these options (REQ-814)."""
    out = {}
    async for p in db.eng0_pictures.find({"slot_id": {"$in": list(option_ids)}, "archived": {"$exists": False}}, {"_id": 0, "id": 1, "slot_id": 1, "judge": 1, "model": 1, "source": 1, "fm2b": 1}):
        out.setdefault(p["slot_id"], []).append(p)
    return out


async def group_fill(gid, cards=None):
    g = await db.fit_rooms.find_one({"id": gid}, {"_id": 0, "fill": 1, "fill_at": 1, "built_at": 1})
    stamp = await db.fit_cards.find_one({}, {"_id": 0, "carded_at": 1}, sort=[("carded_at", -1)])
    key = f"{MATCH_V}|{g.get('built_at')}|{(stamp or {}).get('carded_at')}"
    if g.get("fill_at") == key:
        return g["fill"]
    cells = await group_cells(gid)
    fr = await db.fit_rooms.find_one({"id": gid}, {"_id": 0, "room_def": 1})
    rd = fr["room_def"]
    L, W = rd["L"], rd["W"]  # QA1: the group's smallest room (assumed groups are drawn 4″ smaller) — a picture must not look bigger than any room in the group
    fill = await asyncio.to_thread(fill_group, cells, cards if cards is not None else await all_cards(), L, W)
    await db.fit_rooms.update_one({"id": gid}, {"$set": {"fill": fill, "fill_at": key}})
    return fill


PIC_FIELDS = {"_id": 0, "id": 1, "source": 1, "display": 1, "asset_id": 1, "alt": 1, "credit": 1, "licence": 1, "tone": 1, "provider": 1, "landing_url": 1}


async def pictures_of(ids):
    return {p["id"]: p async for p in db.pictures.find({"id": {"$in": list(ids)}, "status": {"$in": ["Approved", "Pre-approved"]}}, PIC_FIELDS)}


def vv_pic(p):
    u = f"/api/fit/vv/{p['id']}.jpg"
    return {"id": p["id"], "source": "vv", "display": {"src": u, "card": u, "thumb": u}, "alt": VV_LABEL, "credit": {"text": "VV Interio original"}, "vv": True}


# ---------- ranking the 72 designs (REQ-804) ----------
BED_ORDER = ["single", "4-foot", "queen", "king"]


def bed_size(slot, item):
    t = (item or {}).get("dimension_text") or ""
    m = re.search(r"Mattress\s+(\d+)\s*[×x]", t)
    if m:
        w = int(m.group(1))
        return "king" if w >= 175 else "queen" if w >= 145 else "4-foot" if w >= 115 else "single"
    n = (slot.get("name") or "").lower()
    return "king" if "king" in n else "single" if "single" in n else "queen"


def sofa_kind(item):
    t = f"{(item or {}).get('title', '')} {(item or {}).get('form', '')}".lower()
    return ("L-shaped sectional" if "l-shape" in t or "sectional" in t or "corner" in t else "3-seater + chaise" if "chaise" in t
            else "2-seater" if "2-seater" in t or "two-seater" in t or "loveseat" in t else "3-seater + 2 armchairs")


def kitchen_kind(item):
    t = f"{(item or {}).get('title', '')} {(item or {}).get('form', '')}".lower()
    return "U-shaped" if "u-shape" in t else "parallel" if "parallel" in t or "galley" in t else "L-shaped" if "l-shape" in t else "straight" if "straight" in t or "single wall" in t else None


async def room_caps(rooms):
    """Per room: biggest bed that fits, sofa / kitchen types that fit, whether a floor wardrobe fits (FIT1 rules)."""
    caps = {}
    for r in rooms:
        cells = await group_cells(r["group_id"])
        cap = {}
        for c in cells:
            if c["category"] == "Beds":
                cap["bed"] = max([BED_ORDER.index(o["size"]) for o in c["options"] if o.get("size") in BED_ORDER] or [-1])
            if c["category"] == "Sofa":
                cap["sofa"] = {base_type(o) for o in c["options"]}
            if c["category"] == "Kitchen":
                cap["kitchen"] = {base_type(o) for o in c["options"]}
            if c["category"] == "Storage" and c["kind"] == "bedroom":
                cap["wardrobe"] = any(o.get("size") != "loft" for o in c["options"])
        caps[r["room_id"]] = cap
    return caps


async def rank_designs(lay, lr, rooms):
    by_room = {r["room_id"]: r for r in rooms}
    caps = await room_caps(rooms)
    pk = [p async for p in db.packages.find({"layout_id": lay["id"], "active_rev": {"$ne": None}}, {"_id": 0, "id": 1, "theme": 1, "style_no": 1, "style_id": 1, "active_rev": 1})]
    revs = {r["package_id"]: r async for r in db.package_revs.find({"$or": [{"package_id": p["id"], "rev": p["active_rev"]} for p in pk]} if pk else {"_id": None}, {"_id": 0, "package_id": 1, "rooms": 1})}
    keys = {(s.get("included") or {}).get("item_key") for r in revs.values() for rm in r["rooms"] for s in rm["slots"]}
    items = {i["key"]: i async for i in db.items.find({"key": {"$in": [k for k in keys if k]}}, {"_id": 0, "key": 1, "title": 1, "form": 1, "dimension_text": 1})}
    out = {}
    for p in pk:
        ok, total, misses, at = 0, 0, [], []
        for rm in (revs.get(p["id"]) or {}).get("rooms", []):
            r, cap = by_room.get(rm["room_id"]), caps.get(rm["room_id"], {})
            if not r:
                continue
            for s in rm["slots"]:
                it = items.get((s.get("included") or {}).get("item_key"))
                sid = s.get("style_slot") or s["id"]
                if sid == "bed" and "bed" in cap:
                    want = bed_size(s, it)
                    total += 1
                    if cap["bed"] >= BED_ORDER.index(want):
                        ok += 1
                    else:
                        misses.append(f"{r['name']}: {want} bed does not fit — " + (f"we fit a {BED_ORDER[cap['bed']]} bed" if cap["bed"] >= 0 else "no bed in this room"))
                elif sid == "sofa" and "sofa" in cap:
                    want = sofa_kind(it)
                    total += 1
                    if want in cap["sofa"]:
                        ok += 1
                    else:
                        alt = swap_sofa(cap["sofa"])
                        misses.append(f"{r['name']}: {want} does not fit — " + (f"we fit a {alt}" if alt else "no sofa in this room"))
                elif sid == "kitchen" and "kitchen" in cap and kitchen_kind(it):
                    total += 1
                    if kitchen_kind(it) in cap["kitchen"]:
                        ok += 1
                    else:
                        alt = sorted(cap["kitchen"])[0] if cap["kitchen"] else None
                        misses.append(f"{r['name']}: {kitchen_kind(it)} kitchen does not fit — " + (f"we fit a {alt} kitchen" if alt else "no kitchen units in this room"))
                elif sid == "wardrobe" and "wardrobe" in cap:
                    total += 1
                    if cap["wardrobe"]:
                        ok += 1
                    else:
                        misses.append(f"{r['name']}: no floor wardrobe fits — loft storage instead")
                if len(misses) > len(at):
                    at.append({"room_id": rm["room_id"], "slot": s.get("name") or s["id"], "key": (s.get("included") or {}).get("item_key"), "line": plain_miss(misses[-1])})
        out.setdefault(p["theme"], []).append({"style_id": p["style_id"], "style_no": p["style_no"], "ok": ok, "total": total, "score": round(ok / total, 3) if total else 0, "misses": misses, "misses_at": at})
    return {lv: sorted(v, key=lambda x: (-x["score"], x["style_no"])) for lv, v in out.items()}


def plain_miss(m):
    """'Master Bedroom: king bed does not fit — we fit a queen bed' → 'Doesn't fit your Master Bedroom — we use a queen bed'."""
    room, _, rest = m.partition(": ")
    what, _, instead = rest.partition(" — ")
    if what.startswith("no ") and what.endswith(" fits"):
        what = what[3:-5]
    instead = instead.replace("we fit ", "we use ").replace(" instead", "")
    return f"{what.replace(' does not fit', '').capitalize()} doesn't fit your {room}" + (f" — {instead}" if instead else " — we use a smaller piece")


def swap_sofa(kinds):
    """SIM2 REQ-980: name the piece we use instead — the roomiest sofa that still fits."""
    order = ["L-shaped sectional", "3-seater", "2-seater", "loveseat", "accent chair"]
    ks = sorted(kinds or [], key=lambda k: next((i for i, o in enumerate(order) if o.lower() in k.lower()), 99))
    return ks[0] if ks else None


def made_for(rank, theme, n=3):
    return [x for x in (rank or {}).get(theme, [])[:n]]


async def made_for_cur(lid, rank, theme):
    """FM2 REQ-923: the Owner's own 'Made for your flat' picks + cover per design for this flat type; else the fit ranking."""
    flat = await db.fit_flat.find_one({"layout_id": lid}, {"_id": 0, "made_for": 1, "covers": 1}) or {}
    picks = (flat.get("made_for") or {}).get(theme)
    rows = [next((x for x in (rank or {}).get(theme, []) if x["style_id"] == s), {"style_id": s, "style_no": None, "score": None, "misses": []}) for s in picks] if picks else made_for(rank, theme)
    covers = flat.get("covers") or {}
    pics = await pictures_of({v for v in covers.values() if v})
    return [{**x, **({"cover": pics[covers[x["style_id"]]]} if covers.get(x["style_id"]) in pics else {})} for x in rows]


# ---------- views ----------
def caption(r, c, o):
    gaps = [m["gap"] for m in o.get("mins", []) if m.get("gap") is not None]
    walk = f" · {ft(min(gaps))} walkway" if gaps and c["category"] in ("Beds", "Storage", "Sofa", "Kitchen") else ""
    what = {"Beds": f"{o.get('size')} bed", "Sofa": base_type(o), "Kitchen": f"{base_type(o)} kitchen"}.get(c["category"], base_type(o))
    return f"Fits your {ft(r['L'])} × {ft(r['W'])} {r['name'].lower()} · {what}{walk}"


SIMILAR = "Similar look"
SING = {"Beds": "bed", "Wardrobes": "wardrobe", "TV unit": "TV unit", "Crockery / bar": "crockery / bar"}
SIM_TOL = 0.12  # Owner, Dec 15: "12% plus minus chalega"
SRC_ORDER = {"database": 0, VV_LABEL: 1, "shared": 2, SIMILAR: 3, None: 4}


async def similar_pool():
    """Passing VV pictures with the room they were made for: kind, category, level and room area (REQ-934)."""
    out = []
    async for p in db.eng0_pictures.find({"archived": {"$exists": False}, "judge.pass": True}, {"_id": 0, "id": 1, "slot_id": 1, "category": 1, "level": 1, "judge": 1, "model": 1, "source": 1,
                                                                                          "room_kind": 1, "room_area": 1}):
        if not p.get("room_area"):
            try:
                g = await db.fit_rooms.find_one({"id": group_of_option(p["slot_id"])}, {"_id": 0, "kind": 1, "room_def.L": 1, "room_def.W": 1})
            except AppError:
                g = None
            if not g:
                continue
            p["room_kind"], p["room_area"] = g["kind"], g["room_def"]["L"] * g["room_def"]["W"]
        out.append(p)
    return out


async def approved_review():
    """FM2b-R: Owner-side visual review. ai = approved generated picture ids; sim = {picture_id: {option types}} approved as Similar look."""
    st = await db.fm2b_settings.find_one({"id": "main"}, {"_id": 0, "approved_on": 1}) or {}
    if not st.get("approved_on", True):  # unset (fresh production) = on; the Owner can switch it off
        return None
    ai, sim = set(), {}
    async for x in db.fm2b_review.find({"verdict": "approved"}, {"_id": 0, "kind": 1, "picture_id": 1, "option_type": 1}):
        if x["kind"] == "ai":
            ai.add(x["picture_id"])
        else:
            sim.setdefault(x["picture_id"], set()).add(x["option_type"])
    return {"ai": ai, "sim": sim}


def similar_for(pool, kind, cat, o, area, gid, used, allow=None):
    for p in pool:
        if allow is not None and base_type(o) not in allow.get(p["id"], ()):
            continue  # FM2b-R: only pictures approved for this option type
        if p["id"] in used or p["category"] != cat or p["level"] != o["level"] or p["room_kind"] != kind or abs(p["room_area"] - area) > SIM_TOL * area:
            continue
        if p["slot_id"] == o["id"]:
            continue
        try:
            if group_of_option(p["slot_id"]) == gid:
                continue  # same room — that is the VV tier, not a similar look
        except AppError:
            continue
        return p
    return None


async def fit_rooms_view(d, theme=None, staff=True, used=None, layout_id=None, meeting=False):
    """Per room → category → 10 options with fit caption, picture (FM2 designer choice first, then database, then VV visualisation) or the to-scale sketch."""
    used = set() if used is None else used
    flat = await db.fit_flat.find_one({"layout_id": layout_id or d.get("layout_id")}, {"_id": 0}) or {}
    pins, hidden, order = flat.get("pins") or [], set(flat.get("hidden") or []), flat.get("order") or {}
    fam = meeting or not staff
    live = bool((await db.fm2b_settings.find_one({"id": "main"}, {"_id": 0, "meeting_on": 1}) or {}).get("meeting_on"))  # FM2b parked: studio, meetings and TV show FIT1 exactly until switched on
    rev = None if live or not fam else await approved_review()  # FM2b-R: meetings / TV only; the studio pages keep FIT1 as it is
    allow = rev["sim"] if rev else None
    pool = await similar_pool() if live else [p for p in await similar_pool() if p["id"] in allow] if rev else []
    on = live or bool(rev)
    has_pooja = any(r["kind"] == "pooja" for r in d["rooms"])
    out = []
    for r in d["rooms"]:
        cells = await group_cells(r["group_id"])
        fill = await group_fill(r["group_id"])  # REL2: cards load only when a stored fill is stale (was: every card, every view)
        oids = [o["id"] for c in cells for o in c["options"]]
        vv = await vv_for(oids)
        if not live:  # FM2b generated pictures wait for the Owner's review before meetings / TV (FM2b-R: approved ones only)
            vv = {k: [p for p in v if not p.get("fm2b") or (rev and p["id"] in rev["ai"])] for k, v in vv.items()}
        cur = {x["oid"]: x async for x in db.fit_cur.find({"oid": {"$in": oids}}, {"_id": 0, "hist": 0})}
        chosen = {x["pic"]["id"] for x in cur.values() if (x.get("pic") or {}).get("kind") == "picture"}
        pics = await pictures_of({f["picture_id"] for f in fill.values()} | chosen)
        cats = []
        grow = await db.fit_rooms.find_one({"id": r["group_id"]}, {"_id": 0, "kind": 1, "room_def.L": 1, "room_def.W": 1}) or {}
        area = (grow.get("room_def") or {}).get("L", r["L"]) * (grow.get("room_def") or {}).get("W", r["W"])
        for c in cells:
            if c["category"] == "Pooja" and r["kind"] != "pooja" and has_pooja:
                continue  # the flat has its own pooja room
            extra = not live and c["category"] not in F.FIT1_CATS  # FM2b-R: shown only when it has an approved picture
            if extra and not on:
                continue
            opts = []
            for o in c["options"]:
                if not live and o["n"] > 10:
                    continue
                f = fill.get(o["id"])
                pic, src = None, None
                cu = cur.get(o["id"]) or {}
                ch = cu.get("pic") or {}
                okvv = [p for p in vv.get(o["id"], []) if (p.get("judge") or {}).get("pass")]
                if ch.get("kind") == "picture" and ch["id"] in pics:
                    pic, src = pics[ch["id"]], "shared" if cu.get("shared_from") else "database"
                    used.add(ch["id"])
                elif ch.get("kind") == "vv" and any(p["id"] == ch["id"] for p in okvv):
                    pic, src = vv_pic(next(p for p in okvv if p["id"] == ch["id"])), VV_LABEL
                elif f and f["picture_id"] in pics and f["picture_id"] not in used and f["picture_id"] not in chosen:
                    pic, src = pics[f["picture_id"]], "database"
                    used.add(f["picture_id"])
                else:
                    ok = [p for p in vv.get(o["id"], []) if (p.get("judge") or {}).get("pass")]
                    if ok:
                        pic, src = vv_pic(ok[-1]), VV_LABEL  # newest pass (Regenerate puts the new one on top)
                    else:
                        sim = similar_for(pool, grow.get("kind") or r["kind"], c["category"], o, area, r["group_id"], used, allow)
                        if sim:
                            pic, src = vv_pic(sim), SIMILAR
                            used.add(sim["id"])
                row = {"id": o["id"], "n": o["n"], "level": o["level"], "level_label": F.LEVEL_LABEL[o["level"]], "type": base_type(o), "caption": cu.get("caption") or caption(r, c, o),
                       "picture": pic, "source": src, "label": {"shared": "Also in rooms like this", SIMILAR: "Similar look — sized for your room"}.get(src, VV_LABEL if src == VV_LABEL else None),
                       "sketch": f"/api/fit/sketch/{o['id']}.png", "space": F.space(r, o)}
                if staff and not meeting:  # staff notes and curation flags never reach the meeting, the family view or the TV
                    row.update(spec=o["spec"], reason=f and f.get("reason") if src == "database" and not ch else None, note=cu.get("note"), chosen=bool(ch),
                               pinned=o["id"] in pins, hidden=o["id"] in hidden, auto_caption=caption(r, c, o))
                elif staff:
                    row.update(spec=o["spec"], reason=f and f.get("reason") if src == "database" and not ch else None)
                if o["id"] in hidden and (meeting or not staff):
                    continue
                if (meeting or not staff) and not pic:  # LIB1 (Owner, 20 Dec): no to-scale sketch on any family-facing surface — an option without a real picture is left out
                    continue
                opts.append(row)
            if theme:
                opts.sort(key=lambda x: (x["level"] != theme, x["n"]))
            if on and fam:  # REQ-945: exact, VV, shared, Similar look; sketches last
                opts.sort(key=lambda x: SRC_ORDER.get(x["source"], 4))
            if (extra or meeting or not staff) and not any(x["picture"] for x in opts):
                continue
            key = f"{r['group_id']}:{c['category']}"
            if key in order or pins:
                pos = {oid: i for i, oid in enumerate(order.get(key, []))}
                opts.sort(key=lambda x: (x["id"] not in pins, pos.get(x["id"], 10_000)))
            need, n = (F.minimum(c["kind"], c["category"]) if on else None), len([o for o in c["options"] if live or o["n"] <= 10])
            lab = F.label(c["kind"], c["category"])
            cats.append({"category": c["category"], "label": lab, "options": opts, "minimum": need, "count": n, "pictures": sum(1 for x in opts if x["picture"]),
                         "why": None if need is None or n >= need else f"Only {n} {SING.get(lab, lab.lower())} options fit a {ft(r['L'])} × {ft(r['W'])} room with the walkways kept"})
        out.append({"room_id": r["room_id"], "name": r["name"], "kind": r["kind"], "size": f"{ft(r['L'])} × {ft(r['W'])}", "assumed": r["assumed"], "group_id": r["group_id"], "categories": cats})
    return out


def find_option(cells, oid):
    for c in cells:
        for o in c["options"]:
            if o["id"] == oid:
                return c, o
    raise AppError(404, "No such option")


def group_of_option(oid):
    m = re.match(r"^(.*)-(beds|storage|sofa|falseceiling|kitchen|study|pooja|dining|crockerybar)-\d+$", oid)
    if not m:
        raise AppError(404, "No such option")
    g = m.group(1)
    return g if g.startswith(("fr-", "plan-")) else f"plan-{g}"


@pub.get("/sketch/{oid}.png", summary="To-scale top-view sketch of one fitted option (no prices; used by the meeting, the TV and the designer page)")
async def sketch(oid: str, sizes: Optional[int] = None, spacing: Optional[int] = None):
    c, o = find_option(await group_cells(group_of_option(oid)), oid)
    layers = {} if sizes is None and spacing is None else {"sizes": bool(sizes), "spacing": bool(spacing)}  # SPACE1 Present toggles
    png = await asyncio.to_thread(F.sketch_png, c, o, **layers)
    return Response(png, media_type="image/png", headers={"Cache-Control": "public, max-age=86400"})


@router.get("/fit/options/{oid}/quantities", summary="SPACE1: private quantity basis per item (rft / sqft / nos) — Owner / Consultant only; never on the meeting, TV or PDF; no prices")
async def option_quantities(oid: str, user=Depends(roles_only(["Owner", "Consultant"], "Only the owner or a consultant can see quantities"))):
    c, o = find_option(await group_cells(group_of_option(oid)), oid)
    return {"option_id": oid, "room": c["room"], "rows": F.quantities(o)}


@pub.get("/vv/{pid}.jpg", summary="A judge-passed VV visualisation (only passing pictures are ever served)")
async def vv(pid: str):
    from storage import get_object
    p = await db.eng0_pictures.find_one({"id": pid, "judge.pass": True, "archived": {"$exists": False}}, {"_id": 0, "path": 1})
    if not p:
        raise AppError(404, "No such picture")
    data, _ = await asyncio.to_thread(get_object, p["path"])
    return Response(data, media_type="image/jpeg", headers={"Cache-Control": "public, max-age=86400"})


# ---------- designer / owner page (REQ-806) ----------
@router.get("/fit/layouts", summary="Designer / Owner: every flat type with its fitted-options status")
async def layouts(user=Depends(editor)):
    sites = {s["id"]: s.get("name") async for s in db.sites.find({}, {"_id": 0, "id": 1, "name": 1})}
    fits = {d["layout_id"]: d async for d in db.fit_layouts.find({}, {"_id": 0, "layout_id": 1, "rooms": 1, "built_at": 1, "seconds": 1, "rev": 1})}
    on = bool((await db.fm2b_settings.find_one({"id": "main"}, {"_id": 0, "meeting_on": 1}) or {}).get("meeting_on"))
    sizes = {g["_id"]: g["cells"] async for g in db.fit_rooms.aggregate([{"$match": {"cells": {"$ne": None}}}, {"$project": {"cells": {"$map": {
        "input": "$cells", "as": "c", "in": {"cat": "$$c.category", "kind": "$$c.kind", "n": {"$size": "$$c.options"}}}}, "_id": "$id"}}])}
    out = []
    async for lay in db.layouts.find({}, {"_id": 0, "id": 1, "name": 1, "code": 1, "key": 1, "site_id": 1, "current_rev": 1}).sort("key", 1):
        d = fits.get(lay["id"]) or {}
        cells = [c for r in d.get("rooms") or [] for c in sizes.get(r.get("group_id"), [])]
        below = [f"{F.label(c['kind'], c['cat'])} {c['n']} / {F.minimum(c['kind'], c['cat'])}" for c in cells if c["n"] < F.minimum(c["kind"], c["cat"])]
        out.append({"id": lay["id"], "name": lay["name"], "code": lay.get("code") or lay.get("key"), "project": sites.get(lay.get("site_id")), "rooms": len(d.get("rooms") or []),
                    "built_at": d.get("built_at"), "seconds": d.get("seconds"), "current": bool(d) and d.get("rev") == lay.get("current_rev"),
                    "minimums": {"cells": len(cells), "full": len(cells) - len(below), "below": below[:4]} if on else None})
    return {"layouts": out, "groups": await db.fit_rooms.count_documents({"unused": {"$ne": True}})}


@router.get("/fit/layouts/{lid}", summary="Designer / Owner: rooms → categories → 10 fitted options with sketch, fit spec, picture source and render kit")
async def layout_page(lid: str, user=Depends(editor)):
    lay = await db.layouts.find_one({"id": lid}, {"_id": 0})
    if not lay:
        raise AppError(404, "No such flat type")
    d = await fit_of(lid)
    if not d:  # FIX1: the fitted options aren't built yet (or the flat type went away mid-build) — never a 500
        raise AppError(404, "Layout not ready yet")
    rooms = await fit_rooms_view(d, layout_id=lid)
    on = bool((await db.fm2b_settings.find_one({"id": "main"}, {"_id": 0, "meeting_on": 1}) or {}).get("meeting_on"))
    from eng0 import kit_prompt
    for r in rooms:
        cells = await group_cells(r["group_id"])
        for cat in r["categories"]:
            for o in cat["options"]:
                if not o["picture"]:
                    c, oo = find_option(cells, o["id"])
                    o["kit"] = {"prompt": kit_prompt({**c, "room": r["name"], "L": c["room_def"]["L"], "W": c["room_def"]["W"]}, oo)}
                o["made"] = [{"id": p["id"], "source": p["source"], "judge": p.get("judge")} for p in (await vv_for([o["id"]])).get(o["id"], []) if not p.get("fm2b") or on]
    return {"flat_type": {"id": lid, "name": lay["name"], "code": lay.get("code") or lay.get("key")}, "built_at": d.get("built_at"), "seconds": d.get("seconds"),
            "rooms": rooms, "ranking": d.get("ranking"), "like_rule": "Rooms within ±4″ each side (length and width may swap) share options and pictures"}


@router.post("/fit/layouts/{lid}/rebuild", summary="Designer / Owner: rebuild this flat type's fitted options in the background (free)")
async def rebuild(lid: str, user=Depends(editor)):
    if not await db.layouts.find_one({"id": lid}, {"_id": 1}):
        raise AppError(404, "No such flat type")
    build_soon(lid, force=True)
    return {"ok": True, "message": "Rebuilding the fitted options in the background"}


@router.post("/fit/options/{oid}/drop", summary="Designer / Owner: drop pictures into an empty option (PNG / JPG / WebP / ZIP / PDF) → VV originals, carded locally; the judge waits (no paid AI)")
async def drop(oid: str, files: List[UploadFile] = File(...), user=Depends(editor)):
    import eng0
    import eng0_ai as AI
    cells = await group_cells(group_of_option(oid))
    c, o = find_option(cells, oid)
    for f in files:
        if not f.filename.lower().endswith(eng0.OK_EXT):
            raise AppError(415, f"{f.filename}: only PNG, JPG, WebP, a ZIP of them, or a PDF of them can be dropped here")
    done = []
    for f in files:
        data = await f.read(MAX_DROP + 1)
        if len(data) > MAX_DROP:
            raise AppError(413, f"{f.filename}: files up to 40 MB can be dropped here")
        for b in eng0.unpack(f.filename, data):
            try:
                jpg = AI.jpeg(b, 1600, 88)
            except Exception:
                continue
            doc = await eng0.save_pic(c, o, jpg, "owner", f"{user.get('role', 'Designer')} upload", f"dropped {f.filename}", judge=False)
            doc["judge"] = {"pending": "Judge waits: paid AI is off in FIT1 (no AI call made)"}
            await db.eng0_pictures.update_one({"id": doc["id"]}, {"$set": {"judge": doc["judge"]}})
            done.append({k: doc[k] for k in ("id", "slot_id", "judge")})
    if not done:
        raise AppError(422, "No pictures found in the dropped file")
    return {"stored": len(done), "pictures": done}


# ---------- meeting (REQ-808..816) ----------
async def family_fit(fid, unit_id, theme, staff=True):
    from selection import context
    try:
        c = await context(fid, unit_id)
    except AppError as e:  # no flat / no flat type yet (guest meeting); a missing family stays a 404
        if e.status != 400:
            raise
        return {"has_sizes": False, "mode": "all", **({"hint": "Add room sizes to see what fits", "message": e.message} if staff else {})}
    d = await fit_of(c["lay"]["id"])
    in_scope = {rid for rid, r in c["rooms"].items() if r.get("scope", "in") == "in"} if c["rooms"] else None
    if not d or not d.get("has_sizes"):
        return {"has_sizes": False, "mode": "all", **({"hint": "Add room sizes to see what fits"} if staff else {})}
    d = {**d, "rooms": [r for r in d["rooms"] if in_scope is None or r["room_id"] in in_scope]}
    return {"has_sizes": True, "mode": "fit", "made_for_flat": await made_for_cur(c["lay"]["id"], d.get("ranking"), theme), "rooms": await fit_rooms_view(d, theme, staff, meeting=True),
            "theme": theme, "flat_type": {"name": c["lay"]["name"]}}


@router.get("/families/{fid}/fit", summary="Meeting 'Fits my rooms': Made for your flat (top 3 per level) + per room the fitted options with fit captions")
async def meeting_fit(fid: str, theme: str = "minimal", unit_id: Optional[str] = None, user=Depends(front_dep)):
    return await family_fit(fid, unit_id, theme)


async def inspiration(theme, page=0, per=24):
    """World of Aesthetics: Poster Studio boards, Interior Library, free starter library and approved pictures, interleaved."""
    posters = [{"kind": "poster", "id": r["id"], "title": r.get("title"), "asset_id": r["asset_id"], "source": "Poster Studio"}
               async for r in db.poster_renders.aggregate([{"$match": {"asset_id": {"$ne": None}}}, {"$sort": {"version": -1}}, {"$group": {"_id": "$board_code", "r": {"$first": "$$ROOT"}}},
                                                           {"$replaceRoot": {"newRoot": "$r"}}, {"$sort": {"board_code": 1}}])]
    items = [{"kind": "item", "id": i["key"], "title": i.get("title"), "asset_id": i["hero_asset"], "source": "Interior Library"}
             async for i in db.items.find({"hero_asset": {"$ne": None}, "audience": {"$ne": "hidden"}, "approved_themes": theme}, {"_id": 0, "key": 1, "title": 1, "hero_asset": 1}).sort("key", 1)]
    if not items:
        items = [{"kind": "item", "id": i["key"], "title": i.get("title"), "asset_id": i["hero_asset"], "source": "Interior Library"}
                 async for i in db.items.find({"hero_asset": {"$ne": None}}, {"_id": 0, "key": 1, "title": 1, "hero_asset": 1}).sort("key", 1).limit(600)]
    refs = [{"kind": "starter", "id": r["code"], "title": r.get("name"), "asset_id": r["asset_id"], "source": "Free starter library"}
            async for r in db.free_refs.find({"kind": "room", "asset_id": {"$ne": None}}, {"_id": 0, "code": 1, "name": 1, "asset_id": 1}).sort("code", 1)]
    pics = [{"kind": "picture", "id": p["id"], "title": p.get("alt") or f"{ROOM_NAME.get(p.get('room_class'), 'Room')} idea", "picture": p, "source": "Approved pictures"}
            async for p in db.pictures.find({"status": "Approved", "level_fit": theme}, {**PIC_FIELDS, "room_class": 1}).sort("id", 1)]
    feeds, mixed = [posters, pics, items, refs], []
    for i in range(max(len(x) for x in feeds)):
        mixed += [x[i] for x in feeds if i < len(x)]
    return {"label": INSPIRATION, "total": len(mixed), "page": page, "cards": mixed[page * per:(page + 1) * per],
            "counts": {"Poster Studio": len(posters), "Interior Library": len(items), "Free starter library": len(refs), "Approved pictures": len(pics)}}


@router.get("/families/{fid}/inspiration", summary="Meeting 'World of Aesthetics': inspiration labelled 'sized for your rooms by our designer'")
async def meeting_inspiration(fid: str, theme: str = "minimal", page: int = 0, room: Optional[str] = None, level: Optional[str] = None, user=Depends(front_dep)):
    import pres2  # PRES2 REQ-820/821: room scenes only, room + level filters
    from families import get_family
    await get_family(fid)
    return await pres2.inspiration(theme, page, room=room or None, level=level)


async def tv_fit(f, s, focus, theme):
    """TV mirror (REQ-815): what the tablet shows in Fits my rooms / World of Aesthetics — pictures and captions only, no specs, prices or staff notes."""
    mode = focus.get("fit_mode")
    if mode == "woa":
        import pres2
        v = await pres2.inspiration(theme, int(focus.get("woa_page") or 0), 12, room=focus.get("woa_room") or None, level=focus.get("woa_level"))
        return {"mode": "woa", "label": v["label"], "cards": v["cards"]}
    if mode == "posters":  # PRES2: Mood posters on the TV (poster + colours, no prices)
        import pres2
        ps = await pres2.posters_all()
        lv = focus.get("poster_level") or theme
        p = next((x for x in ps if x["code"] == focus.get("poster")), None)
        return {"mode": "posters", "level": lv, "poster": p and {k: p[k] for k in ("code", "name", "asset_id", "colours", "designs")},
                "cards": [{k: x[k] for k in ("code", "name", "asset_id")} for x in ps if lv in x["levels"]][:12]}
    if mode != "fit":
        return None
    d = await family_fit(f["id"], s.get("unit_id"), theme, staff=False)
    if not d.get("has_sizes"):
        return None
    opt = None
    for r in d["rooms"]:
        for cat in r["categories"]:
            for o in cat["options"]:
                if o["id"] == focus.get("fit_option"):
                    opt = {**o, "room": r["name"], "category": cat["category"]}
    room = next((r for r in d["rooms"] if r["room_id"] == focus.get("room_id")), d["rooms"][0] if d["rooms"] else None)
    return {"mode": "fit", "made_for_flat": [x["style_id"] for x in d["made_for_flat"]], "option": opt, "room": room}
