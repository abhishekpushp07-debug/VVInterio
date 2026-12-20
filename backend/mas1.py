"""MAS1 — flat-type master library (reuse across towers & projects, REQ-859..867) + delete = archive with Undo / Recently deleted / refuse-when-in-use (REQ-868..871).
Add-only: no existing document is rewritten; usage is computed live. No AI call."""
import re
from typing import Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from core import AppError, current_user, db, now_iso
from routes_studio import editor, roles_only
from sites import uid
from societies import FlatTypeIn, area_map, create_flat_type_doc

router = APIRouter(prefix="/api", tags=["MAS1 flat-type library · recently deleted"], dependencies=[Depends(current_user)])
LIB = {"id": None, "name": "Library", "aliases": ["LIB"]}


# ---------- usage ----------
async def used_type_ids(sid):
    """Flat types a project uses: its own plus master types its flats point to."""
    own = {x["id"] async for x in db.layouts.find({"site_id": sid, "variant_of": None}, {"id": 1})}
    return own | {x for x in await db.units.distinct("layout_id", {"site_id": sid}) if x}


async def usage(lid, detail=False):
    rows = [x async for x in db.units.aggregate([{"$match": {"layout_id": lid}}, {"$group": {"_id": {"s": "$site_id", "t": "$tower_id"}, "n": {"$sum": 1}, "flats": {"$push": "$label"}}}])]
    out = {"flats": sum(r["n"] for r in rows), "projects": len({r["_id"]["s"] for r in rows})}
    if detail:
        sites = {s["id"]: s["name"] async for s in db.sites.find({"id": {"$in": [r["_id"]["s"] for r in rows]}}, {"id": 1, "name": 1})}
        towers = {t["id"]: t["code"] async for t in db.towers.find({"id": {"$in": [r["_id"]["t"] for r in rows]}}, {"id": 1, "code": 1})}
        out["list"] = [{"project_id": r["_id"]["s"], "project": sites.get(r["_id"]["s"]), "tower": towers.get(r["_id"]["t"]), "flats": sorted(r["flats"])[:60], "count": r["n"]}
                       for r in sorted(rows, key=lambda r: (sites.get(r["_id"]["s"]) or "", towers.get(r["_id"]["t"]) or ""))]
    return out


def plural(n, word):
    return f"{n} {word}{'' if n == 1 else 's'}"


def norm_bhk(b):
    m = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*BHK\s*", b or "", re.I)
    return f"{m.group(1)} BHK" if m else (b or None)


def where(u):
    return "; ".join(f"{x['project']} · Tower {x['tower']}: {plural(x['count'], 'flat')}" for x in u["list"][:4])


# ---------- library ----------
@router.get("/flat-type-library", summary="MAS1: every flat type, independent of projects — search name / code / BHK / area; first used in; used by N flats in M projects")
async def library(q: str = "", bhk: str = ""):
    sites = {s["id"]: s["name"] async for s in db.sites.find({}, {"id": 1, "name": 1})}
    test_sites = {s["id"] async for s in db.sites.find({"$or": [{"test_only": True}, {"name": {"$regex": "^(tscheck|TEST_)", "$options": "i"}}]}, {"id": 1})}
    use, used_in = {}, {}
    async for r in db.units.aggregate([{"$group": {"_id": {"l": "$layout_id", "s": "$site_id"}, "n": {"$sum": 1}}}]):
        u = use.setdefault(r["_id"]["l"], {"flats": 0, "projects": 0})
        u["flats"] += r["n"]
        u["projects"] += 1
        used_in.setdefault(r["_id"]["l"], []).append(sites.get(r["_id"]["s"]) or "")
    names = {x["id"]: x["name"] async for x in db.layouts.find({"variant_of": None}, {"id": 1, "name": 1})}
    rows = []
    rx = q.strip().lower().replace(" ", "")
    async for x in db.layouts.find({"variant_of": None, "archived": {"$ne": True}}, {"_id": 0, "id": 1, "key": 1, "code": 1, "name": 1, "bhk": 1, "carpet_sqft": 1, "site_id": 1, "current_rev": 1, "created_at": 1, "duplicated_from": 1, "test_only": 1}).sort("code", 1):
        x["bhk"] = norm_bhk(x.get("bhk"))
        if bhk and x["bhk"] != norm_bhk(bhk):
            continue
        first = sites.get(x.get("site_id")) or (f"Duplicated from {names.get(x['duplicated_from'], 'another type')}" if x.get("duplicated_from") else "Flat-type library")
        if rx and rx not in f"{x.get('code')} {x['name']} {x['bhk']} {x.get('carpet_sqft')} {first} {' '.join(used_in.get(x['id'], []))}".lower().replace(" ", ""):
            continue
        x["test_only"] = bool(x.get("test_only") or x.get("site_id") in test_sites or re.match(r"(tscheck|tsck|TEST_)", x.get("code") or "", re.I))
        rows.append({**x, "first_used_in": first, "usage": use.get(x["id"], {"flats": 0, "projects": 0})})
    return {"flat_types": rows, "count": len(rows), "bhks": sorted({norm_bhk(x["bhk"]) async for x in db.layouts.find({"variant_of": None}, {"bhk": 1}) if x.get("bhk")})}


