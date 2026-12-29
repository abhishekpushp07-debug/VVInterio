"""BOOK3 — the "New design book": the VV final-design book from a confirmed version's FROZEN choices (MEET3 'rich'), one premium layout:
cover · contents · Your home (ft-in + m, plan) · one section per room (hero, palette, materials, notes, then every kept item) · Home Jewels ·
Colours & materials · What the family said · closing (brand kit contact). Never an amount. Owner Studio switch, default ON (OFF → the classic book)."""
import math
import re
from datetime import datetime

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from core import db, now_iso, owner_only, current_user

router = APIRouter(prefix="/api/design3", tags=["BOOK3 new design book"])
owner = owner_only("Only the owner can change this switch")
LEAK = re.compile(r"₹|\bprices?\b|\bpriced\b|\bcosts?\b|\bmrp\b|\brs\.?\s?\d|\brates?\b|\bgst\b|\binr\b", re.I)
PER_ITEMS = 8
SAFE_KEYS = {"asset_id", "img", "hex", "kind", "key", "variant"}
LABEL = {"hearted": "You chose", "default": "Suggested", "vibe": "From your vibe", "upload": "Your upload", "swapped": "Swapped in"}


async def is_on() -> bool:
    return (await db.settings.find_one({"id": "book3"}, {"_id": 0, "new_design": 1}) or {}).get("new_design", True)  # Owner approved (book3 v2): default ON


@router.get("/settings", summary="BOOK3: is the 'New design book' on (default ON since the Owner's approval; OFF = the classic book)")
async def get_settings(user=Depends(current_user)):
    return {"new_design": await is_on()}


class SetIn(BaseModel):
    new_design: bool


@router.patch("/settings", summary="BOOK3 (Owner): turn the 'New design book' on / off — affects PDFs made from now on; older copies never change")
async def set_settings(b: SetIn, user=Depends(owner)):
    await db.settings.update_one({"id": "book3"}, {"$set": {"new_design": b.new_design, "by": user["name"], "at": now_iso()}}, upsert=True)
    return {"new_design": b.new_design}


def clean(s):
    """No amount, price, rate or GST in any text of the book."""
    import note1
    if not isinstance(s, str):
        return s
    return re.sub(r"\s{2,}", " ", LEAK.sub("", note1.mask(s))).strip(" ·-—,")


def scrub(o):
    if isinstance(o, dict):
        return {k: (v if k in SAFE_KEYS else scrub(v)) for k, v in o.items()}
    if isinstance(o, list):
        return [scrub(x) for x in o]
    return clean(o)


def sizes(sp):
    import present2
    f = 0.3048 if sp.get("unit", "ft") == "ft" else 1
    lm, wm = (sp.get("size_l") or 0) * f, (sp.get("size_w") or 0) * f
    if not (lm and wm):
        return "", ""
    return f"{present2.ftin(lm)} × {present2.ftin(wm)}", f"{lm:.2f} × {wm:.2f} m"


def card(i, category=None, label=None, details=None, note=None, room=None):
    img = i.get("img") if str(i.get("img") or "").startswith("http") else None
    return {"title": (i.get("title") or "").strip() or (category or "Your pick"), "asset_id": i.get("asset_id"), "img": img, "category": category,
            "label": label, "details": details or i.get("details") or None, "note": note, "room": room, "key": i.get("key")}


async def item_details(refs):
    ids = [r.split(":", 1)[1] for r in refs if r and r.split(":", 1)[0] in ("default", "product", "pattern")]
    import card1
    import pre5
    return {i["id"]: pre5.dline({"size": card1.dims(i), "material": i.get("material"), "finish": i.get("finish")})
            async for i in db.vv_items.find({"id": {"$in": ids}}, {"_id": 0, "id": 1, "w": 1, "d": 1, "h": 1, "material": 1, "finish": 1})} if ids else {}


def _pal(raw):
    out = []
    for x in raw or []:
        hx, nm = (x.get("hex"), x.get("name") or x.get("role")) if isinstance(x, dict) else (x, None)
        if isinstance(hx, str) and re.fullmatch(r"#[0-9A-Fa-f]{6}", hx):
            out.append({"hex": hx.upper(), "name": nm})
    return out


