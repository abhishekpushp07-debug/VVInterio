import os
import re
import secrets
import urllib.parse
from datetime import datetime, timedelta, timezone
from typing import Optional

import httpx
from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field

from core import AppError, current_user, db, now_iso, owner_only
from routes_calc import mask
from routes_studio import roles_only
from sites import uid

router = APIRouter(prefix="/api", tags=["families, present mode, TV & films"])
staff = Depends(current_user)
front = roles_only(["Owner", "Consultant", "Front desk", "Designer"], "Only the owner, consultants, designers or front desk can manage families")
film_admin = roles_only(["Owner", "Designer"], "Only the owner or a designer can manage films")
STATUSES = ["New", "In meeting", "Selected", "Confirmed"]
CHAPTERS = ["welcome", "flat", "home", "indesign", "inspiration", "jewels", "customise", "moodboards", "review"]  # HJ3: + jewels (between Inspiration and Heart)  # INSP2: + inspiration (between Designs and Colours)
EXPIRED = "This code has expired — ask your designer for a new one"
NOT_PLAYABLE = "This video can't be played here — set it to Unlisted or Public with embedding allowed"


def ist(ts):
    return datetime.fromisoformat(ts).astimezone(timezone(timedelta(hours=5, minutes=30))).strftime("%d %b %Y, %I:%M %p IST")


async def log(fid, actor, text):
    at = now_iso()
    await db.projects.update_one({"id": fid}, {"$push": {"timeline": {"at": at, "ist": ist(at), "actor": actor, "text": text}}, "$set": {"updated_at": at}})


# ---------- families (extend the Family selections model: projects with kind=family) ----------
class Member(BaseModel):
    name: str
    relation: str = ""
    decision_maker: bool = False


class FamilyIn(BaseModel):
    name: str
    mobile: str
    city: str = ""
    unit_id: Optional[str] = None
    members: list[Member] = Field(default_factory=list)
    language: str = "EN"
    source: str = ""
    consent: bool = False
    budget_band: str = ""
    move_in: str = ""
    brief: str = ""


def display_name(name):
    n = " ".join((name or "").split())
    if not n:
        return "Guest meeting"
    return n if n.split()[-1].lower() == "family" else f"{n} family"


async def next_ref():
    c = await db.counters.find_one_and_update({"id": "family_ref"}, {"$inc": {"n": 1}}, upsert=True, return_document=True)
    return f"FS-2026-{c['n']:05d}"


async def flat_brief(unit_id):
    u = await db.units.find_one({"id": unit_id}, {"_id": 0})
    if not u:
        raise AppError(404, "Flat not found", fields=["unit_id"])
    s = await db.sites.find_one({"id": u["site_id"]}, {"_id": 0, "name": 1, "id": 1})
    lay = await db.layouts.find_one({"id": u.get("layout_id")}, {"_id": 0, "code": 1, "key": 1, "name": 1, "bhk": 1, "carpet_sqft": 1}) if u.get("layout_id") else None
    t = u.get("tower_id") and await db.towers.find_one({"id": u["tower_id"]}, {"_id": 0, "hidden": 1})
    label = u["label"].split("-", 1)[-1] if t and t.get("hidden") else u["label"]  # CUS1: a personal home shows its own name
    return {"unit_id": u["id"], "label": label, "project": s, "flat_type": lay and {"code": lay.get("code", lay["key"]), "name": lay["name"], "bhk": lay["bhk"], "carpet_sqft": lay.get("carpet_sqft")}}


async def ready_unit(unit_id):
    """HOT1 REQ-767: the flat's flat type gets its looks at once (no-op when already prepared)."""
    from looks import ready_soon
    u = await db.units.find_one({"id": unit_id}, {"_id": 0, "layout_id": 1})
    await ready_soon((u or {}).get("layout_id"))


def row(f):
    fam = f["family"]
    return {"id": f["id"], "ref": f["ref"], "name": f.get("name") or display_name(fam["name"]), "phone": mask(fam["mobile"]), "city": fam.get("city"), "status": f.get("status", "New"),
            "flats": [x["label"] for x in f.get("flats", [])], "home": f["flats"][0] and {"label": f["flats"][0]["label"], "society": (f["flats"][0].get("project") or {}).get("name"), "unit_id": f["flats"][0]["unit_id"]} if f.get("flats") else None, "archived": f.get("archived", False), "updated_at": f.get("updated_at"), "demo": bool(f.get("demo"))}


@router.post("/families", summary="New family (Consultant / Front desk / Owner / Designer); duplicate mobile → open existing")
async def create_family(b: FamilyIn, user=Depends(front)):
    mob = re.sub(r"\D", "", b.mobile)[-10:]
    if not re.fullmatch(r"[6-9]\d{9}", mob):
        raise AppError(400, "Enter a valid 10-digit mobile number", fields=["mobile"])
    if not b.name.strip():
        raise AppError(400, "Enter the family name", fields=["name"])
    dup = await db.projects.find_one({"kind": "family", "family.mobile": mob}, {"_id": 0, "id": 1, "ref": 1})
    if dup:
        raise AppError(409, f"This mobile is already registered ({dup['ref']}) — Open existing family", fields=[f"existing:{dup['id']}"])
    flats = [await flat_brief(b.unit_id)] if b.unit_id else []
    at = now_iso()
    doc = {"id": uid(), "kind": "family", "ref": await next_ref(), "name": display_name(b.name), "status": "New", "archived": False,
           "family": {**b.model_dump(exclude={"unit_id", "consent", "members"}), "name": " ".join(b.name.split()), "mobile": mob, "members": [m.model_dump() for m in b.members],
                      "consent_at": at if b.consent else None},
           "flats": flats, "rooms": {}, "timeline": [], "created_by": user["name"], "created_at": at, "updated_at": at}
    await db.projects.insert_one(dict(doc))
    if b.unit_id:
        await ready_unit(b.unit_id)
    await log(doc["id"], user["name"], f"Family created ({doc['ref']})" + (f" for {flats[0]['label']}" if flats else ""))
    return await family(doc["id"], user)


