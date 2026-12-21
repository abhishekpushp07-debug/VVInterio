"""VVC1 — Customers inside Veena Vatika. A VV customer is a normal family (db.projects kind=family) with project_scope = the VV site id; these
endpoints reuse the family engine (families.py create / patch / add flat / delete / restore / present) and add only what VV needs: stage + log,
notes / contact log, one owner family per VV flat with Move here + Undo, unlink + Undo, attachments in object storage, adopt into VV. No prices."""
import re
import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends, File, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

import families as fam
import vv1
from core import AppError, db, now_iso
from routes_calc import mask
from routes_studio import roles_only
from sim1 import LIVE

router = APIRouter(prefix="/api/vv", tags=["VVC1 Veena Vatika customers"])
STAGES = ["Lead", "Visit booked", "Presented", "Confirmed", "Handover"]
LOG_KINDS = {"note": "Note", "call": "Call", "visit": "Visit", "whatsapp": "WhatsApp", "email": "Email"}
EDIT = ("Owner", "Consultant", "Front desk")  # a Sales Manager is a Consultant with the sales_manager flag
view = roles_only(["Owner", "Consultant", "Front desk", "Designer", "Estimator"], "Families of Veena Vatika are for the owner, consultants, front desk, designers and estimators")
edit = roles_only(list(EDIT), "Only the owner, consultants, sales managers or front desk can change customers")
FILE_TYPES = {"application/pdf": "pdf", "image/jpeg": "jpg", "image/png": "png", "image/webp": "webp", "image/heic": "heic"}
MAX_FILE = 20 * 1024 * 1024


def can_edit(user):
    return user.get("role") in EDIT


def can_move(user):
    return user.get("role") == "Owner" or bool(user.get("sales_manager"))


def mover(user):
    if not can_move(user):
        raise AppError(403, "Only the Owner or a Sales Manager can do this")


async def site_of(pid=None):
    s = await vv1.project(pid) if pid else await vv1.main_project()
    if not s:
        raise AppError(404, "Veena Vatika hasn't been created yet")
    return s


async def flat_names(ids):
    """unit id → {name 'Olive 116', code, tower_id, tower}."""
    units = [u async for u in db.units.find({"id": {"$in": list(ids)}}, {"_id": 0, "id": 1, "number": 1, "tower_id": 1, "label": 1, "model_id": 1})]
    towers = {t["id"]: t["name"] async for t in db.towers.find({"id": {"$in": list({u.get("tower_id") for u in units})}}, {"_id": 0, "id": 1, "name": 1})}
    models = {m["id"]: m["name"] async for m in db.models.find({"id": {"$in": [u["model_id"] for u in units if u.get("model_id")]}, "deleted_at": None}, {"_id": 0, "id": 1, "name": 1})}
    return {u["id"]: {"name": f"{towers.get(u.get('tower_id'), '')} {u.get('number') or u['label']}".strip(), "code": u.get("number"), "tower_id": u.get("tower_id"),
                      "tower": towers.get(u.get("tower_id")), "model": models.get(u.get("model_id"))} for u in units}


async def customer(fid):
    f = await db.projects.find_one({"id": fid, "kind": "family"}, {"_id": 0})
    if not f or not f.get("project_scope"):
        raise AppError(404, "Family not found in Veena Vatika")
    return f


async def owner_of(unit_id, but=None):
    q = {"kind": "family", "flats.unit_id": unit_id, **({"id": {"$ne": but}} if but else {})}
    return await db.projects.find_one(q, {"_id": 0, "id": 1, "name": 1, "project_scope": 1})


async def place_of(f):
    """Where a family belongs, for the duplicate-phone message: its VV project, else its first flat's project."""
    if f.get("project_scope"):
        s = await db.sites.find_one({"id": f["project_scope"]}, {"_id": 0, "name": 1})
        return (s or {}).get("name") or "Veena Vatika"
    fl = (f.get("flats") or [{}])[0]
    return (fl.get("project") or {}).get("name") or "no project yet"


async def dup_phone(mob, but=None):
    d = await db.projects.find_one({"kind": "family", "family.mobile": mob, **({"id": {"$ne": but}} if but else {})}, {"_id": 0, "id": 1, "name": 1, "flats": 1, "project_scope": 1})
    if d:
        where = await place_of(d)
        raise AppError(409, f"This phone belongs to {d['name']} ({where})", code="duplicate_phone",
                       fields=[f"existing:{d['id']}", f"vv:{d.get('project_scope') or ''}", f"name:{d['name']}", f"place:{where}"])


