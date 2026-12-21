"""SEL1 — one room plan per room (read-only resolver): the vibe, the pattern and one product per category (several where allowed).
Order per category: hearted → Items & swaps (older families, read only) → the vibe's own products (untickable) → defaults. Never writes projects.sels."""
import functools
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
LABEL = {"hearted": "You chose ♥", "upload": "Your upload", "swapped": "Your swap", "vibe": "From your vibe", "default": "Suggested", "off": "Not included", "skipped": "Not included"}


@functools.lru_cache(maxsize=4096)
def friendly(cat, title=None):
    """INSP6: the LIB1 taxonomy name for a plan row ('bookshelves mahogany' → 'Bookshelf'); else the category in Title Case."""
    import taxonomy as tx
    for text in (cat, title):
        k = tx.of(text or "")
        if not k:
            for w in re.findall(r"[a-z]+", (text or "").lower()):
                for v in (w[:-3] + "f" if w.endswith("ves") else None, w[:-2] if w.endswith("es") else None, w[:-1] if w.endswith("s") else None):
                    if v and tx.of(v):
                        k = tx.of(v)
                        break
                if k:
                    break
        if k and k != "other":
            return tx.label(k)
    return " ".join(x[:1].upper() + x[1:] for x in str(cat or "Other").split())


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
        b = await db.boards.find_one({"$or": [{"code": ref}, {"id": ref}]}, {"_id": 0, "code": 1, "style_id": 1, "furniture": 1, "lighting": 1, "decor": 1, "room_items": 1, "collection": 1})
        if not b and ref.startswith("VB-"):  # VB2: a Home Vibe look → its source board's products by VB1 room rules (records read, never changed)
            hv = await db.vibe_boards.find_one({"id": ref.split("@", 1)[0]}, {"_id": 0, "source_code": 1})
            b = hv and hv.get("source_code") and await db.boards.find_one({"code": hv["source_code"]}, {"_id": 0, "code": 1, "furniture": 1, "lighting": 1, "decor": 1, "room_items": 1})
        if b and b.get("style_id"):
            slots = (await _rev_rooms(layout_id=layout_id, style_id=b["style_id"])).get(norm_room(room), [])
            if not slots and b.get("collection") == "Meeting upload":  # DRM1: a flat without that style's package → the style's look by room name (any layout)
                pk = await db.packages.find_one({"style_id": b["style_id"], "active_rev": {"$ne": None}}, {"_id": 0, "id": 1, "active_rev": 1})
                rv = pk and await db.package_revs.find_one({"package_id": pk["id"], "rev": int(pk["active_rev"] or 0)}, {"_id": 0, "id": 1})
                got = (await _rev_rooms(rev_id=rv["id"])) if rv else {}
                slots = got.get(norm_room(room)) or []
                if rv and not slots:  # "Master bedroom" ↔ "Main bedroom": the first look room of the same kind
                    import vb1
                    kinds = set(vb1.space_kinds(room))
                    rr = await db.package_revs.find_one({"id": rv["id"]}, {"_id": 0, "rooms.name": 1})
                    nm = next((x["name"] for x in (rr or {}).get("rooms") or [] if kinds & set(vb1.space_kinds(x["name"]))), None)
                    slots = got.get(norm_room(nm), []) if nm else []
        if b and not slots and vibe.get("planner") != "vb1":  # VB1: a vibe chosen before VB1 keeps the exact SEL1 reading (never disturb what's built)
            texts = ((b.get("room_items") or {}).get(room) or (b.get("furniture") or []) + (b.get("lighting") or []))
            code = b.get("code") or ref
            got = await board_pictures(code, texts)
            return [entry((got.get(t) or {}).get("cat") or norm(t), "vibe", (got.get(t) or {}).get("title") or t, (got.get(t) or {}).get("asset_id"), f"{kind}:{ref}:{i}", board_item=t,
                          board=code, item_key=(got.get(t) or {}).get("key"), match=(got.get(t) or {}).get("how"), credit=(got.get(t) or {}).get("credit")) for i, t in enumerate(texts)]
        if b and not slots:  # VB1 planner: room fit + the vibe's room boards
            pairs = await vibe_texts(b, room, not vibe.get("room_id"))
            got = {}
            for code in dict.fromkeys(c for c, _ in pairs):
                got[code] = await board_pictures(code, [t for c, t in pairs if c == code])
            out = []
            for i, (code, t) in enumerate(pairs):
                g = got[code].get(t) or {}
                out.append(entry(g.get("cat") or norm(t), "vibe", g.get("title") or t, g.get("asset_id"), f"{kind}:{code}:{i}", board_item=t, board=code, item_key=g.get("key"),
                                 match=g.get("how"), credit=g.get("credit"), lookalike=g.get("how") == "ai_lookalike" or None))
            return out
    its = await _items(k for _, k in slots)
    return [entry(norm(s), "vibe", (its.get(k) or {}).get("title") or (its.get(k) or {}).get("name") or s, _asset(its.get(k)), f"item:{k}") for s, k in slots]


