"""PRES3 — Customise with every library (REQ-832..836), on/off toggles, + Add and custom items (REQ-837..841), Finishing touches in Review (REQ-842..845). Free: no AI call."""
import re
import time
from typing import Optional

from fastapi import APIRouter, Depends, File, UploadFile
from fastapi.concurrency import run_in_threadpool

import selection as SEL
from core import AppError, db, now_iso
from families import front, get_family
from packages import compatible, specs, uid

router = APIRouter(prefix="/api", tags=["PRES3 customise with every library"])
SOURCE = {"wholeflat": "Interior Library", "concept": "VV concept design", "studio": "Design studio", "ceiling": "Ceiling library", "free": "Free starter library"}
LEVELS = {"minimal": "Minimal", "modern": "Modern", "royal": "Luxe"}
JUNK = re.compile(r"^\s*$|^(test|tscheck)", re.I)
REF_FAMILY = {"Sofa sets": ("sofas", "Sofas & Sectionals"), "Wardrobes": ("wardrobes", "Full-Wall Wardrobes"), "Ceilings": ("falseceiling", "False ceiling"),
              "Puja": ("mandir", "Pooja & Mandir Designs"), "Lighting": ("lighting", "Lighting")}
STORAGE = {"wardrobes", "loftwardrobes", "shoe", "display", "crockery", "media", "kitchenrun", "pantry", "utilitycabinet", "cornercabinet", "sinkcabinet", "bathvanity",
           "bathmirror", "bathlinen", "balconycabinet", "appliance", "dresser"}
TOUCH_GROUP = {"pillows": "Soft furnishings", "blanketthrows": "Soft furnishings", "sheetsduvets": "Soft furnishings", "bedspreads": "Soft furnishings", "bedrunners": "Soft furnishings",
               "slipcovers": "Soft furnishings", "sofacushions": "Soft furnishings", "upholstery": "Soft furnishings", "lighting": "Lighting", "trolley": "Accessories",
               "smartstorage": "Small storage", "ottoman": "Small storage", "bathlinen": "Small storage", "decor": "Decor"}
TOUCHES = {"bed": ["sheetsduvets", "bedspreads", "pillows", "blanketthrows", "bedrunners", "lighting"], "living": ["sofacushions", "pillows", "blanketthrows", "ottoman", "lighting"],
           "dining": ["trolley", "lighting"], "kitchen": ["smartstorage", "smartstorage"], "study": ["lighting", "pillows"], "balcony": ["pillows", "blanketthrows"],
           "foyer": ["lighting"], "bath": ["bathlinen"]}
GAP_MIN = 30
NO_SIZE = "Size to be confirmed"
_cache = {}


def cached(key, ttl=120):
    hit = _cache.get(key)
    return hit[1] if hit and time.time() - hit[0] < ttl else None


def remember(key, v):
    _cache[key] = (time.time(), v)
    return v


def group_of(family):
    return "Finishing touches" if family in TOUCH_GROUP else "Storage" if family in STORAGE else "Furniture"


def area_kind(at):
    at = at or ""
    return ("bed" if "bedroom" in at or at == "servant_room" else "living" if at in ("living", "drawing") else "bath" if "washroom" in at or at == "powder_room"
            else "balcony" if at in ("balcony", "terrace") else at if at in TOUCHES else None)


# ---------- every product source, as one item shape ----------
def ref_item(r):
    fam, name = REF_FAMILY[r["area"]]
    lv = (r.get("suggested_theme") or "").lower().replace("luxe", "royal")
    return {"key": f"ref:{r['code']}", "title": r["name"], "hero_asset": r.get("asset_id"), "family": fam, "family_name": name, "finish": None, "source": "free",
            "approved_themes": [lv] if lv in LEVELS else [], "status": "reference", "dimension_text": None, "reference": True}


async def refs():
    got = cached("refs", 600)
    if got is None:
        got = remember("refs", [ref_item(r) async for r in db.free_refs.find({"kind": "room", "area": {"$in": list(REF_FAMILY)}}, {"_id": 0}).sort("code", 1)])
    return got


