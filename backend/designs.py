"""ID2 design catalogue: the InDesign styles collection now holds 24 numbered designs per level (MIN-01…24, MOD-01…24, LUX-01…24).
The 15 original styles are designs 01–05 (ids, recipes, looks, selections untouched); 57 new designs come from hand-written briefs (designs_briefs.py)."""
from typing import Optional

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field

import designs_briefs as B
from core import AppError, current_user, db, now_iso
from routes_studio import roles_only

router = APIRouter(prefix="/api/designs", tags=["designs (ID2)"], dependencies=[Depends(current_user)])
LEVEL = {"minimal": ("MIN", "Minimal"), "modern": ("MOD", "Modern"), "royal": ("LUX", "Luxe")}
SLOTS = ["living", "dining", "kitchen", "master_bedroom", "bedroom", "kids", "study", "pooja", "foyer", "balcony", "bath", "wardrobe_wall", "tv_wall", "ceiling"]
SLOT_LABEL = {"living": "Living", "dining": "Dining", "kitchen": "Kitchen", "master_bedroom": "Master bedroom", "bedroom": "Bedroom", "kids": "Kids room", "study": "Study",
              "pooja": "Pooja", "foyer": "Foyer", "balcony": "Balcony", "bath": "Bath", "wardrobe_wall": "Wardrobe wall", "tv_wall": "TV wall", "ceiling": "Ceiling"}
BEDROOMS = ("master_bedroom", "bedroom", "kids")
MIN_ROOMS = 6


def code_of(theme, n):
    return f"{LEVEL[theme][0]}-{n:02d}"


def label_of(d):
    """'Minimal 06' — the family's name for a design (plan §2.3)."""
    if not d or d.get("theme") not in LEVEL or not d.get("order"):
        return None
    return f"{LEVEL[d['theme']][1]} {d['order']:02d}"


def display_name(d):
    lab = label_of(d)
    return f"{lab} · {d['name']}" if lab else (d or {}).get("name")


def live_check(rooms):
    """REQ-681: Live needs ≥6 rooms with a picture, including living, a bedroom and a kitchen."""
    have = [s for s in SLOTS if rooms.get(s)]
    miss = []
    if "living" not in have:
        miss.append("Living")
    if not any(s in have for s in BEDROOMS):
        miss.append("Bedroom")
    if "kitchen" not in have:
        miss.append("Kitchen")
    if len(have) < MIN_ROOMS:
        miss.append(f"{MIN_ROOMS - len(have)} more room{'s' if MIN_ROOMS - len(have) > 1 else ''}")
    return ("Live" if not miss else "Draft"), miss


def _pal(s):
    return [{"name": n, "hex": h} for n, h in (x.split(":") for x in s.split("|"))]


def brief_doc(theme, n, row):
    name, story, pal, mats, mood, sig, kw = row
    pn = _pal(pal)
    return {"id": f"{theme}-{n}", "theme": theme, "order": n, "name": name, "story": [story, f"{LEVEL[theme][1]} {n:02d} · {mood.replace('|', ', ')}"],
            "palette": [p["hex"] for p in pn], "palette_named": pn, "materials": mats.split("|"), "mood_words": mood.split("|"), "signature": sig.split("|"),
            "keywords": kw.split("|"), "anchor": None, "editorial": None, "design_source": "brief"}


async def migrated_fields(st):
    """Design fields for one of the 15 original styles, read from its editorial board (nothing existing is overwritten)."""
    b = await db.boards.find_one({"code": st.get("editorial")}, {"_id": 0}) or {}
    roles = [r for r in (b.get("roles") or []) if isinstance(r, dict) and r.get("hex")]
    pn = [{"name": r.get("name") or r["hex"], "hex": r["hex"].upper()} for r in roles][:6] or [{"name": h, "hex": h} for h in st.get("palette", [])]
    sig = [x for x in [b.get("feature_wall")] + list(b.get("furniture") or [])[:2] if x]
    return {"palette_named": pn, "materials": list(b.get("materials") or [])[:5], "mood_words": list(b.get("mood_words") or [])[:4], "signature": sig[:3],
            "keywords": [b.get("name", st["name"]).lower()], "design_source": "migrated"}