async def get_type(lid):
    lay = await db.layouts.find_one({"id": lid}, {"_id": 0})
    if not lay:
        raise AppError(404, "Flat type not found")
    return lay


@router.get("/flat-type-library/{lid}", summary="MAS1: flat type with rooms, plan, first used in and the flats / projects using it")
async def library_type(lid: str):
    lay = await get_type(lid)
    rev = await db.layout_revs.find_one({"layout_id": lid, "rev": lay["current_rev"]}, {"_id": 0, "rooms": 1, "rev": 1, "status": 1, "plan": 1})
    site = lay.get("site_id") and await db.sites.find_one({"id": lay["site_id"]}, {"_id": 0, "name": 1})
    plan = await db.plan_files.find_one({"scope": "layout", "layout_id": lid, "kind": "2d", "deleted_at": None}, {"_id": 0, "asset_id": 1, "name": 1})
    rooms = [{"id": r["id"], "name": r.get("display_name") or r["name"], "area_type": r.get("area_type"), "L": r["size"]["L"], "W": r["size"]["W"]} for r in (rev or {}).get("rooms", [])]
    src = lay.get("duplicated_from") and await db.layouts.find_one({"id": lay["duplicated_from"]}, {"_id": 0, "name": 1})
    return {**lay, "bhk": norm_bhk(lay.get("bhk")), "first_used_in": (site or {}).get("name") or (src and f"Duplicated from {src['name']}") or "Flat-type library", "rev": rev and rev["rev"], "rooms": rooms, "plan2d": plan, "usage": await usage(lid, True),
            "revisions": await db.layout_revs.count_documents({"layout_id": lid})}


async def room_specs(rooms):
    at = await area_map()
    out = []
    for r in rooms:
        if r.area_type not in at:
            raise AppError(400, "Choose an area type for every room", fields=["rooms"])
        if not (2 <= r.L <= 60 and 2 <= r.W <= 60):
            raise AppError(400, "Enter room length and width between 2 and 60 ft", fields=["rooms"])
        out.append({**r.model_dump(), "name": r.name.strip() or at[r.area_type]["name"], "prefix": at[r.area_type]["prefix"]})
    return out


@router.post("/flat-type-library", summary="MAS1: create a flat type in the library — no project needed")
async def create_type(b: FlatTypeIn, user=Depends(editor)):
    code = b.code.strip().upper()
    if not code or not b.name.strip() or not b.rooms or not (100 <= b.carpet_sqft <= 20000):
        raise AppError(400, "Enter a code, name, carpet area (100–20,000 sq ft) and at least one room", fields=["code", "name", "carpet_sqft", "rooms"])
    lid, _ = await create_flat_type_doc(LIB, code, b.name.strip(), b.bhk, b.carpet_sqft, b.super_sqft, await room_specs(b.rooms), user["name"], False, b.facing, b.ceiling_ft)
    return await library_type(lid)


class DupIn(BaseModel):
    code: str
    name: str


