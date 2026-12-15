import csv
import io
import re
from typing import Optional

from fastapi import APIRouter, Depends
from fastapi.responses import Response
from pydantic import BaseModel, Field

from core import AppError, current_user, db, fold, now_iso
from routes_studio import editor
from sites import uid
from societies import area_map, society

router = APIRouter(prefix="/api/masters", tags=["masters: project · tower · flat"], dependencies=[Depends(current_user)])
STATUSES = ["Available", "Sold", "Our client", "In progress", "Handed over"]


# ---------- project master ----------
class ProjectIn(BaseModel):
    name: str
    city: str
    developer: str = ""
    address: str = ""
    pin: str = ""
    aliases: list = Field(default_factory=list)
    possession: dict = Field(default_factory=dict)
    cover_asset: Optional[str] = None
    brochure_asset: Optional[str] = None
    status: str = "Active"


async def project_row(s):
    return {**s, "demo": bool(s.get("demo")), "towers": await db.towers.count_documents({"site_id": s["id"]}), "flats": await db.units.count_documents({"site_id": s["id"]}),
            "flat_types": await db.layouts.count_documents({"site_id": s["id"], "variant_of": None})}


@router.get("/projects", summary="Project masters (developments) — search by name or alias")
async def projects(q: str = ""):
    f = fold(q)
    return {"projects": [await project_row(s) async for s in db.sites.find({"kind": "development", "archived": {"$ne": True}}, {"_id": 0}).sort("created_at", 1)
                         if not f or any(f in fold(n) for n in [s["name"], *s.get("aliases", [])])]}


def check_project(b):
    if not b.name.strip() or not b.city.strip():
        raise AppError(400, "Enter the project name and city", fields=["name", "city"])
    if b.status not in ("Active", "Archived"):
        raise AppError(400, "Status is Active or Archived", fields=["status"])
    if b.pin and not re.fullmatch(r"\d{6}", b.pin):
        raise AppError(400, "PIN code has 6 digits", fields=["pin"])


@router.post("/projects", summary="Create a project master (society / development)")
async def create_project(b: ProjectIn, user=Depends(editor)):
    check_project(b)
    s = {**b.model_dump(), "id": uid(), "kind": "development", "name": b.name.strip(), "aliases": [a.strip() for a in b.aliases if a.strip()], "created_at": now_iso()}
    await db.sites.insert_one(dict(s))
    return await project_row(s)


@router.put("/projects/{sid}", summary="Edit a project master")
async def edit_project(sid: str, b: ProjectIn, user=Depends(editor)):
    await society(sid)
    check_project(b)
    await db.sites.update_one({"id": sid}, {"$set": {**b.model_dump(), "aliases": [a.strip() for a in b.aliases if a.strip()]}})
    return await project_row(await society(sid))


# ---------- tower master ----------
class TowerIn(BaseModel):
    code: str
    name: str
    ground: bool = False
    floor_from: int = 1
    floor_to: int
    skip: list = Field(default_factory=list)
    special: list = Field(default_factory=list)
    flats_per_floor: int
    pattern: str = "{floor}{flat:02}"
    stacks: dict = Field(default_factory=dict)
    top_floor_type: Optional[str] = None
    confirm: bool = False


def plan(spec, types):
    floors, flats = [], []
    nums = [n for n in range(spec["floor_from"], spec["floor_to"] + 1) if n not in spec.get("skip", [])]
    seq = [("G", "ground", None)] if spec.get("ground") else []
    for n in nums:
        seq.append((str(n), "residential", n))
        seq += [(sp["label"], "special", None) for sp in spec.get("special", []) if int(sp.get("after", -1)) == n]
    top = max(nums) if nums else None
    for i, (label, kind, n) in enumerate(seq):
        floors.append({"label": label, "seq": i, "kind": kind})
        if kind == "special":
            continue
        for k in range(1, spec["flats_per_floor"] + 1):
            try:
                num = spec["pattern"].format(floor=label, flat=k)
            except (KeyError, ValueError, IndexError):
                raise AppError(400, "Use a pattern like {floor}{flat:02}", fields=["pattern"])
            code = spec.get("top_floor_type") if spec.get("top_floor_type") and n == top else spec.get("stacks", {}).get(f"{k:02d}")
            flats.append({"number": num.zfill(4) if num.isdigit() else num, "label": f"{spec['code']}-{num}", "floor": n, "floor_label": label, "stack": f"{k:02d}",
                          "type": code, "layout_id": (types.get(code) or {}).get("id")})
    return floors, flats