@router.get("/families", summary="Families list: search, status chips, masked phones")
async def families(q: str = "", status: Optional[str] = None, archived: bool = False, user=Depends(front)):
    f = {"kind": "family", "archived": archived, "project_scope": {"$exists": False}}  # VVC1: Veena Vatika customers are managed in VV → Customers
    if status:
        f["status"] = status
    rows = [row(x) async for x in db.projects.find(f, {"_id": 0}).sort("updated_at", -1).limit(1000)]  # REL3: 300 silently dropped the oldest families (the demo set)
    t = q.strip().lower()
    if t:
        rows = [r for r in rows if t in f"{r['ref']} {r['name']} {r['city']} {' '.join(r['flats'])}".lower() or (t.isdigit() and t in (r.get("phone") or ""))]
    import demo
    real = await demo.real_filter()
    counts = {s: await db.projects.count_documents({"kind": "family", "archived": archived, "status": s, "project_scope": {"$exists": False}, **real}) for s in STATUSES}
    vv = await db.projects.count_documents({"kind": "family", "archived": archived, "project_scope": {"$exists": True}, **real})
    return {"families": rows, "counts": counts, "statuses": STATUSES,
            "vv_hidden": {"count": vv, "text": f"{vv} Veena Vatika customer{'' if vv == 1 else 's'} {'is' if vv == 1 else 'are'} managed in Veena Vatika → Customers"} if vv else None}


@router.post("/families/{fid}/delete", summary="Owner: delete a family (soft — hidden everywhere, undo with /restore). Blocked once it has a confirmed Selection")
async def delete_family(fid: str, user=Depends(owner_only("Only the owner can delete a family"))):
    f = await get_family(fid)
    if any((s or {}).get("versions") for s in (f.get("sels") or {}).values()):
        raise AppError(400, "This family has a confirmed Selection — it can't be deleted (archive it instead)")
    await db.projects.update_one({"id": fid}, {"$set": {"kind": "family_deleted", "deleted": {"at": now_iso(), "by": user["name"]}}})
    await log(fid, user["name"], "Family deleted (soft — the owner can restore it)")
    return {"ok": True, "id": fid, "name": f.get("name"), "message": f"{f.get('name') or 'Family'} deleted"}


@router.post("/families/{fid}/restore", summary="Owner: undo a family delete")
async def restore_family(fid: str, user=Depends(owner_only("Only the owner can restore a family"))):
    f = await db.projects.find_one({"id": fid, "kind": "family_deleted"}, {"_id": 0, "family.mobile": 1, "name": 1})
    if not f:
        raise AppError(404, "Deleted family not found")
    mob = (f.get("family") or {}).get("mobile")
    if mob and await db.projects.find_one({"kind": "family", "family.mobile": mob}, {"_id": 1}):
        raise AppError(409, "Another family now uses this mobile number")
    await db.projects.update_one({"id": fid}, {"$set": {"kind": "family"}, "$unset": {"deleted": ""}})
    await log(fid, user["name"], "Family restored after delete")
    return {"ok": True, "id": fid, "message": f"{f.get('name') or 'Family'} restored"}


@router.get("/families-deleted", summary="Owner: recently deleted families (for undo)")
async def deleted_families(user=Depends(owner_only("Only the owner can see deleted families"))):
    rows = [x async for x in db.projects.find({"kind": "family_deleted"}, {"_id": 0, "id": 1, "ref": 1, "name": 1, "deleted": 1}).sort("deleted.at", -1).limit(100)]
    return {"families": rows}


async def get_family(fid):
    f = await db.projects.find_one({"id": fid, "kind": "family"}, {"_id": 0})
    if not f:
        raise AppError(404, "Family not found")
    return f


MONEY_EVENTS = ("Quotation ", "Family opened quotation", "Follow-up: ", "Payment ", "A payment was cancelled", "Deal saved", "Deal changed", "Agreement version", "Private document")


@router.get("/families/{fid}", summary="Family profile (Owner / Consultant / Front desk / Designer): members, flats with rooms, brief, private budget band, timeline")
async def family_route(fid: str, meeting: bool = False, user=Depends(front)):
    f = await family(fid, user)
    if user.get("role") not in ("Owner", "Consultant"):  # CUS2 REQ-1049: deal / payment / agreement events only for Owner + Consultants
        f["timeline"] = [t for t in f.get("timeline") or [] if not t["text"].startswith(MONEY_EVENTS)]
    if meeting:  # PRES4: the meeting screen never carries the private budget band
        f["family"] = {k: v for k, v in f["family"].items() if k != "budget_band"}
    return f


async def get_full(fid):
    return await family(fid, None)


async def family(fid: str, user=None):
    f = await get_family(fid)
    flats = []
    for fl in f.get("flats", []):
        u = await db.units.find_one({"id": fl["unit_id"]}, {"_id": 0})
        rooms = []
        if u and u.get("layout_id"):
            lay = await db.layouts.find_one({"id": u["layout_id"]}, {"_id": 0, "current_rev": 1})
            lr = await db.layout_revs.find_one({"layout_id": u["layout_id"], "rev": u.get("layout_rev") or lay["current_rev"]}, {"_id": 0, "rooms": 1})
            ov = u.get("area_overrides") or {}
            for x in sorted(lr["rooms"], key=lambda x: x["tour_order"]):
                st = (f.get("rooms") or {}).get(f"{u['id']}:{x['id']}", {})
                sz = {**(ov.get(x["id"]) or x.get("size") or {}), **{k: st[k] for k in ("L", "W") if st.get(k)}}
                rooms.append({"room_id": x["id"], "name": x.get("display_name") or x["name"], "area_type": x.get("area_type"), "L": sz.get("L"), "W": sz.get("W"),
                              "scope": st.get("scope", "in" if x.get("in_scope_default", True) else "out"), "retained": st.get("retained", ""), "member": st.get("member", "")})
        o = fl.get("overrides") or {}
        flats.append({**fl, "rooms": rooms, **({"flat_type": {**(fl.get("flat_type") or {}), **o}} if o and fl.get("flat_type") else {})})
    return {**{k: v for k, v in f.items() if k != "family"}, "family": f["family"], "flats": flats, "statuses": STATUSES}


class FamilyPatch(BaseModel):
    name: Optional[str] = None
    mobile: Optional[str] = None
    place: Optional[str] = None
    status: Optional[str] = None
    members: Optional[list[Member]] = None
    budget_band: Optional[str] = None
    move_in: Optional[str] = Field(default=None, pattern=r"^(\d{4}-(0[1-9]|1[0-2]))?$", description="YYYY-MM or empty")
    brief: Optional[str] = None
    language: Optional[str] = None
    source: Optional[str] = None
    city: Optional[str] = None
    estimate_ref: Optional[str] = None
    consent: Optional[bool] = None
    archived: Optional[bool] = None