def phone(v):
    d = re.sub(r"\D", "", v or "")
    mob = d[2:] if len(d) == 12 and d.startswith("91") else d[1:] if len(d) == 11 and d.startswith("0") else d  # +91 / 0 prefixes; an 11-digit typo is refused
    if not re.fullmatch(r"[6-9]\d{9}", mob):
        raise AppError(400, "Enter a valid 10-digit mobile number", fields=["mobile"])
    return mob


class MemberIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    relation: str = Field(default="", max_length=40)
    phone: str = Field(default="", max_length=20)
    email: str = Field(default="", max_length=120)
    primary: bool = False


def members_of(rows, mob):
    out = []
    for m in rows:
        if not m.name.strip():
            raise AppError(400, "Every member needs a name", fields=["members"])
        if m.phone and not re.fullmatch(r"[6-9]\d{9}", re.sub(r"\D", "", m.phone)[-10:]):
            raise AppError(400, f"{m.name}: enter a valid 10-digit mobile number", fields=["members"])
        if m.email and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", m.email.strip()):
            raise AppError(400, f"{m.name}: enter a valid email", fields=["members"])
        out.append({"name": " ".join(m.name.split()), "relation": m.relation.strip(), "decision_maker": m.primary, "phone": re.sub(r"\D", "", m.phone)[-10:] if m.phone else "",
                    "email": m.email.strip(), "primary": m.primary})
    if sum(m["primary"] for m in out) > 1:
        raise AppError(400, "Choose one primary contact", fields=["members"])
    return out


# ---------- list ----------
def vvc2_due(nx):
    import vvc2
    return vvc2.due(nx)


def stage_of(f):
    return (f.get("vv") or {}).get("stage") or "Lead"


@router.get("/customers", summary="VVC1: Customers of Veena Vatika (search name / phone / flat code; filter tower, stage) — masked phones, no prices")
async def customers(project: Optional[str] = None, q: str = "", tower: Optional[str] = None, stage: Optional[str] = None, user=Depends(view)):
    s = await site_of(project)
    rows = [f async for f in db.projects.find({"kind": "family", "project_scope": s["id"], "archived": {"$ne": True}},
                                              {"_id": 0, "id": 1, "ref": 1, "name": 1, "family.mobile": 1, "family.members": 1, "flats.unit_id": 1, "vv.stage": 1, "vv.next": 1, "updated_at": 1})]
    names = await flat_names({fl["unit_id"] for f in rows for fl in f.get("flats") or []})
    out = []
    for f in rows:
        fl = [names[x["unit_id"]] | {"unit_id": x["unit_id"]} for x in f.get("flats") or [] if x["unit_id"] in names]
        out.append({"id": f["id"], "ref": f.get("ref"), "name": f["name"], "phone": mask(f["family"]["mobile"]), "_mob": f["family"]["mobile"], "stage": stage_of(f),
                    "members": len(f["family"].get("members") or []), "flats": [{"unit_id": x["unit_id"], "name": x["name"], "tower_id": x["tower_id"]} for x in fl],
                    "updated_at": f.get("updated_at"), "next": (f.get("vv") or {}).get("next"), "due": vvc2_due((f.get("vv") or {}).get("next"))})
    if tower:
        out = [r for r in out if any(x["tower_id"] == tower for x in r["flats"])]
    counts = {st: sum(r["stage"] == st for r in out) for st in STAGES}
    if stage:
        out = [r for r in out if r["stage"] == stage]
    t = " ".join(q.lower().split())
    if t:
        digits = re.sub(r"\D", "", t)
        out = [r for r in out if t in f"{r['name']} {r['ref']}".lower() or any(t in x["name"].lower() or t == (x["name"].split()[-1] or "").lower() for x in r["flats"])
               or (len(digits) >= 4 and digits == t.replace(" ", "") and digits in r["_mob"])]
    out.sort(key=lambda r: r.get("updated_at") or "", reverse=True)
    towers = [{"id": x["id"], "name": x["name"]} async for x in db.towers.find({"site_id": s["id"], "vv1": True, **LIVE}, {"_id": 0, "id": 1, "name": 1}).sort("seq", 1)]
    return {"project": {"id": s["id"], "name": s["name"]}, "customers": [{k: v for k, v in r.items() if k != "_mob"} for r in out], "shown": len(out), "counts": counts,
            "total": len(rows), "stages": STAGES, "towers": towers, "can_edit": can_edit(user), "can_move": can_move(user), "is_owner": user.get("role") == "Owner",
            "towers_access": user.get("role") in ("Owner", "Designer", "Consultant", "Front desk")}


