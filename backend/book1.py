"""BOOK1 — "Your beautiful home as imagined": the Summary as a book. Pages come from the Selection snapshot (when a design is chosen), the flat's rooms in
flat order, and the family's hearts (Specific, Inspirational, WoA) placed in their rooms. No prices anywhere. A4 landscape PDF via reportlab."""
import re
from datetime import datetime
from typing import Optional
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Response
from starlette.concurrency import run_in_threadpool

import selection as SEL
from core import db
from families import display_name, front

IST = ZoneInfo("Asia/Kolkata")


def today():
    """The book's cover date: today in India (IST), never the UTC date (a book built 00:00–05:30 IST is dated that Indian day)."""
    return datetime.now(IST).strftime("%-d %B %Y")
from pres2 import area_room
from pool1 import AREA_KEY, BED, base_rows

router = APIRouter(prefix="/api/book", tags=["BOOK1 your beautiful home"])
TITLE, TITLE_HI = "Your beautiful home as imagined", "आपका सुंदर घर, जैसा सोचा"
SKEY = {"master_bedroom": "master"}
EMPTY = "We'll design this room together next"
STUDIO_LINE = "Designed with you by VV Interio"


def ft_in(v):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return str(v or "")
    i = round(f * 12)
    return f"{i // 12}′{i % 12}″" if i % 12 else f"{i // 12}′"


def size_of(r):
    return f"{ft_in(r.get('L'))} × {ft_in(r.get('W'))}" if r.get("L") and r.get("W") else ""


def key_of(name):
    a = area_room(name or "")
    return AREA_KEY.get(a) if a else None


def hearts_of(sel):
    """Every heart the family made, read from the selection itself (key = its insp_hearts key): pool pictures, Specific, posters/WoA boards, starters, loved design pictures."""
    out = [{**v, "key": k, "id": v.get("id") or k.split(":", 1)[-1]} for k, v in (sel.get("insp_hearts") or {}).items()]
    out += [{"kind": "design picture", "key": f"dpic:{k}", "id": v.get("picture_id") or k, "title": v.get("room") or "Design picture", "asset_id": v.get("asset_id"),
             "picture_id": v.get("picture_id"), "room": v.get("room")} for k, v in (sel.get("pic_reactions") or {}).items() if v.get("value") == "love"]
    return out


async def heart_rooms(hearts):
    """Each heart's room key and picture: Specific → its CAT1 room, pool pictures → the pool row, posters/boards → the board's room, others → their room name."""
    rows = {r["key"]: r for r in await base_rows()}
    boards = {}
    for r in rows.values():
        if r["kind"] == "board":
            boards[r.get("code")] = boards[r.get("render_id")] = r
    sids = [h.get("id") for h in hearts if h.get("kind") == "specific"]
    spec = {x["id"]: x async for x in db.spec_items.find({"id": {"$in": sids}}, {"_id": 0, "id": 1, "room_id": 1, "asset_id": 1, "archived_at": 1})}
    out = []
    for h in hearts:
        hid, kind = str(h.get("id") or ""), h.get("kind")
        if kind == "specific":
            sp = spec.get(hid)
            if not sp or sp.get("archived_at"):  # an archived (or gone) Specific picture leaves the book
                continue
            k, aid = (sp.get("room_id") or "").removeprefix("tg-roo-") or None, h.get("asset_id") or sp.get("asset_id")
        elif kind == "poster":
            r = boards.get(hid) or boards.get(hid.split("-v")[0]) or {}
            k, aid = r.get("room_key"), h.get("asset_id") or r.get("asset_id")
        else:
            r = rows.get(hid) or rows.get(f"pic:{h.get('picture_id')}") or {}
            k, aid = r.get("room_key") or key_of(h.get("room")), h.get("asset_id") or r.get("asset_id")
            if not aid and not h.get("img") and str(r.get("large") or "").startswith("https://"):
                h = {**h, "img": r["large"]}
        out.append({**h, "room_key": k, "asset_id": aid})
    return out


def clean_title(raw, limit=80):
    """Sentence-case the raw title only: collapse spaces, capitalise the first letter, drop a trailing '... Word' echo; cut at a word with '…' only when too long."""
    t = " ".join(str(raw or "").split())
    m = re.match(r"^(.*?\w)\s*(?:\.\.\.|…)\s*(\w+)$", t)
    if m and m.group(1).split()[-1].lower() == m.group(2).lower():
        t = m.group(1)
    if len(t) > limit:
        t = t[:limit - 1].rsplit(" ", 1)[0].rstrip(",;:·-") + "…"
    return t[:1].upper() + t[1:]