async def look_meta(keys, aids):
    """A room's palette + materials from its chosen looks (InDesign style, board, vibe) and its pictures' own palettes — no AI."""
    pal, mat = [], []
    for k in keys:
        kind, _, kid = (k or "").partition(":")
        d = None
        if kind == "design":
            d = await db.indesign_styles.find_one({"id": kid}, {"_id": 0, "palette_named": 1, "palette": 1, "materials": 1})
            if d:
                pal += _pal(d.get("palette_named") or d.get("palette"))
                mat += d.get("materials") or []
        elif kind in ("board", "palette"):
            d = await db.boards.find_one({"code": kid}, {"_id": 0, "roles": 1, "material_direction": 1})
            if d:
                pal += _pal(d.get("roles"))
                mat += [d["material_direction"]] if d.get("material_direction") else []
        elif kind in ("vibe", "gallery_vibe"):
            d = await db.vibe_boards.find_one({"id": kid}, {"_id": 0, "palette": 1, "materials": 1})
            if d:
                pal += _pal(d.get("palette"))
                mat += d.get("materials") or []
    async for p in db.pictures.find({"asset_id": {"$in": [a for a in aids if a]}}, {"_id": 0, "asset_id": 1, "palette": 1, "materials": 1}):
        pal += _pal(p.get("palette"))
        mat += [m.capitalize() for m in p.get("materials") or [] if isinstance(m, str)]
    seen, sw = set(), []
    for s in pal:
        if s["hex"] not in seen:
            seen.add(s["hex"])
            sw.append(s)
    ms = []
    for m in mat:
        if isinstance(m, str) and m.strip() and m.strip().lower() not in {x.lower() for x in ms}:
            ms.append(m.strip())
    return sw[:6], ms[:6]


def chunks(xs, per):
    if not xs:
        return []
    k = math.ceil(len(xs) / per)
    n = math.ceil(len(xs) / k)  # even pages — never a lonely last card
    return [xs[i:i + n] for i in range(0, len(xs), n)]


async def flat_type(uid, nm):
    if nm.get("flat_type"):
        return nm["flat_type"]
    u = await db.units.find_one({"id": uid}, {"_id": 0, "model_id": 1})
    m = u and u.get("model_id") and await db.models.find_one({"id": u["model_id"]}, {"_id": 0, "name": 1, "flat_type": 1})
    return (m or {}).get("flat_type") or (m or {}).get("name")


async def contact():
    import brand
    b = await brand.brand()
    lines = [" · ".join(x for x in (b.get("phone") and f"Phone {b['phone']}", b.get("whatsapp") and f"WhatsApp {b['whatsapp']}") if x),
             " · ".join(x for x in (b.get("email"), b.get("website")) if x), b.get("address") or "", b.get("hours") or ""]
    lines = [x for x in lines if x]
    if not lines:
        st2 = await db.settings.find_one({"id": "cus2"}, {"_id": 0, "studio_phone": 1, "address": 1}) or {}
        lines = [x for x in (st2.get("studio_phone"), st2.get("address")) if x]
    return b.get("studio_name") or "VV Interio", lines


