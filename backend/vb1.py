"""VB1 — Vibe Board. Pocket 2: the LIB1 taxonomy hook (category → room kinds, space name → room kinds). Pocket 3: one source-merged,
deduplicated list of vibe boards (curated + Inspirational + colour palettes) with section / style. Read only; the boards are never altered."""
import re
import time

from fastapi import APIRouter, Depends

import taxonomy as tx
from pydantic import BaseModel

from core import AppError, db, now_iso, owner_only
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


ANY_GROUPS = {"Lighting", "Decor"}
ANY_SOFT = {"rug", "curtains", "cushions", "throws"}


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
    if category not in tx.T:
        return False
    kinds = set(space_kinds(space_name))
    if kinds and (tx.group(category) in ANY_GROUPS or category in ANY_SOFT and kinds != {"Bathroom"}):
        return True  # VB1 room-fit table: lights, rugs, curtains, art, mirrors, decor, plants → any room
    return bool(set(tx.rooms(category)) & kinds)


def room_fit_table():
    return {k: tx.rooms(k) for k in tx.T}


# ---------- pocket 3: source merge ----------
PALETTE_SECTION = "Colour palettes"
_cache = {"at": 0, "v": None}


def _hidden(b):
    return str(b.get("hidden")).lower() in ("true", "1", "yes")


def _source(b):
    if b.get("collection") == "Meeting upload":  # DRM1
        return "meeting"
    if b.get("collection") == "Board library":
        return "inspirational"
    if b.get("collection") == "Editorial" or b.get("type") == "design" or not b.get("collection"):
        return "curated"
    return "palette"


def _colours(b):
    roles = b.get("roles") or []
    return [r.get("hex") for r in roles if isinstance(r, dict) and r.get("hex")]


INDIAN = {"indian", "heritage", "jaipur", "kerala", "chettinad", "mughal", "goan", "rajasthani", "banarasi", "konkan", "bengal", "himalayan", "pondicherry",
          "mysore", "mumbai", "kutch", "ladakh", "hyderabadi", "nizam", "courtyard", "sandalwood"}
FAMILIES = [("whole", "For your whole home"), ("indian", "Indian & heritage"), ("minimal", "Minimal & calm"), ("modern", "Modern"), ("royal", "Luxe"),
            ("curated", "Designs"), ("palette", PALETTE_SECTION), ("meeting", "From our meetings")]  # DRM1: last, so every earlier row stays where it was
WHOLE_KINDS = {"Living", "Master bedroom", "Dining"}


def family(v):
    if v["source"] == "meeting":
        return "meeting"
    if v["source"] == "palette":
        return "palette"
    if v["source"] in ("curated", "design"):  # VB2: Designs row
        return "curated"
    words = set(re.findall(r"[a-z]+", f"{v['title']} {v['style']}".lower()))
    return "indian" if words & INDIAN else v["level"] if v["level"] in ("minimal", "modern", "royal") else "modern"


def whole_ok(v):
    """'For your whole home': the vibe has room boards for the living, the master bedroom and the dining room."""
    return WHOLE_KINDS <= {k for b in v["boards"] for k in space_kinds(b["room"])}