def card(h):
    return {"title": clean_title(h.get("title")), "asset_id": h.get("asset_id"), "img": h.get("img"), "kind": h.get("kind")}


def same(a, b):
    return a == b or (a in BED and b in BED)


async def build(fid, unit_id, user):
    c = await SEL.context(fid, unit_id)
    sel, fl = c["sel"], c["flat"]
    snap = None
    if sel.get("chosen"):
        from selreview import snapshot
        snap = await snapshot(c, user)
    else:
        snap = {"rooms": []}
    hearts = [h for h in await heart_rooms(hearts_of(sel)) if h.get("asset_id") or h.get("img")]
    by_name = {r["room"]: r for r in snap["rooms"]}
    proj = (fl.get("project") or {}).get("name")
    rooms = [r for r in fl.get("rooms") or [] if r.get("scope") != "out"]
    pages, used, seen = [], set(), set()
    st = sel.get("chosen") and await db.indesign_styles.find_one({"id": sel["chosen"]["style_id"]}, {"_id": 0, "hero": 1, "rooms": 1})
    srooms = (st or {}).get("rooms") or {}
    spic = {p["id"]: p["asset_id"] async for p in db.pictures.find({"id": {"$in": [x for v in srooms.values() for x in v]}, "asset_id": {"$ne": None}}, {"_id": 0, "id": 1, "asset_id": 1})}
    sp = st and st.get("hero") and await db.pictures.find_one({"id": st["hero"]}, {"_id": 0, "asset_id": 1})
    hero = (sp or {}).get("asset_id") or next((p for r in snap["rooms"] for p in r.get("pictures") or []), None) or next((h.get("asset_id") for h in hearts if h.get("asset_id")), None)
    pages.append({"kind": "cover", "title": TITLE, "title_hi": TITLE_HI, "family": display_name(c["f"]["family"]["name"]), "place": " · ".join(x for x in (proj, fl.get("label")) if x),
                  "date": today(), "hero": hero, "style": (snap.get("style") or {}).get("label")})
    pages.append({"kind": "home", "title": "Your home", "plan": (snap.get("plan2d") or {}).get("asset_id"), "rooms": [{"name": r["name"], "size": size_of(r)} for r in rooms],
                  "flat_type": (fl.get("flat_type") or {}).get("name")})
    swatches, materials = [], []
    import note1
    nts, rem = await note1.for_book(fid, c["u"]["id"])  # NOTE1: numbered Notes per room + Remarks (nothing saved → the book is exactly as before)
    rid = {x["name"]: x["id"] for x in await note1.rooms_of(fid, c["u"]["id"])} if nts else {}
    for r in rooms:
        s = by_name.get(r["name"]) or {}
        k = key_of(r.get("area_type") or r["name"])
        raw = ((s.get("palette") or {}).get("colours") if isinstance(s.get("palette"), dict) else s.get("palette")) or (s.get("board") or {}).get("roles") or []
        pal = [{"hex": x.get("hex"), "name": x.get("name")} if isinstance(x, dict) else {"hex": x, "name": None} for x in raw or [] if (x.get("hex") if isinstance(x, dict) else x)]
        mat = (s.get("board") or {}).get("material_direction")
        swatches += [p for p in pal if p not in swatches]
        materials += [mat] if mat and mat not in materials else []
        near = sorted(((SKEY.get(rk, rk), v) for rk, v in srooms.items()), key=lambda t: t[0] != k)
        opts = [spic[x] for rk, v in near if k and same(rk, k) for x in v if x in spic] if s else []
        scene = next((x for x in opts if x not in seen), opts[0] if opts else None)  # two washrooms get different pictures when the design has them
        seen.add(scene)
        design = scene or (s.get("pictures") or [None])[0]
        mine = [h for h in hearts if h["room_key"] and k and same(h["room_key"], k) and h["key"] not in used][:4 if design else 5]  # exactly what the spread shows; the rest go to "loved"
        used |= {h["key"] for h in mine}
        page = {"kind": "room", "title": r["name"], "size": size_of(r), "design": design, "hearts": [card(h) for h in mine],
                "pieces": [{"title": clean_title(x["title"]), "asset_id": x["asset"]} for x in s.get("cards") or [] if x.get("asset") and x["asset"] not in (s.get("pictures") or [])[:0 if scene else 1]][:4 - min(len(mine), 4)],
                "board": (s.get("board") or {}).get("name"), "mood": s.get("mood_words") or "", "swatches": pal, "materials": mat, "items": s.get("items") or []}
        page["empty"] = not (page["design"] or page["hearts"] or page["pieces"] or page["items"])
        if page["empty"]:
            page["note"] = EMPTY
        block, more = note1.room_split(r["name"], nts.get(r.get("id")) or nts.get(rid.get(r["name"])) or [])
        note1.attach(page, block, more)
        pages += [page] + more
    pages.append({"kind": "palette", "title": "Your palette", "swatches": swatches[:12], "materials": materials[:6], "style": (snap.get("style") or {}).get("label")})
    rest = [h for h in hearts if h["key"] not in used]
    pages.append({"kind": "loved", "title": "Inspirations you loved", "hearts": [card(h) for h in rest[:9]], "more": max(len(rest) - 9, 0),
                  "note": None if rest else "Hearts you add in the meeting appear here"})
    from pre5 import older_pages
    pages += await older_pages(fid, c["u"]["id"])  # PRE5 REQ-1941: only when the family has CARD1 selections
    import note2
    pages += note1.pages_of("Notes · Whole home", nts.get("whole") or []) + note2.pages(await note2.for_book(fid, c["u"]["id"])) + note1.pages_of("Remarks", rem)  # NOTE2: step notes before Remarks
    st2 = await db.settings.find_one({"id": "cus2"}, {"_id": 0, "studio_phone": 1, "address": 1}) or {}  # the studio's own details from Settings, nothing invented
    pages.append({"kind": "closing", "title": STUDIO_LINE, "contact": " · ".join(x for x in (st2.get("studio_phone"), st2.get("address")) if x), "family": pages[0]["family"]})
    for i, p in enumerate(pages):
        p["n"] = i + 1
    return {"title": TITLE, "title_hi": TITLE_HI, "family": pages[0]["family"], "unit_id": c["u"]["id"], "pages": pages, "total": len(pages)}