async def compose(v):  # noqa: C901
    """The new design book of version v, from its frozen choices only (a version frozen before MEET3 stored them → today's, marked)."""
    import book2
    import present2
    import design3_pdf
    from book1 import STUDIO_LINE, TITLE, TITLE_HI
    from families import display_name
    fid, uid, n, at = v["family_id"], v["unit_id"], v["n"], v["at"]
    x = v.get("rich") or await book2.rich_inputs(fid, uid)
    lst = v.get("lst") or []
    date = datetime.fromisoformat(at).strftime("%-d %B %Y")
    f = await db.projects.find_one({"id": fid}, {"_id": 0, "family": 1})
    fam = display_name(((f or {}).get("family") or {}).get("name"))
    nm = await present2.names(uid)
    opts = await book2.options(fid, uid)
    on = lambda k: book2.on(opts, k)  # noqa: E731 — Book options chapters, as the classic book
    h = x["heart"]
    cv = await book2.covers(fid, uid, h)
    chosen = [opts["cover"]] if opts["cover"] and any(c["asset_id"] == opts["cover"] for c in cv) else []
    whole_looks = [i["asset_id"] for i in h["whole"]["items"] if i.get("kind") in book2.LOOKS and i.get("asset_id")]
    cover_cands = list(dict.fromkeys(chosen + whole_looks + [c["asset_id"] for c in cv]))  # the Owner's cover, else a whole-home look, else the gallery
    gallery = {}
    for c in cv:
        gallery.setdefault(c.get("label"), c["asset_id"])
    nts = dict(x["notes"]) if on("notes") else {}
    n2 = (x.get("notes2") or {}) if on("notes") else {}
    inote = n2.get("items") or {}
    step_room = {}
    for g in n2.get("steps") or []:
        for c in g["rooms"]:
            step_room.setdefault(c.get("room") or "whole", []).extend(f"{g['label']}: {p}" for p in c["points"])
    pl = {r["id"]: r for r in x["plan"]}
    cap = {r["key"]: r.get("caption") for r in x.get("drm") or []}
    det = await item_details([p.get("item_ref") for r in x["plan"] for p in r["products"]])
    size_of = {sp["id"]: sizes(sp) for sp in lst}
    ftype = await flat_type(uid, nm)
    place = " · ".join(y for y in (nm.get("project"), nm.get("tower"), nm.get("code") and f"Flat {nm['code']}") if y)
    sections, missing = [], []

    def note_of(i):
        return inote.get(i.get("key"))

    def room_cards(sp, rp, room):
        out = []
        if on("indesign"):
            out += [card(i, "Look", i.get("source") or "InDesign", note=note_of(i), room=room) for i in sp["looks"]]
        if on("rooms"):
            pats = ([sp["pattern"]] if sp.get("pattern") and sp["pattern"].get("state") != "missing" else []) + (sp.get("patterns") or [])
            out += [card(i, "Pattern", "You chose" if i.get("state") == "picked" else "Suggested", note=note_of(i), room=room) for i in pats]
            for p in rp["products"]:
                if p["source"] in ("off", "skipped"):
                    continue
                ref = p.get("item_ref") or ""
                d = det.get(ref.split(":", 1)[-1]) or cap.get(ref)
                lab = LABEL.get(p["source"], p.get("label"))
                if book2.vbr(rp) and p.get("replaces"):
                    lab = f"{lab} · replaces {p['replaces']}"
                out.append(card({"title": p.get("title"), "asset_id": p.get("asset_id"), "key": ref}, (p.get("category") or "Item").capitalize(), lab, d,
                                inote.get(ref), room))
        if on("inspiration"):
            out += [card(i, "Inspiration", i.get("source") or "Inspiration", note=note_of(i), room=room) for i in sp["picks"] if i.get("kind") not in book2.LOOKS]
        return out

    async def section(title, eyebrow, room_id, cards, size=("", ""), gal=None, gal_more=()):
        hm = hb.get(room_id) or []  # HOME H3 (versions frozen with Home blocks only): its cards first, the latest one is the room's hero
        cards = [card({"key": x["key"], "title": x["title"], "asset_id": x.get("picture_asset")}, "Home design",
                      ((x.get("site_space") or {}).get("name") or "").strip() if ((x.get("site_space") or {}).get("name") or "").strip().lower() != (title or "").lower() else None,
                      details=" · ".join(c.get("name") or c["hex"] for c in x.get("colours") or []) or None, note=x.get("note"), room=title) for x in reversed(hm)] + cards
        looks = [c for c in cards if c["category"] == "Look"]
        looks = [c for c in reversed(looks) if str(c.get("key") or "").startswith("hboard:")] + [c for c in looks if not str(c.get("key") or "").startswith("hboard:")]  # IND4: latest Home ♥ board first
        photos = [c["asset_id"] for c in cards if c["asset_id"] and c["category"] in ("Look", "Inspiration")]
        cands = list(dict.fromkeys([c["asset_id"] for c in looks if c["asset_id"]] + ([gal] if gal else []) + photos + list(gal_more)))  # this room's own pictures, looks first
        first = looks[0] if looks else None  # the room's own chosen look (none → no look line)
        rest = cards
        sw, mats = await look_meta([c["key"] for c in looks], [c["asset_id"] for c in looks] + ([gal] if gal else []))
        mats += [m for c in rest for m in [(c.get("details") or "").split(" · ")[-1]] if c["category"] not in ("Look", "Inspiration") and m and not re.search(r"\d", m)
                 and m.lower() not in {y.lower() for y in mats}][:3]
        notes = (nts.get(room_id) or []) + step_room.get(room_id, [])
        for c in cards:
            if not (c["asset_id"] or c["img"]):
                missing.append(f"{title} · {c['title']}")
        if hm:  # REQ-3087: latest Home design → latest IND4 board → today's rule; its look, story, colours and finishes on the room page
            last = hm[-1]
            sw = [c for c in _pal(last.get("colours"))] + [c for c in sw if c["hex"] not in {x["hex"].upper() for x in last.get("colours") or [] if x.get("hex")}]
            mats = list(dict.fromkeys([f["finish"] for f in last.get("finishes") or [] if f.get("finish")] + mats))
        pages = [{"kind": "d3_room", "eyebrow": eyebrow, "title": title, "ftin": size[0], "metres": size[1], "heroes": cands, "look": (hm[-1]["title"] if hm else (first or {}).get("title")),
                  "swatches": sw[:8], "materials": mats[:6], "notes": notes, "count": len(rest),
                  **({"home_hero": hm[-1].get("picture_asset") or f"missing:{hm[-1]['key']}",
                      "home": {"title": hm[-1]["title"], "story": (hm[-1].get("story") or "")[:300],
                               "finishes": [{"where": f.get("where"), "finish": f.get("finish"), "hex": f.get("hex"), "swatch": f.get("swatch_asset")} for f in hm[-1].get("finishes") or []]}} if hm else {})}]
        for j, ch in enumerate(chunks(rest, PER_ITEMS)):
            pages.append({"kind": "d3_items", "eyebrow": f"{title} · the details", "title": title + (" (continued)" if j else ""), "items": ch})
        return pages, {"name": title, "swatches": sw, "materials": mats[:6]}

    pages = [{"kind": "d3_cover", "title": TITLE, "title_hi": TITLE_HI, "family": fam, "place": place, "flat_type": ftype, "version": f"Version {n}", "date": date, "heroes": cover_cands},
             {"kind": "d3_contents", "title": "In this book", "entries": []}]
    if on("home"):
        rooms_t = [{"name": book2.short(sp["name"], 34), "ftin": size_of[sp["id"]][0], "metres": size_of[sp["id"]][1]} for sp in lst]
        plan = await book2.plan_page(uid)
        home = [{"kind": "d3_home", "title": "Your home", "flat": " · ".join(y for y in (place, ftype, nm.get("floor")) if y), "plan": plan, "rooms": rooms_t}]
        home += [{"kind": "d3_plan", "title": p["title"], "asset_id": p["asset_id"]} for p in await book2.plan_pages(uid) if p["asset_id"] != plan]
        sections.append(("Your home", home))
    import home3
    hb = home3.by_room(v.get("home"))
    colours = []
    whole = h["whole"]["items"]
    wc = ([card(i, "Look", i.get("source") or "InDesign", note=note_of(i), room="Whole home") for i in whole if i.get("kind") in book2.LOOKS] if on("indesign") else []) + \
         ([card(i, "Inspiration", i.get("source") or "Inspiration", note=note_of(i), room="Whole home") for i in whole if i.get("kind") not in book2.LOOKS] if on("inspiration") else [])
    if wc or nts.get("whole") or step_room.get("whole"):
        pg, col = await section("The whole home", "The whole home", "whole", wc, gal_more=[c["asset_id"] for c in cv])
        sections.append(("The whole home", pg))
        colours.append(col)
    rooms = h["rooms"]
    for i, sp in enumerate(rooms):
        rp = pl.get(sp["id"]) or {"products": []}
        cs = room_cards(sp, rp, sp["name"])
        if not cs and not hb.get(sp["id"]) and not nts.get(sp["id"]) and not step_room.get(sp["id"]) and not (on("rooms") or on("indesign")):
            continue
        pg, col = await section(book2.short(sp["name"], 44), f"Room {i + 1:02d} of {len(rooms):02d}", sp["id"], cs, size_of.get(sp["id"], ("", "")), gallery.get(sp["name"]))
        sections.append((book2.short(sp["name"], 44), pg))
        colours.append(col)
    if on("jewels"):
        js = [{**card(j, "Home Jewel", None, note=note_of(j), room=room), "credit": j.get("credit"), "variant": "large"} for room, its in await book2.jewel_groups(rooms) for j in its]
        missing += [f"Home Jewels · {j['title']}" for j in js if not j["asset_id"]]
        if js:
            sections.append(("Home Jewels", [{"kind": "d3_jewels", "title": "Home Jewels" + (" (continued)" if k else ""), "items": ch} for k, ch in enumerate(chunks(js, 6))]))
    cols = [c for c in colours if c["swatches"] or c["materials"]]
    if cols:
        sections.append(("Colours & materials", [{"kind": "d3_colours", "title": "Colours & materials" + (" (continued)" if k else ""), "rows": ch} for k, ch in enumerate(chunks(cols, 6))]))
    said = []
    for g in n2.get("steps") or []:
        said.append(("h", g["label"]))
        said += [("p", f"{c['name']} — {p}") for c in g["rooms"] for p in c["points"]]
        said += [("p", f"{c['name']} · {it['title']} — {it['text']}") for c in g["rooms"] for it in c["items"]]
    names = {sp["id"]: sp["name"] for sp in rooms}
    if nts.get("whole"):
        said += [("h", "Notes · Whole home")] + [("p", p) for p in nts["whole"]]
    for rid, pts in nts.items():
        if rid != "whole" and pts:
            said += [("h", f"Notes · {names.get(rid, 'Room')}")] + [("p", p) for p in pts]
    if on("remarks") and x.get("remarks"):
        said += [("h", "Remarks")] + [("p", p) for p in x["remarks"]]
    if said:
        sp_ = design3_pdf.said_pages([(k, clean(t)) for k, t in said])
        sections.append(("What the family said", [{"kind": "d3_said", "title": "What the family said" + (" (continued)" if k else ""), "cols": c} for k, c in enumerate(sp_)]))
    if on("closing"):
        studio, lines = await contact()
        sections.append(("Thank you", [{"kind": "d3_closing", "title": STUDIO_LINE, "family": fam, "studio": studio, "contact": lines}]))
    for title, pg in sections:
        pg[0]["section"] = title
        pages += pg
    for k, p in enumerate(pages):
        p["n"] = k + 1
    pages[1]["entries"] = [{"title": p["section"], "n": p["n"]} for p in pages if p.get("section")]
    book = {"design": 3, "title": TITLE, "title_hi": TITLE_HI, "family": fam, "unit_id": uid, "version": n, "pages": pages, "total": len(pages),
            "missing_pictures": missing, "eyebrow": f"Version {n} · {date}"}
    if not v.get("rich"):
        book["footer_note"] = "Built from current choices"
    return scrub(book)