async def ensure_designs():
    """Idempotent: add code / number / design fields to the 15 styles (only fields they do not have) and insert the 57 brief designs by id."""
    n_new = 0
    async for st in db.indesign_styles.find({"order": {"$lte": 5}}, {"_id": 0}):
        add = {"code": code_of(st["theme"], st["order"]), "number": st["order"]}
        if not st.get("materials"):
            add.update(await migrated_fields(st))
        add = {k: v for k, v in add.items() if k not in st}
        if add:
            await db.indesign_styles.update_one({"id": st["id"]}, {"$set": add})
    for theme, rows in B.ALL.items():
        for i, row in enumerate(rows, 6):
            d = brief_doc(theme, i, row)
            r = await db.indesign_styles.update_one({"id": d["id"]}, {"$setOnInsert": {**d, "code": code_of(theme, i), "number": i, "status": "Draft", "created_at": now_iso()}}, upsert=True)
            n_new += bool(r.upserted_id)
    return f"designs: {await db.indesign_styles.count_documents({})} ({n_new} new)"


async def ensure_poster_boards():
    """REQ-683: one anchor poster board per new design (type 'design', code = design code) for the MB1 engine; originals keep their editorial board."""
    n = 0
    async for d in db.indesign_styles.find({"order": {"$gte": 6}}, {"_id": 0}):
        doc = {"id": f"board-{d['code']}", "code": d["code"], "type": "design", "design_id": d["id"], "name": d["name"], "level": LEVEL[d["theme"]][1],
               "subtitle": f"{LEVEL[d['theme']][1]} {d['order']:02d}", "story": (d.get("story") or [""])[0], "mood_words": d.get("mood_words", []),
               "materials": d.get("materials", []), "roles": [{**c, "role": "main"} for c in d.get("palette_named", [])], "furniture": d.get("signature", []),
               "hero_room": "Living room", "status": "Approved", "hidden": True, "approved_levels": [d["theme"]], "images": [], "created_at": now_iso()}
        r = await db.boards.update_one({"id": doc["id"]}, {"$setOnInsert": doc}, upsert=True)
        n += bool(r.upserted_id)
        if not d.get("poster_board"):
            await db.indesign_styles.update_one({"id": d["id"]}, {"$set": {"poster_board": d["code"]}})
    return n


async def boot():
    import pictures_pack
    await db.design_events.create_index("id", unique=True)  # ID3.22: one indexed upsert per event
    await db.design_events.create_index("day")
    pack = await pictures_pack.import_designs()  # first: the pack's assigned designs win over the empty briefs
    note = await ensure_designs()
    await ensure_poster_boards()
    return f"{pack}; {note}"


def card(d, pics):
    rooms = d.get("rooms") or {}
    hero = pics.get(d.get("hero"))
    return {"id": d["id"], "code": d.get("code"), "number": d.get("number"), "label": label_of(d), "name": d["name"], "theme": d["theme"], "status": d.get("status", "Draft"),
            "story": (d.get("story") or [""])[0], "palette": d.get("palette_named") or [{"hex": h} for h in d.get("palette", [])], "hero": hero,
            "card_set": [pics[x] for x in d.get("card_set", []) if x in pics], "rooms": sum(bool(rooms.get(s)) for s in SLOTS), "missing": d.get("missing", []),
            "coherence": d.get("coherence"), "poster_board": d.get("poster_board") or d.get("editorial"),
            "mood_words": d.get("mood_words", []), "materials": d.get("materials", [])}


PIC_FIELDS = {"_id": 0, "id": 1, "source": 1, "asset_id": 1, "display": 1, "credit": 1, "licence": 1, "landing_url": 1, "room_class": 1, "width": 1, "height": 1, "focal": 1,
              "auto_approved": 1, "status": 1, "palette": 1, "bed_size": 1, "ai_label": 1, "title": 1, "hotspots": 1}


