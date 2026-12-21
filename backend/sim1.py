"""SIM1 — Simple Add: Society → Tower → Flat. Plain screens over the existing sites / towers / floors / units / layouts collections;
identical rooms + sizes in a society share one hidden flat type (looks, fitted options, pictures reused)."""
import hashlib
import re
from typing import List, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from core import AppError, db, now_iso
from sites import uid
from routes_studio import roles_only
from societies import create_flat_type_doc

router = APIRouter(prefix="/api/sim", tags=["SIM1 simple add"])
editor = roles_only(["Owner", "Designer"], "Only the owner or a designer can add societies and flats")
TABS = {"living": ("living", "Living"), "dining": ("dining", "Dining"), "living_dining": ("living", "Living and Dining"), "kitchen": ("kitchen", "Kitchen"),
        "master": ("master_bedroom", "Master bedroom"), "bedroom": ("bedroom", "Bedroom"), "kids": ("kids_bedroom", "Kids room"), "study": ("study", "Study"),
        "pooja": ("puja", "Pooja"), "foyer": ("foyer", "Foyer"), "balcony": ("balcony", "Balcony"), "utility": ("utility", "Utility"), "bath": ("common_washroom", "Bath"),
        "store": ("utility", "Store"), "other": ("utility", "Other")}
PREFIX = {"living": "LIV", "dining": "DIN", "kitchen": "KIT", "master_bedroom": "MBR", "bedroom": "BED", "kids_bedroom": "KBR", "study": "STU", "puja": "PUJ", "foyer": "FOY",
          "balcony": "BAL", "utility": "UTL", "common_washroom": "CBA"}
LIVE = {"archived": {"$ne": True}, "deleted_at": None}


def floor_of(code):
    c = code.strip().upper()
    if re.match(r"^(G|UG|LG)", c):
        return 0
    d = re.sub(r"\D", "", c)
    return int(d[:-2]) if len(d) >= 3 else 0


def expand(text):
    """'T1–T6' → T1..T6 · '103, 203' · '503–1503 step 100' → codes."""
    out = []
    for part in [p.strip() for p in re.split(r"[,;\n]+", text or "") if p.strip()]:
        m = re.match(r"^([A-Za-z]*)(\d+)\s*(?:-|–|—|to)\s*([A-Za-z]*)(\d+)(?:\s*step\s*(\d+))?$", part, re.I)
        if m and (not m.group(3) or m.group(3).upper() == m.group(1).upper()):
            pre, a, b, step = m.group(1), int(m.group(2)), int(m.group(4)), int(m.group(5) or 1)
            if b < a or (b - a) // step > 200:
                raise AppError(400, f"Range {part} is too long or backwards", fields=["codes"])
            out += [f"{pre}{n}" for n in range(a, b + 1, step)]
        else:
            out.append(part)
    return list(dict.fromkeys(x.strip().upper() for x in out if x.strip()))


class RoomIn(BaseModel):
    tab: str
    name: str = Field(max_length=60)
    L: float = Field(ge=2, le=60)
    W: float = Field(ge=2, le=60)


def room_docs(rooms):
    out = []
    for r in rooms:
        if r.tab not in TABS:
            raise AppError(400, "Choose a room from the tabs", fields=["rooms"])
        at, default = TABS[r.tab]
        out.append({"area_type": at, "name": r.name.strip() or default, "L": round(r.L, 3), "W": round(r.W, 3), "prefix": PREFIX.get(at, "RM"), "tab": r.tab})
    return out


def sig_of(rooms):
    return hashlib.sha1("|".join(sorted(f"{r['area_type']}:{r['name'].lower()}:{r['L']:.3f}x{r['W']:.3f}" for r in rooms)).encode()).hexdigest()[:16]