# ---------- add ----------
class CustomerIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    mobile: str
    members: List[MemberIn] = Field(default_factory=list)
    unit_id: Optional[str] = None
    move: bool = False


@router.post("/projects/{pid}/customers", summary="VVC1: Add customer — a VV-scoped family (the same family engine); a phone already on any family → 409 with that family")
async def add_customer(pid: str, b: CustomerIn, user=Depends(edit)):
    s = await site_of(pid)
    if not b.name.strip():
        raise AppError(400, "Enter the family name", fields=["name"])
    mob = phone(b.mobile)
    await dup_phone(mob)
    rich = members_of(b.members, mob)
    if b.unit_id:
        await flat_in(s["id"], b.unit_id)
        await owned_check(b.unit_id, None, b.move, user)
    f = await fam.create_family(fam.FamilyIn(name=b.name, mobile=mob, members=[fam.Member(name=m["name"], relation=m["relation"], decision_maker=m["primary"]) for m in rich]), user)
    at = now_iso()
    await db.projects.update_one({"id": f["id"]}, {"$set": {"project_scope": s["id"], "family.members": rich,
                                                            "vv": {"stage": "Lead", "stage_log": [{"stage": "Lead", "from": None, "by": user["name"], "at": at}], "log": [], "files": []}}})
    undo = None
    if b.unit_id:
        undo = await connect(f["id"], b.unit_id, b.move, user)
    return {**await profile_of(f["id"], user), "undo": undo}


# ---------- profile ----------
async def profile_of(fid, user):
    f = await fam.family(fid, user)
    if not f.get("project_scope"):
        raise AppError(404, "Family not found in Veena Vatika")
    names = await flat_names([x["unit_id"] for x in f.get("flats") or []])
    vv = f.get("vv") or {}
    members = f["family"].get("members") or []
    primary = next((m for m in members if m.get("primary")), None)
    timeline = [t for t in f.get("timeline") or [] if not t["text"].startswith(fam.MONEY_EVENTS)]
    confirmed = await has_confirmed(f)
    s = await db.sites.find_one({"id": f["project_scope"]}, {"_id": 0, "id": 1, "name": 1})
    if not can_edit(user):  # view-only roles see masked phones, as in the list
        members = [{**m, "phone": mask(m["phone"]) if m.get("phone") else ""} for m in members]
        primary = primary and {**primary, "phone": mask(primary["phone"]) if primary.get("phone") else ""}
        f["family"] = {**f["family"], "mobile": mask(f["family"]["mobile"])}
    return {"id": f["id"], "ref": f.get("ref"), "name": f["name"], "family_name": f["family"]["name"], "phone": f["family"]["mobile"], "members": members,
            "primary": primary or {"name": f["family"]["name"], "phone": f["family"]["mobile"], "relation": "", "email": ""},
            "stage": vv.get("stage") or "Lead", "stages": STAGES, "stage_log": vv.get("stage_log") or [], "log": list(reversed(vv.get("log") or [])), "log_kinds": LOG_KINDS,
            "files": [{k: x[k] for k in ("id", "name", "mime", "size", "by", "at")} for x in vv.get("files") or []],
            "flats": [{"unit_id": x["unit_id"], **names.get(x["unit_id"], {"name": x.get("label"), "code": None, "tower_id": None, "tower": None})} for x in f.get("flats") or []],
            "next": vv.get("next") and {**vv["next"], "due": vvc2_due(vv["next"])}, "timeline": timeline[-30:][::-1], "archived": bool(f.get("archived")), "confirmed": confirmed, "project": s,
            "can_edit": can_edit(user), "can_move": can_move(user), "is_owner": user.get("role") == "Owner", "can_present": user.get("role") in ("Owner", "Consultant", "Front desk", "Designer")}


async def has_confirmed(f):
    return bool(await db.pre5_versions.find_one({"family_id": f["id"]}, {"_id": 1})) or any((s or {}).get("versions") for s in (f.get("sels") or {}).values())