@router.post("/flat-type-library/{lid}/duplicate", summary="MAS1: 'Duplicate as new type' — rooms, sizes and 2D plan copied under a new name; original untouched")
async def duplicate(lid: str, b: DupIn, user=Depends(editor)):
    lay = await get_type(lid)
    code = b.code.strip().upper()
    if not code or not b.name.strip():
        raise AppError(400, "Enter a code and name for the copy", fields=["code", "name"])
    if await db.layouts.find_one({"site_id": None, "code": code, "variant_of": None}, {"_id": 1}) or code == lay.get("code"):
        raise AppError(409, "This code is already used — choose another", fields=["code"])
    rev = await db.layout_revs.find_one({"layout_id": lid, "rev": lay["current_rev"]}, {"_id": 0})
    nid, key = uid(), f"{lay['key']}-{code}"
    while await db.layouts.find_one({"key": key}, {"_id": 1}):
        key += "X"
    await db.layouts.insert_one({**{k: v for k, v in lay.items() if k not in ("id", "key", "code", "name", "created_at")}, "id": nid, "key": key, "code": code, "name": b.name.strip(),
                                 "site_id": None, "current_rev": 1, "duplicated_from": lid, "created_at": now_iso(), "created_by": user["name"]})
    await db.layout_revs.insert_one({**rev, "id": uid(), "layout_id": nid, "rev": 1, "created_at": now_iso(), "created_by": user["name"]})
    async for p in db.plan_files.find({"scope": "layout", "layout_id": lid, "deleted_at": None}, {"_id": 0}):
        await db.plan_files.insert_one({**p, "id": uid(), "layout_id": nid, "created_at": now_iso(), "by": user["name"]})
    from looks import prepare_soon
    prepare_soon(nid)
    return await library_type(nid)


class SizeIn(BaseModel):
    room_id: str
    L: float
    W: float


class RoomsEdit(BaseModel):
    sizes: list[SizeIn]
    confirm: bool = False


@router.patch("/flat-type-library/{lid}/rooms", summary="MAS1: edit room sizes — first returns 'This changes N flats in M projects'; confirm saves a NEW plan revision (flats stay pinned)")
async def edit_rooms(lid: str, b: RoomsEdit, user=Depends(editor)):
    lay = await get_type(lid)
    u = await usage(lid)
    warn = f"This changes {plural(u['flats'], 'flat')} in {plural(u['projects'], 'project')}" if u["flats"] else "No flats use this flat type yet"
    if not b.confirm:
        return {"warning": warn, "usage": u, "confirm_needed": True}
    rev = await db.layout_revs.find_one({"layout_id": lid, "rev": lay["current_rev"]}, {"_id": 0})
    by = {s.room_id: s for s in b.sizes}
    if not by or any(not (2 <= s.L <= 60 and 2 <= s.W <= 60) for s in b.sizes) or set(by) - {r["id"] for r in rev["rooms"]}:
        raise AppError(400, "Enter sizes between 2 and 60 ft for rooms of this flat type", fields=["sizes"])
    n = max([x["rev"] async for x in db.layout_revs.find({"layout_id": lid}, {"rev": 1})]) + 1
    rooms = [{**r, "size": {**r["size"], "L": by[r["id"]].L, "W": by[r["id"]].W}} if r["id"] in by else r for r in rev["rooms"]]
    await db.layout_revs.insert_one({**rev, "id": uid(), "rev": n, "rooms": rooms, "status": "Provisional", "created_at": now_iso(), "created_by": user["name"], "note": "Room sizes edited (MAS1)"})
    await db.layouts.update_one({"id": lid}, {"$set": {"current_rev": n}})
    from looks import prepare_soon
    import fit
    prepare_soon(lid)
    fit.build_soon(lid)
    return {"ok": True, "rev": n, "message": f"Saved as plan revision {n} · {warn.replace('This changes', 'affects')}", "usage": u}


# ---------- add flats to a tower from the master ----------
class AddFlats(BaseModel):
    layout_id: str
    floor: str
    numbers: str  # "501-504" or "501, 502"
    mirrored: list[str] = []
    confirm: bool = True


