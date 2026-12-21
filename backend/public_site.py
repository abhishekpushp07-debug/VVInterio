"""Cycle 10b — Public website & society showcase (REQ-529–547 except 545).
Whitelisted public API under /api/public (no family data, no drafts, no supplier/internal fields, no private image URLs),
Owner content/settings under /api/site."""
import os
import re
from urllib.parse import urlparse
import time
import uuid
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional
from xml.sax.saxutils import escape

from fastapi import APIRouter, Depends, Query, Request, Response
from pydantic import BaseModel, Field

from core import AppError, db, now_iso
from routes_staff import owner_only
from rights import SUPPLIED

router = APIRouter(prefix="/api")
owner = owner_only("Only the owner can edit the public website")
LEVELS = [("minimal", "Minimal"), ("modern", "Modern"), ("royal", "Luxe")]
VARIANTS = {"thumb", "card", "large"}
STATIC = ["/", "/homes", "/portfolio", "/process", "/visit", "/price-calculator", "/inspiration", "/films", "/privacy", "/terms"]
RL: Dict[tuple, deque] = defaultdict(deque)
_EL = {"at": 0.0, "ids": set()}


def L(en, hi):
    return {"en": en, "hi": hi}


DEFAULT = {
    "headline": L("Homes designed around the way you live", "आपके जीने के ढंग के अनुसार डिज़ाइन किए गए घर"),
    "subheadline": L("Find your flat, see Minimal, Modern and Luxe looks made for its exact rooms, and get your estimate.",
                     "अपना फ़्लैट खोजें, उसके कमरों के लिए बने मिनिमल, मॉडर्न और लक्ज़ लुक देखें, और अपना अनुमान पाएँ।"),
    "process": [{"title": L("Find your flat", "अपना फ़्लैट खोजें"), "body": L("Pick your society, tower and flat number.", "अपनी सोसाइटी, टावर और फ़्लैट नंबर चुनें।")},
                {"title": L("Choose a look", "लुक चुनें"), "body": L("Compare Minimal, Modern and Luxe looks, room by room.", "मिनिमल, मॉडर्न और लक्ज़ लुक कमरे-दर-कमरे देखें।")},
                {"title": L("Visit & measure", "विज़िट और माप"), "body": L("Meet us at the showroom, on site or on video.", "शोरूम, साइट या वीडियो पर हमसे मिलें।")},
                {"title": L("Design & handover", "डिज़ाइन और हैंडओवर"), "body": L("We design, build and hand over your home.", "हम आपका घर डिज़ाइन, तैयार और सौंपते हैं।")}],
    "branches": [{"name": "VV Interio Studio", "address": "Baner, Pune", "hours": "Mon–Sat · 10:00–19:00", "map_url": "https://maps.google.com/?q=Baner+Pune"}],
    "testimonials": [{"quote": L("They showed us our own flat in three looks before we spent a rupee.", "पैसा खर्च करने से पहले ही उन्होंने हमारे अपने फ़्लैट को तीन लुक में दिखाया।"),
                      "name": "A resident", "place": "Pune"}],
    "privacy": L("We use your name and phone only to call you back about your home. We do not use cookies or third-party trackers; page views are counted anonymously per day.",
                 "हम आपका नाम और फ़ोन केवल आपके घर के बारे में वापस कॉल करने के लिए उपयोग करते हैं। हम कुकीज़ या थर्ड-पार्टी ट्रैकर का उपयोग नहीं करते।"),
    "terms": L("Looks and imagery are indicative design proposals. Final scope, materials and prices are confirmed after site measurement. Prices exclude GST.",
               "लुक और चित्र संकेतात्मक डिज़ाइन प्रस्ताव हैं। अंतिम दायरा, सामग्री और कीमतें साइट माप के बाद तय होती हैं। कीमतों में GST शामिल नहीं है।"),
}


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", (s or "").lower()).strip("-")


def client_ip(req: Request):
    """Edge-set client IP (Cloudflare / ingress) first; the client-controlled first X-Forwarded-For entry is never trusted."""
    xff = [x.strip() for x in (req.headers.get("x-forwarded-for") or "").split(",") if x.strip()]
    return req.headers.get("cf-connecting-ip") or req.headers.get("x-real-ip") or (xff[-1] if xff else None) or (req.client.host if req.client else "?")


def inr(paise):
    """Indian grouping, rupees: 89600000 paise → ₹8,96,000."""
    r = str(int(round(paise / 100)))
    if len(r) <= 3:
        return f"₹{r}"
    head, tail = r[:-3], r[-3:]
    groups = []
    while len(head) > 2:
        groups.insert(0, head[-2:])
        head = head[:-2]
    return "₹" + ",".join(([head] if head else []) + groups + [tail])


def limit(req: Request, bucket, n=10):
    q, now = RL[(bucket, client_ip(req))], time.time()
    while q and now - q[0] > 60:
        q.popleft()
    if len(q) >= n:
        raise AppError(429, "Too many requests — please wait a minute and try again", code="rate_limited")
    q.append(now)


