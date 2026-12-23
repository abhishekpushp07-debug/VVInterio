"""PRE4 — Inspirational + World of Aesthetics become selectable (Phase 9). CARD1 cards, grouped by product category, with a source label
(Pool · From <tower> · <model> · World of Aesthetics), room + category filters, "for your rooms" ranking, sha256 dedupe, lazy rows.
Never a family, flat code or price. Owner-only Coverage ("Nothing wasted")."""
import re
import time
from typing import Optional

from fastapi import APIRouter, Depends

import pool1
import present2
from card1 import card, cat_key, ctx, dims, state
from core import db, owner_only
from families import front

router = APIRouter(prefix="/api", tags=["PRE4"])
owner = owner_only("Only the owner can see coverage")
FIRST = 12
LOOK = ("poster", "vibe", "design", "board", "palette")
STOP = {"and", "the", "set", "of", "with"}


def toks(n):
    return {t[:-1] if t.endswith("s") and not t.endswith("ss") else t for t in cat_key(n).split()} - STOP


def same_cat(a, b):
    return bool(a and b and toks(a) & toks(b))


def room_key(n):
    return [w for w in re.sub(r"[^a-z ]+", " ", (n or "").lower()).split() if w not in ("room", "area", "the", "and")]


def same_room(a, b):
    a, b = room_key(a), room_key(b)
    return bool(a and b and (a == b or a[-1] == b[-1]))


async def flat(uid):
    p = await present2.unit_pack(uid)
    lst = (p or {}).get("spaces", {}).get("list") or []
    cats = [c["name"] for sp in lst for c in sp.get("categories") or []]
    own = {x["id"] for sp in lst for x in sp.get("patterns") or []} | {x["id"] for sp in lst for c in sp.get("categories") or [] for x in c.get("products") or []}
    return lst, list(dict.fromkeys(cats)), own


def prefill(name, cats):
    return next((c for c in cats if same_cat(c, name)), name) if name else None


async def other_homes(uid, own, cats):
    """Patterns / products of other models, towers and projects that this flat doesn't resolve (REQ-1897/1898)."""
    u = await db.units.find_one({"id": uid}, {"_id": 0, "site_id": 1}) or {}
    tests = set(await db.sites.distinct("id", {"test_only": True})) - {u.get("site_id")}  # test fixtures never leak into real flats
    rows = [i async for i in db.vv_items.find({"archived_at": None, "deleted_at": None, "asset_id": {"$nin": [None, ""]}, "id": {"$nin": list(own)},
                                               "site_id": {"$nin": list(tests)}}, {"_id": 0})]
    mids = {i["owner_id"] for i in rows if i.get("owner_kind") == "model"}
    models = {m["id"]: m["name"] async for m in db.models.find({"id": {"$in": list(mids)}}, {"_id": 0, "id": 1, "name": 1})}
    towers = {t["id"]: t["name"] async for t in db.towers.find({"id": {"$in": list({i.get("tower_id") for i in rows})}}, {"_id": 0, "id": 1, "name": 1})}
    cnames = {c["id"]: c["name"] async for c in db.vv_categories.find({"id": {"$in": list({i.get("cat_id") for i in rows})}}, {"_id": 0, "id": 1, "name": 1})}
    out = []
    for i in rows:
        mn = models.get(i.get("owner_id")) if i.get("owner_kind") == "model" else None
        mn = None if mn and re.search(r"\d{3,}", mn) else mn  # REQ-1901: a model auto-named after its flat ("Model 301") would show a flat code
        label = " · ".join(x for x in (towers.get(i.get("tower_id")), mn) if x)
        label = f"From {label}" if label else "From another VV home"
        room = (i.get("space_key") or "").title() or None
        if i["kind"] == "pattern":
            out.append({**card(f"pattern:{i['id']}", "pattern", i.get("title") or "Pattern", i["asset_id"], details={"name": i.get("title"), "room": room, "notes": i.get("notes"), "source": label}),
                        "group": ("patterns", "Patterns"), "sha": i.get("sha"), "room_name": room, "source": label})
            continue
        cn = cnames.get(i.get("cat_id")) or (i.get("cat_key") or "").title() or None
        out.append({**card(f"product:{i['id']}", "product", i.get("name") or cn or "Product", i["asset_id"],
                           details={"name": i.get("name"), "room": room, "size": dims(i), "material": i.get("material"), "finish": i.get("finish"), "notes": i.get("notes"), "source": label}),
                    "group": (f"c:{cat_key(cn)}", cn) if cn else ("other", "More ideas"), "sha": i.get("sha"), "room_name": room, "source": label,
                    "category_name": prefill(cn, cats), "needs_category": True})
    return out