def parse_numbers(t):
    out = []
    for part in re.split(r"[,\s]+", t.strip()):
        m = re.fullmatch(r"(\d{1,5})(?:-(\d{1,5}))?", part)
        if not m:
            if part:
                raise AppError(400, f"'{part}' is not a flat number or range like 501-504", fields=["numbers"])
            continue
        a, z = int(m.group(1)), int(m.group(2) or m.group(1))
        if z < a or z - a > 60:
            raise AppError(400, "Use a range of up to 60 flats, low to high", fields=["numbers"])
        out += [str(n) for n in range(a, z + 1) if str(n) not in out]
    if not out:
        raise AppError(400, "Enter flat numbers, e.g. 501-504", fields=["numbers"])
    return out


@router.post("/towers/{tid}/flats", summary="MAS1: add one or many flats to a tower, picking the flat type from the master library (mirror flag per flat)")
async def add_flats(tid: str, b: AddFlats, user=Depends(editor)):
    t = await db.towers.find_one({"id": tid}, {"_id": 0})
    lay = await db.layouts.find_one({"id": b.layout_id, "variant_of": None}, {"_id": 0})
    if not t or not lay:
        raise AppError(404, "Tower or flat type not found")
    nums = parse_numbers(b.numbers)
    floor = b.floor.strip().upper()
    if not floor:
        raise AppError(400, "Enter the floor", fields=["floor"])
    labels = [f"{t['code']}-{n}" for n in nums]
    taken = [x["label"] async for x in db.units.find({"site_id": t["site_id"], "label": {"$in": labels}}, {"label": 1})]
    if taken:
        raise AppError(409, f"Already in this tower: {', '.join(taken)}", fields=["numbers"])
    fl = await db.floors.find_one({"tower_id": tid, "label": floor}, {"_id": 0})
    if not fl:
        fl = {"id": uid(), "site_id": t["site_id"], "tower_id": tid, "label": floor, "seq": int(floor) if floor.isdigit() else 99, "kind": "residential", "created_by": user["name"]}
        await db.floors.insert_one(dict(fl))
    mir = {str(x).strip() for x in b.mirrored}
    docs = [{"id": uid(), "site_id": t["site_id"], "tower_id": tid, "floor_id": fl["id"], "floor": int(floor) if floor.isdigit() else None, "number": n.zfill(4), "label": f"{t['code']}-{n}",
             "stack": n[-2:], "layout_id": lay["id"], "layout_rev": lay["current_rev"], "status": "Available", "mirrored": n in mir, "altered": False, "verified": True, "test_only": False,
             "created_by": user["name"], "created_at": now_iso(), "added_from_library": True} for n in nums]
    await db.units.insert_many([dict(d) for d in docs])
    from looks import prepare_soon
    prepare_soon(lay["id"])  # HOT1: looks for the flat type (already there for a reused type → skipped)
    return {"ok": True, "flats": [{"id": d["id"], "label": d["label"], "mirrored": d["mirrored"]} for d in docs], "message": f"{plural(len(docs), 'flat')} added to Tower {t['code']} · {lay.get('code')}",
            "usage": await usage(lay["id"])}


@router.get("/towers/{tid}/floors", summary="MAS1: floors of a tower with flat counts (for edit / delete)")
async def tower_floors(tid: str):
    n = {r["_id"]: r["n"] async for r in db.units.aggregate([{"$match": {"tower_id": tid}}, {"$group": {"_id": "$floor_id", "n": {"$sum": 1}}}])}
    return {"floors": [{**f, "flats": n.get(f["id"], 0)} async for f in db.floors.find({"tower_id": tid}, {"_id": 0}).sort("seq", 1) if not f.get("sim") or n.get(f["id"])]}


class FloorIn(BaseModel):
    label: str