async def lib_items(keys, fields=None):
    keys = [k for k in keys if k]
    out = {i["key"]: i async for i in db.items.find({"key": {"$in": [k for k in keys if not k.startswith("ref:")]}}, fields or SEL.ITEM_FIELDS)}
    if any(k.startswith("ref:") for k in keys):
        out.update({r["key"]: r for r in await refs() if r["key"] in keys})
    return out


LIVE = {"status": {"$ne": "draft"}, "category_retired": {"$ne": True}}
FIELDS = {**SEL.ITEM_FIELDS, "source": 1, "dimension_text": 1, "form": 1, "status": 1, "search_text": 1}


async def family_items(families):
    out = [i async for i in db.items.find({"family": {"$in": list(families)}, **LIVE}, FIELDS).sort("key", 1) if not JUNK.match(i.get("title") or "")]
    return out + [r for r in await refs() if r["family"] in families]


# ---------- FIT1 fit for an option (REQ-834) ----------
async def caps_for(c):
    import fit
    lid = c["lay"]["id"]
    d = await db.fit_layouts.find_one({"layout_id": lid}, {"_id": 0, "rooms": 1, "rev": 1, "sig": 1, "built_at": 1, "has_sizes": 1})
    if await fit.stale(lid, d):
        fit.build_soon(lid)  # never block the meeting on a rebuild: use the stored fit, refresh in the background
    if not d or not d.get("has_sizes"):
        return {}
    key = ("caps", lid, d.get("sig"), d.get("built_at"))
    return cached(key, 900) or remember(key, await fit.room_caps(d["rooms"]))


def width_mm(i, spec):
    if (spec or {}).get("width_mm"):
        return spec["width_mm"]
    t = i.get("dimension_text") or ""
    m = None if t.startswith("Mattress") else re.search(r"\b(\d{2,3})\s*[×x]\s*\d{2,3}", t)
    return int(m.group(1)) * 10 if m else None


def bed_of(i, spec):
    m = re.search(r"Mattress\s+(\d+)\s*[×x]", i.get("dimension_text") or "")
    w = int(m.group(1)) if m else ((spec or {}).get("width_mm") or 0) / 10 - 15 if (spec or {}).get("width_mm") else None
    if not w:
        return None
    return "king" if w >= 175 else "queen" if w >= 145 else "4-foot" if w >= 115 else "single"


def fit_check(slot, i, spec, cap, room):
    """→ (state, note): 'fits' | 'tbc' (no size: shown with 'Size to be confirmed') | 'no' (hidden, breaks FIT1)."""
    import fit
    fams = set(slot.get("families") or [i["family"]])
    wall = max(room.get("L") or 0, room.get("W") or 0) * 304.8
    known = False
    if fams & {"beds", "bframe"} and "bed" in cap:
        b = bed_of(i, spec)
        if b:
            known = True
            if cap["bed"] < fit.BED_ORDER.index(b):
                return "no", f"{b} bed does not fit — up to {fit.BED_ORDER[cap['bed']] if cap['bed'] >= 0 else 'a smaller'} bed"
    t = f"{i.get('title', '')} {i.get('form') or ''}".lower()
    if "sofas" in fams and "sofa" in cap and re.search(r"l-shape|sectional|corner|chaise|2-seater|two-seater|loveseat", t):
        known = True
        if fit.sofa_kind(i) not in cap["sofa"]:
            return "no", f"{fit.sofa_kind(i)} does not fit"
    if "kitchen" in cap and fit.kitchen_kind(i) and fams & {"kitchenrun"}:
        known = True
        if fit.kitchen_kind(i) not in cap["kitchen"]:
            return "no", f"{fit.kitchen_kind(i)} kitchen does not fit"
    if i["family"] == "wardrobes" and cap.get("wardrobe") is False:
        return "no", "No floor wardrobe fits — loft storage instead"
    w = width_mm(i, spec)
    if w:
        known = True
        if wall and w > wall:
            return "no", f"{round(w / 304.8, 1)} ft wide — wider than the room's longest wall"
    return ("fits", None) if known else ("tbc", NO_SIZE)


