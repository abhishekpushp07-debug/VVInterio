"""POOL1 — the Inspirational pool: every approved, credited VV asset that is not in a flat's Specific list, so nothing is wasted.
A base list (boards, library / AI pictures, FM4 items, asset cards, SPEC1 items) is cached and rebuilt when its signature changes; each flat then
drops its own resolved Specific, keeps Private items inside their place, dedupes, ranks for the family and facets. Families see generic labels only."""
import asyncio
import io
import re
import time
from typing import Literal, Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from starlette.concurrency import run_in_threadpool

import cat1
import spec1
from core import AppError, db
from insp1 import gallery_rows, hearted_codes
from pdf1_filters import dist, phash
from pres2 import LEVELS, area_room
from storage import get_object

router = APIRouter(prefix="/api/pool", tags=["POOL1 inspirational pool"])
SHOWN = ["Approved", "Pre-approved"]
LABEL = {"board": "Inspiration board", "library": "VV library", "home": "From another VV home", "ai": "AI-made picture · VV Interio"}
AREA_KEY = {"Living": "living", "Bedroom": "master", "Kids": "kids", "Dining": "dining", "Kitchen": "kitchen", "Study": "study", "Bath": "bath", "Balcony": "balcony",
            "Pooja": "pooja", "Foyer": "foyer"}
BOARD_ROOM = {"Living room": "living", "Master bedroom": "master", "Kids room": "kids", "Dining": "dining", "Kitchen": "kitchen", "Study": "study", "Bath": "bath",
              "Balcony": "balcony", "Pooja": "pooja", "Foyer": "foyer", "Guest room": "guest", "Bedroom": "bedroom"}
BED = {"master", "bedroom", "guest"}
NEAR = 4
_cache = {"sig": None, "rows": [], "at": 0}
_lock = asyncio.Lock()
LIB1_HIDDEN = ["technical", "off_topic"]


def room_key(v):
    a = area_room(v or "")
    if a:
        return AREA_KEY[a]
    v = (v or "").lower()
    return "living" if "drawing" in v else v.replace(" ", "_") or None


def small(u):
    """Linked Unsplash photos: a 600 px grid thumb instead of the 2000 px original (the viewer keeps the large one)."""
    return re.sub(r"([?&])w=\d+", r"\1w=600", u) if "images.unsplash.com" in (u or "") else u


def num(v):
    """Quality is a number on fit cards and a {score, …} dict on some pictures."""
    if isinstance(v, dict):
        v = v.get("score") or v.get("overall") or v.get("q")
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def style_key(v):
    return re.sub(r"[^a-z]+", " ", (v or "").lower()).strip() or None


async def latest(coll, field, q=None):
    d = await db[coll].find_one({**(q or {}), field: {"$exists": True}}, {"_id": 0, field: 1}, sort=[(field, -1)])
    for k in field.split("."):
        d = (d or {}).get(k)
    return d


async def signature():
    """Cheap, indexed reads that move when boards, approvals, Specific items, FM4 items or asset cards change."""
    return tuple(await asyncio.gather(
        db.pictures.count_documents({"status": {"$in": SHOWN}}), latest("pictures", "decided_at"), db.pictures.count_documents({"reuse_blocked": {"$exists": True}}),
        db.boards.count_documents({"mb23_status": "approved"}), latest("boards", "mb23_review.at"), db.boards.count_documents({"hidden": True}),
        db.spec_items.count_documents({"archived_at": None}), latest("spec_items", "updated_at"), latest("spec_items", "archived_at"),
        db.items.count_documents({"status": "approved"}), latest("items", "updated_at"), db.asset_cards.count_documents({"status": {"$ne": "draft"}, "archived_at": None}),
        latest("asset_cards", "updated_at"), db.pictures.count_documents({"test_only": True}), latest("pictures", "updated_at"),
        db.lib1_inventory.count_documents({"kind": {"$in": LIB1_HIDDEN}})))


