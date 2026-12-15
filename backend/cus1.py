"""CUS1 — Families: saved flat plans (MAS1 library as the store), "Their home" picker, Beautiful personal homes,
profile homes, site measurements and staff-only family documents (Emergent Object Storage)."""
import re
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import Response
from pydantic import BaseModel, Field

import sim1
from core import AppError, db, now_iso
from families import front, get_family, log
from sites import uid

router = APIRouter(prefix="/api/cus", tags=["CUS1 families"])
LIVE = sim1.LIVE
PH_ID, PH_TOWER, PH_NAME = "personal-homes", "personal-homes-list", "Beautiful personal homes"
LIB = {"id": None, "name": "Library", "aliases": ["LIB"]}
CATS = ["Plans", "Photos", "ID / KYC", "Agreement", "Invoices & receipts", "Other"]
MAX = 25 * 1024 * 1024
OK_EXT = {"pdf", "png", "jpg", "jpeg", "webp", "heic", "heif", "gif", "doc", "docx", "xls", "xlsx", "ppt", "pptx", "odt", "ods", "csv", "txt", "mp4", "mov", "m4v", "webm", "avi"}


async def boot():
    """Add-only: the built-in society and its hidden list of homes (no tower step)."""
    if not await db.sites.find_one({"id": PH_ID}, {"_id": 1}):
        await db.sites.insert_one({"id": PH_ID, "kind": "development", "name": PH_NAME, "aliases": [], "city": "", "status": "Active", "builtin": True, "sim": True,
                                   "created_at": now_iso(), "created_by": "System"})
    if not await db.towers.find_one({"id": PH_TOWER}, {"_id": 1}):
        await db.towers.insert_one({"id": PH_TOWER, "site_id": PH_ID, "code": "HOME", "name": "Homes", "hidden": True, "builtin": True, "sim": True,
                                    "created_at": now_iso(), "created_by": "System"})


async def default_tower(site_id, by):
    """A society without towers keeps its homes on one hidden list."""
    if site_id == PH_ID:
        return await sim1.tower(PH_TOWER)
    t = await db.towers.find_one({"site_id": site_id, "hidden": True, **LIVE}, {"_id": 0})
    if not t:
        t = {"id": uid(), "site_id": site_id, "code": "HOME", "name": "Homes", "hidden": True, "sim": True, "created_at": now_iso(), "created_by": by}
        await db.towers.insert_one(dict(t))
    return t


# ---------- flat plans (MAS1 library layouts) ----------
def is_plan(x):
    return not x.get("sim_sig") and not x.get("test_only")  # test runs archive their own plans (archive_tscheck --ns)


@router.get("/plans", summary="Saved flat plans (the MAS1 flat-type library) with rooms and sizes, for 'Use a flat plan'")
async def plans(q: str = "", user=Depends(front)):
    out, rx = [], q.strip().lower()
    sites = {s["id"]: s["name"] async for s in db.sites.find({}, {"_id": 0, "id": 1, "name": 1})}
    async for x in db.layouts.find({"variant_of": None, "sim_sig": {"$exists": False}, **LIVE}, {"_id": 0, "id": 1, "code": 1, "name": 1, "bhk": 1, "test_only": 1, "cus_plan": 1, "site_id": 1}).sort("name", 1):
        if not is_plan(x) or (rx and rx not in f"{x['name']} {x.get('bhk')} {x.get('code')}".lower()):
            continue
        rooms = await sim1.rooms_of(x["id"])
        if rooms:
            out.append({"id": x["id"], "name": x["name"], "bhk": (lambda b: None if not b or b.startswith("0 ") else b)(re.sub(r"(\d)\s*bhk", r"\1 BHK", x.get("bhk") or "", flags=re.I)), "rooms": rooms, "summary": sim1.summary(rooms), "cus": bool(x.get("cus_plan")), "where": sites.get(x.get("site_id")) or "Saved plans",
                        "made": await db.units.count_documents({"plan_id": x["id"], **LIVE})})
    out.sort(key=lambda p: (not p["cus"], p["name"]))
    return {"plans": out}