@router.patch("/floors/{fid}", summary="MAS1: rename a floor (e.g. 'G' → 'Ground')")
async def edit_floor(fid: str, b: FloorIn, user=Depends(editor)):
    fl = await db.floors.find_one({"id": fid}, {"_id": 0})
    label = b.label.strip().upper()
    if not fl or not label:
        raise AppError(404 if not fl else 400, "Floor not found" if not fl else "Enter the floor label", fields=["label"])
    if await db.floors.find_one({"tower_id": fl["tower_id"], "label": label, "id": {"$ne": fid}}, {"_id": 1}):
        raise AppError(409, f"Floor {label} already exists in this tower", fields=["label"])
    await db.floors.update_one({"id": fid}, {"$set": {"label": label, "updated_by": user["name"], "updated_at": now_iso()}})
    return {"ok": True, "label": label}


# ---------- delete = archive (Recently deleted, Undo, refuse when in use) ----------
masters_ed = editor
designer = roles_only(["Owner", "Designer"], "Only the Owner or a Designer can delete this")
KINDS = {"project": ("sites", masters_ed, "name"), "tower": ("towers", masters_ed, "code"), "floor": ("floors", masters_ed, "label"), "flat": ("units", masters_ed, "label"),
         "flat_type": ("layouts", masters_ed, "name"), "film": ("films", designer, "title"), "item": ("items", designer, "title"), "picture": ("pictures", designer, "title"),
         "board": ("boards", designer, "name")}
ID = {"item": "key", "board": "code"}
TYPE_DOCS = ("layout_revs", "packages", "package_revs", "fit_layouts", "plan_files")


async def families_on(unit_ids):
    return [f["name"] async for f in db.projects.find({"kind": "family", "flats.unit_id": {"$in": unit_ids}, "archived": {"$ne": True}}, {"name": 1}).limit(5)]


async def in_use(kind, doc):
    """→ reason string when the record is still used somewhere, else None."""
    i = doc.get("id")
    if doc.get("builtin"):
        return "Beautiful personal homes is built in and can't be deleted"
    if kind == "project":
        n, t = await db.units.count_documents({"site_id": i}), await db.towers.count_documents({"site_id": i})
        return (n or t) and f"Has {t} towers and {n} flats — delete those first"
    if kind == "tower":
        n = await db.units.count_documents({"tower_id": i})
        return n and f"Tower {doc['code']} has {n} flats — delete or move them first"
    if kind == "floor":
        n = await db.units.count_documents({"floor_id": i})
        return n and f"Floor {doc['label']} has {n} flats"
    if kind == "flat":
        fams = await families_on([i])
        return fams and f"Linked to families: {', '.join(fams)}"
    if kind == "flat_type":
        u = await usage(i, True)
        v = await db.layouts.count_documents({"variant_of": i})
        films = await db.film_links.count_documents({"kind": "flat_type", "target_id": i})
        return (u["flats"] and f"Used by {plural(u['flats'], 'flat')} in {plural(u['projects'], 'project')} — {where(u)}") or (v and f"Has {plural(v, 'project variant')}") \
            or (films and f"Has {plural(films, 'film')} linked — remove the film links first")
    if kind == "picture":
        ds = [d.get("code") or d.get("name") async for d in db.indesign_styles.find({}, {"_id": 0, "code": 1, "name": 1, "rooms": 1})
              if i in {x for v in (d.get("rooms") or {}).values() if isinstance(v, list) for x in v}]
        fams = [p["name"] async for p in db.projects.find({"kind": "family", "sels": {"$exists": True}}, {"name": 1, "sels": 1})
                if any(i in {(r or {}).get("picture_id") for r in (s.get("pic_reactions") or {}).values()} for s in (p.get("sels") or {}).values())]
        parts = ([f"in designs {', '.join(ds[:4])}"] if ds else []) + ([f"hearted by {', '.join(fams[:4])}"] if fams else [])
        return parts and f"Used {' and '.join(parts)}"
    if kind == "film":
        n = await db.film_links.count_documents({"film_id": i})
        return n and f"Linked to {n} flats / flat types / projects — remove the links first"
    if kind == "item":
        k = doc["key"]
        looks = await db.package_revs.count_documents({"rooms.slots.included.item_key": k})
        fams = []
        async for p in db.projects.find({"kind": "family", "sels": {"$exists": True}}, {"name": 1, "sels": 1}):
            for s in (p.get("sels") or {}).values():
                keys = {x.get("item_key") for x in (s.get("swaps") or {}).values()} | {e.get("item_key") for ex in (s.get("extras") or {}).values() for e in ex}
                titles = {c.get("title") for v in s.get("versions") or [] for r in (v.get("snapshot") or {}).get("rooms", []) for c in r.get("cards", [])}
                if k in keys or doc["title"] in titles:
                    fams.append(p["name"])
        parts = ([f"in {looks} looks"] if looks else []) + ([f"chosen by {', '.join(sorted(set(fams))[:4])}"] if fams else [])
        return parts and f"Used {' and '.join(parts)}"
    if kind == "board":
        n = await db.indesign_styles.count_documents({"name": doc["name"]})
        fams = [p["name"] async for p in db.projects.find({"kind": "family", "sels": {"$exists": True}}, {"name": 1, "sels": 1})
                if any(doc["code"] in {(b or {}).get("code") if isinstance(b, dict) else b for b in (s.get("boards") or {}).values()} | {(x or {}).get("board") for x in (s.get("palettes") or {}).values()}
                       for s in (p.get("sels") or {}).values())][:4]
        return (n and f"It is the poster of a live design ({doc['name']})") or (fams and f"Picked for rooms by {', '.join(fams)}")
    return None


