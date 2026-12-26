"""CARD1 — Universal card + Heart = select (REQ-1848..1870). Present 2.0 backend: one image-card list per InDesign sub-tab, per-room
selections (own collection `card1_selections`), selection rules (one pattern per space; one product per category per space unless
"allow several"), Undo for 10 s. Earlier hearts (sels.<unit>.insp_hearts, favourites) are READ as selections — never rewritten;
new hearts of inspiration kinds are mirrored into insp_hearts so the book / share / Summary keep showing every loved item."""
import re
import uuid
from datetime import datetime, timedelta, timezone
from typing import Literal, Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field

import pres2
import present2
import selection as SEL
import vibe1
from core import AppError, db, now_iso
from families import front, session

router = APIRouter(prefix="/api/card1", tags=["CARD1 universal card + heart"])
INSP_KINDS = ("poster", "picture", "starter", "specific")  # kinds the book reads from insp_hearts
WHOLE_KINDS = ("design", "poster", "vibe", "colour", "gallery_vibe", "board", "palette")  # IND2: InDesign boards + palettes  # GAL1: a Your home photo as a room / whole-home vibe  # designs, boards, home vibes, colours may be "Whole home"
UNDO_S = 10
TABS = Literal["designs", "inspiration", "vibe", "rooms", "colours"]


async def ctx(sid):
    s = await session(sid)
    uid = await present2.unit_of(sid)
    if not s.get("family_id") or not uid:
        raise AppError(400, "Link a family flat to this meeting first")
    return s, s["family_id"], uid


def media(aid, v="card"):
    return f"/api/media/{aid}/{v}" if aid else None


async def flat_spaces(fid, uid, user):
    """This flat's spaces: MOD1 pack (flat → model → tower → project) for VV flats, else the in-scope rooms of its flat type."""
    p = await present2.unit_pack(uid)
    lst = (p or {}).get("spaces", {}).get("list") or []
    if lst:
        return [{"id": x["id"], "name": x["name"], "patterns": x.get("patterns") or [], "categories": x.get("categories") or []} for x in lst]
    try:
        col = await pres2.family_colours(fid, unit_id=uid, user=user)
    except AppError:
        return []
    return [{"id": r["room_id"], "name": r["room"], "patterns": [], "categories": []} for r in col["rooms"]]


async def selections(fid, uid):
    rows = [r async for r in db.card1_selections.find({"family_id": fid, "unit_id": uid}, {"_id": 0, "family_id": 0, "session_id": 0}).sort("at", 1)]
    have = {r["key"] for r in rows}
    f = await db.projects.find_one({"id": fid}, {"_id": 0, f"sels.{uid}.insp_hearts": 1, f"sels.{uid}.favourites": 1})
    sel = ((f or {}).get("sels") or {}).get(uid) or {}
    for k, v in (sel.get("insp_hearts") or {}).items():  # REQ-1865: earlier hearts are selections (Whole home when no room saved)
        if k not in have:
            rows.append({"id": f"legacy:{k}", "key": k, "kind": v.get("kind"), "title": v.get("title"), "asset_id": v.get("asset_id"), "img": v.get("img"),
                         "room_id": v.get("room_id"), "room": v.get("room") or "Whole home", "legacy": True, "at": v.get("at")})
    for x in sel.get("favourites") or []:
        k = f"item:{x['item_key']}"
        if k not in have:
            rows.append({"id": f"legacy-fav:{x['id']}", "key": k, "kind": "item", "room_id": x.get("room_id"), "room": x.get("room_id") or "Whole home", "legacy": True, "at": x.get("at")})
    return rows


def summary(rows):
    """key → {rooms, chip}: "Living room", "Living room +2", "Whole home", or "No longer available" (archived item, heart kept)."""
    by = {}
    for r in rows:
        by.setdefault(r["key"], []).append(r)
    out = {}
    for k, rs in by.items():
        names = ["Whole home" if not r.get("room_id") else (r.get("room") or r["room_id"]) + (" · Look" if r.get("look") else "") for r in rs]
        whole = "Whole home" in names
        if all(r.get("unavailable") for r in rs):
            out[k] = {"rooms": [r.get("room_id") for r in rs], "chip": "No longer available", "unavailable": True}
            continue
        out[k] = {"rooms": [r.get("room_id") for r in rs], "chip": "Whole home" if whole else names[0] + (f" +{len(names) - 1}" if len(names) > 1 else "")}
    return out