async def pool_cards(uid, cats):
    rows, _ = await pool1.flat_pool(uid)
    rn = {t["id"].removeprefix("tg-roo-"): t["name"] async for t in db.tags.find({"group": "rooms", "archived_at": None}, {"_id": 0, "id": 1, "name": 1})}
    cn = {t["id"]: t["name"] async for t in db.tags.find({"group": "categories", "archived_at": None}, {"_id": 0, "id": 1, "name": 1})}
    need = [r["asset_id"] for r in rows if r.get("asset_id") and not r.get("sha256")]
    shas = {a["id"]: a.get("sha256") async for a in db.assets.find({"id": {"$in": need}}, {"_id": 0, "id": 1, "sha256": 1})} if need else {}
    out = []
    for r in rows:
        room = rn.get(r["room_key"]) or rn.get(pool1.BED_NAME.get(r["room_key"]))
        if r["kind"] == "board" and r.get("code"):
            k, kind, g, need, cname = f"poster:{r['code']}", "poster", ("boards", "Boards"), False, None
        else:
            cname = next((cn[c] for c in r.get("categories") or [] if c in cn), None)
            k, kind = (f"specific:{r['id']}", "specific") if r["source"] == "home" else (f"picture:{r['key']}", "picture")
            g, need = ((f"c:{cat_key(cname)}", cname) if cname else ("other", "More ideas")), True
        out.append({**card(k, kind, r.get("title") or "", r.get("asset_id"), r.get("thumb"), r.get("large"), details={"name": r.get("title"), "room": room, "source": "Pool"}),
                    "group": g, "sha": r.get("sha256") or shas.get(r.get("asset_id")), "room_name": room, "style": r.get("style"), "source": "Pool", "needs_category": need, "category_name": prefill(cname, cats)})
    return out


async def woa_cards(cats):
    items = [i async for i in db.items.find({"status": {"$ne": "draft"}, "category_retired": {"$ne": True}, "hero_asset": {"$nin": [None, ""]}},
                                            {"_id": 0, "key": 1, "title": 1, "family": 1, "family_name": 1, "hero_asset": 1}).sort("title", 1)]
    areas = [a async for a in db.area_types.find({}, {"_id": 0, "name": 1, "families": 1})]
    shas = {a["id"]: a.get("sha256") async for a in db.assets.find({"id": {"$in": [i["hero_asset"] for i in items]}}, {"_id": 0, "id": 1, "sha256": 1})}
    out = []
    for i in items:
        rooms = [a["name"] for a in areas if i["family"] in (a.get("families") or [])]
        cn = i.get("family_name")
        out.append({**card(f"item:{i['key']}", "item", i.get("title") or cn or "Item", i["hero_asset"], details={"name": i.get("title"), "room": ", ".join(rooms[:3]) or None, "source": "World of Aesthetics"}),
                    "group": (f"c:{cat_key(cn)}", cn) if cn else ("other", "More ideas"), "sha": shas.get(i["hero_asset"]), "rooms": rooms, "room_name": rooms[0] if rooms else None,
                    "source": "World of Aesthetics", "needs_category": True, "category_name": prefill(cn, cats)})
    import woa_lib1
    for d in await woa_lib1.docs():  # LIB1-W: board crops + filed library products, after the curated items (empty when the Owner switch is off)
        out.append({**card(f"item:{d['key']}", "item", d["title"], d["hero_asset"], details={"name": d["title"], "room": ", ".join(d["rooms"][:3]) or None, "source": d.get("credit") or "World of Aesthetics"}),
                    "group": (f"c:{cat_key(d['family_name'])}", d["family_name"]), "sha": d["inv_id"], "rooms": d["rooms"], "room_name": (d["rooms"] or [None])[0],
                    "source": "World of Aesthetics", "needs_category": True, "category_name": prefill(d["family_name"], cats), "lib1": True,
                    **({"chip": d["chip"]} if d.get("chip") else {})})
    import insp1
    for b in await insp1.gallery_rows():
        out.append({**card(f"poster:{b['code']}", "poster", b.get("title") or "Board", b.get("asset_id"), b.get("thumb_url"), b.get("large_url"),
                           details={"name": b.get("title"), "room": b.get("room"), "notes": " · ".join(b.get("mood_words") or []), "source": "World of Aesthetics"}),
                    "group": ("boards", "Boards"), "sha": None, "room_name": b.get("room"), "style": b.get("style"), "source": "World of Aesthetics", "needs_category": False})
    return out