async def ensure_indexes():
    for c, k in (("pictures", "status"), ("pictures", "decided_at"), ("pictures", "reuse_blocked"), ("boards", "mb23_status"), ("boards", "mb23_review.at"),
                 ("spec_items", "updated_at"), ("spec_items", "archived_at"), ("items", "status"), ("items", "updated_at"), ("pictures", "updated_at"),
                 ("pictures", "test_only"), ("asset_cards", "updated_at"), ("tag_usage", "ref_id")):
        await db[c].create_index(k)
    return "POOL1 indexes ready"


async def spec_phash(it):
    """PDF1's pHash of a SPEC1 picture, stored on the item the first time it's needed."""
    a = await db.assets.find_one({"id": it["asset_id"]}, {"_id": 0, "variants": 1})
    v = (a or {}).get("variants") or {}
    path = (v.get("card") or v.get("thumb") or v.get("original") or {}).get("path")
    if not path:
        return None
    from PIL import Image
    data, _ = await run_in_threadpool(get_object, path)
    h = await run_in_threadpool(lambda: phash(Image.open(io.BytesIO(data))))
    await db.spec_items.update_one({"id": it["id"]}, {"$set": {"phash": h}})
    return h


def dedupe(rows):
    """Exact key first, then near pHash (Hamming ≤ 4) inside 16-bit bands — the better-ranked picture stays."""
    seen, out, bands = set(), [], {}
    for r in sorted(rows, key=lambda r: -r["quality"]):
        if r["key"] in seen:
            continue
        h = r.get("phash")
        if h and len(h) == 16:
            twins = {k for i in range(4) for k in bands.get((i, h[i * 4:(i + 1) * 4]), ())}
            if any(dist(h, t) <= NEAR for t in twins):
                continue
            for i in range(4):
                bands.setdefault((i, h[i * 4:(i + 1) * 4]), []).append(h)
        seen.add(r["key"])
        out.append(r)
    return out