CACHE = {}


async def cached(fid, unit_id, ttl=20):
    """The TV and share link poll often: reuse a book built in the last `ttl` seconds; expired entries are dropped."""
    import time
    now = time.time()
    for k in [k for k, v in CACHE.items() if v[0] < now]:
        CACHE.pop(k, None)
    hit = CACHE.get((fid, unit_id))
    if not hit:
        import note2
        b = note2.public(await build(fid, unit_id, {"name": ""}))  # NOTE2: the share link + TV copy carries no step / item notes
        hit = CACHE[(fid, unit_id)] = (now + ttl, b, assets_of(b))
    return hit


def assets_of(book):
    out = set()
    for p in book["pages"]:
        out |= {x for x in (p.get("hero"), p.get("plan"), p.get("design")) if x} | {h["asset_id"] for h in (p.get("hearts") or []) + (p.get("pieces") or []) if h.get("asset_id")}
        out |= {h["asset_id"] for h in p.get("items") or [] if isinstance(h, dict) and h.get("asset_id")}  # PRE5 "Your selections" pages
        if p.get("kind") == "planpage" and p.get("asset_id"):  # SEL1 2D / 3D plan pages
            out.add(p["asset_id"])
    return out


@router.get("/families/{fid}", summary="BOOK1: the family's book 'Your beautiful home as imagined' — cover, Your home, a spread per room in flat order (or 'We'll design this room together next'), Your palette, Inspirations you loved, closing. No prices")
async def book(fid: str, unit_id: Optional[str] = None, user=Depends(front)):
    import book2
    b = await build(fid, unit_id, user)
    return await book2.older_filtered(fid, b.get("unit_id") or unit_id, b)  # BOOK2 options; defaults → the same book


@router.get("/families/{fid}/pdf", summary="BOOK1: 'Download book' — the same pages as an A4 landscape PDF with print-quality pictures and page numbers (frozen selection PDFs are untouched)")
async def book_pdf(fid: str, unit_id: Optional[str] = None, user=Depends(front)):
    from book1_pdf import render
    import book2
    b = await build(fid, unit_id, user)
    b = await book2.older_filtered(fid, b.get("unit_id") or unit_id, b)
    paths = {}
    async for a in db.assets.find({"id": {"$in": list(assets_of(b))}}, {"_id": 0, "id": 1, "variants": 1}):
        v = a.get("variants") or {}
        best = v.get("original") or v.get("large") or v.get("card")
        if best:
            paths[a["id"]] = best["path"]
    data = await run_in_threadpool(render, b, paths)
    name = f"{b['family']} - Your beautiful home.pdf".encode("ascii", "ignore").decode() or "book.pdf"
    return Response(data, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{name}"'})