@router.get("/customers/{fid}", summary="VVC1: customer profile — members + primary contact, stage + log, notes / contact log, connected flats, attachments (no prices)")
async def get_customer(fid: str, user=Depends(view)):
    await customer(fid)
    return await profile_of(fid, user)


class CustomerPatch(BaseModel):
    name: Optional[str] = Field(default=None, max_length=80)
    mobile: Optional[str] = None
    members: Optional[List[MemberIn]] = None


@router.patch("/customers/{fid}", summary="VVC1: edit name, primary phone (duplicate check) and members (name, relation, phone, email, one primary)")
async def patch_customer(fid: str, b: CustomerPatch, user=Depends(edit)):
    f = await customer(fid)
    if b.mobile is not None:
        mob = phone(b.mobile)
        if mob != f["family"]["mobile"]:
            await dup_phone(mob, but=fid)
    if b.name is not None or b.mobile is not None:
        await fam.patch_family(fid, fam.FamilyPatch(name=b.name, mobile=b.mobile), user)
    if b.members is not None:
        await db.projects.update_one({"id": fid}, {"$set": {"family.members": members_of(b.members, f["family"]["mobile"]), "updated_at": now_iso()}})
        await fam.log(fid, user["name"], "Updated members")
    return await profile_of(fid, user)


class StageIn(BaseModel):
    stage: str


@router.post("/customers/{fid}/stage", summary="VVC1: change stage (Lead → Visit booked → Presented → Confirmed → Handover) — logged with who / when")
async def set_stage(fid: str, b: StageIn, user=Depends(edit)):
    f = await customer(fid)
    if b.stage not in STAGES:
        raise AppError(400, "Choose " + ", ".join(STAGES), fields=["stage"])
    was = stage_of(f)
    if was != b.stage:
        await db.projects.update_one({"id": fid}, {"$set": {"vv.stage": b.stage, "updated_at": now_iso()}, "$unset": {"vv.auto_visit": ""},
                                                   "$push": {"vv.stage_log": {"stage": b.stage, "from": was, "by": user["name"], "at": now_iso()}}})
        await fam.log(fid, user["name"], f"Stage {was} → {b.stage}")
    return await profile_of(fid, user)


class LogIn(BaseModel):
    kind: str = "note"
    text: str = Field(min_length=1, max_length=2000)


@router.post("/customers/{fid}/log", summary="VVC1: add a note or a contact entry (call, visit, WhatsApp, email) — saved with author and time")
async def add_log(fid: str, b: LogIn, user=Depends(edit)):
    await customer(fid)
    if b.kind not in LOG_KINDS or not b.text.strip():
        raise AppError(400, "Write something and pick note, call, visit, WhatsApp or email", fields=["text"])
    e = {"id": uuid.uuid4().hex[:12], "kind": b.kind, "text": b.text.strip(), "by": user["name"], "at": now_iso()}
    await db.projects.update_one({"id": fid}, {"$push": {"vv.log": e}, "$set": {"updated_at": e["at"]}})
    return e


# ---------- flats ----------
async def flat_in(pid, unit_id):
    u = await db.units.find_one({"id": unit_id, "site_id": pid, **LIVE}, {"_id": 0, "id": 1})
    if not u:
        raise AppError(404, "That flat isn't in this Veena Vatika project", fields=["unit_id"])


async def owned_check(unit_id, fid, move, user):
    o = await owner_of(unit_id, but=fid)
    if o and not move:
        n = (await flat_names([unit_id]))[unit_id]["name"]
        raise AppError(409, f"{n} belongs to {o['name']}" + (" — Move here?" if can_move(user) else " — only the Owner or a Sales Manager can move it"),
                       code="flat_owned", fields=[f"owner:{o['id']}", f"name:{o['name']}", f"can_move:{int(can_move(user))}"])
    if o and move:
        mover(user)
    return o