@router.patch("/families/{fid}", summary="Edit a family (status, members, brief, budget band, move-in, language, source, consent, linked estimate, archive)")
async def patch_family(fid: str, b: FamilyPatch, user=Depends(front)):
    f = await get_family(fid)
    upd, said = {}, []
    cur = {**f["family"], "status": f.get("status"), "archived": f.get("archived", False), "consent": bool(f["family"].get("consent_at"))}
    for k, v in b.model_dump(exclude_none=True).items():
        if cur.get(k) == v or (cur.get(k) is None and v == ""):
            continue
        if k == "status":
            if v not in STATUSES:
                raise AppError(400, "Choose New, In meeting, Selected or Confirmed", fields=["status"])
            upd["status"] = v
        elif k == "archived":
            upd["archived"] = v
        elif k == "consent":
            upd["family.consent_at"] = now_iso() if v else None
        elif k == "name":  # PRES1 REQ-754: meeting edit, this family only
            if not v.strip():
                raise AppError(400, "Enter the family name", fields=["name"])
            upd.update({"family.name": " ".join(v.split()), "name": display_name(v), "guest": False})
        elif k == "mobile":
            mob = re.sub(r"\D", "", v)[-10:]
            if not re.fullmatch(r"[6-9]\d{9}", mob):
                raise AppError(400, "Enter a valid 10-digit mobile number", fields=["mobile"])
            dup = await db.projects.find_one({"kind": "family", "family.mobile": mob, "id": {"$ne": f["id"]}}, {"_id": 0, "ref": 1})
            if dup:
                raise AppError(409, f"This mobile is already registered ({dup['ref']})", fields=["mobile"])
            upd["family.mobile"] = mob
        elif k == "place":
            if v not in ("Home", "Office"):
                raise AppError(400, "Choose Home or Office", fields=["place"])
            upd["family.place"] = v
        elif k == "language" and v not in ("EN", "HI"):
            raise AppError(400, "Language is EN or HI", fields=["language"])
        elif k == "estimate_ref":
            if v and not await db.estimates.find_one({"$or": [{"ref": v}, {"id": v}]}, {"_id": 1}):
                raise AppError(404, "Estimate not found", fields=["estimate_ref"])
            upd["family.estimate_ref"] = v
        else:
            upd[f"family.{k}"] = v
        said.append(("Archived" if v else "Restored") if k == "archived" else f"Status → {v}" if k == "status" else
                    ("Consent recorded" if v else "Consent withdrawn") if k == "consent" else {"budget_band": "budget band", "move_in": "move-in month", "estimate_ref": "linked estimate"}.get(k, k.replace("_", " ")))
    if upd:
        await db.projects.update_one({"id": f["id"]}, {"$set": upd})
        if upd.get("status") == "New":  # HOT1 REQ-774: back to New ends the open meeting (status stays New)
            async for s in db.present_sessions.find({"family_id": f["id"], "ended_at": None}, {"_id": 0, "id": 1}):
                await end_present(s["id"], user)
        plain = [x for x in said if x[0].islower()]
        await log(f["id"], user["name"], " · ".join([x for x in said if not x[0].islower()] + (["Updated " + ", ".join(plain)] if plain else [])))
    return await family(fid, user)


class RoomIn(BaseModel):
    unit_id: str
    room_id: str
    scope: Optional[str] = None
    retained: Optional[str] = None
    member: Optional[str] = None
    L: Optional[float] = Field(default=None, ge=2, le=80, description="PRES1: this family's room length (ft); the Master flat is untouched")
    W: Optional[float] = Field(default=None, ge=2, le=80)


@router.patch("/families/{fid}/rooms", summary="Per-room scope (in / deferred / out), retained furniture and member → room")
async def patch_room(fid: str, b: RoomIn, user=Depends(front)):
    await get_family(fid)
    if b.scope is not None and b.scope not in ("in", "deferred", "out"):
        raise AppError(400, "Scope is in, deferred or out", fields=["scope"])
    key = f"rooms.{b.unit_id}:{b.room_id}"
    upd = {f"{key}.{k}": v for k, v in b.model_dump(exclude={"unit_id", "room_id"}, exclude_none=True).items()}
    await db.projects.update_one({"id": fid}, {"$set": upd})
    out = await family(fid, user)
    name = next((r["name"] for fl in out["flats"] if fl["unit_id"] == b.unit_id for r in fl["rooms"] if r["room_id"] == b.room_id), b.room_id)
    words = {"scope": {"in": "In scope", "deferred": "Later", "out": "Out of scope"}}
    bits = [words.get(k.split(".")[-1], {}).get(v) or (f"retained: {v or '—'}" if k.endswith("retained") else f"{k[-1]} {v} ft" if k[-2:] in (".L", ".W") else f"used by {v or '—'}")
            for k, v in upd.items()]
    await log(fid, user["name"], f"{name}: " + ", ".join(bits))
    return await get_full(fid)


class FlatAdd(BaseModel):
    unit_id: str


@router.post("/families/{fid}/flats", summary="Add another flat to the family")
async def add_flat(fid: str, b: FlatAdd, user=Depends(front)):
    f = await get_family(fid)
    if any(x["unit_id"] == b.unit_id for x in f.get("flats", [])):
        raise AppError(409, "This flat is already on the family", fields=["unit_id"])
    fl = await flat_brief(b.unit_id)
    await db.projects.update_one({"id": fid}, {"$push": {"flats": fl}})
    await ready_unit(b.unit_id)
    await log(fid, user["name"], f"Added flat {fl['label']}")
    return await family(fid, user)


# ---------- present mode ----------
class PresentPatch(BaseModel):
    chapter: Optional[str] = None
    show_prices: Optional[bool] = None
    phone_only: Optional[bool] = None
    unit_id: Optional[str] = None
    focus: Optional[dict] = Field(default=None, description="What the tablet is looking at: theme, style_id, room_id, item_key (TV follows)")
    viewer: Optional[dict] = Field(default=None, description="Shared image viewer on the tablet: {asset_id, caption, label} mirrored on the TV; {} closes it")
    tour: Optional[dict] = Field(default=None, description="FM1 Show on TV: {tour_id, room} opens that walkthrough full screen on the TV; {} closes it")
    sub: Optional[str] = Field(default=None, pattern="^(designs|inspiration|vibe|rooms|colours|vibeboard|home|pattern|specific|inspirational|woa|hub|items)$", description="PRE1: InDesign sub-tab; PRE3: Inspiration tab (TV follows)")
    walk: Optional[str] = Field(default=None, pattern="^(auto|gallery|fallback|unavailable)$", description="PRE1: Welcome / Your home walkthrough mode (TV follows)")
    gal: Optional[dict] = Field(default=None, description="GAL1: Your home player {i, tab photos|2d|3d, page, orbit} (TV follows)")


async def session(sid):
    s = await db.present_sessions.find_one({"id": sid}, {"_id": 0})
    if not s:
        raise AppError(404, "Presentation not found")
    return s