async def state(fid, uid, spaces=None):
    rows = await selections(fid, uid)
    ids = [r["key"].split(":", 1)[1] for r in rows if r["kind"] in ("pattern", "product")]
    live = {i["id"] async for i in db.vv_items.find({"id": {"$in": ids}, "archived_at": None, "deleted_at": None}, {"_id": 0, "id": 1})} if ids else set()
    for r in rows:
        if r["kind"] in ("pattern", "product") and r["key"].split(":", 1)[1] not in live:
            r["unavailable"] = True
    return {"selections": rows, "hearts": summary(rows)}


async def mirror(fid, uid, key, on, card=None):
    """Keep insp_hearts (what the book / share / Summary read) in step for inspiration kinds. Returns how to undo it."""
    kind = key.split(":", 1)[0]
    if kind not in INSP_KINDS:
        return None
    try:
        c = await SEL.context(fid, uid)
    except AppError:  # no flat type: the book has nothing to read anyway
        return None
    sel = c["sel"]
    h = sel.setdefault("insp_hearts", {})
    if on and key not in h:
        cid = key.split(":", 1)[1]
        h[key] = {"kind": kind, "id": cid, "title": ((card or {}).get("title") or "")[:120], "asset_id": (card or {}).get("asset_id"),
                  "picture_id": cid.split(":", 1)[1] if cid.startswith("pic:") else None,
                  "img": (card or {}).get("img") if str((card or {}).get("img") or "").startswith("http") else None, "at": now_iso(), "by": "CARD1"}
        await SEL.write(fid, uid, sel["version"], sel)
        return {"added": key}
    if not on and key in h:
        old = h.pop(key)
        await SEL.write(fid, uid, sel["version"], sel)
        return {"removed": {key: old}}
    return None


async def unmirror(fid, uid, m):
    if not m:
        return
    c = await SEL.context(fid, uid)
    sel = c["sel"]
    h = sel.setdefault("insp_hearts", {})
    if m.get("added"):
        h.pop(m["added"], None)
    for k, v in (m.get("removed") or {}).items():
        h[k] = v
    await SEL.write(fid, uid, sel["version"], sel)


async def ping(sid, key):
    """TV: bump the session so the paired TV re-reads ♥ state on its next poll (≤ 1 s)."""
    await db.present_sessions.update_one({"id": sid}, {"$set": {"card1_at": now_iso(), "card1_key": key}, "$inc": {"seq": 1}})


# ---------- cards per sub-tab ----------
def card(key, kind, title, aid=None, thumb=None, large=None, room_id=None, details=None, **extra):
    return {"key": key, "kind": kind, "title": title, "img": thumb or media(aid, "card"), "large": large or media(aid, "original"), "original": aid and media(aid, "original"), "asset_id": aid,
            "room_id": room_id, "details": {k: v for k, v in (details or {}).items() if v}, **extra}


def dims(it):
    """PROD1 sizes are W × D × H cm: shown in ft-in (its size_ft) and m."""
    cm = [x for x in (it.get("w"), it.get("d"), it.get("h")) if x]
    if not cm:
        return None
    m = " × ".join(f"{x / 100:.2f}" for x in cm) + " m"
    return f"{it['size_ft']} · {m}" if it.get("size_ft") else m