async def connect(fid, unit_id, move, user):
    o = await owned_check(unit_id, fid, move, user)
    undo = None
    if o:
        n = (await flat_names([unit_id]))[unit_id]["name"]
        await db.projects.update_one({"id": o["id"]}, {"$pull": {"flats": {"unit_id": unit_id}}, "$set": {"updated_at": now_iso()}})
        await fam.log(o["id"], user["name"], f"Flat {n} moved to another family")
        undo = {"kind": "move", "unit_id": unit_id, "from": o["id"], "from_name": o["name"]}
    try:
        await fam.add_flat(fid, fam.FlatAdd(unit_id=unit_id), user)
    except Exception:
        if o:  # Move here must never leave the flat with no family
            await db.projects.update_one({"id": o["id"]}, {"$push": {"flats": await fam.flat_brief(unit_id)}})
        raise
    return undo or {"kind": "connect", "unit_id": unit_id}


class FlatIn(BaseModel):
    unit_id: str
    move: bool = False


@router.post("/customers/{fid}/flats", summary="VVC1: connect a flat (tower → flat). One owner family per flat: an owned flat → 409 'belongs to … — Move here?'; move=true (Owner / Sales Manager) moves it")
async def connect_flat(fid: str, b: FlatIn, user=Depends(edit)):
    f = await customer(fid)
    await flat_in(f["project_scope"], b.unit_id)
    if any(x["unit_id"] == b.unit_id for x in f.get("flats") or []):
        raise AppError(409, "This flat is already on this family", fields=["unit_id"])
    undo = await connect(fid, b.unit_id, b.move, user)
    return {**await profile_of(fid, user), "undo": undo}


@router.post("/customers/{fid}/flats/{unit_id}/unlink", summary="VVC1: unlink a flat (Undo = connect it again)")
async def unlink_flat(fid: str, unit_id: str, user=Depends(edit)):
    f = await customer(fid)
    if not any(x["unit_id"] == unit_id for x in f.get("flats") or []):
        raise AppError(404, "This flat isn't on this family")
    n = (await flat_names([unit_id])).get(unit_id, {}).get("name", "flat")
    await db.projects.update_one({"id": fid}, {"$pull": {"flats": {"unit_id": unit_id}}, "$set": {"updated_at": now_iso()}})
    await fam.log(fid, user["name"], f"Unlinked flat {n}")
    return {**await profile_of(fid, user), "undo": {"kind": "unlink", "unit_id": unit_id}}


class UndoMove(BaseModel):
    back_to: str


@router.post("/customers/{fid}/flats/{unit_id}/undo-move", summary="VVC1: Undo a Move here — the flat goes back to the family it came from")
async def undo_move(fid: str, unit_id: str, b: UndoMove, user=Depends(edit)):
    mover(user)
    f = await customer(fid)
    back = await db.projects.find_one({"id": b.back_to, "kind": "family"}, {"_id": 0, "id": 1, "flats": 1})
    if not back or not any(x["unit_id"] == unit_id for x in f.get("flats") or []):
        raise AppError(409, "This move can't be undone any more")
    await db.projects.update_one({"id": fid}, {"$pull": {"flats": {"unit_id": unit_id}}, "$set": {"updated_at": now_iso()}})
    await fam.add_flat(back["id"], fam.FlatAdd(unit_id=unit_id), user)
    await fam.log(fid, user["name"], "Undid a flat move")
    return await profile_of(fid, user)


@router.get("/projects/{pid}/flat-picker", summary="VVC1: tower → flat picker (search by flat code) with each flat's owner family")
async def flat_picker(pid: str, tower: Optional[str] = None, q: str = "", user=Depends(view)):
    s = await site_of(pid)
    f = {"site_id": s["id"], **LIVE, **({"tower_id": tower} if tower else {})}
    units = [u async for u in db.units.find(f, {"_id": 0, "id": 1, "number": 1, "tower_id": 1}).limit(800)]
    t = vv1.norm(q) if q.strip() else ""
    units = [u for u in units if not t or t in vv1.norm(u.get("number") or "")]
    units.sort(key=lambda u: (len(u.get("number") or ""), u.get("number") or ""))
    units = units[:80]
    names = await flat_names([u["id"] for u in units])
    owners = {}
    async for x in db.projects.find({"kind": "family", "flats.unit_id": {"$in": [u["id"] for u in units]}}, {"_id": 0, "id": 1, "name": 1, "flats.unit_id": 1, "project_scope": 1}):
        for fl in x.get("flats") or []:
            owners.setdefault(fl["unit_id"], {"id": x["id"], "name": x["name"], "vv": bool(x.get("project_scope"))})
    towers = [{"id": x["id"], "name": x["name"]} async for x in db.towers.find({"site_id": s["id"], "vv1": True, **LIVE}, {"_id": 0, "id": 1, "name": 1}).sort("seq", 1)]
    return {"flats": [{"unit_id": u["id"], **names[u["id"]], "owner": owners.get(u["id"])} for u in units], "towers": towers}