async def _open_session(fid, s):
    """Exactly one open meeting per family, even under double taps: `open_key` is unique while a meeting is open (cleared when it ends)."""
    from pymongo.errors import DuplicateKeyError
    for _ in range(2):
        try:
            await db.present_sessions.insert_one({**s, "open_key": fid})
            return s
        except DuplicateKeyError:
            got = await db.present_sessions.find_one({"family_id": fid, "ended_at": None}, {"_id": 0})
            if got:
                return got
            await db.present_sessions.update_many({"open_key": fid, "ended_at": {"$ne": None}}, {"$unset": {"open_key": ""}})  # ended elsewhere without clearing
    raise AppError(409, "Couldn't start the meeting — please try again")


@router.post("/families/{fid}/present", summary="Start or resume Present mode for a family (resumes the last chapter)")
async def start_present(fid: str, user=Depends(front), unit_id: Optional[str] = None):
    f = await get_family(fid)
    for fl in f.get("flats") or []:
        await ready_unit(fl["unit_id"])
    s = await db.present_sessions.find_one({"family_id": fid, "ended_at": None}, {"_id": 0})
    if not s:
        last = await db.present_sessions.find_one({"family_id": fid}, {"_id": 0, "chapter": 1}, sort=[("started_at", -1)])
        s = {"id": uid(), "family_id": fid, "chapter": (last or {}).get("chapter", "welcome"), "show_prices": False, "phone_only": False,
             "unit_id": unit_id or (f.get("flats") or [{}])[0].get("unit_id"), "visited": [], "seq": 1, "started_at": now_iso(), "ended_at": None, "by": user["name"]}
        got = await _open_session(fid, s)
        if got["id"] != s["id"]:  # a double tap: the other request already opened it
            import pres4
            return await pres4.session_out(got, user)
        if f.get("status") == "New":
            await db.projects.update_one({"id": fid}, {"$set": {"status": "In meeting"}})
        await log(fid, user["name"], "Meeting started (Present mode)")
    if s.get("chapter") == "moodboards":  # PRE1: old saved Colours meetings reopen on InDesign → Colours
        s.update(chapter="indesign", sub="colours")
        await db.present_sessions.update_one({"id": s["id"]}, {"$set": {"chapter": "indesign", "sub": "colours"}, "$inc": {"seq": 1}})
    import pres4
    return await pres4.session_out(s, user)


@router.get("/present/{sid}", summary="Read a presentation (to resume it, or to see that it has ended)")
async def get_present(sid: str, user=Depends(front)):
    import pres4
    s = await session(sid)
    if s.get("chapter") == "moodboards" and not s.get("ended_at"):  # PRE1: Colours lives in InDesign → Colours; old saved meetings reopen there
        await db.present_sessions.update_one({"id": sid}, {"$set": {"chapter": "indesign", "sub": "colours"}, "$inc": {"seq": 1}})
        s = await session(sid)
    return await pres4.session_out(s, user)


@router.patch("/present/{sid}", summary="Move to a chapter / toggle Show prices / phone-only (TV follows)")
async def patch_present(sid: str, b: PresentPatch, user=Depends(front)):
    s = await session(sid)
    if s.get("ended_at"):
        raise AppError(409, "This meeting has ended")
    upd = b.model_dump(exclude_none=True)
    import pres4
    if upd.get("show_prices") and not await pres4.can_show(user):  # PRES4 REQ-848/849 (switching it off is always allowed)
        raise AppError(403, "Prices are not shown in meetings")
    if "viewer" in upd:  # mirror only an image id, a caption and an AI label — never prices, notes or contact details
        v = upd["viewer"] or {}
        lab = v.get("label") if v.get("label") in ("AI concept — VV Interio", "AI visualisation") else None
        ck = {"key": str(v["key"])[:200]} if v.get("key") else {}  # CARD1: which card is open, so the TV can show its ♥
        import note1
        upd["viewer"] = {"asset_id": str(v.get("asset_id"))[:64], "caption": note1.mask(str(v.get("caption") or ""))[:140], "label": lab, **ck} if v.get("asset_id") else \
            {"picture_id": str(v.get("picture_id"))[:64], "caption": str(v.get("caption") or "")[:140], "label": lab} if v.get("picture_id") else None  # ID3.12: a design picture
    if "tour" in upd:  # FM1: only a library walkthrough id + room name; the TV builds the address itself (no family data)
        v = upd["tour"] or {}
        upd["tour"] = {"tour_id": str(v.get("tour_id"))[:64], "room": str(v.get("room") or "")[:40]} if v.get("tour_id") else None
    if "gal" in upd:  # GAL1: only the photo index, plan tab / page and 3D camera
        import gal1
        upd["gal"] = gal1.clean_gal(upd["gal"])
    if upd.get("chapter") and upd["chapter"] not in CHAPTERS:
        raise AppError(400, "Unknown chapter", fields=["chapter"])
    if upd.get("chapter") == "moodboards":  # PRE1: the Colours chapter is now InDesign → Colours
        upd.update(chapter="indesign", sub="colours")
    await db.present_sessions.update_one({"id": sid}, {"$set": {**upd, "updated_at": now_iso()}, "$inc": {"seq": 1},
                                                     **({"$addToSet": {"visited": upd["chapter"]}} if upd.get("chapter") else {})})
    return await pres4.session_out(await session(sid), user)


@router.post("/present/{sid}/end", summary="End the meeting: duration + chapters to the family timeline; TV unpaired")
async def end_present(sid: str, user=Depends(front)):
    s = await session(sid)
    import pres4
    if s.get("ended_at"):
        return await pres4.session_out(s, user)
    end = now_iso()
    mins = max(1, round((datetime.fromisoformat(end) - datetime.fromisoformat(s["started_at"])).total_seconds() / 60))
    seen = list(dict.fromkeys(["welcome", *s.get("visited", []), s["chapter"]]))
    await db.present_sessions.update_one({"id": sid}, {"$set": {"ended_at": end, "minutes": mins, "visited": seen}, "$unset": {"open_key": ""}})
    await db.tv_links.update_many({"session_id": sid}, {"$set": {"revoked": True}})
    await log(s["family_id"], user["name"], f"Meeting ended — {mins} min · chapters: {', '.join(seen)}")
    return await pres4.session_out(await session(sid), user)


@router.post("/present/{sid}/tv", summary="Show on TV: a 6-digit code valid for 10 minutes")
async def tv_code(sid: str, user=Depends(front)):
    if (await session(sid)).get("ended_at"):
        raise AppError(409, "This meeting has ended")
    code = f"{secrets.randbelow(10 ** 6):06d}"
    await db.tv_links.update_many({"session_id": sid, "token": None}, {"$set": {"revoked": True}})
    exp = (datetime.now(timezone.utc) + timedelta(minutes=10)).isoformat()
    await db.tv_links.insert_one({"id": uid(), "session_id": sid, "code": code, "expires_at": exp, "token": None, "revoked": False, "created_at": now_iso()})
    return {"code": code, "expires_at": exp, "minutes": 10}