async def build():
    cats = {t["name"].lower(): t["id"] async for t in db.tags.find({"group": "categories", "archived_at": None}, {"_id": 0, "id": 1, "name": 1})}
    rows = []
    for b in await gallery_rows():
        rows.append({"key": f"board:{b['code']}", "kind": "board", "source": "board", "id": b["code"], "code": b["code"], "render_id": b["render_id"], "title": b["title"],
                     "asset_id": b["asset_id"], "thumb": b["thumb_url"], "large": b["large_url"], "room_key": BOARD_ROOM.get(b["room"], room_key(b["room"])), "style": b["style"],
                     "level": b["level"], "categories": b["categories"], "quality": 0.9 + min(b["loved"], 10) / 100, "fresh": b["added_at"], "phash": None, "credit": None, "staff": None})
    fit = {f["id"]: f async for f in db.fit_cards.find({}, {"_id": 0, "id": 1, "level": 1, "style": 1, "quality": 1})}
    hid = await db.lib1_inventory.distinct("assets", {"kind": {"$in": LIB1_HIDDEN}})  # LIB1: technical drawings and off-topic pictures stay staff-only
    pics = [p async for p in db.pictures.find({"status": {"$in": SHOWN}, "reuse_blocked": {"$exists": False}, "test_only": {"$ne": True}, "credit": {"$nin": [None, {}]},
                                               "asset_id": {"$nin": hid}},
                                              {"_id": 0, "id": 1, "source": 1, "asset_id": 1, "display": 1, "title": 1, "room_class": 1, "style": 1, "phash": 1, "quality": 1,
                                               "decided_at": 1, "created_at": 1, "credit": 1, "licence": 1})]
    pcat = await cat1.categories_of({p["id"] for p in pics})
    for p in pics:
        ai = p.get("source") in ("vv", "AI (Gemini)") or str((p.get("licence") or {}).get("code", "")).startswith("vv")
        src = p.get("asset_id") and f"/api/media/{p['asset_id']}"
        disp = (p.get("display") or {}).get("src")
        if not (src or disp):
            continue
        f = fit.get(p["id"]) or {}
        rows.append({"key": f"pic:{p['id']}", "kind": "picture", "source": "ai" if ai else "library", "id": p["id"], "title": p.get("title") or "VV library picture",
                     "asset_id": p.get("asset_id"), "thumb": f"{src}/card" if src else small(disp), "large": f"{src}/large" if src else disp,
                     "room_key": room_key(p.get("room_class")), "style": f.get("style") or p.get("style"), "level": f.get("level"), "categories": sorted(pcat.get(p["id"], ())),
                     "quality": num(f.get("quality")) or num(p.get("quality")) or 0.5, "fresh": p.get("decided_at") or p.get("created_at") or "", "phash": p.get("phash"),
                     "credit": (p.get("credit") or {}).get("text") or (p.get("credit") or {}).get("name"), "staff": {"source": p.get("source")}})
    async for i in db.items.find({"status": "approved", "hero_asset": {"$nin": [None, ""]}}, {"_id": 0, "id": 1, "title": 1, "hero_asset": 1, "family": 1, "rooms": 1, "theme": 1, "created_at": 1}):
        c = cats.get((cat1.FAMILY_CATEGORY.get(i.get("family")) or "").lower())
        rows.append({"key": f"item:{i['id']}", "kind": "picture", "source": "library", "id": i["id"], "title": i.get("title") or "VV library", "asset_id": i["hero_asset"],
                     "thumb": f"/api/media/{i['hero_asset']}/card", "large": f"/api/media/{i['hero_asset']}/large", "room_key": room_key((i.get("rooms") or [""])[0]),
                     "style": None, "level": i.get("theme"), "categories": [c] if c else [], "quality": 0.6, "fresh": i.get("created_at") or "", "phash": None, "credit": None,
                     "staff": {"source": "FM4 item"}})
    async for a in db.asset_cards.find({"status": {"$ne": "draft"}, "archived_at": None}, {"_id": 0}):
        aid = (a.get("card") or {}).get("asset_id")
        if aid:
            rows.append({"key": f"card:{a['id']}", "kind": "picture", "source": "library", "id": a["id"], "title": (a.get("card") or {}).get("title") or "VV library",
                         "asset_id": aid, "thumb": f"/api/media/{aid}/card", "large": f"/api/media/{aid}/large", "room_key": None, "style": None, "level": None,
                         "categories": [], "quality": 0.5, "fresh": a.get("imported_at") or "", "phash": None, "credit": None, "staff": {"source": "asset card"}})
    base = dedupe(rows)
    names = {}
    async for s in db.spec_items.find({"archived_at": None}, {"_id": 0}):
        h = s.get("phash") or await spec_phash(s)
        if s["site_id"] not in names:
            names[s["site_id"]] = (await db.sites.find_one({"id": s["site_id"]}, {"_id": 0, "name": 1}) or {"gone": True}).get("name", False)
        if names[s["site_id"]] is False:  # REL3: an item whose society was deleted (test residue) never reaches a meeting — its file went with it
            continue
        base.append({"key": f"spec:{s['id']}", "kind": "picture", "source": "home", "id": s["id"], "title": s.get("caption") or "Made for a VV home", "asset_id": s["asset_id"],
                     "thumb": f"/api/media/{s['asset_id']}/card", "large": f"/api/media/{s['asset_id']}/large", "room_key": s["room_id"].removeprefix("tg-roo-"),
                     "style": None, "level": "royal" if s.get("level") == "luxe" else (None if s.get("level") == "any" else s.get("level")), "categories": [s["category_id"]],
                     "quality": 0.8, "fresh": s["created_at"], "phash": h, "spec_phash": True, "sha256": s.get("sha256"), "private": bool(s.get("private")),
                     "place_kind": s["place_kind"], "place_id": s["place_id"], "site_id": s["site_id"], "tower_id": s.get("tower_id"),
                     "origin_picture": (s.get("origin") or {}).get("picture"), "credit": None,
                     "staff": {"source": "SPEC1", "place": f"{names[s['site_id']] or 'Society'} · {s['place_kind']}", "item": s["id"]}})
    return base