async def merged(force=False):
    """[{code, source, section, family, style, level, title, colours, palette, boards:[{code, room, asset_id}], dupes:[codes], whole_home}] — Inspirational =
    whatever this environment shows (never a fixed 41); curated only when approved (drafts never), palettes as colour boards; one vibe = same title +
    same colours, its boards are its room boards. A second board for the SAME room with the SAME item list — or an exact repeat across sources — is a
    duplicate and collapses into the first (kept in `dupes`, never deleted). Cached 2 min."""
    stamp = ((await db.settings.find_one({"id": "boards_stamp"}, {"_id": 0, "n": 1}) or {}).get("n", 0),  # any boards write, in any process, bumps it
             (await db.settings.find_one({"id": "vb2_gate_stamp"}, {"_id": 0, "n": 1}) or {}).get("n", 0), await db.vibe_boards.estimated_document_count())
    if _cache["v"] is not None and not force and _cache.get("stamp") == stamp and time.time() - _cache["at"] < 120:
        return _cache["v"]
    import insp1
    rows = []
    for g in await insp1.gallery_rows():
        pal = [c if isinstance(c, dict) else {"hex": c} for c in g.get("palette") or []]
        rows.append({"code": g["code"], "source": "inspirational", "style": g.get("style"), "level": g["level"], "title": g.get("title"), "room": g.get("room"),
                     "colours": [c.get("hex") for c in pal], "palette": [{"hex": c.get("hex"), "name": c.get("name")} for c in pal], "asset_id": g.get("asset_id"),
                     "story": g.get("story") or g.get("subtitle"), "mood_words": g.get("mood_words") or []})
    seen_codes = {r["code"] for r in rows}
    async for b in db.boards.find({"code": {"$nin": list(seen_codes)}, "test_only": {"$ne": True}}, {"_id": 0}):
        src, st = _source(b), str(b.get("status") or "").lower()
        if b.get("type") == "design":  # VB2 reads Designs through its own rule (their stored `hidden` stays as it is)
            continue
        if src == "inspirational" or _hidden(b) or st not in ("approved", "concept") or (src == "curated" and st != "approved"):
            continue
        roles = [r for r in b.get("roles") or [] if isinstance(r, dict) and r.get("hex")]
        im = next((i for i in b.get("images") or [] if isinstance(i, dict) and i.get("asset_id")), None)
        rows.append({"code": b["code"], "source": src, "style": b.get("name"), "at": b.get("created_at"), "tags": b.get("tags") or [], "level": str(b.get("level") or (b.get("approved_levels") or ["modern"])[0]).lower(),
                     "title": b.get("name"), "room": b.get("hero_room"), "colours": [r["hex"] for r in roles],
                     "palette": [{"hex": r["hex"], "name": r.get("name") or r.get("role")} for r in roles], "asset_id": None if src == "palette" else (im or {}).get("asset_id"),
                     "story": b.get("story") or b.get("subtitle"), "mood_words": b.get("mood_words") or [], "colours_only": src == "palette"})
    import vb2  # VB2: Home Vibe + Designs that pass the quality gate (read rule; records untouched)
    for c in await vb2.audit(await vb2.inspirational_covers([r for r in rows if r["source"] == "inspirational"])):
        if not c["included"]:
            continue
        base = {"source": c["source"], "style": c["style"], "level": c["level"] if c["level"] in ("minimal", "modern", "royal") else "modern", "title": c["title"],
                "colours": [p["hex"] for p in c["palette"]], "palette": c["palette"], "story": c["story"], "mood_words": c["mood_words"], "at": c.get("at"), "tags": [], "vb2": True,
                "source_code": c.get("source_code")}
        if c["source"] == "homevibe":
            rms = [r for r in c["rooms"] if r.get("room")] or [{"room": "Whole home", "asset_id": c["asset_id"]}]
            for i, r in enumerate(rms):
                rows.append({**base, "code": c["code"] if i == 0 else f"{c['code']}@{r['room']}", "group": c["code"], "room": r["room"], "asset_id": r.get("asset_id") or c["asset_id"],
                             "cover": c["asset_id"]})
        else:
            rows.append({**base, "code": c["code"], "group": c["code"], "room": c.get("hero_room") or "Living room", "asset_id": c["asset_id"], "cover": c["asset_id"]})
    sig = {}
    async for b in db.boards.find({"code": {"$in": [r["code"] for r in rows]}}, {"_id": 0, "code": 1, "furniture": 1, "lighting": 1, "decor": 1}):
        names = sorted(str(i.get("name") if isinstance(i, dict) else i).strip().lower() for f in ("furniture", "lighting", "decor") for i in b.get(f) or [])
        sig[b["code"]] = "|".join(names)
    out, by = [], {}
    for r in rows:
        k = (r["code"],) if r["source"] == "meeting" else (r["group"],) if r.get("vb2") else ((r["title"] or "").strip().lower(), tuple(str(c).lower() for c in r["colours"] if c))
        v = by.get(k) if k[0] else None
        if v is None:
            v = by[k] = {**{f: r.get(f) for f in ("code", "source", "style", "level", "title", "colours", "palette", "asset_id", "story", "mood_words", "at", "tags")},
                         **({"asset_id": r["cover"], "source_code": r.get("source_code")} if r.get("vb2") else {}),
                         "colours_only": r.get("colours_only", False), "boards": [], "dupes": []}
            out.append(v)
        room = (r.get("room") or "Whole home").strip()
        if not r.get("vb2") and (any(x["room"].lower() == room.lower() and sig.get(x["code"]) == sig.get(r["code"]) for x in v["boards"]) or (r["source"] != v["source"] and v["boards"])):
            v["dupes"].append(r["code"])
        else:
            v["boards"].append({"code": r["code"], "room": room, "asset_id": r.get("asset_id")})
    for v in out:
        v["family"] = family(v)
        v["section"] = dict(FAMILIES)[v["family"]]
        v["whole_home"] = not v["colours_only"] and whole_ok(v)
        v["colour_families"] = vb2.families_of(v["palette"])  # VB2 filters
        v["room_kinds"] = sorted({k for b in v["boards"] for k in space_kinds(b["room"])})
    _looks(out)
    _cache.update(at=time.time(), v=out, stamp=stamp)
    return out