async def tab_cards(tab, fid, uid, user, room=None, theme=None, page=0):
    if tab == "designs":
        d = await SEL.indesign(fid, theme=theme or "minimal", unit_id=uid, prices=False, user=user)
        out = []
        for s in d["styles"]:
            cov = next((r.get("cover") for r in s.get("rooms") or [] if r.get("cover")), None) or {}
            aid = ((s.get("hero") or {}).get("source") == "vv" and s["hero"].get("asset_id")) or cov.get("asset_id") or next(iter(cov.get("products") or []), None)  # IND2: render / board, never a reference
            out.append(card(f"design:{s['style_id']}", "design", s["name"], aid, details={"name": s["name"], "notes": " ".join(s.get("story") or [])[:400], "source": s.get("label")}))
        return out
    if tab == "inspiration":  # IND2 REQ-2135: curated boards only — the raw pool lives in Inspiration → World of Aesthetics aisles
        import insp1
        rows = await insp1.gallery_rows() if page == 0 else []
        return [card(f"poster:{b['code']}", "poster", b.get("title") or "Board", b.get("asset_id"), b.get("thumb_url"), b.get("large_url"),
                     details={"name": b.get("title"), "room": b.get("room"), "notes": " · ".join(b.get("mood_words") or []), "source": "Inspiration board"}) for b in rows]
    if tab == "vibe":
        v = await vibe1.boards(level=None, style=None, room=None, colour=None, user=user)
        return [card(f"vibe:{x['id']}", "vibe", x["title"], x.get("asset_id"), x.get("thumb_url"), x.get("large_url"),
                     details={"name": f"{x['title']} — {x.get('subtitle') or ''}".strip(" —"), "notes": " · ".join(x.get("mood_words") or []), "source": x.get("style")}) for x in v["items"]]
    sp = await flat_spaces(fid, uid, user)
    if tab == "colours":
        col = await pres2.family_colours(fid, unit_id=uid, user=user)
        out, seen = [], set()
        for r in col["rooms"]:
            for b in r.get("boards") or []:
                if b["code"] in seen:
                    continue
                seen.add(b["code"])
                out.append(card(f"colour:{b['code']}", "colour", b.get("title") or b.get("name"), b.get("asset_id"), room_id=r["room_id"],
                                swatches=[c["hex"] for c in b.get("colours") or []][:6],
                                details={"name": b.get("title") or b.get("name"), "notes": ", ".join(c["name"] for c in b.get("colours") or []), "room": r["room"]}))
        return out
    # rooms: the boards of one room + (VV flats) its patterns and products with the walkthrough defaults
    rid = room or (sp[0]["id"] if sp else None)
    s = next((x for x in sp if x["id"] == rid), None)
    out = []
    if s:
        for pt in s["patterns"]:
            out.append(card(f"pattern:{pt['id']}", "pattern", pt.get("name") or pt.get("file") or "Pattern", pt.get("asset_id"), room_id=rid, default=bool(pt.get("default")),
                            details={"name": pt.get("name"), "room": s["name"], "notes": pt.get("notes"), "source": pt.get("label")}))
        for c in s["categories"]:
            for pr in c.get("products") or []:
                out.append(card(f"product:{pr['id']}", "product", pr.get("name") or "Product", pr.get("asset_id"), room_id=rid, category_id=c["id"],
                                allow_several=bool(c.get("allow_several")), default=bool(pr.get("default")), category=c["name"],
                                details={"name": pr.get("name"), "room": f"{s['name']} · {c['name']}", "size": dims(pr), "material": pr.get("material"),
                                         "finish": pr.get("finish"), "notes": pr.get("notes"), "source": pr.get("label") or pr.get("brand")}))
    try:
        col = await pres2.family_colours(fid, unit_id=uid, user=user)
        r = next((x for x in col["rooms"] if x["room_id"] == rid or x["room"] == (s or {}).get("name")), None)
        for b in (r or {}).get("boards") or []:
            out.append(card(f"poster:{b['code']}", "poster", b.get("title") or b.get("name"), b.get("asset_id"), room_id=rid,
                            details={"name": b.get("title") or b.get("name"), "room": r["room"], "source": "Mood board"}))
    except AppError:
        pass
    return out