async def eligible_ids():
    """Public-eligible images: approved editorial board images, approved concepts, supplied images marked Public (Rights page)."""
    if time.time() - _EL["at"] < 60:
        return _EL["ids"]
    ids = set()
    async for b in db.boards.find({"type": "editorial"}, {"_id": 0, "images": 1}):
        ids |= {i["asset_id"] for i in b.get("images", []) if i.get("approved") and i.get("asset_id") and i.get("status") == "ready"}
    async for c in db.concepts.find({"status": "approved"}, {"_id": 0, "images.asset_id": 1}):
        ids |= {i["asset_id"] for i in c.get("images", [])}
    async for a in db.assets.find({"source": {"$in": SUPPLIED}, "audience": "Public"}, {"_id": 0, "id": 1}):
        ids.add(a["id"])
    _EL.update(at=time.time(), ids=ids)
    return ids


def invalidate():
    _EL["at"] = 0.0


def img(aid):
    return aid and {"id": aid, "src": f"/api/public/img/{aid}/card", "large": f"/api/public/img/{aid}/large"}


EXP_MODES = ("off", "marine", "all")


async def settings():
    s = await db.site_content.find_one({"id": "settings"}, {"_id": 0}) or {}
    mode = s.get("experience_mode") if s.get("experience_mode") in EXP_MODES else "off"  # EXP1: Experience Centre default Off
    return {"public_prices": bool(s.get("public_prices")), "experience_mode": mode, "experience_media_base": s.get("experience_media_base") or "",
            "experience_tour_url": s.get("experience_tour_url") or ""}


def exp_scope(req: Request) -> str:
    # EXP2: stored Experience settings are PREVIEW-scoped; any other host (live) is always Off with no media base
    sfx = (os.environ.get("EXPERIENCE_PREVIEW_HOST_SUFFIX") or "").strip().lower()
    host = (req.headers.get("x-forwarded-host") or req.headers.get("host") or "").split(",")[0].strip().lower().split(":")[0]
    return "preview" if sfx and host.endswith(sfx) else "live"


def exp_public(st: dict, scope: str) -> dict:
    if scope != "preview" or st["experience_mode"] == "off":
        return {"mode": "off", "media_base": "", "tour_url": "", "scope": scope}
    return {"mode": st["experience_mode"], "media_base": st["experience_media_base"], "tour_url": st["experience_tour_url"], "scope": scope}  # TOUR1: hosted tour link


async def content():
    c = await db.site_content.find_one({"id": "content"}, {"_id": 0}) or {}
    return {k: c.get(k, v) for k, v in DEFAULT.items()}


def lang_of(v, lang):
    if isinstance(v, dict) and "en" in v:
        return v.get(lang) or v["en"]
    if isinstance(v, list):
        return [lang_of(x, lang) for x in v]
    if isinstance(v, dict):
        return {k: lang_of(x, lang) for k, x in v.items()}
    return v


async def shown_sites():
    return [s async for s in db.sites.find({"show_on_website": True, "kind": "development", "archived": {"$ne": True}}, {"_id": 0, "id": 1, "name": 1, "city": 1, "address": 1, "possession": 1})]


async def site_by_slug(sl):
    for s in await shown_sites():
        if slug(s["name"]) == sl:
            return s
    raise AppError(404, "We couldn't find that society")


async def board_imgs(style_id, captions=False):
    st = await db.indesign_styles.find_one({"id": style_id}, {"_id": 0, "editorial": 1})
    b = st and st.get("editorial") and await db.boards.find_one({"code": st["editorial"]}, {"_id": 0, "images": 1})
    ok = await eligible_ids()
    rows = [i for i in (b or {}).get("images", []) if i.get("asset_id") in ok]
    if captions:
        return [(i["asset_id"], i.get("caption") or "") for i in rows if i.get("kind") in ("hero", "room")]
    return [i["asset_id"] for i in rows if i.get("kind") in ("hero", "room")] or [i["asset_id"] for i in rows]


def fmt_ft(v):
    f = int(v)
    i = round((v - f) * 12)
    return f"{f}'" + (f" {i}\"" if i else "")


def pub_img(p, caption=None):
    from designs import pub_pic
    q = pub_pic(p)
    c = p.get("credit") or {}
    credit = f"Photo by {c.get('name')} on Unsplash" if p["source"] == "unsplash" else c.get("text") or " · ".join(x for x in (c.get("name"), (p.get("licence") or {}).get("label")) if x)
    return {"src": q["thumb"], "large": q["src"], "caption": caption, "alt": q["alt"], "credit": credit, "credit_url": c.get("url") or p.get("landing_url"), "picture_id": p["id"]}


async def design_hero(style_id):
    from designs import pic_map
    d = await db.indesign_styles.find_one({"id": style_id, "status": "Live"}, {"_id": 0, "hero": 1})
    pm = d and d.get("hero") and await pic_map([d["hero"]])
    return pub_img(pm[d["hero"]]) if pm and d["hero"] in pm else None