async def details_for(site, rooms, by):
    """REQ-965: identical rooms + sizes in this society → the same hidden flat type; else a new one (HOT1 looks + FIT1 options prepared in the background)."""
    sig = sig_of(rooms)
    lay = await db.layouts.find_one({"site_id": site["id"], "sim_sig": sig, "variant_of": None, **LIVE}, {"_id": 0, "id": 1})
    if lay:
        return lay["id"]
    n = await db.layouts.count_documents({"site_id": site["id"], "sim_sig": {"$exists": True}}) + 1
    bhk = f"{sum(1 for r in rooms if 'bedroom' in r['area_type'])} BHK"
    carpet = max(100, round(sum(r["L"] * r["W"] for r in rooms) * 1.1))
    code = f"S{n:02d}"
    while await db.layouts.find_one({"site_id": site["id"], "code": code}, {"_id": 1}):
        n += 1
        code = f"S{n:02d}"
    lid, _ = await create_flat_type_doc(site, code, f"{site['name']} · {bhk} · {code}", bhk, carpet, round(carpet * 1.3), rooms, by)
    await db.layouts.update_one({"id": lid}, {"$set": {"sim_sig": sig, "sim_rooms": [{k: r[k] for k in ("tab", "name", "L", "W")} for r in rooms]}})
    return lid  # create_flat_type_doc prepares the designs, then the fitted options + ranking


async def rooms_of(layout_id):
    lay = await db.layouts.find_one({"id": layout_id}, {"_id": 0, "current_rev": 1, "sim_rooms": 1})
    if not lay:
        return []
    if lay.get("sim_rooms"):
        return lay["sim_rooms"]
    rev = await db.layout_revs.find_one({"layout_id": layout_id, "rev": lay.get("current_rev")}, {"_id": 0, "rooms": 1}) or {}
    back = {v[0]: k for k, v in TABS.items() if k not in ("living_dining", "store", "other")}
    return [{"tab": "living_dining" if "dining" in (r.get("name") or "").lower() and r.get("area_type") == "living" else back.get(r.get("area_type"), "other"),
             "name": r.get("display_name") or r["name"], "L": r["size"]["L"], "W": r["size"]["W"]} for r in rev.get("rooms", [])]


def summary(rooms):
    beds = sum(1 for r in rooms if r["tab"] in ("master", "bedroom", "kids"))
    return f"{beds} bedroom{'s' if beds != 1 else ''} · {len(rooms)} room{'s' if len(rooms) != 1 else ''}" if rooms else "No rooms yet"


async def media(kind, tid):
    """Videos, walkthroughs and plans placed on one society / tower / flat."""
    films = [x async for x in db.film_links.find({"kind": kind, "target_id": tid}, {"_id": 0})]
    fm = {f["id"]: f async for f in db.films.find({"id": {"$in": [x["film_id"] for x in films]}, "archived": False}, {"_id": 0, "id": 1, "title": 1, "thumbnail": 1})}
    tours = [x async for x in db.tour_links.find({"kind": kind, "target_id": tid}, {"_id": 0})]
    tm = {t["id"]: t async for t in db.tours.find({"id": {"$in": [x["tour_id"] for x in tours]}, "archived": False}, {"_id": 0, "id": 1, "title": 1, "url": 1})}
    scope = {"project": {"scope": "project", "site_id": tid}, "tower": {"scope": "tower", "tower_id": tid}, "flat": {"scope": "unit", "unit_id": tid}}[kind]
    plans = [p async for p in db.plan_files.find({**scope, "deleted_at": None}, {"_id": 0, "id": 1, "kind": 1, "name": 1, "asset_id": 1})]
    return ([{"key": f"film:{x['id']}", "type": "Video", "title": fm[x["film_id"]]["title"], "link_id": x["id"], "media": "film"} for x in films if x["film_id"] in fm]
            + [{"key": f"tour:{x['id']}", "type": "Walkthrough", "title": tm[x["tour_id"]]["title"] or tm[x["tour_id"]]["url"], "link_id": x["id"], "media": "tour"} for x in tours if x["tour_id"] in tm]
            + [{"key": f"plan:{p['id']}", "type": "2D plan" if p["kind"] == "2d" else "3D view", "title": p["name"], "plan_id": p["id"], "asset_id": p["asset_id"], "media": "plan"} for p in plans])


async def society(sid):
    s = await db.sites.find_one({"id": sid, **LIVE}, {"_id": 0})
    if not s:
        raise AppError(404, "Society not found")
    return s


async def tower(tid):
    t = await db.towers.find_one({"id": tid, **LIVE}, {"_id": 0})
    if not t:
        raise AppError(404, "Tower not found")
    return t


# ---------- societies ----------
class SocietyIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    city: str = Field("", max_length=80)