@router.get("/units/{unit_id}/customer", summary="VVC1: the VV flat dialog — its owner family (Open profile) or none (Connect customer)")
async def unit_customer(unit_id: str, user=Depends(view)):
    u = await db.units.find_one({"id": unit_id, **LIVE}, {"_id": 0, "id": 1, "site_id": 1})
    if not u:
        raise AppError(404, "Flat not found")
    o = await db.projects.find_one({"kind": "family", "flats.unit_id": unit_id}, {"_id": 0, "id": 1, "name": 1, "project_scope": 1, "vv.stage": 1})
    return {"unit_id": unit_id, "project": u["site_id"], "name": (await flat_names([unit_id]))[unit_id]["name"],
            "family": o and {"id": o["id"], "name": o["name"], "vv": bool(o.get("project_scope")), "stage": stage_of(o)}, "can_edit": can_edit(user)}


# ---------- delete / archive / adopt ----------
@router.post("/customers/{fid}/delete", summary="VVC1: delete a customer (Owner / Sales Manager; soft, Undo = restore). Refused once it has a confirmed book")
async def delete_customer(fid: str, user=Depends(edit)):
    mover(user)
    f = await customer(fid)
    if await has_confirmed(f):
        raise AppError(409, "Has a confirmed book — archive instead")
    return await fam.delete_family(fid, user)


@router.post("/customers/{fid}/restore", summary="VVC1: Undo a customer delete")
async def restore_customer(fid: str, user=Depends(edit)):
    mover(user)
    f = await db.projects.find_one({"id": fid, "kind": "family_deleted"}, {"_id": 0, "project_scope": 1})
    if not f or not f.get("project_scope"):
        raise AppError(404, "Deleted family not found")
    return await fam.restore_family(fid, user)


class ArchiveIn(BaseModel):
    archived: bool


@router.post("/customers/{fid}/archive", summary="VVC1: archive / unarchive a customer (Owner / Sales Manager)")
async def archive_customer(fid: str, b: ArchiveIn, user=Depends(edit)):
    mover(user)
    f = await db.projects.find_one({"id": fid, "kind": "family", "project_scope": {"$exists": True}}, {"_id": 0, "id": 1})
    if not f:
        raise AppError(404, "Family not found in Veena Vatika")
    await fam.patch_family(fid, fam.FamilyPatch(archived=b.archived), user)
    return {"ok": True, "archived": b.archived}


@router.get("/projects/{pid}/adoptable", summary="VVC1 Owner: families outside Veena Vatika to move in (search name / phone / ref)")
async def adoptable(pid: str, q: str = "", user=Depends(vv1.owner)):
    await site_of(pid)
    t = q.strip()
    if len(t) < 2:
        return {"families": []}
    rx = {"$regex": re.escape(t), "$options": "i"}
    digits = re.sub(r"\D", "", t)
    ors = [{"name": rx}, {"ref": rx}] + ([{"family.mobile": {"$regex": re.escape(digits)}}] if len(digits) >= 4 else [])
    rows = [x async for x in db.projects.find({"kind": "family", "project_scope": {"$exists": False}, "$or": ors}, {"_id": 0, "id": 1, "name": 1, "ref": 1, "family.mobile": 1, "flats.label": 1}).limit(20)]
    return {"families": [{"id": x["id"], "name": x["name"], "ref": x.get("ref"), "phone": mask(x["family"]["mobile"]), "flats": [y["label"] for y in x.get("flats") or []]} for x in rows]}


class AdoptIn(BaseModel):
    family_id: str