async def design_gallery(p, rev):
    """ID3.14: public look gallery from the Live design's own pictures, for this flat's rooms (Unsplash hotlinked; stored copies via the gated route)."""
    from designs import AREA_SLOT, BEDROOMS, label_of, pic_map
    st = await db.indesign_styles.find_one({"theme": p.get("theme"), "order": p.get("style_no"), "status": "Live"}, {"_id": 0})
    if not st or not st.get("rooms"):
        return None
    lay = await db.layouts.find_one({"id": p["layout_id"]}, {"_id": 0, "current_rev": 1})
    lr = await db.layout_revs.find_one({"layout_id": p["layout_id"], "rev": (lay or {}).get("current_rev")}, {"_id": 0, "rooms": 1}) or {}
    area = {x["id"]: x.get("area_type") for x in lr.get("rooms", [])}
    pics = await pic_map([x for v in st["rooms"].values() for x in v])
    rooms, seen = [], set()
    for r in [{"room_id": None, "name": "Living"}] if not rev.get("rooms") else rev["rooms"]:
        slot = AREA_SLOT.get(area.get(r.get("room_id")) or "living")
        cands = st["rooms"].get(slot) or ([x for b in BEDROOMS for x in st["rooms"].get(b, [])] if slot in BEDROOMS else [])
        pid = next((x for x in cands if x in pics and x not in seen), None)
        if pid:
            seen.add(pid)
            rooms.append({"room": r.get("name"), "note": None, "images": [pub_img(pics[pid], f"{label_of(st)} · {r.get('name')}")]})
    if st.get("hero") in pics and st["hero"] not in seen:
        rooms.insert(0, {"room": "Living", "note": None, "images": [pub_img(pics[st["hero"]], f"{label_of(st)} · Living")]})
    return {"rooms": rooms, "name": st["name"], "label": label_of(st), "slug": f"{label_of(st).split()[0].lower()}-{st['order']:02d}"} if rooms else None


async def looks_for(lay, lr, s, u, prices):
    from looks import style_columns
    out = []
    for th, label in LEVELS:
        cols = await style_columns(lay, lr, s, th, u)
        looks = []
        for st in cols["styles"]:
            if not st.get("prepared") or not st.get("package_id"):
                continue
            hero = await design_hero(st["style_id"])  # ID3.14: the design's own hero picture first
            bi = [] if hero else await board_imgs(st["style_id"])
            row = {"style_id": st["style_id"], "name": st["name"], "label": st.get("label"), "story": st.get("story"), "palette": st.get("palette") or [], "package_id": st["package_id"],
                   "image": hero or img(bi[0] if bi else None)}
            if prices and st.get("price"):
                row["price_from"] = f"from {inr(st['price']['low'])} · GST extra"
            looks.append(row)
        out.append({"level": th, "label": label, "looks": looks})
    return out, cols["rooms"] if out else []


# ---------- public reads ----------
def hours_text(hours):
    days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    groups = []
    for i, h in enumerate(hours):
        key = h and f"{h['open']}–{h['close']}"
        if key and groups and groups[-1][1] == key and groups[-1][0][-1] == i - 1:
            groups[-1][0].append(i)
        elif key:
            groups.append(([i], key))
    return ", ".join(f"{days[g[0]]}{'–' + days[g[-1]] if len(g) > 1 else ''} · {k}" for g, k in groups)


async def owner_testimonials():
    import proof
    return await proof.public_testimonials()


async def public_branches():
    """Real (non-TEST) active branches from Studio → Branches; empty → website content is used."""
    return [{"name": b["name"], "address": ", ".join(x for x in (b.get("address"), b.get("city")) if x), "hours": hours_text(b["hours"]), "map_url": b.get("map_url") or None}
            async for b in db.branches.find({"active": True, "test": {"$ne": True}}, {"_id": 0}).sort("created_at", 1)]



@router.get("/public/site", summary="Public: brand, content blocks (en / hi), hero imagery, inspiration, films, testimonials, societies")
async def site(req: Request, lang: str = "en"):
    lang = "hi" if lang == "hi" else "en"
    from brand import brand
    b = await brand()
    c = lang_of(await content(), lang)
    ok = await eligible_ids()
    boards = [x async for x in db.boards.find({"type": "editorial", "status": {"$ne": "archived"}}, {"_id": 0, "code": 1, "name": 1, "level": 1, "images": 1}).sort("code", 1)]
    insp = []
    for x in boards:
        hero = next((i["asset_id"] for i in x.get("images", []) if i.get("slot") == "hero" and i.get("asset_id") in ok), None)
        if hero:
            insp.append({"code": x["code"], "name": x["name"], "slug": slug(x["name"]), "level": dict(LEVELS).get(x.get("level"), x.get("level")), "image": img(hero)})
    films = [{"video_id": f["video_id"], "title": f["title"]} async for f in db.films.find({"featured": True, "archived": {"$ne": True}, "test_only": {"$ne": True},
                                                                                        "tags.category": {"$not": re.compile("^(tscheck|test)", re.I)}}, {"_id": 0, "video_id": 1, "title": 1}).limit(6)]
    socs = [{"slug": slug(s["name"]), "name": s["name"], "city": s.get("city")} for s in await shown_sites()]
    st = await settings()
    phone = re.sub(r"\D", "", b.get("phone") or "")
    return {"experience": exp_public(st, exp_scope(req)),
            "brand": {"name": b.get("studio_name"), "tagline": b.get("tagline"), "logo": "/api/public/brand/logo/light", "phone": b.get("phone") or None,
                      "whatsapp": f"https://wa.me/{phone if len(phone) > 10 else '91' + phone}" if len(phone) >= 10 else None},
            "content": {**c, "branches": await public_branches() or c.get("branches", []), "testimonials": await owner_testimonials() or c.get("testimonials", [])}, "hero": [i["image"] for i in insp[:4]], "inspiration": insp, "films": films, "societies": socs, "public_prices": (await settings())["public_prices"]}