AREA_SLOT = {"living": "living", "dining": "dining", "kitchen": "kitchen", "master_bedroom": "master_bedroom", "bedroom": "bedroom", "kids": "kids", "kids_bedroom": "kids",
             "study": "study", "pooja": "pooja", "puja": "pooja", "foyer": "foyer", "balcony": "balcony", "bath": "bath", "bathroom": "bath", "toilet": "bath", "utility": "utility",
             "parents_bedroom": "bedroom", "guest_bedroom": "bedroom", "master_washroom": "bath", "common_washroom": "bath", "drawing": "living"}
VIEW_FIELDS = {"_id": 0, "id": 1, "source": 1, "asset_id": 1, "display": 1, "credit": 1, "licence": 1, "landing_url": 1, "room_class": 1, "width": 1, "height": 1, "focal": 1,
               "bed_size": 1, "ai_label": 1, "title": 1, "palette": 1, "hotspots": 1}


def alt_of(p, room=None, design=None):
    """ID3.21: alt text from the picture's metadata — own description, room, design number + style name (when shown for a design) and credit; ≤125 chars."""
    desc = desc_of(p, room)
    where = SLOT_LABEL.get(room) or (p.get("room_class") or "").replace("_", " ").capitalize()
    tail = [x for x in (where if where and where.lower() not in desc.lower() else None,
                        f"{label_of(design)} {design.get('name', '')}".strip() if design else None,
                        f"photo {(p.get('credit') or {}).get('name')}" if (p.get("credit") or {}).get("name") else None) if x]
    t = " · ".join([desc, *tail])
    while len(t) > 125 and tail:
        tail.pop()
        t = " · ".join([desc, *tail])
    return t if len(t) <= 125 else t[:t.rfind(" ", 0, 122)] + "…"


def desc_of(p, room=None):
    import re
    t = (p.get("title") or "").strip()
    if p.get("source") == "wikimedia":
        t = re.sub(r"\.(jpe?g|png|webp|tiff?)$", "", t, flags=re.I)
        t = re.sub(r"^(File:)?\s*[A-Z0-9_]*\s*(IMG|DSC|DSCF|P)[ _-]?\d+\s*[-–]?\s*", "", t).replace("_", " ")
    if p.get("source") == "pixabay" and t.count(",") >= 2:
        t = ", ".join([x.strip() for x in t.split(",") if x.strip()][:4])
    t = re.sub(r"\s+", " ", t).strip(" -–·")
    if len(t) < 4:
        t = SLOT_LABEL.get(room) or (p.get("room_class") or "Room").replace("_", " ")
    t = t[0].upper() + t[1:]
    return t if len(t) <= 125 else t[:t.rfind(" ", 0, 122)] + "…"


def view_pic(p, room=None):
    """Picture for family / staff views: own alt text (ID3.21), blur-up tone (ID3.19), reserved hotspots (ID3.18)."""
    pal = p.pop("palette", None) or []
    return {**p, "alt": alt_of(p, room), "tone": (pal[0] or {}).get("hex") if pal else None, "hotspots": p.get("hotspots") or []}


async def design_pictures(style_ids, area_types=None):
    """ID3 REQ-693/695: hero + room strip per design; with a family open only the slots of the family's own rooms (living hero always)."""
    want = {AREA_SLOT[a] for a in (area_types or []) if a in AREA_SLOT}
    ds = [d async for d in db.indesign_styles.find({"id": {"$in": list(style_ids)}}, {"_id": 0, "id": 1, "rooms": 1, "hero": 1, "theme": 1, "order": 1, "name": 1})]
    pics = {p["id"]: p async for p in db.pictures.find({"id": {"$in": [x for d in ds for v in (d.get("rooms") or {}).values() for x in v]},
                                                         "reported": {"$ne": True}, "status": {"$in": ["Approved", "Pre-approved"]}}, VIEW_FIELDS)}
    pics = {k: view_pic(v) for k, v in pics.items()}
    out = {}
    for d in ds:
        strip = [{"slot": s, "label": SLOT_LABEL[s], "picture": {**pics[x], "alt": alt_of(pics[x], s, d)}} for s in SLOTS for x in (d.get("rooms") or {}).get(s, [])[:1]
                 if x in pics and (not want or s in want or s == "living" or (s in BEDROOMS and want & set(BEDROOMS)))]
        hero = pics.get(d.get("hero"))
        out[d["id"]] = {"hero": hero and {**hero, "alt": alt_of(hero, "living", d)}, "strip": strip}
    return out