async def paths(book):
    """asset id → {big: hero / plan file, small: card file} for every picture of the book."""
    ids = {a for p in book["pages"] for a in p.get("heroes") or []} | {p.get("plan") for p in book["pages"]} | {p.get("asset_id") for p in book["pages"]} | \
          {i.get("asset_id") for p in book["pages"] for i in p.get("items") or []} | {p.get("home_hero") for p in book["pages"]} | \
          {f.get("swatch") for p in book["pages"] for f in (p.get("home") or {}).get("finishes") or []}  # HOME H3
    ids.discard(None)
    out = {}
    async for a in db.assets.find({"id": {"$in": list(ids)}}, {"_id": 0, "id": 1, "variants": 1}):
        vs = a.get("variants") or {}
        big = max((vs.get(k) for k in ("large", "original") if vs.get(k)), key=lambda z: (z.get("w") or 0) if (z.get("w") or 0) <= 2600 else -1, default=None)
        small = vs.get("card") if (vs.get("card") or {}).get("w", 0) >= 600 else None
        out[a["id"]] = {"big": (big or vs.get("card") or {}).get("path"), "small": (small or big or {}).get("path")}
    return out


async def pdf(book):
    """The PDF (pictures fetched in parallel, sized for print, never stretched); returns (bytes, missing pictures incl. unreadable ones)."""
    from starlette.concurrency import run_in_threadpool
    import design3_pdf
    return await run_in_threadpool(design3_pdf.render, book, await paths(book))