@router.get("/public/societies", summary="Public: societies shown on the website (Owner toggle 'Show on website')")
async def societies():
    out = []
    for s in await shown_sites():
        towers = [{"code": t["code"], "name": t["name"]} async for t in db.towers.find({"site_id": s["id"]}, {"_id": 0, "code": 1, "name": 1}).sort("code", 1)]
        out.append({"slug": slug(s["name"]), "name": s["name"], "city": s.get("city"), "address": s.get("address"), "possession": (s.get("possession") or {}).get("status"), "towers": towers})
    return {"societies": out}


@router.get("/public/societies/{sl}", summary="Public society page: towers, flat types and their Minimal / Modern / Luxe looks")
async def society_page(sl: str):
    s = await site_by_slug(sl)
    prices = (await settings())["public_prices"]
    towers = [{"code": t["code"], "name": t["name"]} async for t in db.towers.find({"site_id": s["id"]}, {"_id": 0, "code": 1, "name": 1}).sort("code", 1)]
    types = []
    async for lay in db.layouts.find({"site_id": s["id"], "variant_of": None}, {"_id": 0}).sort("code", 1):
        u = await db.units.find_one({"layout_id": lay["id"]}, {"_id": 0})
        lr = u and await db.layout_revs.find_one({"layout_id": lay["id"], "rev": u.get("layout_rev") or lay.get("current_rev")}, {"_id": 0})
        if not lr:
            continue
        lk, _ = await looks_for(lay, lr, await db.sites.find_one({"id": s["id"]}, {"_id": 0}), u, prices)
        types.append({"code": lay.get("code"), "name": lay.get("name"), "bhk": lay.get("bhk"), "carpet_sqft": lay.get("carpet_sqft"), "levels": lk})
    import proof
    return {"slug": sl, "name": s["name"], "city": s.get("city"), "address": s.get("address"), "possession": (s.get("possession") or {}).get("status"),
            "towers": towers, "flat_types": types, "public_prices": prices, "proof": await proof.proof_for(s), "testimonials": await proof.public_testimonials(s["name"])}


async def find_unit(s, tower, number):
    t = await db.towers.find_one({"site_id": s["id"], "$or": [{"code": tower.upper()}, {"name": re.compile(f"^{re.escape(tower)}$", re.I)}]}, {"_id": 0, "id": 1, "code": 1, "name": 1})
    if not t:
        raise AppError(404, "We couldn't find that tower")
    u = await db.units.find_one({"tower_id": t["id"], "number": number.strip().upper()}, {"_id": 0})
    return t, u


async def nearest(tower_id, number):
    nums = [u["number"] async for u in db.units.find({"tower_id": tower_id, "layout_id": {"$ne": None}}, {"_id": 0, "number": 1})]
    q = int(re.sub(r"\D", "", number) or 0)
    return sorted(nums, key=lambda n: (abs(int(re.sub(r"\D", "", n) or 0) - q), n))[:3]


@router.get("/public/flat-lookup", summary="Public: find my flat (society slug + tower + flat number); 404 lists up to 3 nearest numbers; 10/min per IP")
async def flat_lookup(req: Request, society: str, tower: str, number: str = Query(min_length=1, max_length=10)):
    limit(req, "lookup")
    s = await site_by_slug(society)
    t, u = await find_unit(s, tower, number)
    if not u or not u.get("layout_id"):
        raise _not_found(await nearest(t["id"], number))
    return {"found": True, "path": f"/homes/{society}/{t['code'].lower()}/{u['number'].lower()}"}


def _not_found(near):
    """404 'We couldn't find that flat'; error.fields carries up to 3 nearest flat numbers."""
    return AppError(404, "We couldn't find that flat", code="flat_not_found", fields=near)


@router.get("/public/flats/{sl}/{tower}/{number}", summary="Public flat page: flat type, carpet area, rooms with sizes, Minimal / Modern / Luxe looks with films; 30/min per IP")
async def flat_page_route(sl: str, tower: str, number: str, req: Request):
    limit(req, "flatpage", 30)
    return await flat_page(sl, tower, number)


async def flat_page(sl: str, tower: str, number: str):
    s = await site_by_slug(sl)
    t, u = await find_unit(s, tower, number)
    if not u or not u.get("layout_id"):
        raise _not_found(await nearest(t["id"], number))
    lay = await db.layouts.find_one({"id": u["layout_id"]}, {"_id": 0})
    lr = await db.layout_revs.find_one({"layout_id": lay["id"], "rev": u.get("layout_rev") or lay.get("current_rev")}, {"_id": 0})
    prices = (await settings())["public_prices"]
    lk, rooms = await looks_for(lay, lr, await db.sites.find_one({"id": s["id"]}, {"_id": 0}), u, prices)
    rr = [{"name": r["name"], "size": f"{fmt_ft(r['size']['L'])} × {fmt_ft(r['size']['W'])}" if (r.get("size") or {}).get("L") and (r.get("size") or {}).get("W") else None} for r in rooms]
    og = next((x["looks"][0]["image"] for x in lk if x["looks"] and x["looks"][0]["image"]), None)
    from lookfilm import flat_type_label
    return {"society": {"slug": sl, "name": s["name"], "city": s.get("city")}, "tower": t["name"], "tower_code": t["code"], "number": u["number"], "flat_type": flat_type_label(lay), "bhk": lay.get("bhk"),
            "carpet_sqft": lay.get("carpet_sqft"), "facing": lay.get("facing"), "rooms": rr, "levels": lk, "public_prices": prices, "og_image": og}