@router.get("/{sid}/cards/{tab}", summary="CARD1: image-only cards of one InDesign sub-tab (no prices), this flat's spaces, and the family's ♥ state")
async def get_cards(sid: str, tab: TABS, room: Optional[str] = None, theme: Optional[str] = None, page: int = Query(0, ge=0), user=Depends(front)):
    s, fid, uid = await ctx(sid)
    try:
        cards = await tab_cards(tab, fid, uid, user, room=room, theme=theme, page=page)
        msg = None
    except AppError as e:
        cards, msg = [], e.message
    sp = await flat_spaces(fid, uid, user)
    st = await state(fid, uid)
    sels = [r for r in st["selections"] if not r.get("unavailable")]
    for c in cards:  # REQ-1864: Default while nothing of its own kind (pattern / that product category) is hearted in its space
        same = [r for r in sels if r.get("room_id") == c.get("room_id") and r["kind"] == c["kind"] and (c["kind"] != "product" or r.get("category_id") == c.get("category_id"))]
        c["show_default"] = bool(c.pop("default", False)) and not same
        c["hearted"] = c["key"] in st["hearts"]
    return {"tab": tab, "room": room or (sp[0]["id"] if tab == "rooms" and sp else None), "cards": cards, "message": msg,
            "spaces": [{"id": x["id"], "name": x["name"]} for x in sp], "hearts": st["hearts"]}


@router.get("/{sid}/selections", summary="CARD1: this family's selections for this flat (new + earlier hearts read as selections)")
async def get_selections(sid: str, user=Depends(front)):
    s = await session(sid)
    if not s.get("family_id") or not await present2.unit_of(sid):  # REL3: a guest meeting without a flat reads as "nothing chosen yet", not a 400
        return {"selections": [], "hearts": summary([]), "unit_id": None}
    s, fid, uid = await ctx(sid)
    return {**(await state(fid, uid)), "unit_id": uid}


class HeartIn(BaseModel):
    key: str = Field(..., max_length=200)
    kind: Literal["design", "poster", "picture", "specific", "starter", "vibe", "colour", "pattern", "product", "item", "gallery_vibe", "board", "palette", "jewel"]
    title: str = ""
    asset_id: Optional[str] = None
    img: Optional[str] = None
    rooms: list[str] = []
    whole: bool = False
    category_id: Optional[str] = None
    allow_several: bool = False
    category_name: Optional[str] = Field(None, max_length=80, description="PRE4: product category by name — matched to each chosen room's category")
    look: bool = Field(False, description="PRE4: a board / vibe saved as the room's look")
    source: Optional[str] = Field(None, max_length=80, description="PRE4: Pool · From <tower> · <model> · World of Aesthetics")
    planner: Optional[Literal["vb1"]] = Field(None, description="VB1: a 'Use this vibe' choice — that room's plan follows the VB1 planner from now on")


async def audit(user, fid, action, key, title, rooms):
    """PRE4 REQ-1920: who, family, item, room, time — for every heart / replace / remove / undo."""
    await db.card1_audit.insert_one({"id": uuid.uuid4().hex[:12], "action": action, "by": user["name"], "user_id": user.get("id"), "family_id": fid, "key": key,
                                     "title": (title or "")[:120], "rooms": rooms, "at": now_iso()})


def cat_key(n):
    k = re.sub(r"[^a-z0-9]+", " ", (n or "").lower()).strip()
    if k.endswith("ies"):  # IND2: Accessories / Accessory, Shelves / Shelf, Benches / Bench share one aisle
        return k[:-3] + "y"
    if k.endswith("ves"):
        return k[:-3] + "f"
    if k.endswith(("ches", "shes", "xes", "sses")):
        return k[:-2]
    return k[:-1] if k.endswith("s") and not k.endswith("ss") else k


async def room_cats(uid):
    """PRE4: this flat's product categories per space (MOD1 pack)."""
    p = await present2.unit_pack(uid)
    return {sp["id"]: [{"id": c["id"], "name": c["name"], "allow_several": bool(c.get("allow_several"))} for c in sp.get("categories") or []]
            for sp in (p or {}).get("spaces", {}).get("list") or []}