async def pic_map(ids):
    ids = [i for i in ids if i]
    return {p["id"]: {**p, "alt": alt_of(p), "tone": ((p.get("palette") or [{}])[0] or {}).get("hex"), "hotspots": p.get("hotspots") or []}
            async for p in db.pictures.find({"id": {"$in": ids}}, PIC_FIELDS)}


@router.get("", summary="Designs per level: number, name, status (Draft / Live), hero + 6-picture card set, rooms covered and what is missing")
async def list_designs(level: Optional[str] = None, status: Optional[str] = None, room: Optional[str] = None):
    if room and room not in SLOTS:
        raise AppError(400, "Unknown room")
    q = {"code": {"$exists": True}}
    if level:
        if level not in LEVEL:
            raise AppError(400, "Unknown level")
        q["theme"] = level
    if status:
        q["status"] = status
    ds = [d async for d in db.indesign_styles.find(q, {"_id": 0}).sort([("theme", 1), ("order", 1)])]
    rp = {d["id"]: ((d.get("rooms") or {}).get(room) or [None])[0] for d in ds} if room else {}
    pics = await pic_map({x for d in ds for x in [d.get("hero")] + list(d.get("card_set") or [])} | set(rp.values()))
    out = [{**card(d, pics), **({"room_picture": pics.get(rp[d["id"]])} if room else {})} for d in ds]  # ID3.05 room-first browse
    counts = {t: {"live": await db.indesign_styles.count_documents({"theme": t, "code": {"$exists": True}, "status": "Live"}),
                  "draft": await db.indesign_styles.count_documents({"theme": t, "code": {"$exists": True}, "status": {"$ne": "Live"}})} for t in LEVEL}
    return {"designs": out, "counts": counts, "levels": [{"code": t, "label": v[1], "prefix": v[0]} for t, v in LEVEL.items()]}


@router.get("/coverage", summary="Coverage report: Live designs per level with ≥6 room pictures, shared heroes, picture reuse")
async def coverage():
    ds = [d async for d in db.indesign_styles.find({"code": {"$exists": True}}, {"_id": 0, "id": 1, "theme": 1, "status": 1, "rooms": 1, "hero": 1, "missing": 1, "code": 1})]
    heroes, uses = {}, {}
    for d in ds:
        if d.get("hero"):
            heroes.setdefault(d["hero"], []).append(d["code"])
        for x in {p for v in (d.get("rooms") or {}).values() for p in v}:
            uses[x] = uses.get(x, 0) + 1
    per = {t: {"live": 0, "draft": 0, "live_with_6": 0} for t in LEVEL}
    for d in ds:
        n = sum(bool((d.get("rooms") or {}).get(s)) for s in SLOTS)
        k = "live" if d.get("status") == "Live" else "draft"
        per[d["theme"]][k] += 1
        per[d["theme"]]["live_with_6"] += k == "live" and n >= MIN_ROOMS
    shapes, rooms = {}, {s: 0 for s in SLOTS}
    async for d in db.indesign_styles.find({"code": {"$exists": True}}, {"_id": 0, "kitchen_shape": 1, "rooms": 1}):
        shapes[d.get("kitchen_shape") or "none"] = shapes.get(d.get("kitchen_shape") or "none", 0) + 1
        for s in SLOTS:
            rooms[s] += bool((d.get("rooms") or {}).get(s))
    return {"kitchen_shapes": shapes, "rooms_covered": rooms, "levels": per, "shared_heroes": [{"picture_id": k, "designs": v} for k, v in heroes.items() if len(v) > 1], "max_uses": max(uses.values(), default=0),
            "over_3": sum(v > 3 for v in uses.values()), "pictures_used": len(uses),
            "drafts": [{"code": d["code"], "missing": d.get("missing", [])} for d in ds if d.get("status") != "Live"]}