@router.post("/projects/{pid}/customers/adopt", summary="VVC1 Owner: move an existing family into Veena Vatika — sets its scope only (Undo = /customers/{fid}/unadopt)")
async def adopt(pid: str, b: AdoptIn, user=Depends(vv1.owner)):
    s = await site_of(pid)
    f = await db.projects.find_one({"id": b.family_id, "kind": "family"}, {"_id": 0, "id": 1, "name": 1, "project_scope": 1})
    if not f:
        raise AppError(404, "Family not found")
    if f.get("project_scope"):
        raise AppError(409, f"{f['name']} is already in Veena Vatika")
    await db.projects.update_one({"id": f["id"]}, {"$set": {"project_scope": s["id"]}})
    await db.vvc1_adopted.update_one({"family_id": f["id"]}, {"$set": {"family_id": f["id"], "site_id": s["id"], "at": now_iso(), "by": user["name"],
                                                                        "flats": [x["unit_id"] for x in (await fam.get_family(f["id"])).get("flats") or []]}}, upsert=True)
    await fam.log(f["id"], user["name"], f"Moved into {s['name']}")
    return {"ok": True, "id": f["id"], "name": f["name"], "message": f"{f['name']} moved into {s['name']}"}


@router.post("/customers/{fid}/unadopt", summary="VVC1 Owner: Undo a move into Veena Vatika (the family goes back to Families)")
async def unadopt(fid: str, user=Depends(vv1.owner)):
    f = await customer(fid)
    a = await db.vvc1_adopted.find_one({"family_id": fid}, {"_id": 0})
    if not a:
        raise AppError(409, "This family was created in Veena Vatika — it can't be moved back to Families")
    added = [x["unit_id"] for x in f.get("flats") or [] if x["unit_id"] not in a["flats"]]
    if added:
        n = ", ".join(v["name"] for v in (await flat_names(added)).values())
        raise AppError(409, f"Unlink {n} first — flats connected in Veena Vatika stay in Veena Vatika")
    await db.projects.update_one({"id": fid}, {"$unset": {"project_scope": ""}})
    await db.vvc1_adopted.delete_one({"family_id": fid})
    await fam.log(fid, user["name"], "Moved back to Families")
    return {"ok": True, "id": fid, "name": f["name"]}


# ---------- attachments (object storage) ----------
@router.post("/customers/{fid}/files", summary="VVC1: attach a PDF or photo (≤ 20 MB) — stored in object storage, never Base64 in the database")
async def add_file(fid: str, file: UploadFile = File(...), user=Depends(edit)):
    from storage import put_object
    await customer(fid)
    data = await file.read()
    mime = (file.content_type or "").split(";")[0]
    ext = FILE_TYPES.get(mime)
    if not ext:
        raise AppError(400, "Attach a PDF, JPG, PNG, WebP or HEIC file", fields=["file"])
    if not data or len(data) > MAX_FILE:
        raise AppError(400, "Files can be up to 20 MB", fields=["file"])
    xid = uuid.uuid4().hex[:12]
    path = f"vvc1/{fid}/{xid}.{ext}"
    await run_in_threadpool(put_object, path, data, mime)
    x = {"id": xid, "name": (file.filename or f"file.{ext}")[:120], "mime": mime, "size": len(data), "path": path, "by": user["name"], "at": now_iso()}
    await db.projects.update_one({"id": fid}, {"$push": {"vv.files": x}, "$set": {"updated_at": x["at"]}})
    await fam.log(fid, user["name"], f"Attached {x['name']}")
    return {k: x[k] for k in ("id", "name", "mime", "size", "by", "at")}


@router.get("/customers/{fid}/files/{xid}", summary="VVC1: open an attachment inline")
async def get_file(fid: str, xid: str, user=Depends(view)):
    from storage import get_object
    f = await customer(fid)
    x = next((y for y in (f.get("vv") or {}).get("files") or [] if y["id"] == xid), None)
    if not x:
        raise AppError(404, "Attachment not found")
    data, _ = await run_in_threadpool(get_object, x["path"])
    return Response(content=data, media_type=x["mime"], headers={"Content-Disposition": f'inline; filename="{re.sub(r"[^A-Za-z0-9._ -]", "_", x["name"])}"', "Cache-Control": "private, max-age=300"})


@router.delete("/customers/{fid}/files/{xid}", summary="VVC1: remove an attachment from the profile")
async def del_file(fid: str, xid: str, user=Depends(edit)):
    f = await customer(fid)
    x = next((y for y in (f.get("vv") or {}).get("files") or [] if y["id"] == xid), None)
    if not x:
        raise AppError(404, "Attachment not found")
    await db.projects.update_one({"id": fid}, {"$pull": {"vv.files": {"id": xid}}})
    await fam.log(fid, user["name"], f"Removed attachment {x['name']}")
    return {"ok": True}