@router.post("/{sid}/heart", summary="CARD1: Save ♥ — one selection per chosen room (or Whole home); pattern / product rules replace with Undo")
async def heart(sid: str, b: HeartIn, user=Depends(front)):
    s, fid, uid = await ctx(sid)
    if not b.rooms and not b.whole:
        raise AppError(400, "Choose a room or Whole home")
    if b.whole and b.kind not in WHOLE_KINDS:
        raise AppError(400, "Only designs, boards, home vibes and colours can be for the whole home")
    names = {x["id"]: x["name"] for x in await flat_spaces(fid, uid, user)}
    if b.key.startswith("hboard:"):  # IND4: a Home ♥ board always files under its own space (many per space; no one-look rule)
        bd = await db.vv_items.find_one({"id": b.key.split(":", 1)[1], "kind": "board"}, {"_id": 0, "space_key": 1})
        own = bd and next((rid for rid, n in names.items() if " ".join(n.lower().split()) == bd["space_key"]), None)
        if own:
            b.rooms, b.whole, b.look = [own], False, False
    if any(r not in names for r in b.rooms):
        raise AppError(400, "That room is not in this flat", fields=["rooms"])
    if b.look and b.kind not in WHOLE_KINDS:
        raise AppError(400, "Only boards, home vibes and designs can be a room's look")
    prev = [r async for r in db.card1_selections.find({"family_id": fid, "unit_id": uid}, {"_id": 0})]
    import hj3
    before = await hj3.room_status(fid, uid)  # HJ3: Room complete moment
    targets = [None] if b.whole else list(dict.fromkeys(b.rooms))
    rc = await room_cats(uid) if b.category_name and not b.category_id else {}
    cat = {}  # room → (category_id, allow_several): the flat's own category of that name, else a named one
    for room in targets:
        if b.category_id or not b.category_name:
            cat[room] = (b.category_id, b.allow_several)
        else:
            m = next((c for c in rc.get(room, []) if cat_key(c["name"]) == cat_key(b.category_name)), None)
            cat[room] = (m["id"], m["allow_several"]) if m else (f"name:{cat_key(b.category_name)}", False)
    drop, replaced = {r["id"] for r in prev if r["key"] == b.key}, []
    for room in targets:
        cid, several = cat[room]
        for r in prev:
            if r["key"] == b.key or r.get("room_id") != room:
                continue
            if (b.kind == "pattern" and r["kind"] == "pattern") or (cid and r.get("category_id") == cid and not several) or (b.look and r.get("look")):
                drop.add(r["id"])
                replaced.append(r)
    at = now_iso()
    new = [{"id": uuid.uuid4().hex[:12], "family_id": fid, "unit_id": uid, "key": b.key, "kind": b.kind, "title": b.title[:120], "asset_id": b.asset_id,
            "img": b.img if str(b.img or "").startswith(("http", "/api/")) else None, "room_id": room, "room": names.get(room) if room else "Whole home",
            "category_id": cat[room][0], "category": b.category_name, "look": b.look or None, "source": b.source, "at": at, "by": user["name"], "session_id": sid,
            **({"planner": b.planner, "planner_at": at} if b.planner and b.kind in WHOLE_KINDS else {})}
           for room in targets]
    m = await mirror(fid, uid, b.key, True, b.model_dump())
    mo = [await mirror(fid, uid, r["key"], False) for r in replaced if not any(x["key"] == r["key"] and x["id"] not in drop for x in prev)]
    if drop:
        await db.card1_selections.delete_many({"id": {"$in": list(drop)}})
    await db.card1_selections.insert_many([dict(x) for x in new])
    undo = await _undo(fid, uid, prev, [m, *mo])
    await ping(sid, b.key)
    for r in replaced:
        await audit(user, fid, "replaced", r["key"], r.get("title"), [r.get("room") or "Whole home"])
    await audit(user, fid, "heart", b.key, b.title, [x["room"] for x in new])
    return {**(await state(fid, uid)), "replaced": [r.get("title") or r["key"] for r in replaced], "undo_id": undo, "complete": await hj3.check_moment(sid, fid, uid, before)}


async def _undo(fid, uid, prev, mirrors):
    u = {"id": uuid.uuid4().hex[:12], "family_id": fid, "unit_id": uid, "prev": prev, "mirrors": [x for x in mirrors if x],
         "expires_at": (datetime.now(timezone.utc) + timedelta(seconds=UNDO_S + 3)).isoformat()}  # 3 s grace for the network
    await db.card1_undo.insert_one(dict(u))
    return u["id"]