@router.post("/present/{sid}/tv/end", summary="End the TV session (TV returns to the pairing screen)")
async def tv_end(sid: str, user=Depends(front)):
    await db.tv_links.update_many({"session_id": sid}, {"$set": {"revoked": True}})
    return {"ended": True}


class Claim(BaseModel):
    code: str


@router.post("/public/tv/claim", summary="Public: the TV enters the 6-digit code → read-only token scoped to that presentation")
async def tv_claim(b: Claim):
    tok = secrets.token_urlsafe(24)
    link = await db.tv_links.find_one_and_update({"code": b.code.strip(), "token": None, "revoked": False, "expires_at": {"$gt": datetime.now(timezone.utc).isoformat()}},
                                                 {"$set": {"token": tok, "claimed_at": now_iso()}})
    if not link:
        raise AppError(404, EXPIRED)
    await db.present_sessions.update_one({"id": link["session_id"]}, {"$set": {"tv_paired_at": now_iso()}})
    return {"token": tok}


async def _walk(s, f, request):  # PRE1: the TV plays the same walkthrough (Auto walk on Welcome, Gallery on Your home)
    if s["chapter"] not in ("welcome", "flat"):
        return None
    import present2
    return await present2.walk_for(s.get("unit_id") or ((f or {}).get("flats") or [{}])[0].get("unit_id"), request)


@router.get("/public/tv/state", summary="Public, read-only: what the TV shows (no prices unless shown, no budget band, notes, phone or internal fields)")
async def tv_state(token: str, request: Request):
    link = await db.tv_links.find_one({"token": token}, {"_id": 0})
    if not link or link.get("revoked"):
        raise AppError(410, "This TV session has ended")
    s = await session(link["session_id"])
    if s.get("ended_at"):
        raise AppError(410, "This TV session has ended")
    import pres4
    s["show_prices"] = await pres4.effective_show(s)  # PRES4: never on the TV unless the Owner allows prices in meetings
    f = await get_family(s["family_id"])
    flat = next((x for x in f.get("flats", []) if x["unit_id"] == s.get("unit_id")), (f.get("flats") or [None])[0])
    rooms = []
    if flat:
        full = await family(f["id"], None)
        fl = next(x for x in full["flats"] if x["unit_id"] == flat["unit_id"])
        rooms = [{"name": r["name"], "L": r["L"], "W": r["W"], "scope": r["scope"], "retained": r["retained"]} for r in fl["rooms"] if r["scope"] != "out"]
        flat = {**flat, "flat_type": fl.get("flat_type")}  # PRES1: this family's BHK / carpet edits
    film = await db.films.find_one({"welcome": True, "archived": False}, {"_id": 0, "video_id": 1, "title": 1, "thumbnail": 1})
    fo = s.get("focus") or {}
    return {"seq": s["seq"], "chapter": s["chapter"], **({"show_prices": True} if s["show_prices"] else {}), "family": display_name(f["family"]["name"]), "guest": bool(f.get("guest")),
            "play": {k: fo.get(k) for k in ("welcome_playing", "film_level", "film_playing")}, "sub": s.get("sub"), "walk": s.get("walk"), "walkthrough": await _walk(s, f, request),
            "flat": flat and {"label": flat["label"], "project": (flat.get("project") or {}).get("name"), "flat_type": flat.get("flat_type") and {k: flat["flat_type"][k] for k in ("name", "bhk", "carpet_sqft")}},
            "rooms": rooms, "spaces": await tv_spaces(s), "welcome_film": film, **await tv_extra(link, s, f)}


async def tv_spaces(s):  # MEAS1: the tablet's "Your home" spaces (name + ft-in + m) for the TV flat chapter
    import present2
    return (await present2.spaces_of(await present2.unit_of(s["id"])))[1]


async def tv_extra(link, s, f):
    out = await tv_chapter(link, s, f)
    if s["chapter"] == "home":  # HOME H4: the TV follows the presenter's Home design (the site only)
        import home4
        hs = await home4.tv_home(s)
        if hs:
            out["homesite"] = hs
    import hj3
    m = await hj3.tv_moment(link, s)  # HJ3: "<Room> is complete" for 4 s
    if m:
        out["moment"] = m
    tv_t = s.get("tour") and await db.tours.find_one({"id": s["tour"]["tour_id"], "archived": False}, {"_id": 0})
    if tv_t:
        import fm1
        t = fm1.tour_out(tv_t)
        room = next((r for r in t["rooms"] if r["name"] == s["tour"].get("room")), None)
        out["tour"] = {"title": t["title"], "room": room and room["name"], "src": (room or t)["src"], "embed_ok": t["embed"].get("ok", False)}
    v = {} if out.get("vibe") else (s.get("viewer") or {})  # VIBE1: an open Home vibe board wins over a stale photo viewer
    if v.get("asset_id") and await db.assets.find_one({"id": v["asset_id"]}, {"_id": 1}):
        out["viewer"] = {**v}
        if v.get("key") and s.get("family_id"):  # CARD1: ♥ state of the open card (room chip only — no prices, no notes)
            import card1
            import present2
            h = card1.summary(await card1.selections(s["family_id"], await present2.unit_of(s["id"]))).get(v["key"])
            out["viewer"].update(hearted=bool(h), chip=(h or {}).get("chip"))
        out["viewer"].pop("key", None)
        await db.tv_links.update_one({"token": link["token"]}, {"$addToSet": {"assets": v["asset_id"]}})
    elif v.get("picture_id"):  # ID3.12: TV follows the open design picture — Unsplash hotlinked with credit, stored copies via the TV allow-list
        p = await db.pictures.find_one({"id": v["picture_id"], "status": {"$in": ["Approved", "Pre-approved"]}, "reported": {"$ne": True}},
                                       {"_id": 0, "source": 1, "asset_id": 1, "display": 1, "credit": 1, "ai_label": 1})
        if p and p["source"] == "unsplash" and (p.get("display") or {}).get("src"):
            out["viewer"] = {"src": p["display"]["src"], "caption": v["caption"], "label": None, "credit": f"Photo by {(p.get('credit') or {}).get('name', '')} on Unsplash"}
        elif p and p.get("asset_id"):
            out["viewer"] = {"asset_id": p["asset_id"], "caption": v["caption"], "label": p.get("ai_label"), "credit": (p.get("credit") or {}).get("text")}
            await db.tv_links.update_one({"token": link["token"]}, {"$addToSet": {"assets": p["asset_id"]}})
    return out