def matches(c, sp):
    return any(same_room(r, sp["name"]) for r in (c.get("rooms") or [c.get("room_name")]) if r)


_cache = {}
TTL = 90


# INSP5: World of Aesthetics aisles in a fixed, room-friendly order; look-alike aisles share one (Sofa + Sofas & Sectionals …)
AISLES = [("sofa", {"sofa", "sofas", "sectional", "sectionals", "couch"}), ("chair", {"chair", "chairs", "armchair", "armchairs", "recliner", "recliners"}), ("coffee table", {"coffee"}),
          ("tv unit", {"tv"}), ("dining table", {"dining"}), ("crockery", {"crockery", "sideboard", "sideboards"}),
          ("bed", {"bed", "beds"}), ("bedside", {"bedside", "nightstand", "nightstands"}), ("wardrobe", {"wardrobe", "wardrobes"}), ("headboard", {"headboard", "headboards"}),
          ("study", {"study", "desk", "desks"}), ("shoe", {"shoe", "shoes"}), ("kitchen", {"kitchen", "modular"}), ("light", {"light", "lights", "lighting", "lamp", "lamps", "pendant", "pendants", "chandelier", "chandeliers", "jhoomar", "sconce", "sconces"}),
          ("rug", {"rug", "rugs", "carpet", "carpets"}), ("curtain", {"curtain", "curtains", "blind", "blinds"}), ("mirror", {"mirror", "mirrors"}), ("wall", {"wall", "panel", "panelling"}),
          ("art", {"art", "artwork", "painting", "paintings", "frame", "frames"}), ("decor", {"decor", "accessory", "accessories", "vase", "vases"}), ("plant", {"plant", "plants", "planter", "planters"})]


def aisle(g):
    """(id, name) → the canonical aisle (c:<key>, name) for look-alike categories; others unchanged."""
    if not g[0].startswith("c:"):
        return g
    t = set(re.findall(r"[a-z0-9]+", (g[1] or "").lower()))
    if t & {"cushion", "cushions", "fabric", "fabrics", "cover", "covers", "throw", "throws"}:  # soft furnishings keep their own aisle
        return g
    if "dining" in t and t & {"chair", "chairs", "bench", "benches", "stool", "stools"}:
        return ("c:dining chair", g[1])
    if "study" in t:
        return ("c:study", g[1])
    if "mirror" in t and t & {"cabinet", "cabinets", "vanity"}:  # bathroom mirror cabinets keep their own aisle
        return g
    for key, words in AISLES:
        if t & words:
            return (f"c:{key}", g[1])
    return g


def aisle_rank(gid):
    if gid == "boards":
        return len(AISLES) + 1  # boards after every product aisle
    if gid == "c:dining chair":
        return aisle_rank("c:dining table") + 0.5
    return next((i for i, (k, _) in enumerate(AISLES) if gid == f"c:{k}"), len(AISLES))


