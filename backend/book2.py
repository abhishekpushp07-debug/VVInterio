"""BOOK2 — Summary + book for every family, any time. The VV book (cover · Your home + 2D plan · InDesign hearts · each room · Inspiration ·
closing), a Draft built on request (never stored / versioned / shared), and per family+unit Book options. Never prices."""
import asyncio
import re
from datetime import datetime
from typing import Dict, Optional

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

import hrt1
import pre5
import present2
from book1 import STUDIO_LINE, TITLE, TITLE_HI
from core import AppError, db, now_iso
from families import display_name, front

router = APIRouter(prefix="/api/book2", tags=["BOOK2 book for every family"])

VV_CHAPTERS = ("home", "indesign", "rooms", "inspiration", "jewels", "notes", "remarks", "closing")  # NOTE1: Notes / Remarks, on by default
OLDER_CHAPTERS = {"home": ("home",), "rooms": ("room",), "colours": ("palette",), "loved": ("loved",), "selections": ("selections",), "notes": ("notes",), "remarks": ("remarks",),
                  "closing": ("closing",)}
LOOKS = set(hrt1.LOOK_KINDS)
PRICE = re.compile(r"₹|\bprice|\bcost|\bmrp\b|\brs\.?\s?\d", re.I)
PER_LOVED = 9
PER_JEWEL = 6


def short(s, n=70):
    s = (s or "").strip()
    return s if len(s) <= n else s[:n - 1].rstrip() + "…"


def tile(i):
    return {"title": short(i.get("title")), "asset_id": i.get("asset_id"), "img": i.get("img") if str(i.get("img") or "").startswith("http") else None}


async def options(fid, uid):
    o = await db.book2_options.find_one({"family_id": fid, "unit_id": uid}, {"_id": 0}) or {}
    return {"chapters": o.get("chapters") or {}, "cover": o.get("cover"), "custom": bool(o)}


def on(opts, k):
    return opts["chapters"].get(k, True) is not False


async def covers(fid, uid, heart=None):
    """Cover choices: the model's imported gallery photos, the 2D plan renders, then the family's hearted looks."""
    import gal1
    out = []
    try:
        p, m = await gal1.unit_model(uid)
        if m:
            out += [{"asset_id": it["asset_id"], "label": it.get("space") or "Gallery"} for it in gal1.resolve(m, await gal1.model_spaces(m)) if it.get("asset_id") and not it.get("skipped")]
    except AppError:  # a flat without a model / gallery yet
        pass
    h = heart or await hrt1.heart_data(fid, uid)
    out += [{"asset_id": i["asset_id"], "label": "Hearted look"} for sp in h["rooms"] for i in sp["looks"] if i.get("asset_id")]
    out += [{"asset_id": i["asset_id"], "label": "Hearted look"} for i in h["whole"]["items"] if i.get("kind") in LOOKS and i.get("asset_id")]
    seen, uniq = set(), []
    for c in out:
        if c["asset_id"] not in seen:
            seen.add(c["asset_id"])
            uniq.append(c)
    ok = await asyncio.gather(*[servable(c["asset_id"]) for c in uniq])
    return [c for c, good in zip(uniq, ok) if good]


SERVABLE = {}  # asset id → (checked at, ok): a cover choice must load (its stored thumb answers)


async def servable(aid):
    import time
    from storage import get_object
    hit = SERVABLE.get(aid)
    if hit and time.time() - hit[0] < 600:
        return hit[1]
    a = await db.assets.find_one({"id": aid}, {"_id": 0, "variants": 1}) or {}
    v = (a.get("variants") or {})
    path = (v.get("thumb") or v.get("card") or {}).get("path")
    good = False
    if path and v.get("large"):
        try:
            data, _ = await run_in_threadpool(get_object, path)
            good = bool(data)
        except Exception:  # noqa: BLE001 — missing in the store / store not answering → not offered
            good = False
    SERVABLE[aid] = (time.time(), good)
    return good


async def plan_page(uid):
    import gal1
    try:
        pl = (await gal1.plans_for(uid)).get("2d")
    except Exception:  # noqa: BLE001
        return None
    return ((pl or {}).get("pages") or [{}])[0].get("asset_id") if pl and pl.get("kind") == "pages" else None