async def floor_range(tid):
    """Real floors that hold flats (incl. ones added from the flat-type library), e.g. 'G, 1–9'."""
    used = set(await db.units.distinct("floor_id", {"tower_id": tid}))
    labels = [f["label"] async for f in db.floors.find({"tower_id": tid, "id": {"$in": list(used)}}, {"label": 1})]
    nums = sorted(int(x) for x in labels if str(x).isdigit())
    other = sorted(str(x) for x in labels if not str(x).isdigit())
    return ", ".join(other + ([f"{nums[0]}–{nums[-1]}" if nums[0] != nums[-1] else str(nums[0])] if nums else []))


@router.get("/projects/{sid}/towers", summary="Tower masters of a project")
async def towers(sid: str):
    await society(sid)
    return {"towers": [{**t, "flats": await db.units.count_documents({"tower_id": t["id"]}), "floor_range": await floor_range(t["id"])}
                       async for t in db.towers.find({"site_id": sid}, {"_id": 0}).sort("code", 1)]}


@router.post("/projects/{sid}/towers", summary="Tower master: preview flats (counts per flat type, diff when regenerating), then confirm to create exactly the previewed flats")
async def tower(sid: str, b: TowerIn, user=Depends(editor)):
    return await tower_apply(await society(sid), b.model_dump(), user["name"])


def guard(u, with_project):
    if u["id"] in with_project:
        return "Has a family selection — kept unchanged"
    if u.get("added_from_library"):
        return "Added from the flat-type library — kept"
    if u.get("type_override"):
        return "Flat-type exception — kept"
    if u.get("area_overrides"):
        return "Has its own room sizes — kept"
    if u.get("status") not in (None, "Available"):
        return f"Status {u['status']} — kept"
    return None