@router.post("/trash/delete/{kind}/{rid:path}", summary="MAS1: delete = archive to Recently deleted (refused while in use, says where)")
async def delete(kind: str, rid: str, user=Depends(current_user)):
    if kind not in KINDS:
        raise AppError(404, "Unknown record kind")
    coll, guard, label = KINDS[kind]
    await guard(user)
    doc = await db[coll].find_one({ID.get(kind, "id"): rid}, {"_id": 0})
    if not doc:
        raise AppError(404, "Not found (already deleted?)")
    why = await in_use(kind, doc)
    if why:
        raise AppError(409, f"Can't delete — {why}")
    extra = {c: [x async for x in db[c].find({"layout_id": rid}, {"_id": 0})] for c in TYPE_DOCS} if kind == "flat_type" else {}  # its revisions, looks, fit and plans go with it
    if kind == "flat":  # FM1b: the flat's own plans (and their history) go with it and come back on Undo
        extra = {"plan_files": [x async for x in db.plan_files.find({"unit_id": rid, "scope": "unit"}, {"_id": 0})]}
    t = await archive(kind, coll, rid, f"{NOUN.get(kind, '')}{doc.get(label) or rid}", doc, extra, user)
    if kind == "project":  # SIM1: the society's hidden flat details (no flats left — delete is refused otherwise) go with it
        await db.layouts.update_many({"site_id": rid, "sim_sig": {"$exists": True}, "archived": {"$ne": True}}, {"$set": {"archived": True, "archived_with": t["id"]}})
    return {"ok": True, "trash_id": t["id"], "message": f"{t['label']} deleted", "label": t["label"]}


async def drop_orphans(lid):
    """MAS1: a background looks / fit job that finished after its flat type was deleted leaves nothing behind."""
    if not lid or await db.layouts.find_one({"id": lid}, {"_id": 1}):
        return 0
    # REL2: also when the trash entry was emptied, and revisions found through their package (older revisions carry no layout_id)
    pids = await db.packages.distinct("id", {"layout_id": lid})
    n = (await db.package_revs.delete_many({"$or": [{"layout_id": lid}, {"package_id": {"$in": pids}}]})).deleted_count
    for c in ("packages", "fit_layouts", "fit_rooms"):
        n += (await db[c].delete_many({"layout_id": lid})).deleted_count
    return n


NOUN = {"tower": "Tower ", "floor": "Floor ", "flat": "Flat ", "flat_type": "Flat type "}


async def archive(kind, coll, rid, label, doc, extra, user):
    t = {"id": uid(), "kind": kind, "collection": coll, "record_id": rid, "label": label, "doc": doc, "extra": extra, "at": now_iso(), "by": user["name"], "role": user["role"]}
    await db.trash.insert_one(dict(t))
    await db[coll].delete_one({ID.get(kind, "id"): rid})
    for c in extra:
        await db[c].delete_many({"unit_id": rid, "scope": "unit"} if kind == "flat" else {"layout_id": rid})
    return t