async def tv_chapter(link, s, f):
    from selection import context, customise_view, indesign_view
    vid = (s.get("focus") or {}).get("vibe")
    if vid:  # VIBE1: the TV shows the opened Home vibe board full screen, no staff controls
        from vibe1 import APPROVED
        v = await db.vibe_boards.find_one({"id": vid, **APPROVED}, {"_id": 0, "title": 1, "render": 1})
        if v and (v.get("render") or {}).get("asset_id"):
            await db.tv_links.update_one({"token": link["token"]}, {"$set": {"assets": [v["render"]["asset_id"]]}})
            return {"vibe": {"title": v["title"], "asset_id": v["render"]["asset_id"]}}
    import meet3
    if s["chapter"] == "review" and (s.get("focus") or {}).get("book_page") and await meet3.pdf_in_meeting():  # BOOK1: the TV mirrors the open spread (MEET3: only while "PDF in meeting" is on)
        import book1
        import pre5
        uid = s.get("unit_id") or ((f.get("flats") or [{}])[0]).get("unit_id")
        if s["focus"].get("book_draft") and await pre5.is_vv(uid):  # BOOK2: the Draft reader — same page, Draft mark on the TV too
            import book2
            import note1
            b, n = await book2.tv_page(s, f, s["focus"]["book_page"])
            pg, n = note1.tv_safe(b, n)  # NOTE1: never the notes on the TV
            await db.tv_links.update_one({"token": link["token"]}, {"$set": {"assets": sorted(book1.assets_of({"pages": [pg]}))}})
            return {"book": {**pg, "total": b["total"], "book_title": b["title"], "draft": b["draft"]}}
        import note1
        b = (await pre5.share_book(f["id"], uid))[0] if await pre5.is_vv(uid) else (await book1.cached(f["id"], s.get("unit_id")))[1]  # PRE5: VV → the latest version
        n = min(max(int(s["focus"]["book_page"]), 1), b["total"])
        pg, n = note1.tv_safe(b, n)  # NOTE1: never the notes on the TV
        await db.tv_links.update_one({"token": link["token"]}, {"$set": {"assets": sorted(book1.assets_of({"pages": [pg]}))}})
        return {"book": {**pg, "total": b["total"], "book_title": b["title"]}}
    if s["chapter"] == "indesign" and s.get("sub") == "home":  # IND4: Home ♥ — the open board, else the spaces' rows
        import ind2
        import ind4
        uid4 = s.get("unit_id") or ((f.get("flats") or [{}])[0]).get("unit_id")
        sp, hb = await ind4.home_of(uid4), (s.get("focus") or {}).get("hb")
        cur = next(((x, b) for x in sp for b in x["boards"] if b["id"] == hb), None)
        await db.tv_links.update_one({"token": link["token"]}, {"$set": {"assets": [b["asset_id"] for x in sp for b in x["boards"]]}})
        return {"home": {"spaces": sp, "open": cur and {"space": cur[0]["name"], "board": cur[1], "n": cur[0]["boards"].index(cur[1]) + 1, "of": len(cur[0]["boards"]),
                                                          "heart": await ind2.tv_heart(f["id"], uid4, cur[1]["key"], (s.get("focus") or {}).get("heart"))}}}
    if s["chapter"] == "indesign":  # VB1: the Vibe Board on the TV follows the tablet's row / Show All page / board
        import vb1
        v, ids = await vb1.tv_view((s.get("focus") or {}).get("vb1"), s.get("sub"))
        if v:
            await db.tv_links.update_one({"token": link["token"]}, {"$set": {"assets": sorted(set(ids))}})
            return {"vb1": v}
    if (s.get("focus") or {}).get("insp_board"):  # INSP1 REQ-1285: the board opened in Present's gallery, full screen on the TV
        import insp1
        b = await insp1.tv_board(s["focus"]["insp_board"])
        if b:
            await db.tv_links.update_one({"token": link["token"]}, {"$set": {"assets": [b["asset_id"]]}})
            import ind2
            heart = await ind2.tv_heart(f["id"], s.get("unit_id") or ((f.get("flats") or [{}])[0]).get("unit_id"), f"board:{b['code']}", None)
            return {"inspiration": {**b, "heart": heart}}  # IND2: + this board's ♥ chip
    if s["chapter"] == "flat":  # GAL1: a flat with imported photos → the TV mirrors the player and the inline plans
        import gal1
        g = await gal1.tv_gallery(link, s, f)
        if g:
            return {"gallery": g}
    if s["chapter"] == "flat":  # PRES1: home films + plans (plan images via the TV allow-list)
        import meetings
        yf = await meetings.tv_your_flat(f, s)
        p = yf.get("plans") or {}
        ids = {x["asset_id"] for x in ([p["plan2d"]] if p.get("plan2d") else []) + (p.get("views3d") or [])}
        await db.tv_links.update_one({"token": link["token"]}, {"$set": {"assets": sorted(ids | set(link.get("assets") or []))}})
        return {"your_flat": yf}
    if s["chapter"] == "jewels":  # HJ3: the TV mirrors the room chip and the aisle (the open jewel via the shared viewer)
        import hj3
        j = await hj3.tv_jewels(link, s)
        if j:
            return {"jewels": j}
    if s["chapter"] == "customise":
        import hrt1
        import pre5
        vv = await pre5.is_vv(s.get("unit_id") or ((f.get("flats") or [{}])[0]).get("unit_id"))
        hub = None
        if vv or s.get("sub") != "items":  # HRT1: the Heart hub for every family; older families' "Items & swaps" keeps TvCustomise below
            try:
                hub = await hrt1.tv_heart(s)
            except AppError:  # no flat linked yet
                hub = None
        if hub:
            ids = sorted({i["asset_id"] for sp in hub["spaces"] for i in sp["items"] + (sp.get("plan") or []) if i.get("asset_id")} | ({(s.get("viewer") or {})["asset_id"]} if (s.get("viewer") or {}).get("asset_id") else set()))
            if (link.get("assets") or []) != ids:
                await db.tv_links.update_one({"token": link["token"]}, {"$set": {"assets": ids}})
            return {"hub": hub}
    if s["chapter"] == "inspiration" and s.get("sub") in ("pattern", "specific", "inspirational", "woa"):  # PRE3/PRE4: the TV follows the tab + space chip
        import card1
        p3 = await card1.tv_inspo(s)
        ids = sorted({c["asset_id"] for c in p3["cards"] if c.get("asset_id")} | ({(s.get("viewer") or {})["asset_id"]} if (s.get("viewer") or {}).get("asset_id") else set()))
        if (link.get("assets") or []) != ids:
            await db.tv_links.update_one({"token": link["token"]}, {"$set": {"assets": ids}})
        return {"p3": p3}
    if s["chapter"] not in ("indesign", "customise", "moodboards", "review") or not f.get("flats"):
        return {}
    try:
        c = await context(f["id"], s.get("unit_id"), model_type=True)  # IND2: VV flats via the model's InDesign type
    except AppError:  # PRE1: a flat not set up yet (no flat type) must never break the TV
        return {}
    focus = s.get("focus") or {}
    if s["chapter"] in ("moodboards", "review") or (s["chapter"] == "indesign" and s.get("sub") == "colours"):  # PRE1: InDesign → Colours mirrors the colours view
        from moods import board_out, rooms_view
        from selprice import engine, public_view
        rv = await rooms_view(c, public=True)
        b = focus.get("board") and await db.boards.find_one({"code": focus["board"]}, {"_id": 0})
        import pres2
        out = {"moodboards": {**rv, "board": b and board_out(b), "focus_room": focus.get("room_id")}, "colours": {**(await pres2.tv_colours(c, focus) or {}), "heart": focus.get("heart")}}
        if s["chapter"] == "review":
            e = public_view(await engine(c)) if s["show_prices"] else None
            st = c["sel"].get("chosen") and await db.indesign_styles.find_one({"id": c["sel"]["chosen"]["style_id"]}, {"_id": 0, "name": 1})
            out["review"] = {"style": st and st["name"], **({"total": e["total"], "label": "GST extra"} if e else {})}
    elif s["chapter"] == "indesign":
        th = focus.get("theme") or (c["sel"].get("chosen") or {}).get("theme") or "minimal"
        v = await indesign_view(c, th, public=True, show_prices=False)  # IND2 REQ-2150: no prices in InDesign on the TV
        from selection import fit_badges
        await fit_badges(c["lay"]["id"], th, v)
        import ind2
        ind2.dedupe_covers(v["styles"])
        from lookfilm import tv_film
        import fit
        made = focus.get("made")  # IND3: the tablet has a "Made for your flat" InDesign open
        out = {"indesign": {**v, "focus_style": focus.get("style_id"), "focus_room": focus.get("room_id"), "focus_made": made, "film": await tv_film(s),
                            "fit": await fit.tv_fit(f, s, focus, focus.get("theme") or "minimal"),
                            "heart": await ind2.tv_heart(f["id"], c["u"]["id"], f"design:ind3-{made}" if made else focus.get("style_id") and f"design:{focus['style_id']}", focus.get("heart"))}}
    else:
        out = {"customise": {**await customise_view(c, public=True), "focus_room": focus.get("room_id"), "focus_item": focus.get("item_key")}}
    ids = set()

    def walk(x):
        if isinstance(x, dict):
            for k, v in x.items():
                if k in ("hero_asset", "asset_id") and isinstance(v, str):
                    ids.add(v)
                elif k == "products" and isinstance(v, list):
                    ids.update(i for i in v if isinstance(i, str))
                else:
                    walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    walk(out)
    if set(link.get("assets") or []) != ids:
        await db.tv_links.update_one({"token": link["token"]}, {"$set": {"assets": sorted(ids)}})
    return out