LEVEL_LABEL = {"minimal": "Minimal", "modern": "Modern", "royal": "Luxe"}


def _looks(out):
    """VB2: boards with the same title (Inspirational, Designs, Home Vibe) are ONE card with N looks; the first is the card, the others are
    versions inside the detail. Order: Inspirational, Design, then Home Vibe with the most rooms."""
    groups = {}
    for v in out:
        if v["source"] in ("inspirational", "design", "homevibe") and (v.get("title") or "").strip():
            groups.setdefault(v["title"].strip().lower(), []).append(v)
    rank = {"inspirational": 0, "design": 1, "homevibe": 2}
    for g in groups.values():
        g.sort(key=lambda v: (rank[v["source"]], -len(v["boards"]), v["code"]))
        seen = {}
        looks = []
        for v in g:
            rms = [b["room"] for b in v["boards"]]
            lbl = ("Inspiration" if v["source"] == "inspirational" else f"Design {v['code']}" if v["source"] == "design"
                   else f"{LEVEL_LABEL.get(v.get('level'), 'Modern')} · {rms[0] if rms else 'Whole home'}{f' + {len(rms) - 1}' if len(rms) > 1 else ''}")
            seen[lbl] = seen.get(lbl, 0) + 1
            looks.append({"code": v["code"], "label": lbl if seen[lbl] == 1 else f"{lbl} · look {seen[lbl]}", "source": v["source"], "level": v.get("level"),
                          "thumb_url": media(v["asset_id"]), "rooms": [b["room"] for b in v["boards"]]})
        for i, v in enumerate(g):
            v["primary"], v["looks"] = i == 0, looks
            if i == 0 and len(g) > 1:  # the card answers filters for every look it stands for
                v["colour_families"] = list(dict.fromkeys(f for x in g for f in vb2_fams(x)))
                v["room_kinds"] = sorted({k for x in g for k in x["room_kinds"]})


def vb2_fams(v):
    import vb2
    return vb2.families_of(v["palette"])


async def group_of(code):
    """The room boards of the vibe this board belongs to ([] when it is not a merged vibe board, e.g. a test or hidden board)."""
    for v in await merged():
        if any(b["code"] == code for b in v["boards"]) or code in v["dupes"]:
            return v["boards"]
    return []


async def vibe_of(code):
    for v in await merged():
        if v["code"] == code or any(b["code"] == code for b in v["boards"]) or code in v["dupes"]:
            return v
    return None


def media(aid, size="card"):
    return f"/api/media/{aid}/{size}" if aid else None