@router.get("/societies", summary="Societies (cards) with towers and flats counts")
async def societies(q: str = "", user=Depends(editor)):
    out = []
    async for s in db.sites.find({**LIVE, "name": {"$regex": re.escape(q), "$options": "i"}}, {"_id": 0, "id": 1, "name": 1, "city": 1, "address": 1, "cover_asset": 1, "builtin": 1}).sort("name", 1):
        out.append({**s, "towers": await db.towers.count_documents({"site_id": s["id"], "hidden": {"$ne": True}, **LIVE}), "flats": await db.units.count_documents({"site_id": s["id"], **LIVE})})
    return {"societies": out}


@router.post("/societies", summary="+ Add society: name, area / city")
async def add_society(b: SocietyIn, user=Depends(editor)):
    if await db.sites.find_one({"name": {"$regex": f"^{re.escape(b.name.strip())}$", "$options": "i"}, **LIVE}, {"_id": 1}):
        raise AppError(409, "A society with this name already exists", fields=["name"])
    s = {"id": uid(), "kind": "development", "name": b.name.strip(), "aliases": [], "city": b.city.strip(), "status": "Active", "created_at": now_iso(), "created_by": user["name"], "sim": True}
    await db.sites.insert_one(dict(s))
    return s


@router.patch("/societies/{sid}", summary="Rename a society / change its area")
async def edit_society(sid: str, b: SocietyIn, user=Depends(editor)):
    if (await society(sid)).get("builtin"):
        raise AppError(403, "Beautiful personal homes is built in — it can't be renamed")
    await db.sites.update_one({"id": sid}, {"$set": {"name": b.name.strip(), "city": b.city.strip()}})
    return await society(sid)


@router.get("/societies/{sid}", summary="A society: its towers and the uploads for all its towers")
async def society_page(sid: str, user=Depends(editor)):
    s = await society(sid)
    towers = []
    async for t in db.towers.find({"site_id": sid, **LIVE}, {"_id": 0, "id": 1, "code": 1, "name": 1, "hidden": 1}).sort("code", 1):
        towers.append({**t, "flats": await db.units.count_documents({"tower_id": t["id"], **LIVE})})
    return {"society": s, "towers": towers, "uploads": await media("project", sid)}


class TowersIn(BaseModel):
    names: str = Field(min_length=1, max_length=200)


@router.post("/societies/{sid}/towers", summary="+ Add tower: one name or a range ('T1–T6' → 6 towers)")
async def add_towers(sid: str, b: TowersIn, user=Depends(editor)):
    if (await society(sid)).get("builtin"):
        raise AppError(400, "Beautiful personal homes has no towers — add the home directly")
    names = expand(b.names)
    have = {t["code"].upper() async for t in db.towers.find({"site_id": sid, **LIVE}, {"_id": 0, "code": 1})}
    new = [n for n in names if n not in have]
    docs = [{"id": uid(), "site_id": sid, "code": n, "name": f"Tower {n}", "created_at": now_iso(), "created_by": user["name"], "sim": True} for n in new]
    if docs:
        await db.towers.insert_many([dict(d) for d in docs])
    return {"added": [d["code"] for d in docs], "skipped": [n for n in names if n in have]}


@router.patch("/towers/{tid}", summary="Rename a tower")
async def edit_tower(tid: str, b: TowersIn, user=Depends(editor)):
    t = await tower(tid)
    if t.get("hidden"):
        raise AppError(403, "This is the built-in list of homes — it can't be renamed")
    code = b.names.strip().upper()
    if not code:
        raise AppError(400, "Enter the tower name", fields=["names"])
    if code != t["code"].upper() and await db.towers.find_one({"site_id": t["site_id"], "code": {"$regex": f"^{re.escape(code)}$", "$options": "i"}, **LIVE}, {"_id": 1}):
        raise AppError(409, f"Tower {code} is already in this society", fields=["names"])
    await db.towers.update_one({"id": tid}, {"$set": {"code": code, "name": f"Tower {code}"}})
    return await tower(tid)