async def tower_apply(s, spec, by):
    spec["code"] = spec["code"].strip().upper()
    if not spec["code"] or not spec["name"].strip():
        raise AppError(400, "Enter the tower code and display name", fields=["code", "name"])
    if not (1 <= spec["flats_per_floor"] <= 20 and 0 <= spec["floor_from"] <= spec["floor_to"] <= 120):
        raise AppError(400, "Enter a floor range and 1–20 flats per floor", fields=["floor_to", "flats_per_floor"])
    types = {x.get("code", x["key"]): x async for x in db.layouts.find({"site_id": s["id"], "variant_of": None}, {"_id": 0, "id": 1, "code": 1, "key": 1, "current_rev": 1})}
    bad = sorted({c for c in [*spec["stacks"].values(), spec.get("top_floor_type")] if c and c not in types})
    if bad:
        raise AppError(400, f"Unknown flat type in this project: {', '.join(bad)}", fields=["stacks"])
    floors, flats = plan(spec, types)
    t = await db.towers.find_one({"site_id": s["id"], "code": spec["code"]}, {"_id": 0})
    have = {u["number"]: u async for u in db.units.find({"tower_id": t["id"]}, {"_id": 0})} if t else {}
    ids = [u["id"] for u in have.values()]
    with_project = (set(await db.projects.distinct("unit_id", {"unit_id": {"$in": ids}})) | set(await db.projects.distinct("flats.unit_id", {"flats.unit_id": {"$in": ids}}))) if have else set()  # MAS1: families link via flats.unit_id
    plan_by = {f["number"]: f for f in flats}
    add = [f for n, f in plan_by.items() if n not in have]
    retype, keep, conflicts, same = [], [], [], 0
    for n, f in plan_by.items():
        u = have.get(n)
        if u and u.get("layout_id") != f["layout_id"]:
            why = guard(u, with_project)
            if why:
                conflicts.append({"label": u["label"], "reason": why})
            else:
                retype.append(f)
        elif u:
            same += 1
    remove = []
    for n, u in have.items():
        if n not in plan_by:
            why = guard(u, with_project)
            (conflicts.append({"label": u["label"], "reason": why.replace("kept unchanged", "not removed").replace("— kept", "— not removed")}) if why else remove.append(u))
    counts = {}
    for f in flats:
        counts[f["type"] or "Unmapped"] = counts.get(f["type"] or "Unmapped", 0) + 1
    res_floors = len([f for f in floors if f["kind"] != "special"])
    msg = f"Tower {spec['code']}: {res_floors} floors × {spec['flats_per_floor']} flats = {len(flats)} flats — " + ", ".join(f"{v} × {k}" for k, v in sorted(counts.items()))
    out = {"message": msg, "total": len(flats), "counts": counts, "floors": [f["label"] for f in floors], "special_floors": [f["label"] for f in floors if f["kind"] == "special"],
           "diff": {"add": len(add), "retype": len(retype), "remove": len(remove), "unchanged": same, "conflicts": conflicts} if t else None,
           "sample": [f["label"] for f in flats[:6]], "applied": False}
    if not spec.get("confirm"):
        return out
    master = {k: spec[k] for k in ("ground", "floor_from", "floor_to", "skip", "special", "flats_per_floor", "pattern", "stacks", "top_floor_type")}
    if not t:
        t = {"id": uid(), "site_id": s["id"], "code": spec["code"], "name": spec["name"].strip()}
        await db.towers.insert_one(dict(t))
    await db.towers.update_one({"id": t["id"]}, {"$set": {"name": spec["name"].strip(), "master": master, "generated_at": now_iso(), "generated_by": by}})
    fids = {}
    for f in floors:
        x = await db.floors.find_one({"tower_id": t["id"], "label": f["label"]}, {"id": 1})
        fids[f["label"]] = x["id"] if x else uid()
        if not x:
            await db.floors.insert_one({"id": fids[f["label"]], "site_id": s["id"], "tower_id": t["id"], "label": f["label"], "seq": f["seq"], "kind": f["kind"]})
    rev = {k: v["current_rev"] for k, v in types.items()}
    if add:
        await db.units.insert_many([{"id": uid(), "site_id": s["id"], "tower_id": t["id"], "floor_id": fids[f["floor_label"]], "floor": f["floor"], "number": f["number"], "label": f["label"],
                                     "stack": f["stack"], "layout_id": f["layout_id"], "layout_rev": rev.get(f["type"]), "status": "Available", "mirrored": False, "altered": False,
                                     "verified": True, "test_only": bool(s.get("test_only"))} for f in add])
    for f in retype:
        await db.units.update_one({"tower_id": t["id"], "number": f["number"]}, {"$set": {"layout_id": f["layout_id"], "layout_rev": rev.get(f["type"]), "mapping_changed_at": now_iso()}})
    if remove:  # MAS1: removed flats go to Recently deleted (restorable), never a hard delete
        from mas1 import archive
        for u in remove:
            await archive("flat", "units", u["id"], f"Flat {u['label']} (tower regenerated)", u, {}, {"name": by, "role": "tower regenerate"})
    if have:
        used = set(await db.units.distinct("floor_id", {"tower_id": t["id"]}))
        await db.floors.delete_many({"tower_id": t["id"], "kind": {"$ne": "special"}, "id": {"$nin": list(used)}, "label": {"$nin": [f["label"] for f in floors]}})
    return {**out, "applied": True, "created": len(add), "retyped": len(retype), "removed": len(remove)}


# ---------- flat master ----------
async def flat_row(u, codes=None, towers=None):
    codes = codes or {}
    return {**{k: u.get(k) for k in ("id", "label", "number", "floor", "stack", "mirrored", "altered", "type_override", "duplex_with")}, "status": u.get("status", "Available"),
            "tower": (towers or {}).get(u.get("tower_id")), "flat_type": codes.get(u.get("layout_id")), "has_overrides": bool(u.get("area_overrides"))}


@router.get("/projects/{sid}/flats", summary="Flat master: filter by tower, status, flat type or text")
async def flats(sid: str, tower: Optional[str] = None, status: Optional[str] = None, flat_type: Optional[str] = None, q: str = "", limit: int = 300):
    await society(sid)
    towers = {t["id"]: t["code"] async for t in db.towers.find({"site_id": sid}, {"id": 1, "code": 1})}
    from mas1 import used_type_ids
    codes = {x["id"]: x.get("code", x["key"]) async for x in db.layouts.find({"$or": [{"site_id": sid}, {"id": {"$in": list(await used_type_ids(sid))}}]}, {"id": 1, "code": 1, "key": 1})}
    f = {"site_id": sid}
    if tower:
        f["tower_id"] = {"$in": [k for k, v in towers.items() if v == tower.upper()]}
    if status:
        f["status"] = status if status != "Available" else {"$in": ["Available", None]}
    if flat_type:
        f["layout_id"] = {"$in": [k for k, v in codes.items() if v == flat_type.upper()]}
    if q:
        f["label"] = {"$regex": re.escape(q.upper())}
    total = await db.units.count_documents(f)
    rows = [await flat_row(u, codes, towers) async for u in db.units.find(f, {"_id": 0}).sort([("tower_id", 1), ("floor", 1), ("number", 1)]).limit(min(limit, 1000))]
    return {"total": total, "flats": rows, "statuses": STATUSES}