def look_card(v):
    """VBL1: one look as its own Show All card — its own title, no "N looks" badge; look_label = its name in the board's look switcher."""
    lbl = next((lk["label"] for lk in v.get("looks") or [] if lk["code"] == v["code"]), None)
    c = {k: x for k, x in card(v).items() if k not in ("large_url", "dupes", "look_codes")}
    return {**c, "story": (c.get("story") or "")[:140], "looks": 1, "look_label": lbl}


def card(v):
    """A light Vibe Board card (no prices, no product lists)."""
    return {"code": v["code"], "title": v["title"], "style": v["style"], "source": v["source"], "family": v["family"], "palette": v["palette"][:6],
            "colours_only": v["colours_only"], "whole_home": v["whole_home"], "rooms": [b["room"] for b in v["boards"]], "story": v.get("story"),
            "board_codes": [b["code"] for b in v["boards"]], "look_codes": [lk["code"] for lk in v.get("looks") or [] if lk["code"] != v["code"]], "dupes": v["dupes"],
            "thumb_url": media(v["asset_id"]), "large_url": media(v["asset_id"], "large"), "asset_id": v["asset_id"],
            "level": v.get("level"), "mood_words": (v.get("mood_words") or [])[:6], "colour_families": v.get("colour_families") or [], "room_kinds": v.get("room_kinds") or [],
            "looks": len(v.get("looks") or []) or 1}


@router.get("/room-fit", summary="VB1: the LIB1 room-fit table (category → room kinds) and a space-name matcher check")
async def get_room_fit(space: str = "", category: str = "", user=Depends(front)):
    return {"table": room_fit_table(), **({"space": space, "kinds": space_kinds(space)} if space else {}),
            **({"fits": fits(category, space)} if space and category else {})}


@router.get("/boards", summary="VB1: every vibe board this environment has — curated + Inspirational + colour palettes, deduplicated, as sectioned rows")
async def get_boards(user=Depends(front)):
    allrows = await merged()
    rows = [v for v in allrows if v.get("primary", True)]  # VB2: one card per title; the other looks open inside it
    secs = []
    for k, name in FAMILIES:
        vs = [v for v in rows if (v["whole_home"] if k == "whole" else v["family"] == k)]
        if k == "meeting":
            vs.sort(key=lambda v: v.get("at") or "", reverse=True)
        if vs:
            secs.append({"key": k, "name": name, "count": len(vs), "boards": [card(v) for v in vs]})
    import vb2
    chips = {"colour": [{"key": k, "label": lbl, "count": sum(k in r["colour_families"] for r in rows)} for k, lbl in vb2.FAMS],
             "room": [{"key": k, "label": k, "count": n} for k, n in sorted(__import__("collections").Counter(x for r in rows for x in r["room_kinds"]).items(), key=lambda x: -x[1])],
             "style": [{"key": k, "label": name, "count": sum((r["whole_home"] if k == "whole" else r["family"] == k) for r in rows)} for k, name in FAMILIES]}
    return {"count": len(rows), "looks_total": len(allrows), "room_boards": sum(len(r["boards"]) for r in rows), "by_source": {s: sum(r["source"] == s for r in rows) for s in ("curated", "inspirational", "palette", "meeting", "homevibe", "design")},
            "chips": {k: [c for c in v if c["count"]] for k, v in chips.items()},
            "dupes_collapsed": sum(len(r["dupes"]) for r in rows), "sections": secs,
            "every": [look_card(v) for v in allrows]}  # VBL1: Show All lists every look as its own card (the rows stay grouped)


def _tile(i):
    return {"name": i["name"], "category": i.get("category"), "category_label": i.get("category_label"), "group": i.get("group")}