async def plan_pages(uid):
    """SEL1 Your home: up to 4 pages of the 2D plan, then the 3D plan (the 360 plan PDF's pages, else the GLB poster saved by the viewer)."""
    import gal1
    try:
        pl = await gal1.plans_for(uid)
    except Exception:  # noqa: BLE001
        return []
    out = []
    for k, name in (("2d", "2D plan"), ("3d", "3D plan")):
        d = pl.get(k) or {}
        ids = [x["asset_id"] for x in d.get("pages") or [] if x.get("asset_id")][:4] or ([d["poster"]] if d.get("poster") else [])
        out += [{"kind": "planpage", "title": f"Your home · {name}" + (f" ({i + 1} of {len(ids)})" if len(ids) > 1 else ""), "asset_id": a} for i, a in enumerate(ids)]
    return out


def jewel_tile(i):  # HJ3: jewels print from the large variant; the JSON reader gets the same large URL. LIVE1 P38: + the photo credit, never a price
    t = {**tile(i), "img": f"/api/media/{i['asset_id']}/large", "variant": "large"} if i.get("asset_id") else tile(i)
    return {**t, "credit": i["credit"]} if i.get("credit") else t


async def jewel_groups(rooms):
    """Hearted jewels per room with their photo credit (Home Jewels page); rooms without jewels are left out — no jewels, no page."""
    import hj3
    ids = [(str(j["key"]).split(":", 1)[-1] if str(j.get("key", "")).startswith("jewel:") else str(j.get("id"))) for sp in rooms for j in sp.get("jewels") or []]
    want = set(ids)  # REL3: credits come through HJ3's approved-only door, like every other client surface
    cr = {i["id"]: f"Photo: {i.get('author') or 'Unknown'} · {hj3.licence_label(i.get('licence'))}" for i in await hj3.approved() if i["id"] in want} if ids else {}
    return [(sp["name"], [{**j, "credit": cr.get((str(j["key"]).split(":", 1)[-1] if str(j.get("key", "")).startswith("jewel:") else str(j.get("id"))))} for j in sp["jewels"]]) for sp in rooms if sp.get("jewels")]


def vbr(room_plan):
    """VB1: this room follows a 'Use this vibe' choice — its hearted products say what they replace."""
    return (room_plan.get("vibe") or {}).get("planner") == "vb1"


def loved_pages(title, groups, eyebrow, per=PER_LOVED):
    out = []
    for name, its in groups:
        its = [(jewel_tile if per == PER_JEWEL else tile)(i) for i in its if i.get("asset_id") or i.get("img")]
        for j in range(0, len(its), per):
            out.append({"kind": "loved", "title": f"{title} · {name}" + (" (continued)" if j else ""), "eyebrow": eyebrow, "hearts": its[j:j + per], "note": ""})
    return out


async def rich_inputs(fid, uid):
    """MEET3: the family's choices the VV book is built from — hearts, the room plan (vibe Keep / Rejected), notes / remarks, the vibe choice, uploads.
    Frozen into a version at Confirm, so its PDF made days later shows exactly what was confirmed."""
    import note1
    import note2
    import roomplan
    nts, rem = await note1.for_book(fid, uid)
    drm = [r async for r in db.card1_selections.find({"family_id": fid, "unit_id": uid, "drm1": {"$exists": True}}, {"_id": 0, "key": 1, "caption": 1, "title": 1, "drm1": 1,
                                                                                                                   "pdf_page": 1, "room": 1, "category": 1})]
    ups = {u["id"]: u.get("caption") async for u in db.drm1_uploads.find({"id": {"$in": list({r["drm1"] for r in drm if r.get("pdf_page")})}}, {"_id": 0, "id": 1, "caption": 1})}
    return {"heart": await hrt1.heart_data(fid, uid), "notes": [[k, v] for k, v in nts.items()], "remarks": rem,
            "vb": bool(await db.card1_selections.find_one({"family_id": fid, "unit_id": uid, "planner": "vb1"}, {"_id": 1})),
            "plan": (await roomplan.plan(fid, uid))["rooms"], "drm": drm, "uploads": [[k, v] for k, v in ups.items()], "notes2": await note2.for_book(fid, uid)}