class EventIn(BaseModel):
    design_id: str = Field(max_length=40)
    picture_id: Optional[str] = Field(default=None, max_length=40)
    kind: str = Field(pattern="^(open|picture)$", description="open = the design viewer was opened; picture = one picture was shown")
    family_id: Optional[str] = Field(default=None, max_length=40, description="Family being presented (only used to tag DEMO families; not stored)")


async def record(design_id, picture_id, kind, where, demo=False):
    """ID3.22: daily counters per design and picture (no personal data); DEMO-family events are counted separately."""
    day = now_iso()[:10]
    await db.design_events.update_one({"id": f"{design_id}:{picture_id or '-'}:{kind}:{where}:{day}{':demo' if demo else ''}"},
                                      {"$setOnInsert": {"design_id": design_id, "picture_id": picture_id, "kind": kind, "where": where, "day": day, **({"demo": True} if demo else {})},
                                       "$inc": {"n": 1}}, upsert=True)


async def check_event(design_id, picture_id, live_only):
    d = await db.indesign_styles.find_one({"id": design_id, "code": {"$exists": True}, **({"status": "Live"} if live_only else {})}, {"_id": 0, "rooms": 1})
    if not d or (picture_id and picture_id not in {x for v in (d.get("rooms") or {}).values() for x in v}):
        raise AppError(404, "No such design picture")


@router.post("/events", summary="ID3.22: record a design view or a picture view in Present / staff (counters only)")
async def staff_event(b: EventIn):
    await check_event(b.design_id, b.picture_id, False)
    demo = bool(b.family_id and await db.projects.find_one({"id": b.family_id, "demo": True}, {"_id": 1}))
    await record(b.design_id, b.picture_id, b.kind, "present", demo)
    return {"ok": True}


owner_only = roles_only(["Owner"], "Only the owner can see design analytics")


@router.get("/analytics", summary="Owner report (ID3.22): views and hearts per design and per picture (Present + public website), last N days; DEMO data excluded unless include_demo")
async def analytics(days: int = 30, include_demo: Optional[bool] = None, user=Depends(owner_only)):
    from datetime import datetime, timedelta, timezone

    import demo as DM
    inc = (await DM.settings()).get("include_demo", False) if include_demo is None else include_demo
    nodemo = {} if inc else {"demo": {"$ne": True}}
    since = (datetime.now(timezone.utc) - timedelta(days=max(1, min(days, 365)))).isoformat()[:10]
    per, pics = {}, {}
    async for e in db.design_events.find({"day": {"$gte": since}, **nodemo}, {"_id": 0}):
        r = per.setdefault(e["design_id"], {"views": 0, "picture_views": 0, "public_views": 0, "loves": 0, "picture_hearts": 0})
        r["views" if e["kind"] == "open" else "picture_views"] += e["n"]
        r["public_views"] += e["n"] if e["where"] == "public" and e["kind"] == "open" else 0
        if e.get("picture_id") and e["kind"] == "picture":
            pics.setdefault(e["picture_id"], {"picture_id": e["picture_id"], "design_id": e["design_id"], "views": 0, "hearts": 0})["views"] += e["n"]
    async for f in db.projects.find({"kind": "family", "sels": {"$exists": True}, **nodemo}, {"_id": 0, "sels": 1}):
        for sel in (f.get("sels") or {}).values():
            for sid, v in (sel.get("reactions") or {}).items():
                if v == "love":
                    per.setdefault(sid, {"views": 0, "picture_views": 0, "public_views": 0, "loves": 0, "picture_hearts": 0})["loves"] += 1
            for key, v in (sel.get("pic_reactions") or {}).items():
                pid = v.get("picture_id") or key
                if v.get("value") == "love" and v.get("style_id"):
                    per.setdefault(v["style_id"], {"views": 0, "picture_views": 0, "public_views": 0, "loves": 0, "picture_hearts": 0})["picture_hearts"] += 1
                    pics.setdefault(pid, {"picture_id": pid, "design_id": v["style_id"], "views": 0, "hearts": 0})["hearts"] += 1
    ds = {d["id"]: d async for d in db.indesign_styles.find({"id": {"$in": list(per)}, "code": {"$exists": True}}, {"_id": 0, "id": 1, "code": 1, "name": 1, "theme": 1, "order": 1})}
    rows = sorted([{"design_id": k, "code": ds[k]["code"], "label": label_of(ds[k]), "name": ds[k]["name"], **v} for k, v in per.items() if k in ds],
                  key=lambda x: -(x["views"] + x["picture_views"] + 3 * (x["loves"] + x["picture_hearts"])))
    top = sorted(pics.values(), key=lambda x: -(x["hearts"] * 3 + x["views"]))[:24]
    pm = await pic_map([x["picture_id"] for x in top])
    top = [{**x, "picture": pm.get(x["picture_id"]), "code": (ds.get(x["design_id"]) or {}).get("code")} for x in top if x["picture_id"] in pm]
    return {"since": since, "include_demo": inc, "designs": rows, "pictures": top, "totals": {k: sum(r[k] for r in rows) for k in ("views", "picture_views", "public_views", "loves", "picture_hearts")}}