@router.get("/boards/{code}", summary="VB1 board detail: the untouched board picture, swatches, its room boards, 'In this board' (own crops + seen products) and 'Also in this vibe' by category")
async def get_board(code: str, user=Depends(front)):
    import lib1
    v = await vibe_of(code)
    if not v:
        raise AppError(404, "This vibe was removed", code="vibe_removed")  # gone (hidden / deleted / reset): the app says so and goes back
    b = next((x for x in v["boards"] if x["code"] == code), None) or v["boards"][0]
    out = {"vibe": card(v), "board": {**b, "large_url": media(b["asset_id"], "large"), "thumb_url": media(b["asset_id"])},
           "boards": [{**x, "thumb_url": media(x["asset_id"])} for x in v["boards"]], "in_board": [], "also": [], "flag": None}
    if v["colours_only"]:
        return {**out, "empty": None}
    out["looks"] = [{**lk, "on": lk["code"] == v["code"]} for lk in v.get("looks") or []]  # VB2: the versions of this title
    src = v.get("source_code") if v["source"] == "homevibe" else b["code"]  # VB2: a Home Vibe room reads its source board's products (room rules)
    try:
        d = await lib1.board_items(src, user) if src else {"items": [], "seen_products": [], "flag": None}
    except AppError:
        d = {"items": [], "seen_products": [], "flag": None}
    if v["source"] == "homevibe":
        d["items"] = [i for i in d["items"] if not i.get("category") or fits(i["category"], b["room"])]
    out["flag"] = d.get("flag")
    for i in d["items"]:
        th = i["thumb"]
        if th.get("how") == "board crop" and not out["flag"]:
            out["in_board"].append({**_tile(i), "kind": "listed", "asset_id": th.get("asset_id"), "low_res": bool(th.get("low_res")), "key": th.get("key")})
        else:
            pic = th.get("asset_id") if th.get("how") not in (None, "name tile", "board crop") else None
            out["also"].append({**_tile(i), "kind": "listed", "asset_id": pic, "lookalike": bool(pic), "how": th.get("how") if pic else "name tile"})
    for sp in d["seen_products"]:
        out["in_board"].append({"name": sp["title"], "category": sp["category"], "category_label": sp["category_label"], "group": None, "kind": "seen",
                                "asset_id": sp["thumb"]["asset_id"], "low_res": bool(sp["thumb"].get("low_res")), "key": sp["key"]})
    import taxonomy as tx
    order = {k: n for n, k in enumerate(tx.T)}
    for g in ("in_board", "also"):
        out[g].sort(key=lambda x: (order.get(x["category"], 999), x["name"]))
    out["empty"] = None if out["in_board"] or out["also"] else "No products listed for this board"
    if out["flag"]:  # VB1: the note must be true for this board — seen pieces above, or (none seen) its pieces as listed
        out["flag_note"] = ("This board's list doesn't match its picture exactly — the pieces seen in the picture are above, its listed pieces are here."
                            if out["in_board"] else "This board's list doesn't match its picture; pieces are shown as listed.")
    return out


class SettingsIn(BaseModel):
    legacy_tabs: bool


@router.get("/settings", summary="VB1: InDesign shows only 'Vibe Board' unless the Owner brings back Designs / Home Vibe / Room by Room (hidden, never deleted)")
async def get_settings(user=Depends(front)):
    s = await db.app_settings.find_one({"key": "vb1_legacy_tabs"}, {"_id": 0}) or {}
    return {"legacy_tabs": bool(s.get("value")), "can_edit": user["role"] == "Owner"}


@router.patch("/settings", summary="VB1 (Owner): bring back / hide the old InDesign sub-tabs")
async def set_settings(b: SettingsIn, user=Depends(owner_only("Only the Owner can change the InDesign sub-tabs"))):
    await db.app_settings.update_one({"key": "vb1_legacy_tabs"}, {"$set": {"key": "vb1_legacy_tabs", "value": b.legacy_tabs, "by": user["name"], "at": now_iso()}}, upsert=True)
    return {"legacy_tabs": b.legacy_tabs}