async def base_rows():
    sig = await signature()
    if _cache["sig"] != sig or time.time() - _cache["at"] > 900:
        async with _lock:
            if _cache["sig"] != sig or time.time() - _cache["at"] > 900:
                _cache["rows"], _cache["sig"], _cache["at"] = await build(), sig, time.time()
    return _cache["rows"]


def in_scope(r, p, fid):
    return (r["place_kind"] == "flat" and r["place_id"] == fid) or (r["place_kind"] == "tower" and r["place_id"] == p["tower_id"]) or (r["place_kind"] == "project" and r["place_id"] == p["site_id"])


async def flat_pool(fid):
    """This flat's pool rows (unranked): base minus its shown Specific (id, sha256, pHash, origin picture); hidden ones come back; Private stays in its place."""
    p = await spec1.place("flat", fid)
    shown = [x for x in await spec1.resolve(fid, with_hidden=True) if not x["hidden"]]
    docs = {d["id"]: d async for d in db.spec_items.find({"id": {"$in": [x["id"] for x in shown]}}, {"_id": 0, "id": 1, "sha256": 1, "phash": 1, "origin": 1})}
    ids, shas = set(docs), {d.get("sha256") for d in docs.values()}
    hs = [d["phash"] for d in docs.values() if d.get("phash")]
    origins = {(d.get("origin") or {}).get("picture") for d in docs.values()} - {None}
    rows = await base_rows()
    placed = {r["origin_picture"] for r in rows if r["source"] == "home" and r.get("origin_picture") and r["id"] not in ids and not (r["private"] and not in_scope(r, p, fid))}
    out = []
    for r in rows:
        if r["source"] == "home":
            if r["id"] in ids or r.get("sha256") in shas or (r["private"] and not in_scope(r, p, fid)) or (r["phash"] and any(dist(r["phash"], h) <= NEAR for h in hs)):
                continue
        elif r["kind"] == "picture" and (r["id"] in origins or r["id"] in placed):  # a library picture placed somewhere shows once, as that home's picture
            continue
        out.append(r)
    return dedupe([r for r in out if r["source"] == "home"]) + [r for r in out if r["source"] != "home"], p


async def family_wants(family_id, fid):
    """The family's room keys, and their chosen style + level (from INSP1's Present preset)."""
    if not family_id:
        return set(), None, None
    from insp1 import present_preset
    import selection as SEL
    pre = await present_preset(family_id, fid, None)
    try:
        c = await SEL.context(family_id, fid)
        keys = {AREA_KEY[a] for a in (area_room(x.get("area_type") or x.get("name")) for x in c["flat"]["rooms"] if x.get("scope") != "out") if a}
    except AppError:
        keys = set()
    return keys, style_key(pre.get("style")), pre.get("level")


BED_NAME = {"bedroom": "master", "guest": "guest"}


def lvl(v):
    """minimal / modern / royal only — FM4 themes like "modern, royal" take their first."""
    v = (str(v or "").split(",")[0]).strip().lower()
    return {"luxe": "royal"}.get(v, v) if v in ("minimal", "modern", "royal", "luxe") else None


def mix(hit, top=60, every=6):
    """POOL1 (a): All view — about 1 board in every 6 cards across the first screens, each list keeping its family-room ranking."""
    boards, pics = [r for r in hit if r["kind"] == "board"], [r for r in hit if r["kind"] != "board"]
    out = []
    while (boards or pics) and len(out) < top:
        out.append(boards.pop(0) if (len(out) % every == 2 and boards) or not pics else pics.pop(0))
    pos = {id(r): i for i, r in enumerate(hit)}
    return out + sorted(boards + pics, key=lambda r: pos[id(r)])


def same_room(a, keys):
    return a in keys or (a in BED and keys & BED)


def card(r, hearted, staff):
    out = {k: r.get(k) for k in ("key", "kind", "source", "id", "code", "render_id", "title", "asset_id", "thumb", "large", "credit", "categories")}
    out.update(label=LABEL[r["source"]], room=r.get("room_name"), style=r.get("style_name"), level=r.get("level"), level_label=LEVELS.get(r.get("level")) if r.get("level") else None,
               hearted=hearted)
    if staff:
        out["staff"] = r.get("staff")  # place names only here — the UI shows them in the staff row, never on a card or the TV
    return out