async def vibe_texts(b, room, whole):
    """VB1: [(board code, item name)] for this room. A board's own room list wins (room_items). Otherwise its furniture / lighting / decor whose LIB1
    category fits the room (room-fit table) — one per category. Whole home: the vibe's other room boards (same title + colours, VB1 merge) add the
    categories this board lacks — for Whole home and for a room alike — the board made for this kind of room first (Master bedroom board → its bed),
    then the chosen board. A room's own board keeps unknown-category items, and keeps its whole list when nothing in it fits."""
    import taxonomy as tx
    import vb1
    code = b.get("code")
    own = (b.get("room_items") or {}).get(room)
    if own:
        return [(code, t) for t in own]
    kinds = set(vb1.space_kinds(room))
    boards = [b]
    grp = await vb1.group_of(code)
    if grp:
        more = {x["code"]: x async for x in db.boards.find({"code": {"$in": [g["code"] for g in grp if g["code"] != code]}}, {"_id": 0, "code": 1, "furniture": 1, "lighting": 1, "decor": 1})}
        rest = [{**more[g["code"]], "_room": g["room"]} for g in grp if g["code"] in more]
        mine = {**b, "_room": next((g["room"] for g in grp if g["code"] == code), "")}
        boards = sorted([mine] + rest, key=lambda x: (not (set(vb1.space_kinds(x["_room"])) & kinds), x is not mine))
        b = mine
    out, cats = [], set()
    for bb in boards:
        for t in (bb.get("furniture") or []) + (bb.get("lighting") or []) + (bb.get("decor") or []):
            c = tx.of(t)
            if c is None and (whole or bb is not b):
                continue
            if c is not None and not vb1.fits(c, room):
                continue
            k = c or norm(t)
            if k not in cats:
                cats.add(k)
                out.append((bb.get("code"), t))
    if not out and not whole:
        out = [(code, t) for t in (b.get("furniture") or []) + (b.get("lighting") or [])]
    return out


def la_key(name):
    return " ".join((name or "").lower().split())


async def board_pictures(code, texts):
    """{board item name: picture} in the LIB1 order (REQ-2433): staff override → the crop of the board picture assigned to it ('board crop')
    → precise library title match → a verified library look-alike ('ai_lookalike', VB1) → CLIP text→image ≥ 0.3 in the same category (stored by the preview
    pass) → none (name tile). A whole board / room picture never stands in for a product (VB1, 21 Dec: 'board picture' rows are kept but no longer used)."""
    lp = [x async for x in db.lib1_board_pictures.find({"board": code, "asset_id": {"$ne": None}}, {"_id": 0})]
    lib = lambda how: {x["name"]: {"asset_id": x["asset_id"], "title": None, "cat": None, "how": how} for x in lp if x["how"] == how}  # noqa: E731
    la = {}
    if texts:
        keys = {la_key(t): t for t in texts}
        async for x in db.vb1_lookalikes.find({"key": {"$in": list(keys)}, "ok": True}, {"_id": 0}):
            la[keys[x["key"]]] = {"asset_id": x["asset_id"], "title": None, "cat": x.get("category"), "how": "ai_lookalike", "lookalike": True}
    return {**lib("clip"), **la, **await board_map(code, texts), **lib("board crop"),
            **{o["name"]: {**o["pick"], "cat": None, "how": "picked by staff"} async for o in db.roomplan_board_overrides.find({"code": code, "pick": {"$ne": None}}, {"_id": 0})}}


_LIB = {"at": 0}
STOP = {"and", "with", "the", "a", "an", "of", "in", "on", "for", "style", "piece", "x"}
SOFT = {"round", "low", "small", "large", "modern", "classic", "slim", "curved", "oval", "square", "rectangular", "tall", "wide", "simple", "minimal", "contemporary"}


def nname(t):
    return " ".join(re.findall(r"[a-z0-9]+", (t or "").lower()))


def toks(t):
    """Meaningful words, singular: 'Spindle-back chairs' → ['spindle', 'back', 'chair']."""
    out = []
    for w in nname(t).split():
        if w in STOP:
            continue
        out.append(w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w)
    return out


def head(t):
    w = toks(t)
    return w[-1] if w else ""