@router.get("/public/looks/{pid}/film", summary="Public look film (only looks of societies shown on the website; private images replaced by the look's editorial board imagery)")
async def public_film(pid: str):
    from lookfilm import manifest
    p = await db.packages.find_one({"id": pid, "active_rev": {"$ne": None}}, {"_id": 0, "layout_id": 1, "style_id": 1})
    lay = p and await db.layouts.find_one({"id": p["layout_id"]}, {"_id": 0, "site_id": 1})
    if not lay or not await db.sites.find_one({"id": lay.get("site_id"), "show_on_website": True}, {"_id": 1}):
        raise AppError(404, "Film not found")
    from lookfilm import words
    m = await manifest(pid)
    ok, spare = await eligible_ids(), await board_imgs(p["style_id"], captions=True)
    used = {s["image"]["asset_id"] for s in m["slides"] if s.get("image")}
    live_ids = {x for d in await db.indesign_styles.find({"status": "Live", "id": p["style_id"]}, {"_id": 0, "rooms": 1}).to_list(1) for v in (d.get("rooms") or {}).values() for x in v}
    for sl in m["slides"]:
        im = sl.get("image")
        if im and im.get("picture_id") in live_ids:  # ID3.13: stored design picture → gated public picture route (asset stays Private)
            sl["live"] = {"src": f"/api/public/designs/picture/{im['picture_id']}/large", "w": im["w"], "h": im["h"], "picture_id": im["picture_id"], "credit": sl.get("credit")}
            sl["image"] = None
            continue
        if im and im["asset_id"] not in ok:
            sl["image"] = None
            want = words(sl.get("title")) if sl["kind"] == "room" else None
            pick = next((a for a, cap in spare if a not in used and (want is None or want & words(cap))), None)
            if pick:
                used.add(pick)
                a = await db.assets.find_one({"id": pick}, {"_id": 0, "variants.large": 1})
                sl["image"] = {"asset_id": pick, "w": a["variants"]["large"]["w"], "h": a["variants"]["large"]["h"]}
    return {key: m[key] for key in ("package_id", "style", "level", "flat_type", "palette", "slides", "crossfade", "total_s")}


@router.get("/public/img/{asset_id}/{variant}", summary="Public image — only Public-eligible images (AI images for VV, supplied images marked Public); otherwise 404")
async def public_img(asset_id: str, variant: str):
    from media import _serve
    if variant not in VARIANTS or asset_id not in await eligible_ids():
        raise AppError(404, "Image not found")
    data, mime = await _serve(asset_id, variant)
    return Response(content=data, media_type=mime, headers={"Cache-Control": "public, max-age=86400"})


# ---------- enquiry ----------
class PublicEnquiryIn(BaseModel):
    referral_code: str = Field(default="", max_length=20)
    name: str = Field(default="", max_length=80)
    phone: str = Field(default="", max_length=20)
    society: str = Field(default="", max_length=80)
    flat: str = Field(default="", max_length=20)
    visit_type: str = Field(default="showroom", max_length=20)
    message: str = Field(default="", max_length=600)
    website: str = Field(default="", max_length=200, description="Honeypot — leave empty")


THANKS = "Thank you — we'll call you within 1 working day"


@router.post("/public/enquiry", summary="Public website enquiry → staff enquiry inbox (source 'website'); 10/min per IP; honeypot silently dropped; nothing is sent")
async def public_enquiry(b: PublicEnquiryIn, req: Request):
    limit(req, "enquiry")
    if b.website.strip():
        return {"ok": True, "message": THANKS}
    if not 2 <= len(b.name.strip()) <= 80:
        raise AppError(400, "Enter your name", fields=["name"])
    d = re.sub(r"\D", "", b.phone)
    d = d[2:] if len(d) == 12 and d.startswith("91") else d[1:] if len(d) == 11 and d.startswith("0") else d
    if not re.fullmatch(r"[6-9]\d{9}", d):
        raise AppError(400, "Enter a 10-digit mobile number", fields=["phone"])
    if b.visit_type not in ("showroom", "site", "video"):
        raise AppError(400, "Choose showroom, site or video visit", fields=["visit_type"])
    doc = {"id": uuid.uuid4().hex, "name": b.name.strip(), "phone": d, "city": "", "note": b.message.strip(), "society": b.society.strip() or None, "flat": b.flat.strip().upper() or None,
           "visit_type": b.visit_type, "estimate_id": None, "estimate_ref": None, "status": "New", "source": "website", "channel": "Public website", "created_at": now_iso(), "created_by": None}
    await db.enquiries.insert_one(dict(doc))
    import leads
    await leads.attach(doc["id"])
    import proof
    await proof.link_referral(doc["id"], b.referral_code)
    await db.outbox.insert_one({"id": uuid.uuid4().hex, "channel": "internal", "to": "studio", "subject": f"New website enquiry — {doc['name']}",
                                "body": f"{doc['society'] or ''} {doc['flat'] or ''} · {b.visit_type} visit", "status": "Not sent (outbox only)", "created_at": now_iso()})
    return {"ok": True, "message": THANKS, "id": doc["id"]}