@router.get("/towers/{tid}", summary="A tower: its flats (code, rooms summary, uploads) and the uploads for all its flats")
async def tower_page(tid: str, user=Depends(editor)):
    t = await tower(tid)
    s = await society(t["site_id"])
    flats = []
    async for u in db.units.find({"tower_id": tid, **LIVE}, {"_id": 0, "id": 1, "number": 1, "label": 1, "floor": 1, "layout_id": 1, "plan_name": 1}):
        rooms = await rooms_of(u["layout_id"]) if u.get("layout_id") else []
        own = await db.film_links.count_documents({"kind": "flat", "target_id": u["id"]}) + await db.tour_links.count_documents({"kind": "flat", "target_id": u["id"]}) \
            + await db.plan_files.count_documents({"scope": "unit", "unit_id": u["id"], "deleted_at": None})
        flats.append({"id": u["id"], "code": code_of(u, t), "floor": u.get("floor"), "rooms": summary(rooms), "uploads": own, "plan_name": u.get("plan_name")})
    flats.sort(key=lambda f: (f["floor"] if f["floor"] is not None else floor_of(f["code"]), int(re.sub(r"\D", "", f["code"]) or 0), f["code"]))
    return {"tower": t, "society": {"id": s["id"], "name": s["name"]}, "flats": flats, "uploads": await media("tower", tid)}


def code_of(u, t):
    n = (u.get("label") or "").split("-", 1)[-1] if u.get("label") else (u.get("number") or "").lstrip("0")
    return n or u.get("number") or "?"


# ---------- flats ----------
class FlatIn(BaseModel):
    code: str = Field(min_length=1, max_length=40)
    floor: Optional[int] = Field(None, ge=-3, le=200)
    rooms: List[RoomIn] = Field(min_length=1)
    scope: Optional[str] = None  # "only" | "all" when the details are shared
    plan_id: Optional[str] = Field(None, description="CUS1: rooms came from this saved flat plan (shown as '303 · 3 BHK Type 1')")
    save_plan: Optional[str] = Field(None, max_length=60, description="CUS1: also save these rooms as a new flat plan with this name")


async def floor_doc(t, floor, by):
    label = "G" if floor == 0 else str(floor)
    fl = await db.floors.find_one({"tower_id": t["id"], "label": label}, {"_id": 0, "id": 1})
    if not fl:
        fl = {"id": uid(), "site_id": t["site_id"], "tower_id": t["id"], "label": label, "seq": floor, "kind": "residential", "created_by": by, "sim": True}
        await db.floors.insert_one(dict(fl))
    return fl["id"]


async def new_unit(t, code, floor, lid, by):
    return {"id": uid(), "site_id": t["site_id"], "tower_id": t["id"], "floor_id": await floor_doc(t, floor, by), "floor": floor, "number": code.zfill(4), "label": f"{t['code']}-{code}",
            "stack": code[-2:], "layout_id": lid, "layout_rev": 1, "status": "Available", "mirrored": False, "altered": False, "verified": True, "test_only": False,
            "created_by": by, "created_at": now_iso(), "sim": True}


async def taken(t, codes):
    if t.get("hidden"):  # CUS1: house names are unique ignoring case
        rx = "|".join(re.escape(f"{t['code']}-{c}") for c in codes)
        return {x["label"].split("-", 1)[-1] async for x in db.units.find({"tower_id": t["id"], "label": {"$regex": f"^({rx})$", "$options": "i"}, **LIVE}, {"_id": 0, "label": 1})}
    return {x["label"].split("-", 1)[-1] async for x in db.units.find({"site_id": t["site_id"], "label": {"$in": [f"{t['code']}-{c}" for c in codes]}, **LIVE}, {"_id": 0, "label": 1})}


@router.post("/towers/{tid}/flats", summary="+ Add flat: code (floor from the code), rooms with sizes; ready to present after Save")
async def add_flat(tid: str, b: FlatIn, user=Depends(editor)):
    return await make_flat(await tower(tid), b, user)