@router.get("/{sid}/state", summary="VB1: this meeting's flat rooms and which vibe board each room uses (its own, else Whole home) — for 'Use this vibe'")
async def get_state(sid: str, user=Depends(front)):
    import card1
    import roomplan
    _, fid, uid = await card1.ctx(sid)
    sp = await card1.flat_spaces(fid, uid, user)
    rows = (await card1.state(fid, uid))["selections"]
    looks = [r for r in rows if r["kind"] in roomplan.LOOKS]
    use = {}
    for r in looks:  # latest wins (rows come oldest first); earlier design / vibe / palette hearts count too (rule 18, read only)
        use[r.get("room_id") or "whole"] = {"key": r["key"], "code": r["key"].split(":", 1)[-1], "kind": r["kind"], "title": r.get("title"), "at": r.get("at"),
                                            "planner": r.get("planner"), "earlier": r.get("planner") != "vb1"}
    cols = {}
    for r in rows:
        if r["kind"] == "colour":
            cols[r.get("room_id") or "whole"] = {"key": r["key"], "code": r["key"].split(":", 1)[-1], "title": r.get("title"), "at": r.get("at"), "planner": r.get("planner")}
    return {"spaces": [{"id": x["id"], "name": x["name"]} for x in sp], "use": use, "colours": cols}