class HotspotIn(BaseModel):
    x: float = Field(ge=0, le=1)
    y: float = Field(ge=0, le=1)
    item_key: Optional[str] = Field(default=None, max_length=60)
    label: Optional[str] = Field(default=None, max_length=60)


class HotspotsIn(BaseModel):
    hotspots: list[HotspotIn] = Field(max_length=12)


curator = roles_only(["Owner", "Designer"], "Only the owner or a designer can place hotspots")


@router.put("/pictures/{pid}/hotspots", summary="ID3.18: reserved hotspot positions on a picture (x / y 0–1, optional catalogue item); the editor comes in ID5")
async def put_hotspots(pid: str, b: HotspotsIn, user=Depends(curator)):
    if not await db.pictures.find_one({"id": pid}, {"_id": 1}):
        raise AppError(404, "No such picture")
    hs = [{**h.model_dump(), "by": user["name"], "at": now_iso()} for h in b.hotspots]
    await db.pictures.update_one({"id": pid}, {"$set": {"hotspots": hs}})
    return {"picture_id": pid, "hotspots": hs}


@router.get("/{code}", summary="Staff design page: every room picture with credit, palette, materials, signature, anchor poster and price range per flat type")
async def design_page(code: str):
    d = await db.indesign_styles.find_one({"code": code.upper()}, {"_id": 0, "clip_text": 0})
    if not d:
        raise AppError(404, "No such design")
    rooms = d.get("rooms") or {}
    pics = await pic_map([x for v in rooms.values() for x in v])
    poster_code = d.get("poster_board") or d.get("editorial")
    from posters import current_render
    board = poster_code and await db.boards.find_one({"code": poster_code, "type": {"$in": ["editorial", "design"]}}, {"_id": 0})
    r = board and await current_render(board)  # an outdated poster is hidden until re-rendered
    render = r and {k: r.get(k) for k in ("id", "asset_id", "version", "rendered_at")}
    from looks import look_price
    prices = []
    async for p in db.packages.find({"style_id": d["id"], "active_rev": {"$ne": None}}, {"_id": 0, "id": 1, "layout_id": 1}).limit(200):  # REQ-685: via the price engine
        if len(prices) >= 12:
            break
        lay = await db.layouts.find_one({"id": p["layout_id"]}, {"_id": 0, "code": 1, "key": 1, "name": 1, "site_id": 1})
        site = await db.sites.find_one({"id": (lay or {}).get("site_id")}, {"_id": 0, "name": 1}) or {}
        if (site.get("name") or "").startswith("tscheck") or sum(x["society"] == site.get("name") for x in prices) >= 4:  # skip test residue; spread over societies
            continue
        t = (await look_price(p["id"]))["total"]
        prices.append({"flat_type": (lay or {}).get("code") or (lay or {}).get("key"), "flat_name": (lay or {}).get("name"), "society": site.get("name"),
                       "package_id": p["id"], "low": t["low"], "high": t["high"]})
    return {**card(d, {**pics, **(await pic_map([d.get("hero")] + list(d.get("card_set") or [])))}), "story": d.get("story"), "materials": d.get("materials", []),
            "mood_words": d.get("mood_words", []), "signature": d.get("signature", []), "keywords": d.get("keywords", []),
            "room_pictures": [{"slot": s, "label": SLOT_LABEL[s], "pictures": [{**pics[x], "coherence": (d.get("scores") or {}).get(x)} for x in rooms.get(s, []) if x in pics]} for s in SLOTS],
            "poster": {"board": poster_code, "render": render}, "prices": sorted(prices, key=lambda x: x.get("flat_type", "")), "display_name": display_name(d)}