class KeyIn(BaseModel):
    key: str = Field(..., max_length=200)


@router.post("/{sid}/unheart", summary="CARD1: un-heart — removes only this item's selections (and its earlier heart)")
async def unheart(sid: str, b: KeyIn, user=Depends(front)):
    s, fid, uid = await ctx(sid)
    prev = [r async for r in db.card1_selections.find({"family_id": fid, "unit_id": uid}, {"_id": 0})]
    m = await mirror(fid, uid, b.key, False)
    gone = [r for r in prev if r["key"] == b.key]
    await db.card1_selections.delete_many({"family_id": fid, "unit_id": uid, "key": b.key})
    undo = await _undo(fid, uid, prev, [m])
    await ping(sid, b.key)
    await audit(user, fid, "remove", b.key, (gone[0] if gone else {}).get("title"), [r.get("room") or "Whole home" for r in gone])
    return {**(await state(fid, uid)), "undo_id": undo}


class UndoIn(BaseModel):
    undo_id: str


@router.post("/{sid}/undo", summary="CARD1: Undo within 10 s — restores the exact previous selection")
async def undo(sid: str, b: UndoIn, user=Depends(front)):
    s, fid, uid = await ctx(sid)
    u = await db.card1_undo.find_one({"id": b.undo_id, "family_id": fid, "unit_id": uid, "kind": {"$ne": "hrt1"}}, {"_id": 0})  # HRT1 undos restore rows via /hrt1
    if not u or u["expires_at"] < datetime.now(timezone.utc).isoformat():
        raise AppError(409, "Undo has expired")
    import hj3
    before = await hj3.room_status(fid, uid)
    await db.card1_selections.delete_many({"family_id": fid, "unit_id": uid})
    if u["prev"]:
        await db.card1_selections.insert_many([dict(x) for x in u["prev"]])
    for m in reversed(u["mirrors"]):
        await unmirror(fid, uid, m)
    await db.card1_undo.delete_one({"id": u["id"]})
    await ping(sid, None)
    await audit(user, fid, "undo", None, None, sorted({r.get("room") or "Whole home" for r in u["prev"]}))
    return {**(await state(fid, uid)), "complete": await hj3.check_moment(sid, fid, uid, before)}


@router.get("/{sid}/audit", summary="PRE4: this family's heart / replace / remove / undo log (who, item, room, time)")
async def audit_list(sid: str, limit: int = Query(50, ge=1, le=500), user=Depends(front)):
    s, fid, uid = await ctx(sid)
    return {"entries": [r async for r in db.card1_audit.find({"family_id": fid}, {"_id": 0, "user_id": 0}).sort("at", -1).limit(limit)]}


# ---------- PRE3: Inspiration chapter — Pattern → Specific (VV flats) ----------
def pattern_card(pt, sp):
    return card(f"pattern:{pt['id']}", "pattern", pt.get("name") or "Pattern", pt.get("asset_id"), room_id=sp["id"], default=bool(pt.get("default")),
                details={"name": pt.get("name"), "room": sp["name"], "notes": pt.get("notes"), "source": pt.get("label")})


def product_card(pr, c, sp):
    return card(f"product:{pr['id']}", "product", pr.get("name") or "Product", pr.get("asset_id"), room_id=sp["id"], category_id=c["id"],
                allow_several=bool(c.get("allow_several")), default=bool(pr.get("default")), category=c["name"],
                details={"name": pr.get("name"), "room": f"{sp['name']} · {c['name']}", "size": dims(pr), "material": pr.get("material"),
                         "finish": pr.get("finish"), "notes": pr.get("notes"), "source": pr.get("label") or pr.get("brand")})