async def ranked(tab, fid, uid):
    """The flat's cards for a tab, deduped and ranked; cached briefly (hearts are applied per request)."""
    k = (tab, fid, uid)
    hit = _cache.get(k)
    if hit and time.time() - hit[0] < TTL:
        return hit[1]
    lst, cats, own = await flat(uid)
    own_sha = set(await db.vv_items.distinct("sha", {"id": {"$in": list(own)}})) - {None}
    if tab == "inspirational":
        cards = (await pool_cards(uid, cats)) + (await other_homes(uid, own, cats))
    else:  # IND2 REQ-2136: categorised pool pictures join their World of Aesthetics aisle (uncategorised stay in Studio)
        cards = await woa_cards(cats) + [{**c, "source": "World of Aesthetics"} for c in await pool_cards(uid, cats) if c["kind"] in ("picture", "specific") and c["group"][0].startswith("c:")]
        cards = [{**c, "group": aisle(c["group"])} for c in cards]
    seen, uniq = set(own_sha), []
    for c in cards:  # REQ-1912: one image per sha256 (and never one of this flat's own)
        if c["sha"] and c["sha"] in seen:
            continue
        seen.add(c["sha"])
        uniq.append(c)
    _, style, _lv = await pool1.family_wants(fid, uid)
    import cont1
    ai = await cont1.ai_order()
    for c in uniq:  # REQ-1911: this flat's spaces first, then its categories, then the chosen style; other VV homes before the pool on a tie
        a = (ai.get(c["key"].rsplit(":", 1)[-1]) if c["kind"] == "picture" else None) if cont1.is_cont1_group(c["group"][1]) else None  # CTO iter 167: AI concepts FIRST in CONT1 categories
        if a is None and cont1.is_cont1_group(c["group"][1]) and str(c.get("title") or "").startswith("AI concept — VV Interio"):
            a = 1000  # an older AI-concept catalogue item: still in the AI block, after the CONT1 set
        c["_rank"] = (a is None, a or 0, bool(c.get("lib1")), not any(matches(c, sp) for sp in lst), not any(same_cat(c["group"][1], n) for n in cats),
                      not (style and pool1.style_key(c.get("style")) == style),
                      not str(c.get("source") or "").startswith("From"))
    uniq.sort(key=lambda c: c["_rank"])
    if len(_cache) > 200:
        _cache.clear()
    _cache[k] = (time.time(), (lst, cats, uniq))
    return lst, cats, uniq


def _fc(c):
    return "ceiling" in str(c["group"][1] or "").lower()


async def shown_cards(tab, fid, uid):
    """INSP6: while 'False ceiling swap' is on, the two tabs trade their False ceiling cards (display only; same keys, so hearts stay linked)."""
    import insp6
    lst, cats, uniq = await ranked(tab, fid, uid)
    if not await insp6.fc_swap_on():
        return lst, cats, uniq
    other = (await ranked("woa" if tab == "inspirational" else "inspirational", fid, uid))[2]
    mine, theirs = [c for c in uniq if _fc(c)], [c for c in other if _fc(c)]
    if not theirs and not mine:
        return lst, cats, uniq
    g = mine[0]["group"] if mine else (aisle(theirs[0]["group"]) if tab == "woa" else theirs[0]["group"])
    at = next((i for i, c in enumerate(uniq) if _fc(c)), len(uniq))
    rest = [c for c in uniq if not _fc(c)]
    rest[at:at] = [{**c, "group": g} for c in theirs]
    return lst, cats, rest


async def drop_gone(d):
    """REL3: a card whose picture is gone (no asset record, or the LIVE1 log says missing / gone) is left out, so a meeting never asks for a 404.
    Logged ones stay in Studio → Missing pictures for re-upload."""
    cards = [c for g in d.get("groups") or [] for c in g.get("cards") or [] if c.get("asset_id")]
    ids = list({c["asset_id"] for c in cards})
    if not ids:
        return d
    have = set(await db.assets.distinct("id", {"id": {"$in": ids}}))
    gone = set(await db.media_missing.distinct("asset_id", {"asset_id": {"$in": ids}, "status": {"$in": ["missing", "gone"]}}))
    bad = {i for i in ids if i not in have} | gone
    if not bad:
        return d
    for g in d["groups"]:
        g["cards"] = [c for c in g.get("cards") or [] if c.get("asset_id") not in bad]
    return d