def credit_of(x):
    c = x.get("credit") or {}
    return {"name": c.get("name"), "source": c.get("source") or x.get("source"), "url": c.get("url"), "licence": (x.get("licence") or {}).get("label")}


async def library():
    """Rebuilt every 10 min. Library items (Interior Library = WoA) by normalised category; approved Home Jewels (licensed, credit kept,
    uitest excluded) by head noun — for the lights, rugs, art, mirrors, decor and plants the library lacks. Inspiration pictures are whole
    rooms, not the item: the precision check rejected them (see sel1 match sheet)."""
    if time.time() - _LIB["at"] > 600:
        from pres3 import LIVE
        by_cat, by_title, extra = {}, {}, {}
        async for i in db.items.find({**LIVE, "hero_asset": {"$nin": [None, ""]}}, {"_id": 0, "key": 1, "title": 1, "family_name": 1, "hero_asset": 1}):
            x = {"key": i["key"], "title": i["title"], "asset_id": i["hero_asset"], "t": set(toks(i["title"])), "n": " ".join(toks(i["title"])), "h": head(i["title"]),
                 "cat": norm(i.get("family_name") or i["title"]), "from": "Interior Library"}
            by_cat.setdefault(x["cat"], []).append(x)
            by_title.setdefault(i["title"].strip().lower(), x)
        async for j in db.hj_items.find({"status": "approved", "uitest": {"$exists": False}, "asset_id": {"$nin": [None, ""]}, "licence": {"$ne": None}},
                                        {"_id": 0, "id": 1, "jewel_title": 1, "title": 1, "asset_id": 1, "credit": 1, "licence": 1, "source": 1}):
            t = j.get("jewel_title") or j.get("title") or ""
            x = {"key": f"jewel:{j['id']}", "title": t, "asset_id": j["asset_id"], "t": set(toks(t)), "n": " ".join(toks(t)), "h": head(t), "from": "Home Jewels", "credit": credit_of(j)}
            extra.setdefault(x["h"], []).append(x)
        _LIB.update({"at": time.time(), "by_cat": by_cat, "by_title": by_title, "extra": extra})
    return _LIB


def _best(t, pool):
    """ALL meaningful board words in the title and the same head noun, else fuzzy ≥ 0.75 with the same head noun where only shape / size words are missing
    (a missing material, colour or type word — 'cane', 'walnut', 'shell' — never matches: a wrong picture is worse than a name)."""
    from difflib import SequenceMatcher
    w, n, h = set(toks(t)), " ".join(toks(t)), head(t)
    if not w:
        return None
    hit = [i for i in pool if w <= i["t"] and i["h"] == h]  # the same thing: 'Platform bed' is never an 'Under-Bed Drawer Platform'
    if hit:
        return {**min(hit, key=lambda i: len(i["t"])), "how": "all words"}
    best, score = None, 0.0
    for i in pool:
        if i["h"] != h or not (w - i["t"]) <= SOFT:
            continue
        r = SequenceMatcher(None, n, i["n"]).ratio()
        if r > score:
            best, score = i, r
    return {**best, "how": f"fuzzy {score:.2f}"} if best and score >= 0.75 else None


def match(t, lib):
    """A board's item name → a picture: the exact library title; the same normalised name, all words, or fuzzy + head noun within its
    library category; then approved Home Jewels with the same head noun."""
    x = lib["by_title"].get(t.strip().lower())
    if x:
        return {**x, "how": "exact"}
    pool = lib["by_cat"].get(norm(t), [])
    n = " ".join(toks(t))
    x = next((i for i in pool if i["n"] == n), None)
    if x:
        return {**x, "how": "normalised"}
    return _best(t, pool) or _best(t, lib["extra"].get(head(t), []))


async def board_map(code, texts):
    """Cached per board (and its item list): {board item name: {key, title, asset_id, how}} for the names that matched."""
    sg = hashlib.sha256(json.dumps(texts).encode()).hexdigest()[:16]
    from datetime import datetime, timedelta, timezone
    day = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()  # library edits reach the books within a day
    c = await db.roomplan_board_map.find_one({"code": code, "sig": sg, "at": {"$gt": day}}, {"_id": 0, "map": 1})
    if c:
        return c["map"]
    lib = await library()
    m = {t: {k: v for k, v in x.items() if k not in ("n", "t", "h")} for t in texts if (x := match(t, lib))}
    await db.roomplan_board_map.update_one({"code": code, "sig": sg}, {"$set": {"map": m, "at": now_iso()}}, upsert=True)
    return m