class FlatPatch(BaseModel):
    status: Optional[str] = None
    flat_type: Optional[str] = None
    mirrored: Optional[bool] = None
    altered: Optional[bool] = None
    duplex_with: Optional[str] = None
    facing: Optional[str] = None


@router.patch("/flats/{fid}", summary="Set a flat's status or exceptions (flat-type override, mirrored, altered, merged duplex)")
async def patch_flat(fid: str, b: FlatPatch, user=Depends(editor)):
    u = await db.units.find_one({"id": fid}, {"_id": 0})
    if not u:
        raise AppError(404, "Flat not found")
    upd = {k: v for k, v in b.model_dump().items() if v is not None and k != "flat_type"}
    if b.status is not None and b.status not in STATUSES:
        raise AppError(400, "Choose Available, Sold, Our client, In progress or Handed over", fields=["status"])
    if b.flat_type:
        lay = await db.layouts.find_one({"site_id": u["site_id"], "code": b.flat_type.upper(), "variant_of": None}, {"_id": 0})
        if not lay:
            raise AppError(400, "Unknown flat type in this project", fields=["flat_type"])
        upd.update({"layout_id": lay["id"], "layout_rev": lay["current_rev"], "type_override": lay["code"], "area_overrides": {}})
    if b.mirrored or b.altered:
        upd["verified"] = False
    await db.units.update_one({"id": fid}, {"$set": upd})
    return await profile(fid)


TOK = re.compile(r"([A-Za-z]{1,2})\s*-?\s*(\d{1,4})|(\d{1,4})\s*-?\s*([A-Za-z]{1,2})\b|(\d{1,4})")


@router.get("/search", summary="Smart flat search: 'C-1102', '1102 C', 'Green Meadows 1102', 'GM C 1102'")
async def search(q: str, sid: Optional[str] = None):
    text = q.strip()
    sites = [s async for s in db.sites.find({"kind": "development", "archived": {"$ne": True}}, {"_id": 0, "id": 1, "name": 1, "aliases": 1, "demo": 1}).sort("created_at", 1)]
    hit = None
    for s in sorted(sites, key=lambda s: -max(len(n) for n in [s["name"], *s.get("aliases", [])])):
        for n in sorted([s["name"], *s.get("aliases", [])], key=len, reverse=True):
            m = re.search(rf"(?<![A-Za-z]){re.escape(n)}(?![A-Za-z])", text, re.I)
            if m:
                hit, text = s, (text[:m.start()] + " " + text[m.end():]).strip()
                break
        if hit:
            break
    sid = sid or (hit or {}).get("id")
    m = TOK.search(text)
    if not m:
        raise AppError(400, "Type a flat number, e.g. C-1102", fields=["q"])
    tower, num = (m.group(1), m.group(2)) if m.group(1) else (m.group(4), m.group(3)) if m.group(3) else (None, m.group(5))
    f = {"number": num.zfill(4), **({"site_id": sid} if sid else {})}
    if tower:
        f["tower_id"] = {"$in": [t["id"] async for t in db.towers.find({"code": tower.upper(), **({"site_id": sid} if sid else {})}, {"id": 1})]}
    names = {s["id"]: s["name"] for s in sites}
    newest = {s["id"]: i + (1000 if s.get("demo") else 0) for i, s in enumerate(reversed(sites))}
    out = []
    async for u in db.units.find(f, {"_id": 0}).limit(20):
        lay = await db.layouts.find_one({"id": u.get("layout_id")}, {"_id": 0, "code": 1, "key": 1, "name": 1}) if u.get("layout_id") else None
        out.append({"id": u["id"], "label": u["label"], "project_id": u["site_id"], "project": names.get(u["site_id"]), "flat_type": lay and lay.get("code", lay["key"]),
                    "flat_type_name": lay and lay["name"], "status": u.get("status", "Available")})
    out.sort(key=lambda x: (newest.get(x["project_id"], 99), x["label"]))
    return {"query": q, "project": (hit or {}).get("name"), "tower": tower and tower.upper(), "number": num, "flats": out}


class ImportIn(BaseModel):
    csv: str
    confirm: bool = False