@router.get("/{sid}/inspo", summary="PRE3: Pattern → Specific for this flat — space chips (model order) with progress, one space's patterns + product rows")
async def inspo(sid: str, space: Optional[str] = None, user=Depends(front)):
    s, fid, uid = await ctx(sid)
    p = await present2.unit_pack(uid)
    lst = (p or {}).get("spaces", {}).get("list") or []
    st = await state(fid, uid)
    if not lst:
        return {"vv": False, "spaces": [], "space": None, "hearts": st["hearts"]}
    live = [r for r in st["selections"] if not r.get("unavailable")]
    chips = []
    for sp in lst:
        mine = [r for r in live if r.get("room_id") == sp["id"]]
        pat = next((r["key"] for r in mine if r["kind"] == "pattern"), None)
        dflt = next((f"pattern:{x['id']}" for x in sp.get("patterns") or [] if x.get("default")), None)
        cats = sp.get("categories") or []
        done = {r.get("category_id") for r in mine if r.get("category_id")}  # PRE4: Inspirational / WoA picks count too
        chips.append({"id": sp["id"], "name": sp["name"], "patterns": len(sp.get("patterns") or []), "pattern": pat, "default_pattern": dflt,
                      "categories": len(cats), "chosen": sum(1 for c in cats if c["id"] in done)})
    cur = next((x for x in lst if x["id"] == space), lst[0])
    pats = [pattern_card(x, cur) for x in cur.get("patterns") or []]
    used = {r.get("room_id") for r in live if r["kind"] == "pattern"}  # a hearted product never hides the pattern default
    for c in pats:
        c["show_default"] = bool(c.pop("default", False)) and cur["id"] not in used
    rows = []
    for c in cur.get("categories") or []:
        cs = [product_card(x, c, cur) for x in c.get("products") or []]
        have = {x["key"] for x in cs}
        cs = [card(r["key"], r["kind"], r.get("title") or "", r.get("asset_id"), r.get("img"), room_id=cur["id"], category_id=c["id"], source=r.get("source"),
                   details={"name": r.get("title"), "room": f"{cur['name']} · {c['name']}", "source": r.get("source")})  # PRE4: a pick made in Inspirational / WoA
              for r in live if r.get("room_id") == cur["id"] and r.get("category_id") == c["id"] and r["key"] not in have] + cs
        for x in cs:
            x["show_default"] = bool(x.pop("default", False)) and not any(r.get("category_id") == c["id"] and r.get("room_id") == cur["id"] for r in live)
        rows.append({"id": c["id"], "name": c["name"], "allow_several": bool(c.get("allow_several")), "cards": cs})
    return {"vv": True, "spaces": chips, "space": {"id": cur["id"], "name": cur["name"], "patterns": pats, "categories": rows},
            "all_spaces": [{"id": x["id"], "name": x["name"]} for x in lst], "hearts": st["hearts"]}


LABEL = {"pattern": "Pattern", "specific": "Specific"}


async def tv_inspo(s):
    """PRE3 TV: tab name + space name + that space's cards with ♥ (no prices, no staff hints, no details)."""
    if s["sub"] in ("inspirational", "woa"):
        import pre4
        try:
            return await pre4.tv(s)
        except AppError:
            return {"tab": s["sub"], "space": None, "cards": []}
    uid = await present2.unit_of(s["id"])
    p = await present2.unit_pack(uid) if uid else None
    lst = (p or {}).get("spaces", {}).get("list") or []
    sp = next((x for x in lst if x["id"] == (s.get("focus") or {}).get("p3_space")), lst[0] if lst else None)
    if not sp:
        return {"tab": LABEL[s["sub"]], "space": None, "cards": []}
    h = summary(await selections(s["family_id"], uid)) if s.get("family_id") else {}
    if s["sub"] == "pattern":
        items = [(f"pattern:{x['id']}", x.get("asset_id")) for x in sp.get("patterns") or []]
    else:
        items = [(f"product:{x['id']}", x.get("asset_id")) for c in sp.get("categories") or [] for x in (c.get("products") or [])[:12]]
    cards = [{"key": k, "asset_id": a, "hearted": k in h, "chip": (h.get(k) or {}).get("chip")} for k, a in items]
    cards.sort(key=lambda c: not c["hearted"])
    return {"tab": LABEL[s["sub"]], "space": sp["name"], "cards": cards[:24]}