async def ensure_recipes():
    """REQ-684: room recipes for the new designs with the existing recipe engine (level-approved catalogue items; each design's kitchen offset so kitchens differ)."""
    from looks import RECIPES, slot_q
    from packages import eligible
    areas = {a["code"]: a async for a in db.area_types.find({}, {"_id": 0})}
    n = 0
    async for sty in db.indesign_styles.find({"order": {"$gte": 6}}, {"_id": 0, "id": 1, "theme": 1, "order": 1}):
        for ai, (area, recipe) in enumerate(RECIPES.items()):
            rid = f"{sty['id']}:{area}"
            if area not in areas or await db.room_styles.find_one({"id": rid}, {"_id": 1}):
                continue
            slots = []
            for si, s in enumerate(recipe):
                s = {**s, "included": None}
                ok, _ = await eligible(slot_q(s, areas[area]), sty["theme"])
                if ok:
                    s["included"] = {"item_key": ok[(sty["order"] - 1 + (0 if si == 0 else si * 2 + ai)) % len(ok)]["key"], "variant_id": None}
                slots.append(s)
            await db.room_styles.insert_one({"id": rid, "style_id": sty["id"], "theme": sty["theme"], "area_type": area, "version": 1, "slots": slots, "cover_asset": None,
                                             "updated_by": "ID2 designs", "updated_at": now_iso()})
            n += 1
    return n


async def ensure_looks(by="ID2 designs"):
    """REQ-684: looks for every flat type that already has looks × every Live design (existing generate_look; drafts activated only when complete)."""
    from looks import activate_rev, ensure_draft, gen_context, generate_look, reasons_of, styles_of
    sts = [s for s in await styles_of(live=True)]
    ctx = {s["id"]: await gen_context(s) for s in sts}
    made = act = 0
    for lid in await db.packages.distinct("layout_id"):
        lay = await db.layouts.find_one({"id": lid}, {"_id": 0})
        lr = lay and await db.layout_revs.find_one({"layout_id": lid, "rev": lay["current_rev"]}, {"_id": 0})
        if not lr:
            continue
        for st in sts:
            res = await generate_look(lay, lr, st, by, ctx[st["id"]])
            if res["result"] != "created":
                continue
            made += 1
            p = await db.packages.find_one({"id": res["package_id"]}, {"_id": 0})
            r = await ensure_draft(p, by)
            if not reasons_of(r, {x["id"]: x for x in lr["rooms"]}) and not await activate_rev(r, by):
                act += 1
    return {"created": made, "activated": act}


public_router = APIRouter(prefix="/api/public/designs", tags=["public designs (ID3)"])
PUB_LEVEL = {"minimal": "minimal", "modern": "modern", "luxe": "royal", "min": "minimal", "mod": "modern", "lux": "royal"}


def pub_pic(p, room=None, design=None):
    """Public picture: Unsplash hotlinked with credit; stored copies through the gated public picture route (assets stay Private)."""
    if p["source"] == "unsplash":
        src, thumb = (p.get("display") or {}).get("src"), (p.get("display") or {}).get("thumb")
    else:
        src, thumb = f"/api/public/designs/picture/{p['id']}/large", f"/api/public/designs/picture/{p['id']}/card"
    return {k: p.get(k) for k in ("id", "source", "credit", "licence", "landing_url", "room_class", "ai_label")} | {"src": src, "thumb": thumb, "alt": alt_of(p, room, design),
                                                                                                                "tone": ((p.get("palette") or [{}])[0] or {}).get("hex")}