async def build(tab, sid, room=None, cat=None, group=None):
    import insp6
    import cont1
    s, fid, uid = await ctx(sid)
    lst, cats, uniq = await shown_cards(tab, fid, uid)
    st = await state(fid, uid)
    uniq = cont1.keep(uniq, st["hearts"], *await cont1.hidden())  # CONT1: CEO-hidden weak pictures leave the meeting (hearted stay for that family)
    sp = next((x for x in lst if x["id"] == room), None)
    in_room = [c for c in uniq if not sp or matches(c, sp)]
    shown = [c for c in in_room if not cat or c["group"][0] == cat]
    # IND2: one aisle per category id — Bed / Beds (same cat_key) merge, the WoA name wins, WoA items first, then pictures
    counts = {}  # the WoA name wins — the biggest category's name when look-alikes merge
    for c in in_room:
        k = (c["group"][0], c["group"][1])
        counts[k] = counts.get(k, 0) + (1000 if c["kind"] == "item" else 1)
    names = {}
    for (g, n), v in sorted(counts.items(), key=lambda kv: -kv[1]):
        names.setdefault(g, (n,))
    groups = {}
    for c in shown:
        groups.setdefault(c["group"][0], []).append(c)
    for v in groups.values():
        v.sort(key=lambda c: (c.get("_rank", (True, 0))[:2], c["kind"] != "item"))  # CTO iter 167: the AI block first (interleaved order), then items, then pictures; stable inside
    gcount = {}
    for c in in_room:
        gcount[c["group"][0]] = gcount.get(c["group"][0], 0) + 1
    out_g = [{"id": g, "name": names[g][0], "count": len(v), "cards": [clean(c, st) for c in (v if group == g else v[:FIRST])]} for g, v in groups.items()]
    seen = list(groups) + [g for g in sorted(gcount, key=lambda g: -gcount[g]) if g not in groups]
    # INSP5: ONE ordered list for aisles and chips; INSP6: main items first (Sofa, TV unit, Bed, Headboard, False ceiling, Kitchen, Wardrobe, …), then today's order
    order = sorted(seen, key=lambda g: (insp6.main_rank(names[g][0]), aisle_rank(g), seen.index(g))) if tab == "woa" else seen
    if tab == "woa":
        out_g.sort(key=lambda x: order.index(x["id"]))
    return {"tab": tab, "vv": bool(lst), "room": room, "category": cat, "total": len(shown),
            "rooms": [{"id": x["id"], "name": x["name"], "count": sum(1 for c in uniq if matches(c, x) and (not cat or c["group"][0] == cat))} for x in lst],
            "categories": [{"id": g, "name": names[g][0], "count": gcount[g]} for g in (order if tab == "woa" else sorted(gcount, key=lambda g: -gcount[g])) if g in gcount],
            "groups": out_g, "all_spaces": [{"id": x["id"], "name": x["name"]} for x in lst], "flat_categories": cats, "hearts": st["hearts"]}


def clean(c, st):
    out = {k: v for k, v in c.items() if k not in ("sha", "_rank", "rooms", "style", "group")}
    out["hearted"] = c["key"] in st["hearts"]
    out["look_ok"] = c["kind"] in LOOK
    return out


@router.get("/card1/{sid}/inspirational", summary="PRE4: Inspirational — pool pictures + 'From other homes' as CARD1 cards by category; room / category filters; "
            "first 12 per row (group= returns one row in full). No family, flat code or price.")
async def inspirational(sid: str, room: Optional[str] = None, category: Optional[str] = None, group: Optional[str] = None, warm: bool = False, user=Depends(front)):
    if warm:  # the Inspiration chapter opened: get Inspirational + WoA ready before the tab is tapped
        s, fid, uid = await ctx(sid)
        await ranked("inspirational", fid, uid)
        await ranked("woa", fid, uid)
        return {"ok": True}
    return await drop_gone(await build("inspirational", sid, room, category, group))