async def make_flat(t, b, user):
    code = " ".join(b.code.split()) if t.get("hidden") else b.code.strip().upper()  # CUS1: a house name keeps its own spelling
    if await taken(t, [code]):
        raise AppError(409, f"{code} is already here" if t.get("hidden") else f"Flat {code} is already in Tower {t['code']}", fields=["code"])
    rooms = room_docs(b.rooms)
    lid = await details_for(await society(t["site_id"]), rooms, user["name"])
    u = await new_unit(t, code, 0 if t.get("hidden") and b.floor is None else floor_of(code) if b.floor is None else b.floor, lid, user["name"])
    import cus1
    plan = await cus1.plan_for_flat(b, rooms, user)
    if plan:
        u.update(plan_id=plan["id"], plan_name=plan["name"])
    await db.units.insert_one(dict(u))
    return {"id": u["id"], "code": code, "label": code if t.get("hidden") else u["label"], "plan": plan, "message": f"{'Home' if t.get('hidden') else 'Flat'} {code} saved — getting ready to present"}


@router.get("/flats/{fid}", summary="A flat: code, floor, rooms, uploads inherited from the tower / society (with hide switches) and its own")
async def flat_page(fid: str, user=Depends(editor)):
    u = await db.units.find_one({"id": fid, **LIVE}, {"_id": 0})
    if not u:
        raise AppError(404, "Flat not found")
    t, s = await tower(u["tower_id"]), await society(u["site_id"])
    hidden = set(u.get("sim_hidden") or [])
    inh = [{**m, "from": f"Tower {t['code']}", "hidden": m["key"] in hidden} for m in await media("tower", t["id"])]
    inh += [{**m, "from": s["name"], "hidden": m["key"] in hidden} for m in await media("project", s["id"])]
    shared = await db.units.count_documents({"site_id": u["site_id"], "layout_id": u["layout_id"], **LIVE}) if u.get("layout_id") else 1
    ready = bool(u.get("layout_id") and await db.fit_layouts.find_one({"layout_id": u["layout_id"]}, {"_id": 1}))
    return {"id": fid, "code": code_of(u, t), "floor": u.get("floor") if u.get("floor") is not None else floor_of(code_of(u, t)), "tower": {"id": t["id"], "code": t["code"]},
            "society": {"id": s["id"], "name": s["name"]}, "rooms": await rooms_of(u["layout_id"]) if u.get("layout_id") else [], "inherited": inh, "own": await media("flat", fid),
            "shared_with": shared, "ready": ready}


@router.put("/flats/{fid}", summary="Edit a flat; when its details are shared, asks 'only this flat, or all N?'")
async def edit_flat(fid: str, b: FlatIn, user=Depends(editor)):
    u = await db.units.find_one({"id": fid, **LIVE}, {"_id": 0})
    if not u:
        raise AppError(404, "Flat not found")
    t = await tower(u["tower_id"])
    code = b.code.strip().upper()
    if code != code_of(u, t) and await taken(t, [code]):
        raise AppError(409, f"Flat {code} is already in Tower {t['code']}", fields=["code"])
    rooms = room_docs(b.rooms)
    same = [{k: r[k] for k in ("tab", "name", "L", "W")} for r in rooms] == [{k: (round(r[k], 3) if k in ("L", "W") else r[k]) for k in ("tab", "name", "L", "W")} for r in await rooms_of(u["layout_id"])] \
        if u.get("layout_id") else False
    upd = {}
    if code != code_of(u, t):  # only touch number / floor when they really changed (legacy flats stay as they are)
        upd.update(label=f"{t['code']}-{code}", number=code.zfill(4), stack=code[-2:])
    floor = floor_of(code) if b.floor is None else b.floor
    shown = u.get("floor") if u.get("floor") is not None else floor_of(code_of(u, t))
    if floor != shown or (code != code_of(u, t) and floor != u.get("floor")):
        upd.update(floor=floor, floor_id=await floor_doc(t, floor, user["name"]))
    moved = 0
    if not same:
        n = await db.units.count_documents({"site_id": u["site_id"], "layout_id": u["layout_id"], **LIVE}) if u.get("layout_id") else 1
        if n > 1 and b.scope not in ("only", "all"):
            return {"confirm": True, "count": n, "message": f"Change only {code_of(u, t)}, or all {n} flats with the same details?"}
        lid = await details_for(await society(u["site_id"]), rooms, user["name"])
        q = {"site_id": u["site_id"], "layout_id": u["layout_id"], **LIVE} if b.scope == "all" and n > 1 else {"id": fid}
        moved = (await db.units.update_many(q, {"$set": {"layout_id": lid, "layout_rev": 1}})).modified_count
    if upd:
        await db.units.update_one({"id": fid}, {"$set": upd})
    return {"ok": True, "changed": max(moved, 1), "message": f"Saved{f' for {moved} flats' if moved > 1 else ''}"}


