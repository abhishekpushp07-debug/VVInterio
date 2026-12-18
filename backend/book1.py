"""BOOK1 — "Your beautiful home as imagined": the Summary as a book. Pages come from the Selection snapshot (when a design is chosen), the flat's rooms in
flat order, and the family's hearts (Specific, Inspirational, WoA) placed in their rooms. No prices anywhere. A4 landscape PDF via reportlab."""
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, Response
from starlette.concurrency import run_in_threadpool

import selection as SEL
from core import AppError, db
from families import display_name, front
from pres2 import area_room
from pool1 import AREA_KEY, BED, base_rows

router = APIRouter(prefix="/api/book", tags=["BOOK1 your beautiful home"])
TITLE, TITLE_HI = "Your beautiful home as imagined", "आपका सुंदर घर, जैसा सोचा"
EMPTY = "We'll design this room together next"
STUDIO = {"name": "VV Interio", "line": "Designed with you by VV Interio", "contact": "studio@vvinterio.com"}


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


async def heart_rooms(hearts):
    """Each heart's room key: Specific → its CAT1 room, pool pictures → the pool's room, boards → the board's room."""
    rows = {r["key"]: r for r in await base_rows()}
    spec = {s["id"]: s["room_id"].removeprefix("tg-roo-") async for s in db.spec_items.find({"id": {"$in": [h["id"] for h in hearts if h.get("kind") == "specific"]}}, {"_id": 0, "id": 1, "room_id": 1})}
    out = []
    for h in hearts:
        k = spec.get(h["id"]) if h.get("kind") == "specific" else (rows.get(h["id"]) or rows.get(f"pic:{h.get('picture_id')}") or {}).get("room_key")
        if not k and h.get("kind") == "poster":
            k = next((r["room_key"] for r in rows.values() if r["kind"] == "board" and r.get("render_id") == h["id"]), None)
        out.append({**h, "room_key": k, "key": f"{h.get('kind')}:{h.get('id')}"})
    return out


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
        from selreview import loved_and_hearts
        snap = {"rooms": [], **(await loved_and_hearts(sel))}
    hearts = await heart_rooms([h for h in snap.get("hearts", []) if h.get("asset_id") or h.get("img")])
    by_name = {r["room"]: r for r in snap["rooms"]}
    proj = (fl.get("project") or {}).get("name")
    rooms = [r for r in fl.get("rooms") or [] if r.get("scope") != "out"]
    pages, used = [], set()
    hero = next((p for r in snap["rooms"] for p in r.get("pictures") or []), None) or next((h.get("asset_id") for h in hearts if h.get("asset_id")), None)
    pages.append({"kind": "cover", "title": TITLE, "title_hi": TITLE_HI, "family": display_name(c["f"]["family"]["name"]), "place": " · ".join(x for x in (proj, fl.get("label")) if x),
                  "date": datetime.now(timezone.utc).strftime("%-d %B %Y"), "hero": hero, "style": (snap.get("style") or {}).get("label")})
    pages.append({"kind": "home", "title": "Your home", "plan": (snap.get("plan2d") or {}).get("asset_id"), "rooms": [{"name": r["name"], "size": size_of(r)} for r in rooms],
                  "flat_type": (fl.get("flat_type") or {}).get("name")})
    swatches, materials = [], []
    for r in rooms:
        s = by_name.get(r["name"]) or {}
        k = key_of(r.get("area_type") or r["name"])
        mine = [h for h in hearts if h["room_key"] and k and same(h["room_key"], k) and h["key"] not in used][:6]
        used |= {h["key"] for h in mine}
        raw = ((s.get("palette") or {}).get("colours") if isinstance(s.get("palette"), dict) else s.get("palette")) or (s.get("board") or {}).get("roles") or []
        pal = [{"hex": x.get("hex"), "name": x.get("name")} if isinstance(x, dict) else {"hex": x, "name": None} for x in raw or [] if (x.get("hex") if isinstance(x, dict) else x)]
        mat = (s.get("board") or {}).get("material_direction")
        swatches += [p for p in pal if p not in swatches]
        materials += [mat] if mat and mat not in materials else []
        page = {"kind": "room", "title": r["name"], "size": size_of(r), "design": (s.get("pictures") or [None])[0], "hearts": [{k2: h.get(k2) for k2 in ("title", "asset_id", "img")} for h in mine]
                + [{"title": x["title"], "asset_id": x["asset"]} for x in s.get("cards") or [] if x.get("asset") and x["asset"] not in (s.get("pictures") or [])][:4 - min(len(mine), 4)],
                "board": (s.get("board") or {}).get("name"), "mood": s.get("mood_words") or "", "swatches": pal, "materials": mat, "items": s.get("items") or []}
        page["empty"] = not (page["design"] or page["hearts"] or page["items"])
        if page["empty"]:
            page["note"] = EMPTY
        pages.append(page)
    pages.append({"kind": "palette", "title": "Your palette", "swatches": swatches[:12], "materials": materials[:6], "style": (snap.get("style") or {}).get("label")})
    rest = [h for h in hearts if h["key"] not in used]
    pages.append({"kind": "loved", "title": "Inspirations you loved", "hearts": [{k2: h.get(k2) for k2 in ("title", "asset_id", "img")} for h in rest[:9]],
                  "note": None if rest else "Hearts you add in the meeting appear here"})
    pages.append({"kind": "closing", "title": STUDIO["line"], "contact": STUDIO["contact"], "family": pages[0]["family"]})
    for i, p in enumerate(pages):
        p["n"] = i + 1
    return {"title": TITLE, "title_hi": TITLE_HI, "family": pages[0]["family"], "unit_id": c["u"]["id"], "pages": pages, "total": len(pages)}


def assets_of(book):
    out = set()
    for p in book["pages"]:
        out |= {x for x in (p.get("hero"), p.get("plan"), p.get("design")) if x} | {h["asset_id"] for h in p.get("hearts") or [] if h.get("asset_id")}
    return out


@router.get("/families/{fid}", summary="BOOK1: the family's book 'Your beautiful home as imagined' — cover, Your home, a spread per room in flat order (or 'We'll design this room together next'), Your palette, Inspirations you loved, closing. No prices")
async def book(fid: str, unit_id: Optional[str] = None, user=Depends(front)):
    try:
        return await build(fid, unit_id, user)
    except AppError as e:
        raise AppError(e.status_code if hasattr(e, "status_code") else 400, "Link a flat to this family to make its book") from e


@router.get("/families/{fid}/pdf", summary="BOOK1: 'Download book' — the same pages as an A4 landscape PDF with print-quality pictures and page numbers (frozen selection PDFs are untouched)")
async def book_pdf(fid: str, unit_id: Optional[str] = None, user=Depends(front)):
    from book1_pdf import render
    b = await build(fid, unit_id, user)
    paths = {}
    async for a in db.assets.find({"id": {"$in": list(assets_of(b))}}, {"_id": 0, "id": 1, "variants": 1}):
        v = a.get("variants") or {}
        best = v.get("original") or v.get("large") or v.get("card")
        if best:
            paths[a["id"]] = best["path"]
    data = await run_in_threadpool(render, b, paths)
    name = f"{b['family']} - Your beautiful home.pdf".encode("ascii", "ignore").decode() or "book.pdf"
    return Response(data, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{name}"'})