@router.get("/card1/{sid}/woa", summary="PRE4: World of Aesthetics — its products and boards as CARD1 cards by category; room / category filters; lazy rows")
async def woa(sid: str, room: Optional[str] = None, category: Optional[str] = None, group: Optional[str] = None, user=Depends(front)):
    return await drop_gone(await build("woa", sid, room, category, group))


async def tv(s):
    """TV mirror for Inspirational / WoA: the tab, the room filter and the first cards (labels only)."""
    f = s.get("focus") or {}
    d = await build(s["sub"], s["id"], f.get("p3_room"), f.get("p3_cat"))
    cards = [c for g in d["groups"] for c in g["cards"]][:24]
    rn = next((x["name"] for x in d["rooms"] if x["id"] == f.get("p3_room")), None)
    h = d["hearts"]
    return {"tab": "Inspirational" if s["sub"] == "inspirational" else "World of Aesthetics", "space": rn or "All rooms",
            "cards": [{"key": c["key"], "asset_id": c.get("asset_id"), "hearted": c["key"] in h, "chip": (h.get(c["key"]) or {}).get("chip"), "label": c.get("source")} for c in cards if c.get("asset_id")]}


# ---------- Studio → Veena Vatika → Coverage ("Nothing wasted") ----------
@router.get("/vv/coverage", summary="PRE4 Owner: per tower and model — total assets, used by flats, shown in Inspirational (read-only)")
async def coverage(include_tests: bool = False, user=Depends(owner)):
    q = {"deleted_at": None, "asset_id": {"$nin": [None, ""]}}
    if not include_tests:
        q["site_id"] = {"$nin": await db.sites.distinct("id", {"test_only": True})}
    rows = [i async for i in db.vv_items.find(q, {"_id": 1, "id": 1, "owner_kind": 1, "owner_id": 1, "tower_id": 1, "site_id": 1, "sha": 1, "archived_at": 1, "hidden_units": 1})]
    models = {m["id"]: m async for m in db.models.find({}, {"_id": 0, "id": 1, "name": 1})}
    towers = {t["id"]: t["name"] async for t in db.towers.find({}, {"_id": 0, "id": 1, "name": 1})}
    sites = {s["id"]: s["name"] async for s in db.sites.find({}, {"_id": 0, "id": 1, "name": 1})}
    flats_by_model, flats_by_tower = {}, {}
    async for u in db.units.find({"model_id": {"$nin": [None, ""]}}, {"_id": 0, "id": 1, "model_id": 1, "tower_id": 1}):
        flats_by_model.setdefault(u["model_id"], set()).add(u["id"])
        flats_by_tower.setdefault(u["tower_id"], set()).add(u["id"])
    seen, out = set(), {}
    for i in sorted(rows, key=lambda r: r["_id"]):  # TST1: the first upload of a shared image is the one counted as shown (was random by id)
        k = (i.get("site_id"), i.get("tower_id"), i["owner_id"] if i.get("owner_kind") == "model" else None)
        r = out.setdefault(k, {"project": sites.get(k[0]), "tower": towers.get(k[1]), "model": (models.get(k[2]) or {}).get("name") if k[2] else "Whole tower",
                               "total": 0, "used_by_flats": 0, "shown_in_inspirational": 0})
        r["total"] += 1
        flats = flats_by_model.get(k[2], set()) if k[2] else flats_by_tower.get(k[1], set())
        if not i.get("archived_at") and flats - set(i.get("hidden_units") or []):
            r["used_by_flats"] += 1
        if not i.get("archived_at") and (not i.get("sha") or i["sha"] not in seen):
            r["shown_in_inspirational"] += 1
        seen.add(i.get("sha"))
    rows = sorted(out.values(), key=lambda r: (r["project"] or "", r["tower"] or "", r["model"] or ""))
    return {"rows": rows, "totals": {k: sum(r[k] for r in rows) for k in ("total", "used_by_flats", "shown_in_inspirational")}}