# ---------- page views (no cookies) ----------
class PageViewIn(BaseModel):
    path: str = Field(max_length=200)


@router.post("/public/pageview", summary="Privacy-friendly page view: daily count per path; no cookies, no IP stored")
async def pageview(b: PageViewIn):
    p = re.sub(r"[?#].*$", "", b.path)[:120] or "/"
    if p.startswith(("/studio", "/api", "/signin", "/present")):
        return {"ok": False}
    day = datetime.now(timezone.utc).date().isoformat()
    await db.page_views.update_one({"day": day, "path": p}, {"$inc": {"n": 1}}, upsert=True)
    return {"ok": True}


@router.get("/site/pageviews", summary="Owner: daily public page views (last N days) + top pages")
async def pageviews(days: int = Query(14, ge=1, le=90), user=Depends(owner)):
    since = (datetime.now(timezone.utc).date() - timedelta(days=days - 1)).isoformat()
    by_day, top = defaultdict(int), defaultdict(int)
    async for r in db.page_views.find({"day": {"$gte": since}}, {"_id": 0}):
        by_day[r["day"]] += r["n"]
        top[r["path"]] += r["n"]
    return {"days": [{"day": d, "views": by_day[d]} for d in sorted(by_day, reverse=True)], "top": sorted(({"path": k, "views": v} for k, v in top.items()), key=lambda x: -x["views"])[:12]}


# ---------- owner content + settings ----------
class Bi(BaseModel):
    en: str = Field(default="", max_length=4000)
    hi: str = Field(default="", max_length=4000)


class Step(BaseModel):
    title: Bi
    body: Bi


class Branch(BaseModel):
    name: str = Field(max_length=80)
    address: str = Field(default="", max_length=200)
    hours: str = Field(default="", max_length=120)
    map_url: str = Field(default="", max_length=400)


class Testimonial(BaseModel):
    quote: Bi
    name: str = Field(max_length=80)
    place: str = Field(default="", max_length=80)


class ContentIn(BaseModel):
    headline: Bi
    subheadline: Bi
    process: List[Step] = Field(max_length=8)
    branches: List[Branch] = Field(max_length=8)
    testimonials: List[Testimonial] = Field(max_length=12)
    privacy: Bi
    terms: Bi


@router.get("/site/content", summary="Owner: public content blocks (en / hi)")
async def get_content(user=Depends(owner)):
    return {**(await content()), "settings": await settings()}


@router.put("/site/content", summary="Owner: save public content blocks (public site updates without code)")
async def put_content(b: ContentIn, user=Depends(owner)):
    if not b.headline.en.strip():
        raise AppError(400, "The English headline cannot be empty", fields=["headline"])
    for br in b.branches:
        if br.map_url and not re.match(r"^https://", br.map_url):
            raise AppError(400, "Map links must start with https://", fields=["branches"])
    await db.site_content.update_one({"id": "content"}, {"$set": {"id": "content", **b.model_dump(), "updated_by": user["name"], "updated_at": now_iso()}}, upsert=True)
    return await content()


class SettingsIn(BaseModel):
    public_prices: Optional[bool] = None
    experience_mode: Optional[str] = Field(None, description="EXP1 Experience Centre: off | marine | all (default off)")
    experience_media_base: Optional[str] = Field(None, max_length=300, description="EXP2: HTTPS media library root (no query, fragment or credentials); files are <base>/marine/<file>")
    experience_tour_url: Optional[str] = Field(None, max_length=500, description="TOUR1: optional hosted tour link (https, no credentials); while the media base is empty /experience/marine embeds it")


@router.patch("/site/settings", summary="Owner: public prices on / off (default off); Experience Centre mode, media base and hosted tour link")
async def put_settings(b: SettingsIn, user=Depends(owner)):
    upd = b.model_dump(exclude_none=True)
    if "experience_mode" in upd and upd["experience_mode"] not in EXP_MODES:
        raise AppError(400, "Choose Off, Marine or All", fields=["experience_mode"])
    if "experience_media_base" in upd:
        mb = upd["experience_media_base"].strip().rstrip("/")
        if mb and not re.fullmatch(r"https://[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+(:\d{1,5})?(/[A-Za-z0-9._~%-]+)*", mb):
            raise AppError(400, "Enter an https:// library address without query, # or login details", fields=["experience_media_base"])
        if mb.lower().endswith("/marine"):
            raise AppError(400, "Enter the library root only; /marine is added automatically", fields=["experience_media_base"])
        upd["experience_media_base"] = mb
    if "experience_tour_url" in upd:
        tu = upd["experience_tour_url"].strip()
        p = urlparse(tu)
        if tu and (p.scheme != "https" or not p.hostname or p.username or p.password or "@" in p.netloc or any(c.isspace() for c in tu)):
            raise AppError(400, "Use a full https link", fields=["experience_tour_url"])
        upd["experience_tour_url"] = tu
    await db.site_content.update_one({"id": "settings"}, {"$set": {"id": "settings", **upd, "updated_by": user["name"], "updated_at": now_iso()}}, upsert=True)
    return await settings()


class ShowIn(BaseModel):
    show_on_website: bool