@router.post("/projects/{sid}/flats/import", summary="CSV import (tower, floor, number, flat_type, status): preview valid rows and error rows with reasons, then confirm")
async def import_flats(sid: str, b: ImportIn, user=Depends(editor)):
    s = await society(sid)
    towers = {t["code"]: t async for t in db.towers.find({"site_id": sid}, {"_id": 0})}
    types = {x.get("code", x["key"]): x async for x in db.layouts.find({"site_id": sid, "variant_of": None}, {"_id": 0})}
    rows = list(csv.DictReader(io.StringIO(b.csv.strip())))
    valid, errors, seen = [], [], set()
    for i, r in enumerate(rows, 2):
        r = {k.strip().lower(): (v or "").strip() for k, v in r.items() if k}
        t, n, ft, st = r.get("tower", "").upper(), r.get("number", ""), r.get("flat_type", "").upper(), r.get("status") or "Available"
        why = f"Unknown tower {t or '(blank)'}" if t not in towers else "Missing flat number" if not n else f"Unknown flat type {ft}" if ft and ft not in types else \
            "Unknown status" if st not in STATUSES else None
        num = n.zfill(4) if n.isdigit() else n
        if not why and ((t, num) in seen or await db.units.find_one({"tower_id": towers[t]["id"], "number": num}, {"_id": 1})):
            why = "Flat already exists"
        if why:
            errors.append({"line": i, "row": r, "reason": why})
            continue
        seen.add((t, num))
        valid.append({"tower": t, "floor": r.get("floor", ""), "number": num, "label": f"{t}-{n}", "flat_type": ft or None, "status": st})
    out = {"valid": valid, "errors": errors, "message": f"{len(valid)} valid rows · {len(errors)} errors", "imported": 0}
    if b.confirm and valid:
        for v in valid:
            t = towers[v["tower"]]
            fl = await db.floors.find_one({"tower_id": t["id"], "label": v["floor"]}, {"id": 1}) if v["floor"] else None
            if v["floor"] and not fl:
                fl = {"id": uid()}
                await db.floors.insert_one({"id": fl["id"], "site_id": sid, "tower_id": t["id"], "label": v["floor"], "seq": int(v["floor"]) if v["floor"].isdigit() else 99, "kind": "residential"})
            lay = types.get(v["flat_type"])
            await db.units.insert_one({"id": uid(), "site_id": sid, "tower_id": t["id"], "floor_id": fl and fl["id"], "floor": int(v["floor"]) if v["floor"].isdigit() else None,
                                       "number": v["number"], "label": v["label"], "layout_id": lay and lay["id"], "layout_rev": lay and lay["current_rev"], "status": v["status"],
                                       "mirrored": False, "altered": False, "verified": True, "imported_by": user["name"], "test_only": bool(s.get("test_only"))})
        out["imported"] = len(valid)
    return out


@router.get("/projects/{sid}/flats.csv", summary="Export the flat master as CSV")
async def export_flats(sid: str):
    d = await flats(sid, limit=1000)
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["tower", "floor", "number", "label", "flat_type", "status"])
    for f in d["flats"]:
        w.writerow([f["tower"], f["floor"] or "", f["number"], f["label"], f["flat_type"] or "", f["status"]])
    return Response(buf.getvalue(), media_type="text/csv", headers={"Content-Disposition": "attachment; filename=flats.csv"})