async def mark_fit(c, rev, room_id, lines):
    """The design's own pick can be too big for this flat's room: say so on the line (FIT1 rules), so staff pick a fitting option."""
    keys = [(l.get("item") or {}).get("key") for l in lines]
    its = await lib_items(keys, FIELDS)
    sp = await specs(k for k in keys if k)
    cap = (await caps_for(c)).get(room_id, {})
    room = c["rooms"].get(room_id) or {}
    for l in lines:
        i = its.get((l.get("item") or {}).get("key"))
        if i and not l["retained"]:
            state, note = fit_check({"families": l["families"]}, i, sp.get(i["key"]), cap, room)
            if state == "no":
                l["fit_warning"] = f"Too big for this room: {note}"


def option(i, t, spec, state, note, theme, favs, slot=None):
    lv = [x for x in i.get("approved_themes") or [] if x in LEVELS]
    return {"key": i["key"], "title": i["title"], "hero_asset": i.get("hero_asset"), "family_name": i.get("family_name"), "finish": i.get("finish"), "colours": t["colours"],
            "materials": t["materials"], "levels": lv, "level_label": " · ".join(LEVELS[x] for x in lv) or ("Reference design" if i.get("reference") else "Level not reviewed"),
            "source": SOURCE.get(i.get("source"), "Interior Library"), "fit": state, "size_note": note or (f"{round(width_mm(i, spec) / 304.8, 1)} ft wide" if width_mm(i, spec) else None),
            "check_fit": "width" in compatible(slot or {}, spec), "favourite": i["key"] in favs, "match": theme in lv}


async def options(c, rev, room_id, slot_id, q="", level="", colour="", material=""):
    s = SEL.find_slot(rev, room_id, slot_id)
    room = c["rooms"].get(room_id) or {}
    items = await family_items(s.get("families") or [])
    sp = await specs(i["key"] for i in items)
    cap = (await caps_for(c)).get(room_id, {})
    favs = {x["item_key"] for x in c["sel"]["favourites"] if x.get("room_id") == room_id}
    matches, more, hidden = [], [], []
    for i in items:
        state, note = fit_check(s, i, sp.get(i["key"]), cap, room)
        if state == "no":
            hidden.append({"title": i["title"], "reason": note})
            continue
        t = SEL.tag_item(i, sp.get(i["key"]))
        o = option(i, t, sp.get(i["key"]), state, note, rev["theme"], favs, s)
        if q and q.lower() not in f"{i['title']} {i.get('finish') or ''} {i.get('family_name') or ''}".lower():
            continue
        if (level == "unreviewed" and o["levels"]) or (level and level != "unreviewed" and level not in o["levels"]):
            continue
        if (colour and not set(colour.split(",")) & set(t["colours"])) or (material and material not in t["materials"]):
            continue
        (matches if o["match"] else more).append(o)
    key = lambda x: (not x["favourite"], x["fit"] != "fits", x["key"])  # noqa: E731
    matches.sort(key=key)
    more.sort(key=lambda x: (not x["favourite"], x["source"] == SOURCE["free"], x["fit"] != "fits", x["key"]))
    return s, matches, more, hidden


@router.get("/families/{fid}/customise/options", summary="PRES3: a slot's options from every product source — 'Matches this design' first, then 'More from our library'; only options that fit the room (FIT1); level / colour / material filters + search")
async def slot_options(fid: str, room_id: str, slot_id: str, unit_id: Optional[str] = None, q: str = "", level: str = "", colour: str = "", material: str = "", user=Depends(front)):
    t0 = time.perf_counter()
    c = await SEL.context(fid, unit_id)
    rev = await SEL.chosen_rev(c["sel"])
    if not rev:
        raise AppError(400, "Choose an InDesign style first")
    s, matches, more, hidden = await options(c, rev, room_id, slot_id, q, level, colour, material)
    return {"slot": {"id": s["id"], "name": s["name"]}, "room": (c["rooms"].get(room_id) or {}).get("name"), "matches": matches, "more": more, "count": len(matches) + len(more),
            "hidden": len(hidden), "hidden_examples": hidden[:4], "levels": [{"value": k, "label": v} for k, v in LEVELS.items()] + [{"value": "unreviewed", "label": "Level not reviewed"}],
            "colours": SEL.COLOURS, "materials": SEL.MATERIALS, "seconds": round(time.perf_counter() - t0, 3)}