@router.patch("/site/projects/{sid}", summary="Owner: 'Show on website' toggle for a project (default off)")
async def show_project(sid: str, b: ShowIn, user=Depends(owner)):
    r = await db.sites.update_one({"id": sid, "kind": "development"}, {"$set": {"show_on_website": b.show_on_website, "website_by": user["name"], "website_at": now_iso()}})
    if not r.matched_count:
        raise AppError(404, "Project not found")
    return {"id": sid, "show_on_website": b.show_on_website}


@router.get("/site/projects", summary="Owner: projects with their 'Show on website' state")
async def list_projects(user=Depends(owner)):
    return {"projects": [{"id": s["id"], "name": s["name"], "city": s.get("city"), "show_on_website": bool(s.get("show_on_website"))}
                         async for s in db.sites.find({"kind": "development", "archived": {"$ne": True}, "name": {"$not": re.compile("^tscheck")}}, {"_id": 0}).sort("name", 1)]}


# ---------- SEO + health ----------
def origin(req: Request):
    host = req.headers.get("x-forwarded-host") or req.headers.get("host")
    return f"{req.headers.get('x-forwarded-proto', 'https')}://{host}"


@router.get("/public/sitemap.xml", summary="Public sitemap (home, static pages, society + flat pages of shown societies)")
async def sitemap(req: Request):
    o, urls = origin(req), list(STATIC)
    for s in await shown_sites():
        sl = slug(s["name"])
        urls.append(f"/homes/{sl}")
        async for u in db.units.find({"site_id": s["id"], "layout_id": {"$ne": None}, "tower_id": {"$ne": None}, "number": {"$ne": None}}, {"_id": 0, "number": 1, "tower_id": 1}):
            t = await db.towers.find_one({"id": u["tower_id"]}, {"_id": 0, "code": 1})
            if not t:  # REL3: a flat whose tower is gone is skipped, never a 500
                continue
            urls.append(f"/homes/{sl}/{t['code'].lower()}/{u['number'].lower()}")
    ok = await eligible_ids()
    async for b in db.boards.find({"type": "editorial", "status": {"$ne": "archived"}}, {"_id": 0, "name": 1, "images": 1}):
        if any(i.get("slot") == "hero" and i.get("asset_id") in ok for i in b.get("images", [])):
            urls.append(f"/inspiration/{slug(b['name'])}")
    xml = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + \
          "".join(f"  <url><loc>{escape(o + u)}</loc></url>\n" for u in urls) + "</urlset>\n"
    return Response(content=xml, media_type="application/xml")


@router.get("/public/robots.txt", summary="robots.txt: public site crawlable, staff paths disallowed")
async def robots(req: Request):
    dis = ["/studio", "/signin", "/present", "/tv", "/share", "/s/", "/q/", "/estimate", "/library", "/families", "/api/"]
    txt = "User-agent: *\nAllow: /\n" + "".join(f"Disallow: {d}\n" for d in dis) + f"Allow: /api/public/img/\nSitemap: {origin(req)}/sitemap.xml\n"
    return Response(content=txt, media_type="text/plain")


TITLES = {"/": "Interior design for your flat", "/homes": "Find my flat", "/portfolio": "Portfolio", "/process": "Our process", "/visit": "Visit us",
          "/inspiration": "Inspiration", "/films": "Films", "/privacy": "Privacy", "/terms": "Terms", "/price-calculator": "Price calculator"}


async def seo_for(path, req):
    from brand import brand
    b = await brand()
    name = b.get("studio_name") or "VV Interio"
    title, desc, image = TITLES.get(path.rstrip("/") or "/", "Page not found"), lang_of(DEFAULT["subheadline"], "en"), None
    c = await content()
    m = re.match(r"^/inspiration/([a-z0-9-]+)/?$", path)
    if m:
        try:
            ib = await inspiration_board(m.group(1))
            return {"title": ib["seo"]["title"], "description": ib["seo"]["description"], "image": ib["seo"]["image"]}
        except AppError:
            pass
    if path == "/":
        desc = lang_of(c["subheadline"], "en")
    m = re.match(r"^/homes/([a-z0-9-]+)(?:/([a-z0-9]+)/([a-z0-9]+))?/?$", path)
    try:
        if m and m.group(2):
            f = await flat_page(m.group(1), m.group(2), m.group(3))
            title = f"{f['flat_type']} · {f['tower']} {f['number']} · {f['society']['name']}"
            desc = f"{f['bhk']} · {f['carpet_sqft']} sq ft carpet · Minimal, Modern and Luxe looks designed for this flat."
            image = (f.get("og_image") or {}).get("large")
        elif m:
            s = await society_page(m.group(1))
            title, desc = f"{s['name']} · flat types and looks", f"Interior looks for every flat type at {s['name']}, {s.get('city') or ''}."
    except AppError:
        title = "Page not found"
    if not image:
        h = (await site(req))["hero"]
        image = h[0]["large"] if h else None
    return {"title": f"{title} · {name}", "description": desc, "image": image}


@router.get("/public/seo", summary="SEO title, description and Open Graph image (Public-eligible) for a public path")
async def seo(req: Request, path: str = Query("/", max_length=200)):
    return await seo_for(path, req)