async def vv_rich(fid, uid, lst, n=None, at=None, draft=False, frozen=None):  # noqa: C901
    """The VV book. `draft` → every page carries the Draft mark (book['draft'] = date); a version (n) is built only by PRE5 Confirm.
    `frozen` (MEET3) → the choices saved at Confirm (rich_inputs) instead of today's."""
    x = frozen or await rich_inputs(fid, uid)
    at = at or now_iso()
    date = datetime.fromisoformat(at).strftime("%-d %B %Y")
    eyebrow = f"Draft · {date}" if draft else f"Your selections · v{n} · {date}"
    f = await db.projects.find_one({"id": fid}, {"_id": 0, "family": 1})
    fam = display_name(((f or {}).get("family") or {}).get("name"))
    nm = await present2.names(uid)
    h = x["heart"]
    opts = await options(fid, uid)
    cv = await covers(fid, uid, h)
    hero = opts["cover"] if opts["cover"] and any(c["asset_id"] == opts["cover"] for c in cv) else (cv[0]["asset_id"] if cv else None)
    pages = [{"kind": "cover", "title": TITLE, "title_hi": TITLE_HI, "family": fam, "place": " · ".join(x for x in (nm.get("project"), nm.get("tower"), nm.get("code")) if x),
              "date": date, "hero": hero, "style": "Draft" if draft else f"Your selections · v{n}"}]
    if on(opts, "home"):
        floor = nm.get("floor")
        pages.append({"kind": "home", "title": "Your home", "plan": await plan_page(uid), "rooms": [{"name": short(sp["name"], 26), "size": pre5.size(sp) or ""} for sp in lst],
                      "flat_type": " · ".join(x for x in (nm.get("code") and f"Flat {nm['code']}", nm.get("tower"), floor) if x)})
        pages += await plan_pages(uid)
    rooms = h["rooms"]
    import note1
    nts, rem = dict(x["notes"]), x["remarks"]  # NOTE1: numbered Notes per room + Remarks (nothing saved → the book is exactly as before)
    nts = nts if on(opts, "notes") else {}
    vb = x["vb"]  # VB1: books of families without a VB1 choice stay as they were
    if on(opts, "indesign"):
        gs = [(sp["name"], [i for i in sp["looks"] + sp["picks"] if i.get("kind") in LOOKS]) for sp in rooms]
        whole = ("Whole home", [i for i in h["whole"]["items"] if i.get("kind") in LOOKS])
        gs = [whole] + gs if vb else gs + [whole]  # VB1: the Whole home vibe page first, with its board picture, then each room's own vibe
        pages += loved_pages("Your vibe" if vb else "InDesign", [g for g in gs if g[1]], eyebrow)
    if on(opts, "rooms"):
        pl = {r["id"]: r for r in x["plan"]}  # SEL1: room pages come from the plan — hearted wins, the vibe fills the rest, each row with its source
        drm = x["drm"]
        cap = {r["key"]: r.get("caption") for r in drm}  # DRM1: an upload's caption prints under its picture (amounts already masked)
        groups = []
        for sp in rooms:
            rp = pl.get(sp["id"]) or {"products": [], "missing": [m["category"] for m in sp["missing"]]}
            its = sp["looks"] + ([sp["pattern"]] if sp["pattern"] and sp["pattern"]["state"] != "missing" else []) + sp["patterns"] + \
                [{"title": p["title"], "asset_id": p.get("asset_id"), "label": f"{p['category'].capitalize()} · {p['label']}" + (f" · replaces {p['replaces']}" if vbr(rp) and p.get("replaces") else ""),
                  "plan": True, **({"details": cap[p["item_ref"]]} if cap.get(p.get("item_ref")) else {})} for p in rp["products"] if p["source"] not in ("off", "skipped")]
            groups.append({"name": short(sp["name"], 40), "size": sp.get("size"), "items": [{**x, "title": short(x.get("title"))} for x in its],
                           "missing": rp["missing"]})
        from book1 import EMPTY
        for sp, g in zip(rooms, groups):  # every room gets a page; nothing hearted yet → the older book's gentle line
            got = pre5.sel_pages(lambda x: x["name"], [g], eyebrow) or [{"kind": "selections", "title": g["name"], "size": g.get("size"), "eyebrow": eyebrow, "items": [], "missing": [], "note": EMPTY}]
            block, more = note1.room_split(g["name"], nts.get(sp["id"]) or [], eyebrow)
            note1.attach(got[0], block, more)
            pages += got + more
        pdfs = {}
        for r in drm:  # DRM1: a "From your PDF" note per PDF — which products came from it (title, room, category, page); raw pages are never reprinted
            if r.get("pdf_page"):
                pdfs.setdefault(r["drm1"], []).append(r)
        ups = dict(x["uploads"])
        for upid, rs in pdfs.items():
            pages += note1.pages_of(f"From your PDF · {short(note1.mask(ups.get(upid) or 'PDF'), 50)}",
                                    [f"{r['title']} — {r['room']} · {r['category']} · p.{r['pdf_page']}" for r in sorted(rs, key=lambda x: x["pdf_page"])], 1, eyebrow)
    if on(opts, "rooms") and x.get("home"):  # HOME H3 REQ-3066: versions frozen with Home blocks list them by space and name (older versions: unchanged)
        hg = {}
        for hb in x["home"]:
            hg.setdefault(short(hb.get("room") or "Whole home", 40), []).append({"title": short(hb["title"]), "asset_id": hb.get("picture_asset"), "label": "Home design",
                                                                               "details": " · ".join(c.get("name") or c["hex"] for c in hb.get("colours") or [])[:120] or None, "state": "picked"})
        pages += loved_pages("Home designs", list(hg.items()), eyebrow)
    if on(opts, "inspiration"):
        gs = [(sp["name"], [i for i in sp["picks"] if i.get("kind") not in LOOKS]) for sp in rooms]
        gs.append(("Whole home", [i for i in h["whole"]["items"] if i.get("kind") not in LOOKS]))
        pages += loved_pages("Inspiration", [g for g in gs if g[1]], eyebrow)
    if on(opts, "jewels"):  # HJ3: hearted (approved) jewels per room, up to 6 a page
        pages += loved_pages("Home Jewels", await jewel_groups(rooms), eyebrow, PER_JEWEL)
    pages += note1.pages_of("Notes · Whole home", nts.get("whole") or [], 1, eyebrow)
    import note2
    pages += note2.pages(x.get("notes2"), eyebrow) if on(opts, "notes") else []  # NOTE2: a Notes section per step (frozen with the version)
    if on(opts, "remarks"):
        pages += note1.pages_of("Remarks", rem, 1, eyebrow)
    if on(opts, "closing"):
        st2 = await db.settings.find_one({"id": "cus2"}, {"_id": 0, "studio_phone": 1, "address": 1}) or {}
        pages.append({"kind": "closing", "title": STUDIO_LINE, "contact": " · ".join(x for x in (st2.get("studio_phone"), st2.get("address")) if x), "family": fam})
    for i, p in enumerate(pages):
        p["n"] = i + 1
    inote = ((x.get("notes2") or {}).get("items") or {}) if on(opts, "notes") else {}
    for p in pages:  # NOTE2: an item's note prints under the item (masked; stripped on the TV by note1.tv_safe)
        for it in (p.get("items") or []) + (p.get("hearts") or []):
            if inote.get(it.get("key")):
                it["note2"] = inote[it["key"]]
    for p in pages:  # REQ-2230: no prices in any text
        for it in (p.get("items") or []):
            if it.get("details") and PRICE.search(it["details"]):
                it["details"] = None
    out = {"title": TITLE, "title_hi": TITLE_HI, "family": fam, "unit_id": uid, "pages": pages, "total": len(pages), "version": n}
    if draft:
        out["draft"] = date
    return out