# ---------- flat profile & quick entry ----------
@router.get("/flats/{fid}/profile", summary="Flat profile: project, tower, floor, number, flat type, BHK, areas, facing, ceiling height and every room's size (per-flat overrides marked)")
async def profile(fid: str):
    u = await db.units.find_one({"id": fid}, {"_id": 0})
    if not u:
        raise AppError(404, "Flat not found")
    s = await db.sites.find_one({"id": u["site_id"]}, {"_id": 0, "id": 1, "name": 1, "city": 1})
    t = await db.towers.find_one({"id": u["tower_id"]}, {"_id": 0, "code": 1, "name": 1}) or {}
    lay = await db.layouts.find_one({"id": u.get("layout_id")}, {"_id": 0}) if u.get("layout_id") else None
    base = {"id": u["id"], "project": s, "tower": t, "floor": u.get("floor"), "number": u["number"], "label": u["label"], "status": u.get("status", "Available"),
            "exceptions": {k: u.get(k) for k in ("type_override", "mirrored", "altered", "duplex_with") if u.get(k)}}
    if not lay:
        return {**base, "flat_type": None, "areas": [], "message": "This flat has no flat type yet"}
    lr = await db.layout_revs.find_one({"layout_id": lay["id"], "rev": u.get("layout_rev") or lay["current_rev"]}, {"_id": 0})
    at = await area_map()
    ov = u.get("area_overrides") or {}
    areas = []
    for x in sorted(lr["rooms"], key=lambda x: x["tour_order"]):
        sz = ov.get(x["id"]) or x.get("size") or {}
        areas.append({"room_id": x["id"], "name": x.get("display_name") or x["name"], "area_type": x.get("area_type"), "area_name": at.get(x.get("area_type"), {}).get("name"),
                      "L": sz.get("L"), "W": sz.get("W"), "sqft": round((sz.get("L") or 0) * (sz.get("W") or 0), 1), "differs": x["id"] in ov,
                      "type_size": {"L": (x.get("size") or {}).get("L"), "W": (x.get("size") or {}).get("W")}})
    total = round(sum(a["sqft"] for a in areas), 1)
    carpet = lay.get("carpet_sqft") or 0
    diff = round((total - carpet) / carpet * 100, 1) if carpet else None
    return {**base, "flat_type": {"id": lay["id"], "code": lay.get("code", lay["key"]), "name": lay["name"], "key": lay["key"]}, "bhk": lay["bhk"], "carpet_sqft": carpet,
            "super_sqft": lay.get("super_sqft"), "facing": u.get("facing") or lay.get("facing"), "ceiling_ft": lay.get("ceiling_ft"), "areas": areas, "areas_sqft": total,
            "carpet_diff_pct": diff, "carpet_flag": diff is not None and abs(diff) > 10}


class AreaEdit(BaseModel):
    L: Optional[float] = None
    W: Optional[float] = None
    reset: bool = False


@router.patch("/flats/{fid}/areas/{room_id}", summary="Edit one room's size for this flat only (saved as 'Differs from type'; flat type and other flats untouched)")
async def edit_area(fid: str, room_id: str, b: AreaEdit, user=Depends(editor)):
    u = await db.units.find_one({"id": fid}, {"_id": 0})
    if not u or not u.get("layout_id"):
        raise AppError(404, "Flat not found or has no flat type")
    if b.reset:
        await db.units.update_one({"id": fid}, {"$unset": {f"area_overrides.{room_id}": ""}})
        return await profile(fid)
    if not b.L or not b.W or not (2 <= b.L <= 60 and 2 <= b.W <= 60):
        raise AppError(400, "Enter room length and width between 2 and 60 ft", fields=["L", "W"])
    lay = await db.layouts.find_one({"id": u["layout_id"]}, {"current_rev": 1})
    lr = await db.layout_revs.find_one({"layout_id": u["layout_id"], "rev": u.get("layout_rev") or lay["current_rev"]}, {"rooms.id": 1})
    if room_id not in {x["id"] for x in lr["rooms"]}:
        raise AppError(404, "Room not found in this flat")
    await db.units.update_one({"id": fid}, {"$set": {f"area_overrides.{room_id}": {"L": round(b.L, 1), "W": round(b.W, 1), "by": user["name"], "at": now_iso()}}})
    return await profile(fid)


@router.get("/projects/{sid}/towers/{code}/flats/{number}", summary="Quick entry: project → tower → typed flat number opens the profile; unknown numbers suggest the nearest")
async def quick(sid: str, code: str, number: str):
    await society(sid)
    t = await db.towers.find_one({"site_id": sid, "code": code.upper()}, {"_id": 0, "id": 1, "code": 1})
    if not t:
        raise AppError(404, f"Tower {code.upper()} is not in this project")
    n = number.strip().upper()
    u = await db.units.find_one({"tower_id": t["id"], "number": n.zfill(4) if n.isdigit() else n}, {"_id": 0, "id": 1})
    if u:
        return await profile(u["id"])
    nums = [x["number"] async for x in db.units.find({"tower_id": t["id"]}, {"number": 1})]
    key = int(n) if n.isdigit() else 0
    near = sorted(nums, key=lambda x: abs((int(x) if x.isdigit() else 10 ** 6) - key))[:5]
    raise AppError(404, f"Flat {n} is not in Tower {t['code']}", fields=["number"], ) if not near else AppError(
        404, f"Flat {n} is not in Tower {t['code']} — nearest: {', '.join(str(int(x)) if x.isdigit() else x for x in near)}", fields=["number"])