PARENT = {"tower": [("site_id", "sites", "project")], "floor": [("tower_id", "towers", "tower")], "flat": [("tower_id", "towers", "tower"), ("floor_id", "floors", "floor"), ("layout_id", "layouts", "flat type")]}


@router.post("/trash/restore/{tid}", summary="MAS1: restore a deleted record exactly as it was (Undo / Recently deleted)")
async def restore(tid: str, user=Depends(current_user)):
    t = await db.trash.find_one({"id": tid, "restored_at": None}, {"_id": 0})
    if not t:
        raise AppError(404, "Nothing to restore")
    await KINDS[t["kind"]][1](user)
    if await db[t["collection"]].find_one({ID.get(t["kind"], "id"): t["record_id"]}, {"_id": 1}):
        raise AppError(409, "A record with this id exists again — nothing restored")
    d = t["doc"]
    for field, coll, noun in PARENT.get(t["kind"], []):
        if d.get(field) and not await db[coll].find_one({"id": d[field]}, {"_id": 1}):
            raise AppError(409, f"Restore its {noun} first — it is in Recently deleted")
    if t["kind"] == "flat_type" and await db.layouts.find_one({"site_id": d.get("site_id"), "code": d.get("code"), "variant_of": None}, {"_id": 1}):
        raise AppError(409, f"Code {d.get('code')} is used by another flat type now — rename that one first")
    if t["kind"] == "flat" and await db.units.find_one({"site_id": d["site_id"], "label": d["label"]}, {"_id": 1}):
        raise AppError(409, f"Flat {d['label']} exists again — nothing restored")
    for c in (t.get("extra") or {}):
        await db[c].delete_many({"unit_id": t["record_id"], "scope": "unit"} if t["kind"] == "flat" else {"layout_id": t["record_id"]})  # rebuilt meanwhile → replaced by the archived ones
    await db[t["collection"]].insert_one(dict(t["doc"]))
    for c, rows in (t.get("extra") or {}).items():
        if rows:
            await db[c].insert_many([dict(r) for r in rows])
    if t["kind"] == "project":  # SIM1: its hidden flat details come back with it
        await db.layouts.update_many({"archived_with": tid}, {"$set": {"archived": False}, "$unset": {"archived_with": 1}})
    await db.trash.update_one({"id": tid}, {"$set": {"restored_at": now_iso(), "restored_by": user["name"]}})
    return {"ok": True, "message": f"{t['label']} restored", "kind": t["kind"], "record_id": t["record_id"]}


@router.get("/trash", summary="MAS1: Recently deleted (not yet restored), newest first; families deleted by the Owner and revoked people included")
async def recently_deleted(kind: Optional[str] = None, user=Depends(current_user)):
    f = {"restored_at": None, **({"kind": kind} if kind else {})}
    rows = [{k: t[k] for k in ("id", "kind", "label", "record_id", "at", "by")} async for t in db.trash.find(f, {"_id": 0, "doc": 0, "extra": 0}).sort("at", -1).limit(200)]
    if user["role"] == "Owner" and kind in (None, "family"):
        rows += [{"id": x["id"], "kind": "family", "label": x["name"], "record_id": x["id"], "at": x["deleted"]["at"], "by": x["deleted"]["by"]}
                 async for x in db.projects.find({"kind": "family_deleted"}, {"_id": 0, "id": 1, "name": 1, "deleted": 1}).sort("deleted.at", -1).limit(100)]
    if user["role"] == "Owner" and kind in (None, "person"):
        rows += [{"id": x["id"], "kind": "person", "label": f"{x['name']} ({x['email']})", "record_id": x["id"], "at": x.get("revoked_at"), "by": x.get("revoked_by")}
                 async for x in db.users.find({"active": False}, {"_id": 0, "id": 1, "name": 1, "email": 1, "revoked_at": 1, "revoked_by": 1}).limit(100)]
    return {"items": sorted(rows, key=lambda x: x.get("at") or "", reverse=True)}