# ---------- Finishing touches (REQ-842) ----------
async def touch_pool(family):
    got = cached(("pool", family), 300)
    if got is None:
        got = remember(("pool", family), await family_items([family]))
    return got


async def touches_for(c, rev, room_id, idx):
    room = c["rooms"].get(room_id) or {}
    kind = area_kind(room.get("area_type"))
    r = next((x for x in rev["rooms"] if x["room_id"] == room_id), None)
    have = {f for s in (r or {}).get("slots", []) for f in s.get("families", [])}
    added = await lib_items([e["item_key"] for e in c["sel"]["extras"].get(room_id, [])], {"_id": 0, "key": 1, "family": 1})
    have |= {i["family"] for i in added.values()}  # a family the room already added is not suggested again (no double pricing)
    out, used = [], set(added)
    for n, fam in enumerate(TOUCHES.get(kind) or []):
        if fam in have:
            continue
        pool = sorted(await touch_pool(fam), key=lambda i: (rev["theme"] not in (i.get("approved_themes") or []), i["key"]))
        pool = [i for i in pool if i["key"] not in used]
        if not pool:
            continue
        best = [i for i in pool if rev["theme"] in (i.get("approved_themes") or [])] or pool
        i = best[(idx + n) % len(best)]
        used.add(i["key"])
        out.append({"key": f"touch:{room_id}:{fam}:{n}", "family": fam, "group": TOUCH_GROUP[fam], "item_key": i["key"],
                    "item": {k: i.get(k) for k in ("key", "title", "hero_asset", "family_name")}, "source": SOURCE.get(i.get("source"), "Interior Library")})
    return out


async def all_touches(c, rev):
    key = ("touches", c["u"]["id"], rev["id"], tuple(sorted((k, v.get("scope"), v.get("area_type")) for k, v in c["rooms"].items())),
           tuple(sorted((rid, e["item_key"]) for rid, ex in c["sel"]["extras"].items() for e in ex)))
    got = cached(key, 120)
    if got is None:
        rids = [r["room_id"] for r in rev["rooms"] if (c["rooms"].get(r["room_id"]) or {}).get("scope", "in") == "in"]
        got = remember(key, {rid: await touches_for(c, rev, rid, i) for i, rid in enumerate(rids)})
    return got


# ---------- + Add from every library (REQ-839) ----------
@router.get("/families/{fid}/catalogue", summary="PRES3 '+ Add': categories from every library, or items of one category / a search (e.g. 'fridge') — with fit for the room")
async def catalogue(fid: str, room_id: str, unit_id: Optional[str] = None, family: str = "", q: str = "", user=Depends(front)):
    c = await SEL.context(fid, unit_id)
    room = c["rooms"].get(room_id) or {}
    if not family and not q:
        cats = cached("cats", 300)
        if cats is None:
            rows = await db.items.aggregate([{"$match": LIVE}, {"$group": {"_id": {"f": "$family", "n": "$family_name"}, "n": {"$sum": 1}}}]).to_list(200)
            ref_n = {}
            for r in await refs():
                ref_n[(r["family"], r["family_name"])] = ref_n.get((r["family"], r["family_name"]), 0) + 1
            merged = {(x["_id"]["f"], x["_id"]["n"]): x["n"] for x in rows if x["_id"]["f"] != "studio"}
            for k, n in ref_n.items():
                merged[k] = merged.get(k, 0) + n
            cats = remember("cats", sorted(({"family": f, "name": n, "count": v, "group": group_of(f)} for (f, n), v in merged.items()), key=lambda x: x["name"]))
        return {"categories": cats}
    if family:
        items = await family_items([family])
    else:
        rx = re.escape(q.strip())
        items = [i async for i in db.items.find({"$or": [{"title": {"$regex": rx, "$options": "i"}}, {"search_text": {"$regex": rx, "$options": "i"}}, {"family_name": {"$regex": rx, "$options": "i"}}], **LIVE}, FIELDS).limit(120)
                 if not JUNK.match(i.get("title") or "") and i["family"] != "studio"] + [r for r in await refs() if q.lower() in f"{r['title']} {r['family_name']}".lower()]
    sp = await specs(i["key"] for i in items if not i["key"].startswith("ref:"))
    cap = (await caps_for(c)).get(room_id, {})
    rev = await SEL.chosen_rev(c["sel"])
    out, hidden = [], 0
    for i in items:
        state, note = fit_check({"families": [i["family"]]}, i, sp.get(i["key"]), cap, room)
        if state == "no":
            hidden += 1
            continue
        out.append(option(i, SEL.tag_item(i, sp.get(i["key"])), sp.get(i["key"]), state, note, (rev or {}).get("theme"), set()))
    out.sort(key=lambda x: (not x["match"], x["key"]))
    return {"items": out, "count": len(out), "hidden": hidden, **({} if out else {"message": "Nothing in our libraries — add it as a custom item"})}