async def tv_view(fc, sub):
    """VB1 TV: mirrors the tablet — the rows, a Show All page, or the open board (with the chosen-room toast). None → not the Vibe Board."""
    if sub != "vibeboard" and fc is None:  # an old / unset sub-tab: the old InDesign TV (the tablet moves a stale one to Vibe Board itself)
        return None, []
    fc = fc or {}
    toast = fc.get("toast")
    if fc.get("board"):
        try:
            d = await get_board(fc["board"], None)
        except AppError:
            d = None
        if d:
            tiles = (d["in_board"] + d["also"])[:12]
            ids = [d["board"]["asset_id"]] + [t["asset_id"] for t in tiles if t.get("asset_id")]
            return {"mode": "board", "vibe": d["vibe"], "board": d["board"], "tiles": tiles, "toast": toast, "flag": d["flag"]}, [i for i in ids if i]
    secs = (await get_boards(None))["sections"]
    if fc.get("row"):
        r = {"key": "all", "name": "All vibes", "boards": (await get_boards(None))["every"]} if fc["row"] == "all" else next((x for x in secs if x["key"] == fc["row"]), None)
        if r:
            page = max(0, int(fc.get("page") or 0))
            got = r["boards"][page * 25:page * 25 + 25]
            return {"mode": "showall", "row": r["name"], "page": page, "pages": -(-len(r["boards"]) // 25), "boards": got, "toast": toast}, [b["asset_id"] for b in got if b["asset_id"]]
    rows = [{**x, "boards": x["boards"][:6]} for x in secs]
    return {"mode": "rows", "sections": rows, "toast": toast}, [b["asset_id"] for x in rows for b in x["boards"] if b["asset_id"]]


SEARCH_ROLES = ("Owner", "Designer", "Front desk", "Consultant")


def _mask(p):
    p = re.sub(r"\D", "", p or "")
    return f"{p[:2]}••••{p[-4:]}" if p else ""


async def usage(codes=None):
    """{board code: [selection rows]} — every room / Whole home that chose a board (VB1 'Use this vibe' and earlier board hearts)."""
    q = {"kind": {"$in": ["board", "poster", "gallery_vibe", "vibe"]}}
    out = {}
    async for r in db.card1_selections.find(q, {"_id": 0, "family_id": 1, "unit_id": 1, "key": 1, "room": 1, "at": 1, "planner": 1}):
        code = r["key"].split(":", 1)[-1].split("-v")[0] if r["key"].startswith(("board:", "poster:")) else None
        if code and (codes is None or code in codes):
            out.setdefault(code, []).append(r)
    return out


def can_search(user):
    return bool(user.get("sales_manager")) or user["role"] in ("Owner", "Designer", "Front desk")


async def family_usage(codes=None):
    """{board code: {(family_id, unit_id): [rows]}} — the Vibe search counting rule: a room / Whole home choice of that board by a family that still
    exists (hearts left by a deleted family are not usage), never a test-only board; one count per family flat."""
    use = await usage(codes)
    test = {b["code"] async for b in db.boards.find({"code": {"$in": list(use)}, "$or": [{"test_only": True}, {"name": {"$regex": "^uitest", "$options": "i"}}]},
                                                    {"_id": 0, "code": 1})}
    use = {c: rs for c, rs in use.items() if c not in test}  # test-only boards (Moonlight UVB1M, any uitest board) are never usage
    fids = {r["family_id"] for rs in use.values() for r in rs}
    live = {f["id"] async for f in db.projects.find({"id": {"$in": list(fids)}, "kind": "family"}, {"_id": 0, "id": 1})}
    out = {}
    for c, rs in use.items():
        for r in rs:
            if r["family_id"] in live:
                out.setdefault(c, {}).setdefault((r["family_id"], r["unit_id"]), []).append(r)
    return out


@router.get("/usage", summary="VB1: per-board usage count for the Studio board cards — the same counting rule as Vibe search (families that still exist, one per flat)")
async def get_usage(user=Depends(front)):
    if not can_search(user):
        raise AppError(403, "Only the Owner, Sales Managers, Designers and Front desk can see vibe usage")
    return {"usage": {c: len(v) for c, v in (await family_usage()).items()}}


@router.get("/search", summary="VB1 Vibe search (Studio): which families chose a vibe — by board name / code, style or colour; Front desk sees names and masked phones only")
async def search(q: str = "", style: str = "", colour: str = "", user=Depends(front)):
    sales = user.get("sales_manager") or user["role"] in ("Owner", "Designer")
    if not can_search(user):
        raise AppError(403, "Only the Owner, Sales Managers, Designers and Front desk can search vibes")
    ql, sl, cl = q.strip().lower(), style.strip().lower(), colour.strip().lower()
    hits = []
    for v in await merged():
        codes = {b["code"] for b in v["boards"]} | set(v["dupes"]) | {v["code"]}
        if ql and not (ql in (v["title"] or "").lower() or any(ql == c.lower() for c in codes) or ql in f"{v['style']} {v['section']}".lower()
                       or any(ql in (p.get("name") or "").lower() for p in v["palette"])):
            continue
        if sl and sl not in f"{v['style']} {v['section']}".lower():
            continue
        if cl and not any(cl in (p.get("name") or "").lower() or cl == (p.get("hex") or "").lower() for p in v["palette"]):
            continue
        hits.append((v, codes))
    use = await family_usage({c for _, cs in hits for c in cs})
    fids = {fid for _, cs in hits for c in cs for fid, _u in use.get(c, {})}
    fams = {f["id"]: f async for f in db.projects.find({"id": {"$in": list(fids)}, "kind": "family"}, {"_id": 0, "id": 1, "name": 1, "family": 1, "status": 1, "flats": 1, "vv.stage": 1})}
    out = []
    for v, cs in hits[:60]:
        by = {}
        for c in cs:
            for k, rs in use.get(c, {}).items():
                by.setdefault(k, []).extend(rs)
        fam_rows = []
        for (fid, uid), rs in by.items():
            f = fams.get(fid)
            if not f:  # hearts left by a family that no longer exists are not usage
                continue
            fl = next((x for x in f.get("flats") or [] if x.get("unit_id") == uid), {})
            row = {"family_id": fid, "name": f.get("name") or (f.get("family") or {}).get("name") or "Family", "phone": _mask((f.get("family") or {}).get("mobile"))}
            if sales:
                row.update({"flat": " · ".join(x for x in ((fl.get("project") or {}).get("name"), fl.get("label")) if x), "rooms": sorted({r.get("room") or "Whole home" for r in rs}),
                            "date": max(r.get("at") or "" for r in rs)[:10], "stage": (f.get("vv") or {}).get("stage") or f.get("status"), "profile": f"/families/{fid}"})
            fam_rows.append(row)
        out.append({**card(v), "usage": len(fam_rows), "families": sorted(fam_rows, key=lambda x: x.get("date") or "", reverse=True)})
    out.sort(key=lambda x: -x["usage"])
    return {"count": len(out), "results": out, "full": bool(sales)}