class CopyIn(BaseModel):
    codes: str = Field(min_length=1, max_length=400)


@router.post("/flats/{fid}/copy", summary="Copy to flats: codes or a range ('403, 503–1503 step 100'); same rooms, sizes and own uploads; existing codes skipped")
async def copy_flat(fid: str, b: CopyIn, user=Depends(editor)):
    u = await db.units.find_one({"id": fid, **LIVE}, {"_id": 0})
    if not u:
        raise AppError(404, "Flat not found")
    t = await tower(u["tower_id"])
    codes = expand(b.codes)
    skip = await taken(t, codes)
    new = [await new_unit(t, c, floor_of(c), u.get("layout_id"), user["name"]) for c in codes if c not in skip]
    if new:
        await db.units.insert_many([dict(x) for x in new])
    own_f = [x async for x in db.film_links.find({"kind": "flat", "target_id": fid}, {"_id": 0})]
    own_t = [x async for x in db.tour_links.find({"kind": "flat", "target_id": fid}, {"_id": 0})]
    own_p = [x async for x in db.plan_files.find({"scope": "unit", "unit_id": fid, "deleted_at": None}, {"_id": 0})]
    for x in new:
        if own_f:
            await db.film_links.insert_many([{**f, "id": uid(), "target_id": x["id"], "created_at": now_iso()} for f in own_f])
        if own_t:
            await db.tour_links.insert_many([{**f, "id": uid(), "target_id": x["id"], "created_at": now_iso()} for f in own_t])
        if own_p:
            await db.plan_files.insert_many([{**p, "id": uid(), "unit_id": x["id"], "created_at": now_iso()} for p in own_p])
        if u.get("sim_hidden"):
            await db.units.update_one({"id": x["id"]}, {"$set": {"sim_hidden": u["sim_hidden"]}})
    return {"created": [x["label"].split("-", 1)[-1] for x in new], "skipped": sorted(skip)}


class HideIn(BaseModel):
    key: str
    hidden: bool


@router.post("/flats/{fid}/hide", summary="Hide / show one inherited upload for this flat only")
async def hide(fid: str, b: HideIn, user=Depends(editor)):
    if not await db.units.find_one({"id": fid, **LIVE}, {"_id": 1}):
        raise AppError(404, "Flat not found")
    page = await flat_page(fid, user)
    if b.key not in {m["key"] for m in page["inherited"]}:
        raise AppError(400, "This upload does not come from the tower or society")
    await db.units.update_one({"id": fid}, {"$addToSet" if b.hidden else "$pull": {"sim_hidden": b.key}})
    return {"ok": True}


@router.get("/flats-like/{tid}", summary="'Same as flat …': other flats in this society to copy rooms from")
async def flats_like(tid: str, user=Depends(editor)):
    t = await tower(tid)
    towers = {x["id"]: x["code"] async for x in db.towers.find({"site_id": t["site_id"]}, {"_id": 0, "id": 1, "code": 1})}
    out, seen = [], set()
    async for u in db.units.find({"site_id": t["site_id"], "layout_id": {"$ne": None}, **LIVE}, {"_id": 0, "id": 1, "label": 1, "tower_id": 1, "layout_id": 1}).limit(400):
        if u["layout_id"] in seen and len(out) > 30:
            continue
        seen.add(u["layout_id"])
        out.append({"id": u["id"], "label": f"{towers.get(u.get('tower_id'), '')} {(u.get('label') or '').split('-', 1)[-1]}".strip(), "rooms": await rooms_of(u["layout_id"])})
    return {"flats": out}


@router.delete("/links/{media}/{lid}", summary="Remove a video / walkthrough placed on a society, tower or flat")
async def unlink(media: str, lid: str, user=Depends(editor)):
    if media not in ("film", "tour"):
        raise AppError(400, "Unknown upload")
    r = await (db.film_links if media == "film" else db.tour_links).delete_one({"id": lid, "kind": {"$in": ["project", "tower", "flat"]}})
    if not r.deleted_count:
        raise AppError(404, "Upload not found")
    return {"ok": True}