# ---------- custom item photo (Object Storage, private) ----------
PHOTO_MAX = 15 * 1024 * 1024


@router.post("/families/{fid}/custom-photo", summary="PRES3: photo for a custom item (JPG / PNG / WebP up to 15 MB) → private asset id")
async def custom_photo(fid: str, file: UploadFile = File(...), user=Depends(front)):
    await get_family(fid)
    from meetings import sniff
    from media import make_asset
    data = await file.read(PHOTO_MAX + 1)
    mime = sniff(data, file.filename or "")
    if len(data) > PHOTO_MAX or mime not in ("image/jpeg", "image/png", "image/webp"):
        raise AppError(400, "Add a JPG, PNG or WebP photo up to 15 MB", fields=["file"])
    try:
        a = await run_in_threadpool(make_asset, "custom_items", f"{fid}/{file.filename}", data, mime, {"family_id": fid, "custom_item": True})
    except Exception:
        raise AppError(400, "This photo could not be read — try another one", fields=["file"])
    await db.assets.update_one({"id": a["id"]}, {"$setOnInsert": a}, upsert=True)
    return {"asset_id": a["id"]}


# ---------- staff-only catalogue gap list (REQ-836) ----------
@router.get("/customise/gaps", summary="PRES3 staff-only: categories with fewer than 30 options, most-used in meetings first")
async def gaps(user=Depends(front)):
    got = cached("gaps", 300)
    if got:
        return got
    rows = await db.items.aggregate([{"$match": LIVE}, {"$group": {"_id": {"f": "$family", "n": "$family_name"}, "n": {"$sum": 1}}}]).to_list(200)
    count = {x["_id"]["f"]: [x["_id"]["n"], x["n"]] for x in rows if x["_id"]["f"] != "studio"}
    for r in await refs():
        count.setdefault(r["family"], [r["family_name"], 0])[1] += 1
    use, revs = {}, {}
    async for p in db.projects.find({"kind": "family", "sels": {"$exists": True}}, {"_id": 0, "sels": 1}):
        for s in (p.get("sels") or {}).values():
            ch = (s or {}).get("chosen")
            if not ch:
                continue
            if ch["rev_id"] not in revs:
                rv = await db.package_revs.find_one({"id": ch["rev_id"]}, {"_id": 0, "rooms.slots.families": 1}) or {}
                revs[ch["rev_id"]] = [f for r in rv.get("rooms", []) for sl in r.get("slots", []) for f in sl.get("families", [])[:1]]
            for f in revs[ch["rev_id"]]:
                use[f] = use.get(f, 0) + 1
    for f in ("decor",):
        count.setdefault(f, ["Decor (art, vases, rugs)", 0])
    out = sorted(({"family": f, "category": n, "options": k, "meetings": use.get(f, 0), "short_by": GAP_MIN - k} for f, (n, k) in count.items() if k < GAP_MIN),
                 key=lambda x: (-x["meetings"], x["options"]))
    return remember("gaps", {"min": GAP_MIN, "categories": out, "count": len(out)})


# ---------- selection ops: on/off, + Add, custom items ----------
def all_keys(c, sel, rev, touches):
    keys = set()
    for r in rev["rooms"]:
        keys |= {f"{r['room_id']}:{s['id']}" for s in r["slots"]}
    keys |= {e["id"] for ex in sel["extras"].values() for e in ex} | {x["id"] for xs in (sel.get("custom") or {}).values() for x in xs}
    keys |= {t["key"] for ts in touches.values() for t in ts}
    return keys