@router.get("/flats/{fid}", summary="POOL1: a flat's Inspirational pool — every approved VV asset not in its Specific list, family rooms first, then style + level; "
            "Category / Room / Style / Level / Source filters with counts, search, paging; views all · boards · pictures. Family labels only; staff meta separate. No prices.")
async def pool(fid: str, family_id: Optional[str] = None, view: Literal["all", "boards", "pictures"] = "all", category: Optional[str] = None, room: Optional[str] = None,
               style: Optional[str] = None, level: Optional[str] = None, source: Optional[Literal["board", "library", "home", "ai"]] = None, q: Optional[str] = None,
               page: int = Query(0, ge=0), per: int = Query(24, ge=1, le=96), user=Depends(spec1.READ)):
    rows, _ = await flat_pool(fid)
    keys, want_style, want_level = await family_wants(family_id, fid)
    rnames = {t["id"].removeprefix("tg-roo-"): t["name"] async for t in db.tags.find({"group": "rooms", "archived_at": None}, {"_id": 0, "id": 1, "name": 1})}
    cnames = {t["id"]: t["name"] async for t in db.tags.find({"group": "categories", "archived_at": None}, {"_id": 0, "id": 1, "name": 1})}
    rows = [{**r, "room_name": rnames.get(r["room_key"]) or rnames.get(BED_NAME.get(r["room_key"])), "level": lvl(r["level"]),
             "style_name": (style_key(r["style"]) or "").title() or None} for r in rows]
    rows.sort(key=lambda r: str(r["fresh"] or ""), reverse=True)  # freshness breaks quality ties (stable sort)
    rows.sort(key=lambda r: (not same_room(r["room_key"], keys), not (want_style and style_key(r["style"]) == want_style or want_level and r["level"] == want_level), -r["quality"]))
    ql = (q or "").strip().lower()
    f = {"category": category, "room": room, "style": style, "level": level, "source": source}

    def ok(r, skip=None):
        g = {**f, skip: None} if skip else f
        return ((view == "all" or (view == "boards") == (r["kind"] == "board")) and (not g["category"] or g["category"] in r["categories"])
                and (not g["room"] or r["room_name"] == g["room"]) and (not g["style"] or r["style_name"] == g["style"]) and (not g["level"] or r["level"] == g["level"])
                and (not g["source"] or r["source"] == g["source"]) and (not ql or ql in " ".join(x for x in (r["title"], r["room_name"], r["style_name"]) if x).lower()))

    def facet(key, vals):
        c = {}
        for r in rows:
            if ok(r, key):
                for v in vals(r):
                    if v:
                        c[v] = c.get(v, 0) + 1
        return dict(sorted(c.items(), key=lambda kv: -kv[1]))
    hit = [r for r in rows if ok(r)]
    if view == "all" and not any(f.values()) and not ql:
        hit = mix(hit)
    counts = {"category": {cnames.get(k, k): n for k, n in facet("category", lambda r: r["categories"]).items()}, "room": facet("room", lambda r: [r["room_name"]]),
              "style": facet("style", lambda r: [r["style_name"]]), "level": facet("level", lambda r: [r["level"]]), "source": facet("source", lambda r: [r["source"]])}
    hearts, codes = set(), set()
    if family_id:
        from insp2 import hearts as h2
        hearts = set((await h2(family_id, fid, user))["keys"])
        codes = await hearted_codes(family_id)
    staff = True  # every caller is studio staff (READ); families never call this API
    ids = {"category": [{"id": k, "name": cnames.get(k, k)} for k in facet("category", lambda r: r["categories"])]}
    return {"total": len(hit), "all": len(rows), "page": page, "per": per, "view": view, "counts": counts, "category_ids": ids["category"], "labels": LABEL, "levels": LEVELS,
            "family": {"rooms": sorted(keys), "style": want_style, "level": want_level},
            "items": [card(r, (r["code"] in codes) if r["kind"] == "board" else (f"specific:{r['id']}" in hearts if r["source"] == "home" else f"picture:{r['key']}" in hearts), staff)
                      for r in hit[page * per:(page + 1) * per]]}