async def leaves_out(fid, uid):
    """Chapters switched off in Book options (labels) — shown on the Confirm sheet before a version is frozen with them."""
    o = await options(fid, uid)
    lab = {"home": "Your home", "indesign": "InDesign hearts", "rooms": "Each room", "inspiration": "Inspiration", "jewels": "Home Jewels", "notes": "Notes", "remarks": "Remarks", "closing": "Closing"}
    return [lab[k] for k in VV_CHAPTERS if not on(o, k)]


async def older_filtered(fid, uid, book):
    """Older families: the Book options chapters off → those page kinds left out; no options saved → the very same book object."""
    opts = await options(fid, uid)
    off = {k for ch, ks in OLDER_CHAPTERS.items() if not on(opts, ch) for k in ks}
    jw = []
    if on(opts, "jewels"):  # HJ3: hearted jewels per room (only when there are some — otherwise the very same book)
        h = await hrt1.heart_data(fid, uid)
        jw = loved_pages("Home Jewels", await jewel_groups(h["rooms"]), (book["pages"][-1] if book["pages"] else {}).get("eyebrow"), PER_JEWEL)
    if not off and not jw:
        return book
    pages = [{k: v for k, v in p.items() if "notes" not in off or k not in ("notes", "notes_more")} for p in book["pages"] if p["kind"] not in off]
    if jw:
        at = next((i for i, p in enumerate(pages) if p["kind"] == "closing"), len(pages))
        pages[at:at] = jw
    for i, p in enumerate(pages):
        p["n"] = i + 1
    return {**book, "pages": pages, "total": len(pages)}


async def ctx(sid):
    s, fid, uid, lst = await pre5.flat_of(sid)
    if not await pre5.is_vv(uid):
        raise AppError(400, "The draft book is for Veena Vatika flats — older families use Book")
    return fid, uid, lst


@router.get("/{sid}/book", summary="BOOK2: the current VV book as a Draft (built on request; never stored, versioned or shared)")
async def draft_book(sid: str, user=Depends(front)):
    fid, uid, lst = await ctx(sid)
    try:
        return await vv_rich(fid, uid, lst, draft=True)
    except Exception as e:  # noqa: BLE001 — GAL2: never a raw 500
        raise pre5.failure("Couldn't build the book", "try again", e, "book_failed")