@router.get("/public/tv/media/{asset_id}/{variant}", summary="Image for the paired TV: only assets on the TV's current screen, only with a live TV token")
async def tv_media(asset_id: str, variant: str, token: str, w: Optional[int] = None):
    from fastapi import Response
    from media import SIZES, _serve, _sized
    link = await db.tv_links.find_one({"token": token, "revoked": False}, {"_id": 0, "assets": 1})
    if not link or asset_id not in (link.get("assets") or []) or variant not in ("thumb", "card", "large"):
        raise AppError(404, "Image not found")
    data, mime = await (_sized(asset_id, w) if w in SIZES else _serve(asset_id, variant))  # INSP5: right-sized cards on the TV too
    return Response(content=data, media_type=mime, headers={"Cache-Control": "private, max-age=600", "X-Content-Type-Options": "nosniff"})


# ---------- films ----------
YT = re.compile(r"(?:youtube\.com/(?:watch\?(?:.*&)?v=|shorts/|embed/|live/)|youtu\.be/|youtube-nocookie\.com/embed/)([A-Za-z0-9_-]{11})")


def video_id(url):
    m = YT.search(url.strip())
    if not m:
        raise AppError(400, "Paste a YouTube link (watch, youtu.be, shorts or embed)", fields=["url"])
    return m.group(1)


class Tags(BaseModel):
    project_id: Optional[str] = None
    style_id: Optional[str] = None
    area_type: Optional[str] = None
    category: Optional[str] = None


class FilmIn(BaseModel):
    url: str
    tags: Tags = Tags()


async def oembed(vid):
    try:
        async with httpx.AsyncClient(timeout=8) as c:
            r = await c.get("https://www.youtube.com/oembed", params={"url": f"https://www.youtube.com/watch?v={vid}", "format": "json"})
    except httpx.HTTPError:
        raise AppError(502, "YouTube didn't answer — try again in a moment")
    if r.status_code != 200:
        raise AppError(400, NOT_PLAYABLE, fields=["url"])
    return r.json()


async def film_out(f):
    used = []
    if f.get("welcome"):
        used.append("Welcome chapter")
    t = f.get("tags") or {}
    if t.get("project_id"):
        s = await db.sites.find_one({"id": t["project_id"]}, {"_id": 0, "name": 1})
        used.append(f"Project {s['name'] if s else t['project_id']}")
    if t.get("style_id"):
        s = await db.indesign_styles.find_one({"id": t["style_id"]}, {"_id": 0, "name": 1})
        used.append(f"Style {s['name'] if s else t['style_id']}")
    used += [f"Area {t['area_type'].replace('_', ' ')}"] if t.get("area_type") else []
    used += [f"Category {t['category']}"] if t.get("category") else []
    import meetings
    return {**f, "where_used": used, "plays_for": await meetings.plays_for(f["id"]), "embed": f"https://www.youtube-nocookie.com/embed/{f['video_id']}?autoplay=1&rel=0"}


@router.post("/films", summary="Owner / Designer: add a film by YouTube link (oEmbed title + thumbnail, no API key)")
async def add_film(b: FilmIn, user=Depends(film_admin)):
    vid = video_id(b.url)
    if await db.films.find_one({"video_id": vid, "archived": False}, {"_id": 1}):
        raise AppError(409, "This film is already in the library", fields=["url"])
    o = await oembed(vid)
    f = {"id": uid(), "video_id": vid, "title": o.get("title", ""), "author": o.get("author_name", ""), "thumbnail": o.get("thumbnail_url") or f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg",
         "tags": b.tags.model_dump(), "featured": False, "welcome": False, "archived": False, "plays": 0, "source": "link", "added_by": user["name"], "created_at": now_iso()}
    await db.films.insert_one(dict(f))
    return await film_out(f)