# ---------- Studio → Unused pictures (REQ-1431) ----------
async def unused_rows():
    used = {c["picture_id"] async for b in db.boards.find({"mb23_credits.0": {"$exists": True}}, {"_id": 0, "mb23_credits.picture_id": 1}) for c in b["mb23_credits"] if c.get("picture_id")}
    used |= {f["id"] async for f in db.fit_cards.find({"slot_id": {"$nin": [None, ""]}}, {"_id": 0, "id": 1})}
    used |= {(s.get("origin") or {}).get("picture") async for s in db.spec_items.find({"archived_at": None, "origin.picture": {"$exists": True}}, {"_id": 0, "origin": 1})}
    return [r for r in await base_rows() if r["key"].startswith("pic:") and r["asset_id"] and r["id"] not in used]


@router.get("/unused", summary="POOL1 Studio → Unused pictures: approved stored pictures on no board, no design slot and no Specific item — with category and room")
async def unused(category: Optional[str] = None, room: Optional[str] = None, page: int = Query(0, ge=0), per: int = Query(48, ge=1, le=200), user=Depends(spec1.WRITE)):
    rows = await unused_rows()
    cn = {t["id"]: t["name"] async for t in db.tags.find({"group": "categories", "archived_at": None}, {"_id": 0, "id": 1, "name": 1})}
    rn = {t["id"].removeprefix("tg-roo-"): t["name"] async for t in db.tags.find({"group": "rooms", "archived_at": None}, {"_id": 0, "id": 1, "name": 1})}
    hit = [r for r in rows if (not category or category in r["categories"]) and (not room or r["room_key"] == room)]
    return {"total": len(hit), "all": len(rows), "page": page, "per": per,
            "items": [{"id": r["id"], "title": r["title"], "asset_id": r["asset_id"], "thumb": r["thumb"], "source": r["source"], "label": LABEL[r["source"]], "credit": r["credit"],
                       "categories": [{"id": c, "name": cn.get(c, c)} for c in r["categories"]], "category_id": (r["categories"] or [None])[0],
                       "room_key": r["room_key"], "room": rn.get(r["room_key"]), "room_id": f"tg-roo-{r['room_key']}" if r["room_key"] in rn else None}
                      for r in hit[page * per:(page + 1) * per]]}


class PlaceIn(BaseModel):
    kind: Literal["project", "tower", "flat"]
    place_id: str
    category_id: str = ""
    room_id: str = ""
    level: str = "any"


@router.post("/unused/{pid}/place", summary="POOL1 'Add to a place…': make this unused picture a Specific item on a project / tower / flat (it then leaves the Unused list)")
async def add_to_place(pid: str, b: PlaceIn, user=Depends(spec1.WRITE)):
    pic = await db.pictures.find_one({"id": pid, "status": {"$in": SHOWN}}, {"_id": 0, "id": 1, "asset_id": 1, "title": 1})
    if not pic or not pic.get("asset_id"):
        raise AppError(404, "Only approved pictures stored by VV can be added to a place")
    p = await spec1.place(b.kind, b.place_id)
    if p["personal"] and b.kind != "flat":
        raise AppError(400, "Beautiful personal homes don't share pictures — add them on each home")
    cid, rid = await spec1.check_tags(b.category_id, b.room_id)
    a = await db.assets.find_one({"id": pic["asset_id"]}, {"_id": 0, "variants": 1, "mime": 1})
    v = (a or {}).get("variants") or {}
    best = v.get("original") or v.get("large") or {}
    data, mime = await run_in_threadpool(get_object, best["path"])
    it = await spec1.create_item(p, user, data, best.get("mime") or mime, pic.get("title") or pid, cid, rid, spec1.level_of(b.level), "", {"picture": pid, "pdf_name": None})
    return it