@router.get("/{sid}/draft.pdf", summary="BOOK2 staff: the Draft book as a PDF (built in a threadpool; every page marked Draft)")
async def draft_pdf(sid: str, user=Depends(front)):
    fid, uid, lst = await ctx(sid)
    try:
        b = await vv_rich(fid, uid, lst, draft=True)
        data = await pre5.pdf_of(b)
    except Exception as e:  # noqa: BLE001 — GAL2: never a raw 500
        raise pre5.failure("Couldn't build the book", "try again", e, "book_failed")
    name = re.sub(r"[^A-Za-z0-9]+", "-", b["family"] or "family").strip("-")
    return Response(data, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{name}-draft-book.pdf"', "Cache-Control": "no-store"})


class OptionsIn(BaseModel):
    unit_id: Optional[str] = Field(None, max_length=40)
    chapters: Dict[str, bool] = Field(default_factory=dict)
    cover: Optional[str] = Field(None, max_length=40)


async def unit_for(fid, unit_id):
    f = await db.projects.find_one({"id": fid, "kind": "family"}, {"_id": 0, "flats": 1})
    if not f:
        raise AppError(404, "Family not found")
    uids = [x.get("unit_id") for x in f.get("flats") or []]
    uid = unit_id or (uids[0] if uids else None)
    if uid not in uids:
        raise AppError(400, "That flat is not this family's", fields=["unit_id"])
    return uid


@router.get("/options/{fid}", summary="BOOK2 staff: Book options for this family + flat — chapters on/off (order fixed) and cover photo choices")
async def get_options(fid: str, unit_id: Optional[str] = None, user=Depends(front)):
    uid = await unit_for(fid, unit_id)
    vv = await pre5.is_vv(uid)
    o = await options(fid, uid)
    keys = VV_CHAPTERS if vv else tuple(OLDER_CHAPTERS)
    return {"unit_id": uid, "vv": vv, "chapters": {k: on(o, k) for k in keys}, "cover": o["cover"], "covers": await covers(fid, uid) if vv else []}


@router.put("/options/{fid}", summary="BOOK2 staff: save Book options (unknown chapter keys refused; all on = the defaults, stored nothing)")
async def put_options(fid: str, b: OptionsIn, user=Depends(front)):
    uid = await unit_for(fid, b.unit_id)
    keys = VV_CHAPTERS if await pre5.is_vv(uid) else tuple(OLDER_CHAPTERS)
    bad = [k for k in b.chapters if k not in keys]
    if bad:
        raise AppError(400, f"Unknown chapter: {', '.join(bad)}", fields=["chapters"])
    ch = {k: v for k, v in b.chapters.items() if v is False}
    if not ch and not b.cover:
        await db.book2_options.delete_one({"family_id": fid, "unit_id": uid})
    else:
        await db.book2_options.update_one({"family_id": fid, "unit_id": uid}, {"$set": {"family_id": fid, "unit_id": uid, "chapters": ch, "cover": b.cover,
                                                                                         "at": now_iso(), "by": user["name"]}}, upsert=True)
    import book1
    book1.CACHE.pop((fid, uid), None)
    return await get_options(fid, uid, user)


TV_CACHE = {}  # (family, unit) → (built at, hearts stamp, book): the TV polls every 500 ms; rebuild only when hearts / options change or after 20 s


async def tv_page(s, f, n):
    """TV mirror of the Draft reader (focus.book_draft): the same page, Draft mark included."""
    import time
    uid = s.get("unit_id") or ((f.get("flats") or [{}])[0]).get("unit_id")
    last = await db.card1_selections.find_one({"family_id": f["id"], "unit_id": uid}, {"_id": 0, "at": 1}, sort=[("at", -1)])
    op = await db.book2_options.find_one({"family_id": f["id"], "unit_id": uid}, {"_id": 0, "at": 1})
    stamp = (await db.card1_selections.count_documents({"family_id": f["id"], "unit_id": uid}), (last or {}).get("at"), (op or {}).get("at"))
    hit = TV_CACHE.get((f["id"], uid))
    if hit and hit[1] == stamp and time.time() - hit[0] < 20:
        b = hit[2]
    else:
        lst = (((await present2.unit_pack(uid)) or {}).get("spaces") or {}).get("list") or []
        b = await vv_rich(f["id"], uid, lst, draft=True)
        TV_CACHE[(f["id"], uid)] = (time.time(), stamp, b)
    n = min(max(int(n), 1), b["total"])
    return b, n  # NOTE1: the caller shows note1.tv_safe(b, n)