@router.get("/films", summary="Films library (filter by tag, featured, archived)")
async def films(archived: bool = False, featured: Optional[bool] = None, project_id: Optional[str] = None, style_id: Optional[str] = None,
                area_type: Optional[str] = None, category: Optional[str] = None, user=staff):
    q = {"archived": archived, **({"featured": featured} if featured is not None else {})}
    for k, v in (("project_id", project_id), ("style_id", style_id), ("area_type", area_type), ("category", category)):
        if v:
            q[f"tags.{k}"] = v
    return {"films": [await film_out(f) async for f in db.films.find(q, {"_id": 0}).sort([("featured", -1), ("created_at", -1)])]}


class FilmPatch(BaseModel):
    featured: Optional[bool] = None
    welcome: Optional[bool] = None
    archived: Optional[bool] = None
    tags: Optional[Tags] = None


@router.patch("/films/{fid}", summary="Owner / Designer: tags, featured, welcome film (only one), archive")
async def patch_film(fid: str, b: FilmPatch, user=Depends(film_admin)):
    if not await db.films.find_one({"id": fid}, {"_id": 1}):
        raise AppError(404, "Film not found")
    upd = b.model_dump(exclude_none=True)
    if upd.get("welcome"):
        await db.films.update_many({"welcome": True}, {"$set": {"welcome": False}})
    if upd.get("archived"):
        upd["welcome"] = False
    await db.films.update_one({"id": fid}, {"$set": upd})
    return await film_out(await db.films.find_one({"id": fid}, {"_id": 0}))


@router.post("/films/{fid}/play", summary="Count a play (when the iframe is opened)")
async def play(fid: str, user=staff):
    await db.films.update_one({"id": fid}, {"$inc": {"plays": 1}})
    return {"ok": True}


# ---------- upload to the studio channel (real OAuth; never faked) ----------
SCOPE = "https://www.googleapis.com/auth/youtube.upload"


def yt_conf():
    return os.environ.get("GOOGLE_YT_CLIENT_ID"), os.environ.get("GOOGLE_YT_CLIENT_SECRET")


@router.get("/films/youtube/status", summary="Is YouTube upload configured / connected?")
async def yt_status(user=staff):
    cid, sec = yt_conf()
    tok = await db.yt_tokens.find_one({"id": "studio"}, {"_id": 0, "connected_at": 1})
    return {"configured": bool(cid and sec), "connected": bool(tok), "message": None if cid and sec else "Connect YouTube — needs the owner's Google login setup"}


@router.get("/films/youtube/connect", summary="Owner: start Google OAuth for YouTube upload")
async def yt_connect(request: Request, user=Depends(roles_only(["Owner"], "Only the owner can connect YouTube"))):
    cid, sec = yt_conf()
    if not (cid and sec):
        raise AppError(409, "Connect YouTube — needs the owner's Google login setup")
    redirect = str(request.base_url).rstrip("/").replace("http://", "https://") + "/api/public/youtube/callback"
    state = secrets.token_urlsafe(16)
    await db.yt_tokens.update_one({"id": "oauth_state"}, {"$set": {"state": state, "redirect": redirect}}, upsert=True)
    return {"url": "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode(
        {"client_id": cid, "redirect_uri": redirect, "response_type": "code", "scope": SCOPE, "access_type": "offline", "prompt": "consent", "state": state})}


@router.get("/public/youtube/callback", summary="Google OAuth callback (stores the studio channel refresh token)")
async def yt_callback(code: str, state: str):
    st = await db.yt_tokens.find_one({"id": "oauth_state"}, {"_id": 0})
    cid, sec = yt_conf()
    if not st or st["state"] != state or not cid:
        raise AppError(400, "YouTube connection expired — start again")
    async with httpx.AsyncClient(timeout=15) as c:
        r = await c.post("https://oauth2.googleapis.com/token", data={"code": code, "client_id": cid, "client_secret": sec, "redirect_uri": st["redirect"], "grant_type": "authorization_code"})
    if r.status_code != 200 or "refresh_token" not in r.json():
        raise AppError(400, "Google didn't grant YouTube access — try again")
    await db.yt_tokens.update_one({"id": "studio"}, {"$set": {"refresh_token": r.json()["refresh_token"], "connected_at": now_iso()}}, upsert=True)
    return RedirectResponse(st["redirect"].split("/api/")[0] + "/films?youtube=connected")


@router.post("/films/upload", summary="Owner / Designer: upload a video to the studio channel (resumable, Unlisted, embeddable) and add it to the library")
async def upload(file: UploadFile = File(...), title: str = Form(...), user=Depends(film_admin)):
    cid, sec = yt_conf()
    tok = await db.yt_tokens.find_one({"id": "studio"}, {"_id": 0})
    if not (cid and sec and tok):
        raise AppError(409, "Connect YouTube — needs the owner's Google login setup")
    async with httpx.AsyncClient(timeout=None) as c:
        a = await c.post("https://oauth2.googleapis.com/token", data={"refresh_token": tok["refresh_token"], "client_id": cid, "client_secret": sec, "grant_type": "refresh_token"})
        if a.status_code != 200:
            raise AppError(409, "YouTube connection lost — reconnect")
        h = {"Authorization": f"Bearer {a.json()['access_token']}"}
        meta = {"snippet": {"title": title[:100], "categoryId": "26"}, "status": {"privacyStatus": "unlisted", "embeddable": True, "selfDeclaredMadeForKids": False}}
        init = await c.post("https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status", json=meta,
                            headers={**h, "X-Upload-Content-Type": file.content_type or "video/*"})
        if init.status_code != 200:
            raise AppError(502, "YouTube refused the upload — check the channel")
        done = await c.put(init.headers["Location"], content=await file.read(), headers={**h, "Content-Type": file.content_type or "video/*"})
    if done.status_code not in (200, 201):
        raise AppError(502, "Upload did not finish — try again")
    vid = done.json()["id"]
    f = {"id": uid(), "video_id": vid, "title": title, "author": "VV Interio", "thumbnail": f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg", "tags": Tags().model_dump(),
         "featured": False, "welcome": False, "archived": False, "plays": 0, "source": "upload", "added_by": user["name"], "created_at": now_iso()}
    await db.films.insert_one(dict(f))
    return await film_out(f)