async def op_item_off(b, c, sel, user):
    rev = await SEL.chosen_rev(sel)
    if not rev:
        raise AppError(400, "Choose an InDesign style first")
    if b.target_id not in all_keys(c, sel, rev, await all_touches(c, rev)):
        raise AppError(404, "Item not found in this selection")
    off = sel.setdefault("off", {})
    if b.value == "on":
        off.pop(b.target_id, None)
        return None
    off[b.target_id] = {"at": now_iso(), "by": user["name"]}
    return None


async def op_lib_add(b, c, sel, user):
    rev = await SEL.chosen_rev(sel)
    room = c["rooms"].get(b.room_id) or {}
    if not rev or room.get("scope") != "in":
        raise AppError(400, "Choose an in-scope room of the chosen design")
    it = (await lib_items([b.item_key])).get(b.item_key)
    if not it or JUNK.match(it.get("title") or ""):
        raise AppError(404, "Item not found in our libraries")
    sp = (await specs([b.item_key])).get(b.item_key)
    state, note = fit_check({"families": [it["family"]]}, it, sp, (await caps_for(c)).get(b.room_id, {}), room)
    if state == "no":
        raise AppError(400, f"Does not fit {room['name']}: {note}")
    e = {"id": uid()[:8], "item_key": b.item_key, "source": "add", "at": now_iso(), "by": user["name"]}
    sel["extras"].setdefault(b.room_id, []).append(e)
    SEL.change(sel, user, c, b.room_id, it.get("family_name") or "Added", None, it, "Added", {"extra_add": e["id"], "room_id": b.room_id})
    return f"Added {it['title']} to {room['name']}"


def custom_of(sel, cid):
    return next(((rid, x) for rid, xs in (sel.get("custom") or {}).items() for x in xs if x["id"] == cid), (None, None))


async def check_photo(asset_id, fid):
    if asset_id and not await db.assets.find_one({"id": asset_id, "meta.family_id": fid, "meta.custom_item": True}, {"_id": 1}):
        raise AppError(400, "Upload the photo again")


async def op_custom_add(b, c, sel, user):
    room = c["rooms"].get(b.room_id) or {}
    name = (b.value or "").strip()
    if room.get("scope") != "in":
        raise AppError(400, "Choose an in-scope room")
    if not name:
        raise AppError(400, "Enter the item's name", fields=["name"])
    await check_photo(b.item_key, c["f"]["id"])
    x = {"id": uid()[:8], "name": name[:80], "remarks": (b.note or "").strip()[:300], "asset_id": b.item_key or None, "at": now_iso(), "by": user["name"]}
    sel.setdefault("custom", {}).setdefault(b.room_id, []).append(x)
    return f"Custom item {x['name']} added to {room['name']}"


async def op_custom_edit(b, c, sel, user):
    rid, x = custom_of(sel, b.target_id)
    if not x:
        raise AppError(404, "Custom item not found")
    if b.value is not None:
        if not b.value.strip():
            raise AppError(400, "Enter the item's name", fields=["name"])
        x["name"] = b.value.strip()[:80]
    if b.note is not None:
        x["remarks"] = b.note.strip()[:300]
    if b.item_key is not None:
        await check_photo(b.item_key, c["f"]["id"])
        x["asset_id"] = b.item_key or None
    x["edited_at"], x["edited_by"] = now_iso(), user["name"]
    return f"Custom item {x['name']} updated"


async def op_custom_remove(b, c, sel, user):
    rid, x = custom_of(sel, b.target_id)
    if not x:
        raise AppError(404, "Custom item not found")
    sel["custom"][rid] = [y for y in sel["custom"][rid] if y["id"] != x["id"]]
    (sel.get("off") or {}).pop(x["id"], None)
    return f"Custom item {x['name']} removed"


SEL.EXTRA_OPS.update({"item_off": op_item_off, "lib_add": op_lib_add, "custom_add": op_custom_add, "custom_edit": op_custom_edit, "custom_remove": op_custom_remove})
SEL.BLANK.update({"off": {}, "custom": {}})