async def rooms_of(fid, uid):
    """VV: the model's spaces; older families: the chosen look's rooms (else the layout's rooms)."""
    p = await present2.unit_pack(uid)
    lst = ((p or {}).get("spaces") or {}).get("list") or []
    if lst:
        return "vv", [{"id": s["id"], "name": s["name"], "categories": s.get("categories") or [], "patterns": s.get("patterns") or []} for s in lst], None
    cus = await customise(fid, uid)
    if cus:  # Items & swaps exactly as the Customise chapter shows it (its in-scope rooms, in flat order)
        return "older", [{"id": r["room_id"], "name": r["name"], "categories": [], "patterns": [], "cus": r} for r in cus["rooms"]], cus
    sel = None
    try:  # the same layout rooms Heart shows for this flat
        lay = [{"id": x["id"], "name": x["name"], "categories": [], "patterns": []} for x in await card1.flat_spaces(fid, uid, None)]
    except Exception:  # noqa: BLE001
        lay = []
    return "older", lay, sel


async def customise(fid, uid):
    """The Customise chapter's own view (read only, public=True: no fit marks) — None when the family has no look chosen yet."""
    import selection
    try:
        v = await selection.customise_view(await selection.context(fid, uid), public=True)
    except Exception:  # noqa: BLE001 — no flat type / no family record: no Items & swaps
        return None
    return v if v.get("chosen") else None


def cus_rows(r):
    """One plan row per Customise line / extra / touch / custom item: the look's item ('From your vibe'), a change or an extra ('Your swap'), off ('Not included')."""
    out = []
    for x in r["lines"]:
        it = x.get("item") or {}
        if not it:
            continue
        src = "off" if x["off"] else "swapped" if x["changed"] else "vibe"
        out.append(entry(norm(x["slot"]), src, it.get("title"), it.get("hero_asset"), f"line:{x['key']}", slot=x["slot"], item_key=it.get("key")))
    for x in r["extras"]:
        it = x.get("item") or {}
        out.append(entry(norm(it.get("family_name") or it.get("title")), "off" if x["off"] else "swapped", it.get("title"), it.get("hero_asset"), f"extra:{x['id']}", item_key=it.get("key")))
    for x in r["touches"]:
        it = x.get("item") or {}
        out.append(entry(norm(x.get("family") or it.get("family_name")), "off" if x["off"] else "vibe", it.get("title"), it.get("hero_asset"), x["key"], item_key=it.get("key")))  # a finishing touch keeps its own kind (sofa cushions ≠ sofa)
    for x in r["custom"]:
        out.append(entry(norm(x["name"]), "off" if x["off"] else "swapped", x["name"], x.get("asset_id"), f"custom:{x['id']}"))
    return out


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
    out = []
    for rm in rooms:
        mine = [r for r in rows if r.get("room_id") == rm["id"]]
        vibe = next((r for r in reversed(mine) if r["kind"] in LOOKS), None) or whole
        cats = {c["id"]: c for c in rm["categories"]}
        several = {norm(c["name"]) for c in rm["categories"] if c.get("allow_several")}
        pat = next((r for r in reversed(mine) if r["kind"] == "pattern"), None)
        dp = next((x for x in rm["patterns"] if x.get("default")), None)
        by = {}
        cus = cus_rows(rm["cus"]) if rm.get("cus") else []
        if cus and not vibe:
            vibe = {"kind": "look", "key": f"look:{chosen.get('style_id')}", "title": chosen.get("name") or chosen.get("label") or chosen.get("style_id"), "source": "Items & swaps"}
        vp = [] if cus or not vibe or vibe.get("kind") == "look" else await _vibe_products(vibe, rm["name"], layout_id)
        vibe_by = {}
        for e in vp + [e for e in cus if e["source"] == "vibe"]:
            vibe_by.setdefault(e["category"], e)
        drm = any(r.get("drm1") for r in mine)  # DRM1: only a room that received an upload reads "newer wins"; every other room as before
        for r in mine:
            if r["kind"] in PRODUCTS:
                c = norm((cats.get(r.get("category_id")) or {}).get("name") or r.get("category") or r.get("title"))
                e = entry(c, "upload" if r.get("drm1") else "hearted", r.get("title"), r.get("asset_id"), r["key"], replaces=(vibe_by.get(c) or {}).get("title"), at=r.get("at"))
                if drm and c not in several and by.get(c):  # one per category: the newer upload / heart wins, "Replaces …" names the one it took over from
                    e["replaces"] = by[c][-1]["title"]
                    by[c] = [e]
                else:
                    by.setdefault(c, []).append(e)
        if cus:  # every Customise row, in order; a hearted product of the same kind takes the look item's place
            hearted = set(by)
            for e in cus:
                c = e["category"]
                if e["source"] == "vibe" and c in hearted:
                    continue
                if e["source"] == "vibe" and (rm["id"], c) in skips:
                    e = {**e, "source": "skipped", "label": LABEL["skipped"], "unticked": True}
                elif e["source"] == "vibe":
                    e = {**e, "unticked": False}
                by.setdefault(c, []).append(e)
            vibe_by = {}
        for c, e in vibe_by.items():
            if c in by and c not in several:
                continue
            if c in several and any(x["source"] in ("hearted", "upload") for x in by.get(c, [])):
                continue
            by[c] = [{**e, "source": "skipped", "label": LABEL["skipped"], "unticked": True}] if (rm["id"], c) in skips else [{**e, "unticked": False}]
        for c in rm["categories"]:
            k = norm(c["name"])
            dflt = next((x for x in c.get("products") or [] if x.get("default")), None)
            if k not in by and dflt:
                by[k] = [entry(k, "default", dflt.get("name") or dflt.get("title"), dflt.get("asset_id"), f"default:{dflt.get('id')}")]
        out.append({"id": rm["id"], "name": rm["name"], "vibe": vibe and {"kind": vibe["kind"], "key": vibe["key"], "title": clean_title(vibe.get("title")), "asset_id": vibe.get("asset_id"),
                                                                       "whole_home": vibe is whole, **({"planner": "vb1"} if vibe.get("planner") == "vb1" else {})},
                    "pattern": ({"title": pat.get("title"), "asset_id": pat.get("asset_id"), "source": "hearted"} if pat else
                                {"title": dp.get("name"), "asset_id": dp.get("asset_id"), "source": "default"} if dp else None),
                    "products": [x for c in sorted(by) for x in by[c]],
                    "missing": [c["name"] for c in rm["categories"] if norm(c["name"]) not in by and not c.get("optional")]})
    for r in out:  # INSP6 REQ-2541: a friendly category name to show (display only; `category` stays the key)
        for p in r.get("products") or []:
            p["category_label"] = friendly(p.get("category"), p.get("title"))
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