class PlanIn(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    rooms: List[sim1.RoomIn] = Field(min_length=1)


async def new_plan(name, rooms, by):
    from societies import create_flat_type_doc
    if await db.layouts.find_one({"name": {"$regex": f"^{re.escape(name.strip())}$", "$options": "i"}, "site_id": None, "variant_of": None, **LIVE}, {"_id": 1}):
        raise AppError(409, "A flat plan with this name already exists", fields=["name"])
    n = await db.layouts.count_documents({"cus_plan": True}) + 1
    while await db.layouts.find_one({"site_id": None, "code": f"P{n:03d}"}, {"_id": 1}):
        n += 1
    bhk = f"{sum(1 for r in rooms if 'bedroom' in r['area_type'])} BHK"
    carpet = max(100, round(sum(r["L"] * r["W"] for r in rooms) * 1.1))
    lid, _ = await create_flat_type_doc(LIB, f"P{n:03d}", name.strip(), bhk, carpet, round(carpet * 1.3), rooms, by)
    await db.layouts.update_one({"id": lid}, {"$set": {"cus_plan": True, "sim_rooms": [{k: r[k] for k in ("tab", "name", "L", "W")} for r in rooms], "created_by": by}})
    return {"id": lid, "name": name.strip()}


async def plan_for_flat(b, rooms, user):
    """SIM1 add flat: 'Save as a flat plan' makes a new plan; 'Use a flat plan' remembers which one."""
    if b.save_plan and b.save_plan.strip():
        return await new_plan(b.save_plan, rooms, user["name"])
    if b.plan_id:
        p = await db.layouts.find_one({"id": b.plan_id}, {"_id": 0, "id": 1, "name": 1})
        return p and {"id": p["id"], "name": p["name"]}
    return None


@router.post("/plans", summary="Add a flat plan (name + rooms with sizes) to the flat-type library")
async def add_plan(b: PlanIn, user=Depends(sim1.editor)):
    p = await new_plan(b.name, sim1.room_docs(b.rooms), user["name"])
    return {**p, "message": f"Flat plan {p['name']} saved"}


@router.put("/plans/{lid}", summary="Edit a flat plan; flats already made from it keep their sizes")
async def edit_plan(lid: str, b: PlanIn, user=Depends(sim1.editor)):
    from mas1 import plural, usage
    from societies import plan_rooms
    lay = await db.layouts.find_one({"id": lid, **LIVE}, {"_id": 0})
    if not lay or not is_plan(lay):
        raise AppError(404, "Flat plan not found")
    u = await usage(lid)
    if u["flats"]:
        raise AppError(409, f"This plan is used directly by {plural(u['flats'], 'flat')} in the classic screens — duplicate it to change the sizes")
    if b.name.strip().lower() != lay["name"].lower() and await db.layouts.find_one({"name": {"$regex": f"^{re.escape(b.name.strip())}$", "$options": "i"}, "site_id": None, "variant_of": None, **LIVE}, {"_id": 1}):
        raise AppError(409, "A flat plan with this name already exists", fields=["name"])
    rooms = sim1.room_docs(b.rooms)
    rev = await db.layout_revs.find_one({"layout_id": lid, "rev": lay["current_rev"]}, {"_id": 0}) or {}
    n = max([x["rev"] async for x in db.layout_revs.find({"layout_id": lid}, {"rev": 1})] or [0]) + 1
    await db.layout_revs.insert_one({**rev, "id": uid(), "layout_id": lid, "rev": n, "rooms": plan_rooms(rooms), "status": "Provisional", "created_at": now_iso(), "created_by": user["name"],
                                     "note": "Rooms edited (CUS1 flat plans)"})
    await db.layouts.update_one({"id": lid}, {"$set": {"name": b.name.strip(), "current_rev": n, "bhk": f"{sum(1 for r in rooms if 'bedroom' in r['area_type'])} BHK",
                                                       "sim_rooms": [{k: r[k] for k in ("tab", "name", "L", "W")} for r in rooms]}})
    made = await db.units.count_documents({"plan_id": lid, **LIVE})
    await db.units.update_many({"plan_id": lid}, {"$set": {"plan_name": b.name.strip()}})
    return {"ok": True, "message": "Flat plan saved" + (" · Flats already made from this plan keep their sizes" if made else "")}


class DupIn(BaseModel):
    name: str = Field(min_length=1, max_length=60)


@router.post("/plans/{lid}/duplicate", summary="Duplicate a flat plan under a new name")
async def dup_plan(lid: str, b: DupIn, user=Depends(sim1.editor)):
    rooms = await sim1.rooms_of(lid)
    if not rooms:
        raise AppError(404, "Flat plan not found")
    p = await new_plan(b.name, sim1.room_docs([sim1.RoomIn(**{k: r[k] for k in ("tab", "name", "L", "W")}) for r in rooms]), user["name"])
    return {**p, "message": f"Duplicated as {p['name']}"}


# ---------- "Their home" picker ----------
@router.get("/places/societies", summary="Their home picker: societies (Beautiful personal homes is 'Not applicable')")
async def p_societies(q: str = "", user=Depends(front)):
    rows = [s async for s in db.sites.find({**LIVE, "id": {"$ne": PH_ID}, "name": {"$regex": re.escape(q.strip()), "$options": "i"}}, {"_id": 0, "id": 1, "name": 1, "city": 1}).sort("name", 1).limit(300)]
    return {"societies": rows}


@router.get("/places/societies/{sid}/towers", summary="Their home picker: towers of a society (empty → 'Not applicable')")
async def p_towers(sid: str, user=Depends(front)):
    await sim1.society(sid)
    rows = [t async for t in db.towers.find({"site_id": sid, "hidden": {"$ne": True}, **LIVE}, {"_id": 0, "id": 1, "code": 1, "name": 1}).sort("code", 1)]
    return {"towers": rows}


@router.get("/places/flats", summary="Their home picker: flats of a tower (or of a society with no towers) — code + plan name, with search")
async def p_flats(society_id: str, tower_id: Optional[str] = None, q: str = "", user=Depends(front)):
    if tower_id:
        t = await sim1.tower(tower_id)
        query = {"tower_id": tower_id}
    else:
        hidden = [t["id"] async for t in db.towers.find({"site_id": society_id, "hidden": True}, {"_id": 0, "id": 1})]
        query = {"site_id": society_id, "$or": [{"tower_id": {"$in": hidden}}, {"tower_id": None}, {"tower_id": {"$exists": False}}]}
        t = None
    rx, out = q.strip().lower(), []
    async for u in db.units.find({**query, **LIVE}, {"_id": 0, "id": 1, "label": 1, "number": 1, "layout_id": 1, "plan_name": 1}).limit(800):
        code = sim1.code_of(u, t or {})
        if rx and rx not in f"{code} {u.get('label')} {u.get('plan_name') or ''}".lower():
            continue
        out.append({"id": u["id"], "code": code, "label": code if not t else u["label"], "plan_name": u.get("plan_name")})
    out.sort(key=lambda f: (int(re.sub(r"\D", "", f["code"]) or 0), f["code"]))
    return {"flats": out[:300], "count": len(out)}


class HomeIn(sim1.FlatIn):
    society_id: Optional[str] = None
    tower_id: Optional[str] = None
    family_id: Optional[str] = None


@router.post("/homes", summary="+ Add their home / + Add flat here: creates the flat (SIM1 rules) and links it to the family when given")
async def add_home(b: HomeIn, user=Depends(front)):
    sid = b.society_id or PH_ID
    t = await sim1.tower(b.tower_id) if b.tower_id else await default_tower(sid, user["name"])
    if t["site_id"] != sid:
        raise AppError(400, "That tower is not in this society")
    r = await sim1.make_flat(t, b, user)
    if b.family_id:
        from families import add_flat, FlatAdd
        await add_flat(b.family_id, FlatAdd(unit_id=r["id"]), user)
    return r


# ---------- profile: homes, main home, notes ----------
@router.get("/families/{fid}/homes", summary="Home & rooms: each home with society / tower, plan name, the family's room sizes and the videos, walkthroughs and plans it shows")
async def homes(fid: str, user=Depends(front)):
    from families import family
    f = await family(fid, user)
    out = []
    for fl in f["flats"]:
        u = await db.units.find_one({"id": fl["unit_id"]}, {"_id": 0}) or {}
        t = u.get("tower_id") and await db.towers.find_one({"id": u["tower_id"]}, {"_id": 0, "id": 1, "code": 1, "hidden": 1})
        s = await db.sites.find_one({"id": u.get("site_id")}, {"_id": 0, "id": 1, "name": 1}) or {}
        hidden = set(u.get("sim_hidden") or [])
        media = (await sim1.media("flat", u["id"]) if u else []) + [m for m in ((await sim1.media("tower", t["id"])) if t else []) + ((await sim1.media("project", s["id"])) if s else []) if m["key"] not in hidden]
        master = {}
        if u.get("layout_id"):
            lay = await db.layouts.find_one({"id": u["layout_id"]}, {"_id": 0, "current_rev": 1})
            lr = await db.layout_revs.find_one({"layout_id": u["layout_id"], "rev": u.get("layout_rev") or lay["current_rev"]}, {"_id": 0, "rooms": 1}) or {}
            ov = u.get("area_overrides") or {}
            master = {x["id"]: {**(x.get("size") or {}), **(ov.get(x["id"]) or {})} for x in lr.get("rooms", [])}
        rooms = [{**r, "plan_L": (master.get(r["room_id"]) or {}).get("L"), "plan_W": (master.get(r["room_id"]) or {}).get("W"),
                  "edited": bool(((f.get("rooms") or {}).get(f"{u.get('id')}:{r['room_id']}") or {}).get("L") or ((f.get("rooms") or {}).get(f"{u.get('id')}:{r['room_id']}") or {}).get("W"))} for r in fl["rooms"]]
        out.append({"unit_id": fl["unit_id"], "label": fl["label"], "code": sim1.code_of(u, t or {}) if u else fl["label"], "society": s.get("name"), "personal": s.get("id") == PH_ID,
                    "tower": None if not t or t.get("hidden") else t.get("code"), "plan_name": u.get("plan_name"), "sim": bool(u.get("sim")), "rooms": rooms,
                    "media": [{k: m.get(k) for k in ("key", "type", "title", "asset_id")} for m in media]})
    return {"homes": out, "main": out[0]["unit_id"] if out else None}


class MainIn(BaseModel):
    unit_id: str


@router.post("/families/{fid}/main", summary="Mark one of the family's homes as the main home (it is listed first and opens in Present)")
async def main_home(fid: str, b: MainIn, user=Depends(front)):
    f = await get_family(fid)
    fl = f.get("flats") or []
    if not any(x["unit_id"] == b.unit_id for x in fl):
        raise AppError(404, "This home is not on the family")
    await db.projects.update_one({"id": fid}, {"$set": {"flats": sorted(fl, key=lambda x: x["unit_id"] != b.unit_id)}})
    await log(fid, user["name"], f"Main home → {next(x['label'] for x in fl if x['unit_id'] == b.unit_id)}")
    return {"ok": True}


class NoteIn(BaseModel):
    text: str = Field(min_length=1, max_length=2000)


@router.post("/families/{fid}/notes", summary="Add a timeline note from the profile")
async def note(fid: str, b: NoteIn, user=Depends(front)):
    await get_family(fid)
    await log(fid, user["name"], f"Note: {b.text.strip()}")
    return {"ok": True}


# ---------- measurement ----------
class MRoom(BaseModel):
    room_id: str
    name: str = ""
    L: float = Field(ge=2, le=60)
    W: float = Field(ge=2, le=60)
    H: Optional[float] = Field(None, ge=6, le=30)


class MeasureIn(BaseModel):
    unit_id: str
    date: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    measured_by: str = Field(min_length=1, max_length=80)
    rooms: List[MRoom] = Field(min_length=1)
    notes: str = Field("", max_length=4000)
    photos: List[str] = []


@router.get("/families/{fid}/measurements", summary="Site measurement history (who / when) with the difference from the plan sizes per room")
async def measurements(fid: str, user=Depends(front)):
    await get_family(fid)
    hs = {h["unit_id"]: h for h in (await homes(fid, user))["homes"]}
    out = []
    async for m in db.measurements.find({"family_id": fid, "deleted_at": None}, {"_id": 0}).sort("created_at", -1):
        plan = {r["room_id"]: r for r in (hs.get(m["unit_id"]) or {}).get("rooms", [])}
        m["rooms"] = [{**r, "plan_L": (plan.get(r["room_id"]) or {}).get("plan_L"), "plan_W": (plan.get(r["room_id"]) or {}).get("plan_W"),
                       "dL": round(r["L"] - plan[r["room_id"]]["plan_L"], 3) if (plan.get(r["room_id"]) or {}).get("plan_L") else None,
                       "dW": round(r["W"] - plan[r["room_id"]]["plan_W"], 3) if (plan.get(r["room_id"]) or {}).get("plan_W") else None} for r in m["rooms"]]
        hm = hs.get(m["unit_id"]) or {}
        m["home"] = hm.get("code") if hm.get("personal") else hm.get("label")
        out.append(m)
    return {"measurements": out}


@router.post("/families/{fid}/measurements", summary="Add a site measurement: date, measured by, per room L × W (× H), notes, photos (document ids)")
async def add_measurement(fid: str, b: MeasureIn, user=Depends(front)):
    f = await get_family(fid)
    if not any(x["unit_id"] == b.unit_id for x in f.get("flats") or []):
        raise AppError(400, "Choose one of the family's homes", fields=["unit_id"])
    names = {r["room_id"]: r["name"] for h in (await homes(fid, user))["homes"] if h["unit_id"] == b.unit_id for r in h["rooms"]}
    if any(r.room_id not in names for r in b.rooms):
        raise AppError(400, "Measure the rooms of this home", fields=["rooms"])
    for r in b.rooms:
        r.name = r.name.strip() or names[r.room_id]
    m = {"id": uid(), "family_id": fid, **b.model_dump(), "created_by": user["name"], "created_at": now_iso(), "applied_at": None, "deleted_at": None}
    await db.measurements.insert_one(dict(m))
    await log(fid, user["name"], f"Site measurement {b.date} by {b.measured_by} · {len(b.rooms)} rooms")
    return {"id": m["id"], "message": "Measurement saved"}


@router.post("/measurements/{mid}/apply", summary="'Use these sizes': updates the family's own copy of the room sizes — the master flat stays unchanged")
async def apply(mid: str, user=Depends(front)):
    m = await db.measurements.find_one({"id": mid, "deleted_at": None}, {"_id": 0})
    if not m:
        raise AppError(404, "Measurement not found")
    await get_family(m["family_id"])
    upd = {f"rooms.{m['unit_id']}:{r['room_id']}.{k}": r[k] for r in m["rooms"] for k in ("L", "W")}
    await db.projects.update_one({"id": m["family_id"]}, {"$set": upd})
    await db.measurements.update_one({"id": mid}, {"$set": {"applied_at": now_iso(), "applied_by": user["name"]}})
    await log(m["family_id"], user["name"], f"Used the {m['date']} measurement sizes for this family ({len(m['rooms'])} rooms) — the flat itself is unchanged")
    return {"ok": True, "message": "Sizes updated for this family only"}


# ---------- documents (Emergent Object Storage; staff only) ----------
def doc_out(d):
    return {k: d.get(k) for k in ("id", "name", "category", "size", "content_type", "ext", "uploaded_by", "created_at", "deleted_at")}


@router.get("/families/{fid}/docs", summary="Family documents (staff only), grouped by category; recently deleted kept for Undo")
async def docs(fid: str, user=Depends(front)):
    await get_family(fid)
    rows = [doc_out(d) async for d in db.family_docs.find({"family_id": fid, **money_only(user)}, {"_id": 0}).sort("created_at", -1)]
    cats = CATS if not money_only(user) else [c for c in CATS if c not in MONEY_CATS]
    return {"docs": [d for d in rows if not d["deleted_at"]], "deleted": [d for d in rows if d["deleted_at"]][:20], "categories": cats, "max_mb": 25}


@router.post("/families/{fid}/docs", summary="Upload a document (PDF / image / Office / video, max 25 MB) to Emergent Object Storage")
async def upload_doc(fid: str, file: UploadFile = File(...), category: str = Form("Other"), user=Depends(front)):
    from storage import APP_NAME, put_object
    await get_family(fid)
    if category not in CATS or (category in MONEY_CATS and money_only(user)):
        raise AppError(400, "Choose a category", fields=["category"])
    name = (file.filename or "file").strip()[:120]
    ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
    if ext not in OK_EXT:
        raise AppError(400, "This file type isn't supported")
    data = await file.read(MAX + 1)
    if len(data) > MAX:
        raise AppError(413, "Too large (max 25 MB)")
    if not data:
        raise AppError(400, "The file is empty")
    ct = file.content_type or "application/octet-stream"
    path = (await run_in_threadpool(put_object, f"{APP_NAME}/family-docs/{fid}/{uid()}.{ext}", data, ct))["path"]
    d = {"id": uid(), "family_id": fid, "name": name, "category": category, "size": len(data), "content_type": ct, "ext": ext, "path": path,
         "uploaded_by": user["name"], "created_at": now_iso(), "deleted_at": None}
    await db.family_docs.insert_one(dict(d))
    await log(fid, user["name"], f"{doc_word(category)} added: {name} ({category})")
    return doc_out(d)


MONEY_CATS = ["Agreement", "Invoices & receipts"]


def doc_word(*cats):
    """Timeline wording: agreement / receipt documents are 'Private document' (hidden from Designer and Front desk)."""
    return "Private document" if any(c in MONEY_CATS for c in cats if c) else "Document"


def money_only(user):
    """CUS2 REQ-1049: agreement and receipt documents only for Owner + Consultants."""
    return {} if user.get("role") in ("Owner", "Consultant") else {"category": {"$nin": MONEY_CATS}}


async def get_doc(did, user=None):
    d = await db.family_docs.find_one({"id": did, **(money_only(user) if user else {})}, {"_id": 0})
    if not d:
        raise AppError(404, "Document not found")
    await get_family(d["family_id"])
    return d


@router.get("/docs/{did}/file", summary="Download / view a document — signed-in staff only, never public")
async def doc_file(did: str, download: bool = False, user=Depends(front)):
    from storage import get_object
    d = await get_doc(did, user)
    if d["deleted_at"]:
        raise AppError(404, "Document not found")
    data, _ = await run_in_threadpool(get_object, d["path"])
    disp = "attachment" if download else "inline"
    safe = re.sub(r'[^\w .()-]', "_", d["name"])
    return Response(data, media_type=d["content_type"], headers={"Content-Disposition": f'{disp}; filename="{safe}"', "Cache-Control": "private, no-store"})


class DocPatch(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=120)
    category: Optional[str] = None


@router.patch("/docs/{did}", summary="Rename or re-categorise a document")
async def doc_patch(did: str, b: DocPatch, user=Depends(front)):
    d = await get_doc(did, user)
    upd = {k: v.strip() if k == "name" else v for k, v in b.model_dump(exclude_none=True).items()}
    if "name" in upd and not upd["name"]:
        raise AppError(400, "Enter a name for the document", fields=["name"])
    if upd.get("category") and (upd["category"] not in CATS or (upd["category"] in MONEY_CATS and money_only(user))):
        raise AppError(400, "Choose a category", fields=["category"])
    if upd:
        await db.family_docs.update_one({"id": did}, {"$set": upd})
        await log(d["family_id"], user["name"], f"{doc_word(d['category'], upd.get('category'))} {d['name']}: " + ", ".join(f"{k} → {v}" for k, v in upd.items()))
    return doc_out(await get_doc(did, user))


@router.post("/docs/{did}/delete", summary="Delete a document (archived — Undo restores it)")
async def doc_delete(did: str, user=Depends(front)):
    d = await get_doc(did, user)
    await db.family_docs.update_one({"id": did}, {"$set": {"deleted_at": now_iso(), "deleted_by": user["name"]}})
    await log(d["family_id"], user["name"], f"{doc_word(d['category'])} deleted: {d['name']}")
    return {"ok": True, "message": f"{d['name']} deleted"}


@router.post("/docs/{did}/restore", summary="Undo a document delete")
async def doc_restore(did: str, user=Depends(front)):
    d = await get_doc(did, user)
    await db.family_docs.update_one({"id": did}, {"$set": {"deleted_at": None}})
    await log(d["family_id"], user["name"], f"{doc_word(d['category'])} restored: {d['name']}")
    return {"ok": True, "message": f"{d['name']} restored"}