@public_router.get("/picture/{pid}/{variant}", summary="Stored copy of a picture used by a Live design (assets stay Private; this route is the rights gate, ID1 Q-434)")
async def public_picture(pid: str, variant: str, request: Request, token: Optional[str] = None):
    import web2
    from fastapi import Response
    if not await web2.staff_or_tv(request, token):  # WEB2: design pictures only for signed-in staff or the paired TV (?token=)
        raise AppError(404, "No such picture")
    from starlette.concurrency import run_in_threadpool
    from storage import get_object
    if variant not in ("thumb", "card", "large"):
        raise AppError(404, "No such picture")
    p = await db.pictures.find_one({"id": pid, "status": {"$in": ["Approved", "Pre-approved"]}, "reported": {"$ne": True}, "asset_id": {"$exists": True}}, {"_id": 0, "asset_id": 1})
    used = p and await db.indesign_styles.find_one({"status": "Live", "$or": [{f"rooms.{s}": pid} for s in SLOTS]}, {"_id": 1})
    if not used:
        raise AppError(404, "No such picture")
    a = await db.assets.find_one({"id": p["asset_id"]}, {"_id": 0, "variants": 1})
    v = ((a or {}).get("variants") or {}).get(variant) or ((a or {}).get("variants") or {}).get("large")
    if not v:
        raise AppError(404, "No such picture")
    data, ct = await run_in_threadpool(get_object, v["path"])
    return Response(content=data, media_type=ct or "image/jpeg", headers={"Cache-Control": "private, max-age=86400"})


@public_router.get("/{code}", summary="Public design page (ID3 REQ-700): Live designs only — number, name, story, palette, materials and every room picture with credit")
async def public_design(code: str):
    c = code.lower()
    m = c.split("-")
    if len(m) == 2 and m[0] in PUB_LEVEL and m[1].isdigit():
        q = {"theme": PUB_LEVEL[m[0]], "order": int(m[1])}
    else:
        raise AppError(404, "No such design")
    d = await db.indesign_styles.find_one({**q, "status": "Live"}, {"_id": 0})
    if not d:
        raise AppError(404, "No such design")
    pics = await pic_map([x for v in (d.get("rooms") or {}).values() for x in v])
    rooms = [{"slot": s, "label": SLOT_LABEL[s], "picture": pub_pic(pics[x], s, d)} for s in SLOTS for x in (d.get("rooms") or {}).get(s, [])[:1] if x in pics]
    others = [x async for x in db.indesign_styles.find({"theme": d["theme"], "status": "Live", "id": {"$ne": d["id"]}}, {"_id": 0, "theme": 1, "order": 1, "name": 1, "hero": 1}).sort("order", 1).limit(6)]
    hp = await pic_map([x.get("hero") for x in others])
    same = [{"code": f"{LEVEL[x['theme']][1].lower()}-{x['order']:02d}", "label": label_of(x), "name": x["name"], "hero": pub_pic(hp[x["hero"]], "living", x) if x.get("hero") in hp else None} for x in others]
    return {"code": d["code"], "slug": f"{LEVEL[d['theme']][1].lower()}-{d['order']:02d}", "label": label_of(d), "name": d["name"], "level": LEVEL[d["theme"]][1],
            "story": (d.get("story") or [""])[0], "palette": d.get("palette_named") or [], "materials": d.get("materials", []), "rooms": rooms, "more": same}


class PublicViewIn(BaseModel):
    picture_id: Optional[str] = Field(default=None, max_length=40)


@public_router.post("/{code}/view", summary="ID3.22: count a public design page view (no picture) or one picture shown in its viewer — Live designs only")
async def public_view(code: str, b: PublicViewIn):
    d = await public_design(code)
    st = await db.indesign_styles.find_one({"code": d["code"]}, {"_id": 0, "id": 1})
    await check_event(st["id"], b.picture_id, True)
    await record(st["id"], b.picture_id, "picture" if b.picture_id else "open", "public")
    return {"ok": True}