class PickIn(BaseModel):
    board: str = Field(..., max_length=40)
    board_item: str = Field(..., max_length=200)
    item_key: str = Field("", max_length=80, description="the WoA library item; empty with undo=true restores the previous picture")
    undo: bool = False


def _board_row(pl, board, name):
    return next((p for r in pl["rooms"] for p in r["products"] if p.get("board") == board and p.get("board_item") == name), None)


@router.get("/{sid}/pictures", summary="SEL1 'Pick a picture': WoA (Interior Library) items of the same normalised category, searched by title")
async def pictures(sid: str, category: str = "", q: str = "", user=Depends(front)):
    await card1.ctx(sid)
    lib = await library()
    pool = lib["by_cat"].get(norm(category), [])
    same = bool(pool)
    pool = pool or [i for v in lib["by_cat"].values() for i in v]
    w = set(toks(q))
    hits = [i for i in pool if w <= i["t"]] if w else pool
    return {"same_category": same, "items": [{"key": i["key"], "title": i["title"], "asset_id": i["asset_id"]} for i in sorted(hits, key=lambda i: i["title"])[:36]]}


@router.post("/{sid}/board-pick", summary="SEL1: staff pick the picture for a board's vibe item (per board, for everyone afterwards); undo=true puts the previous one back")
async def board_pick(sid: str, b: PickIn, user=Depends(front)):
    _, fid, uid = await card1.ctx(sid)
    if not _board_row(await plan(fid, uid), b.board, b.board_item):
        raise AppError(404, "That vibe item isn't in this flat's plan")
    cur = await db.roomplan_board_overrides.find_one({"code": b.board, "name": b.board_item}, {"_id": 0})
    if b.undo:
        prev = (cur or {}).get("prev")
        await db.roomplan_board_overrides.update_one({"code": b.board, "name": b.board_item}, {"$set": {"pick": prev, "prev": None, "at": now_iso(), "by": user["name"]}})
    else:
        it = await db.items.find_one({"key": b.item_key, "hero_asset": {"$nin": [None, ""]}}, {"_id": 0, "key": 1, "title": 1, "hero_asset": 1})
        if not it:
            raise AppError(404, "That picture isn't in the library")
        await db.roomplan_board_overrides.update_one({"code": b.board, "name": b.board_item}, {"$set": {
            "pick": {"key": it["key"], "title": it["title"], "asset_id": it["hero_asset"]}, "prev": (cur or {}).get("pick"), "at": now_iso(), "by": user["name"]}}, upsert=True)
    return await plan(fid, uid)