@router.get("/public/og", summary="HTML with Open Graph tags for link-preview crawlers (served for bot user agents)")
async def og(req: Request, path: str = Query("/", max_length=200)):
    s = await seo_for(path, req)
    o = origin(req)
    e = lambda v: escape(v or "", {'"': "&quot;"})  # noqa: E731
    html = (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{e(s["title"])}</title><meta name="description" content="{e(s["description"])}">'
            f'<meta property="og:type" content="website"><meta property="og:title" content="{e(s["title"])}"><meta property="og:description" content="{e(s["description"])}">'
            f'<meta property="og:url" content="{e(o + path)}">' + (f'<meta property="og:image" content="{e(o + s["image"])}"><meta name="twitter:card" content="summary_large_image">' if s["image"] else "")
            + f'<link rel="canonical" href="{e(o + path)}"></head><body><a href="{e(path)}">{e(s["title"])}</a></body></html>')
    return Response(content=html, media_type="text/html")


@router.get("/public/health", summary="Public health: API + database")
async def health():
    t0 = time.perf_counter()
    await db.command("ping")
    return {"ok": True, "api": "up", "database": "up", "db_ms": round((time.perf_counter() - t0) * 1000, 1), "time": now_iso()}


@router.get("/public/inspiration/{key}", summary="Public inspiration board page (/inspiration/<slug>): collage, palette, materials, rooms — Public-eligible images only")
async def inspiration_board(key: str):
    ok = await eligible_ids()
    async for b in db.boards.find({"type": "editorial", "status": {"$ne": "archived"}}, {"_id": 0}):
        if key not in (slug(b["name"]), b["code"].lower()):
            continue
        ims = [{**img(i["asset_id"]), "caption": i.get("caption") or b["name"], "kind": i.get("kind"), "slot": i.get("slot"), "label": i.get("label") or None}
               for i in b.get("images", []) if i.get("asset_id") in ok and i.get("status", "ready") == "ready"]
        if not any(i["slot"] == "hero" for i in ims):
            break
        return {"code": b["code"], "slug": slug(b["name"]), "name": b["name"], "subtitle": b.get("subtitle"), "level": dict(LEVELS).get(b.get("level"), b.get("level")),
                "level_key": b.get("level"), "story": b.get("story"), "mood_words": b.get("mood_words") or [], "palette": [{"name": r.get("name"), "hex": r.get("hex"), "role": r.get("role")} for r in b.get("roles") or []],
                "materials": b.get("materials") or [], "furniture": b.get("furniture") or [], "rooms": [b.get("hero_room")] + list(b.get("secondary_rooms") or []), "images": ims,
                "seo": {"title": f"{b['name']} interiors — {b.get('subtitle') or ''} | VV Interio".replace(" —  |", " |"), "description": (b.get("story") or "")[:155], "image": ims[0]["large"] if ims else None}}
    raise AppError(404, "This inspiration board is not on the website")


@router.get("/public/looks/{package_id}/gallery", summary="Public look gallery, room by room (only for looks of societies shown on the website; Public-eligible images only)")
async def look_gallery(package_id: str):
    p = await db.packages.find_one({"id": package_id, "active_rev": {"$ne": None}}, {"_id": 0})
    lay = p and await db.layouts.find_one({"id": p["layout_id"]}, {"_id": 0, "site_id": 1})
    if not lay or lay.get("site_id") not in {s["id"] for s in await shown_sites()}:
        raise AppError(404, "This look is not on the website")
    rev = await db.package_revs.find_one({"package_id": package_id, "rev": p["active_rev"]}, {"_id": 0, "rooms": 1})
    g = await design_gallery(p, rev or {})
    if g:
        return {"package_id": package_id, "name": g["name"], "design_label": g["label"], "design_slug": g["slug"], "level": p.get("theme"), "rooms": g["rooms"], "board": [], "label": None}
    ok = await eligible_ids()
    rooms = []
    for r in (rev or {}).get("rooms", []):
        ims = [{**img(a["asset_id"]), "caption": r.get("name")} for a in r.get("angles") or [] if a.get("asset_id") in ok]
        if not ims:  # room render not public: show the room's included products that are Public-eligible
            keys = [(x.get("included") or {}).get("item_key") for x in r.get("slots") or []]
            async for it in db.items.find({"key": {"$in": [k for k in keys if k]}}, {"_id": 0, "key": 1, "title": 1, "hero_asset": 1}):
                if it.get("hero_asset") in ok and len(ims) < 4:
                    ims.append({**img(it["hero_asset"]), "caption": f"{r.get('name')} · {it['title']}"})
        if ims:
            rooms.append({"room": r.get("name"), "note": r.get("rationale"), "images": ims})
    st = await db.indesign_styles.find_one({"theme": p.get("theme"), "order": p.get("style_no")}, {"_id": 0, "id": 1, "name": 1})
    bids = await board_imgs(st["id"]) if st else []
    caps = {}
    async for b in db.boards.find({"type": "editorial", "images.asset_id": {"$in": bids}}, {"_id": 0, "images": 1}):
        caps |= {i["asset_id"]: i.get("caption") for i in b["images"]}
    board = [{**img(i), "caption": caps.get(i) or "Look board"} for i in bids]
    if not rooms:  # no public room renders: walk the look's board room by room
        for im in board:
            rooms.append({"room": im["caption"], "note": None, "images": [im]})
    return {"package_id": package_id, "name": (st or {}).get("name") or p.get("name"), "level": p.get("theme"), "rooms": rooms, "board": board, "label": "AI visualisation"}
