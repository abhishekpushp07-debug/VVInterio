import csv
import io
import logging
import re
import uuid
from datetime import date, datetime, time, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from pydantic import BaseModel, Field

from core import IST, AppError, db, ist_label, now_iso
from routes_studio import roles_only

log = logging.getLogger("vv.leads")
router = APIRouter(prefix="/api", tags=["leads inbox"])
STAGES = ["New", "Contacted", "Visit booked", "Visited", "Selected", "Quoted", "Won", "Lost"]
CLOSED = ("Won", "Lost")
LOST_REASONS = ["Budget", "Chose competitor", "Postponed", "Not reachable", "Builder delay", "Other"]
SOURCES = {"calculator": "Calculator", "website": "Website", "walk-in": "Walk-in", "phone": "Phone"}
OUTCOMES = ["Connected", "No answer", "Busy", "Switched off", "Wrong number", "Call back later"]
VISIT_TYPES = ("showroom", "site", "video")
OPEN_H, CLOSE_H, DAY_HOURS = 10, 19, 9
TEMPLATES = {
    "callback": ("Call-back", "Hello {name}, this is {consultant} from VV Interio. We tried to reach you about your home interiors — when is a good time to call back?"),
    "visit_confirmation": ("Visit confirmation", "Hello {name}, your VV Interio visit is confirmed{when}. Reply here if you need to change it."),
    "reminder": ("Reminder", "Hello {name}, a gentle reminder about your VV Interio visit{when}. We look forward to seeing you."),
}
SCORE_RULE = ("Points: source walk-in 3, website 2, calculator 2, phone 1; +2 if the society is shown on the website; estimate (top of picked range) "
              "≥ ₹8 lakh +3, ≥ ₹3 lakh +2, any estimate +1; created ≤3 days ago +3, ≤14 days +1. Hot ≥ 7, Warm 4–6, Cold ≤ 3.")
STAFF = roles_only(["Owner", "Consultant", "Front desk"], "Only the owner, consultants or front desk can open leads")
OWNER = roles_only(["Owner"], "Only the owner can do this")


def mask(p):
    return f"{p[:2]}••••{p[-4:]}" if p else ""


def ten_digits(p):
    d = re.sub(r"\D", "", p or "")
    d = d[2:] if len(d) == 12 and d.startswith("91") else d[1:] if len(d) == 11 and d.startswith("0") else d
    if not re.fullmatch(r"[6-9]\d{9}", d):
        raise AppError(400, "Enter a 10-digit mobile number", fields=["phone"])
    return d


def today_ist():
    return datetime.now(timezone.utc).astimezone(IST).date()


# ---------- working-day timer (Mon–Sat 10:00–19:00 IST, branch holidays) ----------
async def holidays():
    out = set()
    async for b in db.branches.find({}, {"_id": 0, "holidays": 1}):
        out |= {h["date"] for h in b.get("holidays", [])}
    return out


def add_working(start: datetime, hours: float, hol: set) -> datetime:
    t, left = start.astimezone(IST), timedelta(hours=hours)
    while True:
        d = t.date()
        nxt = datetime.combine(d + timedelta(days=1), time(OPEN_H), IST)
        if d.weekday() == 6 or d.isoformat() in hol:
            t = nxt
            continue
        o, c = datetime.combine(d, time(OPEN_H), IST), datetime.combine(d, time(CLOSE_H), IST)
        t = max(t, o)
        if t >= c:
            t = nxt
            continue
        if t + left <= c:
            return (t + left).astimezone(timezone.utc)
        left -= c - t
        t = nxt


def timer(x, hol):
    if x.get("stage") != "New" or x.get("first_contact_at"):
        return None
    due = add_working(datetime.fromisoformat(x["created_at"]), DAY_HOURS, hol)
    left = int((due - datetime.now(timezone.utc)).total_seconds() // 60)
    return {"due_at": due.isoformat(), "due_label": ist_label(due.isoformat()), "breached": left < 0, "minutes_left": left}


# ---------- migration: leads extend the enquiries collection ----------
async def attach(lid):
    """Make one enquiry a lead right away (public enquiry / calculator / booking); idempotent."""
    x = await db.enquiries.find_one({"id": lid, "lead_v": {"$exists": False}}, {"_id": 0})
    return await _attach(x) if x else 0


async def _attach(x):
    stage = {"Contacted": "Contacted", "Closed": "Lost"}.get(x.get("status"), "New")
    src = x.get("lead_source") or ("website" if x.get("channel") == "Public website" else "calculator")
    text = f"Enquiry received ({SOURCES[src]})" + (f" · estimate {x['estimate_ref']}" if x.get("estimate_ref") else "")
    add = {"stage": stage, "lead_source": src, "assigned_to": None, "follow_up": None, "notes": [], "calls": [], "family_id": None, "merged_into": None,
           "lost_reason": "Other" if stage == "Lost" else None, "first_contact_at": None, "stage_at": x["created_at"], "society": None, "flat": None, "visit_type": None,
           "history": [{"at": x["created_at"], "actor": "System", "kind": "created", "text": text}]}
    r = await db.enquiries.update_one({"id": x["id"], "lead_v": {"$exists": False}}, {"$set": {"lead_v": 1, **{k: v for k, v in add.items() if k not in x}}})
    return r.modified_count


async def migrate(record=False):
    before = await db.enquiries.count_documents({})
    n = 0
    async for x in db.enquiries.find({"lead_v": {"$exists": False}}, {"_id": 0}):
        n += await _attach(x)
    after = await db.enquiries.count_documents({})
    if n and record:
        await db.lead_migrations.insert_one({"id": uuid.uuid4().hex, "at": now_iso(), "before": before, "after": after, "migrated": n})
    if before != after:
        log.error("lead migration count changed %s -> %s", before, after)
    return {"before": before, "after": after, "migrated": n}


async def setup():
    await db.enquiries.create_index("id", unique=True)
    await db.enquiries.create_index("phone")
    await db.lead_audit.create_index([("lead_id", 1), ("at", -1)])
    await migrate(record=True)


# ---------- shared helpers (also used by visits) ----------
async def audit(lid, user, action, detail=""):
    await db.lead_audit.insert_one({"id": uuid.uuid4().hex, "lead_id": lid, "at": now_iso(), "actor": user["name"] if user else "System",
                                    "actor_role": user["role"] if user else "System", "action": action, "detail": detail})


async def add_history(lid, user, kind, text, extra=None):
    at = now_iso()
    await db.enquiries.update_one({"id": lid}, {"$push": {"history": {"at": at, "actor": user["name"] if user else "System", "kind": kind, "text": text}},
                                                "$set": {"updated_at": at, **(extra or {})}})
    await audit(lid, user, kind, text)


def legacy_status(stage):
    return "New" if stage == "New" else "Closed" if stage in CLOSED else "Contacted"


async def set_stage(lid, stage, user, reason=None):
    x = await db.enquiries.find_one({"id": lid}, {"_id": 0, "stage": 1})
    if not x or x.get("stage") == stage:
        return
    extra = {"stage": stage, "stage_at": now_iso(), "status": legacy_status(stage), "lost_reason": reason if stage == "Lost" else None}
    await add_history(lid, user, "stage", f"Stage {x.get('stage')} → {stage}" + (f" ({reason})" if reason else ""), extra)
    if stage == "Won":
        import proof
        await proof.on_won(lid)


def lead_doc(name, phone, source, user=None, society=None, flat=None, visit_type=None, note="", text=None):
    at = now_iso()
    return {"id": uuid.uuid4().hex, "name": " ".join(name.split()), "phone": phone, "city": "", "note": note, "estimate_id": None, "estimate_ref": None,
            "status": "New", "source": source, "lead_source": source, "channel": SOURCES[source], "created_at": at, "created_by": user["id"] if user else None,
            "lead_v": 1, "stage": "New", "stage_at": at, "assigned_to": None, "follow_up": None, "notes": [], "calls": [], "family_id": None, "merged_into": None,
            "lost_reason": None, "first_contact_at": None, "society": society or None, "flat": (flat or "").upper() or None, "visit_type": visit_type,
            "history": [{"at": at, "actor": user["name"] if user else "System", "kind": "created", "text": text or f"Lead added ({SOURCES[source]})"}]}


async def ensure_lead(name, phone, source, user=None, society=None, flat=None, visit_type=None, note=""):
    """Link to the newest open lead with this mobile, or create one. Returns (lead, created)."""
    x = await db.enquiries.find_one({"phone": phone, "merged_into": None, "stage": {"$nin": list(CLOSED)}}, {"_id": 0}, sort=[("created_at", -1)])
    if x:
        upd = {k: v for k, v in (("society", society), ("flat", flat), ("visit_type", visit_type)) if v and not x.get(k)}
        if upd:
            await db.enquiries.update_one({"id": x["id"]}, {"$set": upd})
        return {**x, **upd}, False
    doc = lead_doc(name, phone, source, user, society, flat, visit_type, note)
    await db.enquiries.insert_one(dict(doc))
    await audit(doc["id"], user, "created", f"Lead added ({SOURCES[source]})")
    return doc, True


def visible(user, x):
    return user["role"] in ("Owner", "Front desk") or x.get("assigned_to") in (None, user["id"])


def full_phone(user, x):
    return user["role"] == "Owner" or (user["role"] == "Consultant" and x.get("assigned_to") == user["id"])


async def get_lead(lid, user):
    x = await db.enquiries.find_one({"id": lid}, {"_id": 0})
    if not x or not x.get("lead_v"):
        raise AppError(404, "Lead not found")
    if not visible(user, x):
        raise AppError(403, "This lead is assigned to another consultant")
    return x


def est_total(e):
    if not e:
        return 0
    r = e["revisions"][-1]["result"]
    pk = next((c for c in r["levels"] if c["key"] == r["picked"]), None)
    t = (pk or {}).get("total") or 0
    return t.get("high", 0) if isinstance(t, dict) else t


def score(x, shown, total):
    p = {"walk-in": 3, "website": 2, "calculator": 2, "phone": 1}.get(x.get("lead_source"), 1)
    p += 2 if x.get("society") and x["society"].lower() in shown else 0
    p += (3 if total >= 80_000_000 else 2 if total >= 30_000_000 else 1) if total else 0
    age = (datetime.now(timezone.utc) - datetime.fromisoformat(x["created_at"])).days
    p += 3 if age <= 3 else 1 if age <= 14 else 0
    return p, "Hot" if p >= 7 else "Warm" if p >= 4 else "Cold"


async def context(rows):
    users = {u["id"]: u["name"] async for u in db.users.find({"id": {"$in": list({r.get("assigned_to") for r in rows if r.get("assigned_to")})}}, {"_id": 0, "id": 1, "name": 1})}
    shown = {s["name"].lower() async for s in db.sites.find({"show_on_website": True}, {"_id": 0, "name": 1})}
    ests = {e["id"]: est_total(e) async for e in db.estimates.find({"id": {"$in": [r["estimate_id"] for r in rows if r.get("estimate_id")]}}, {"_id": 0, "id": 1, "revisions": {"$slice": -1}})}
    phones = {g["_id"]: g["n"] async for g in db.enquiries.aggregate([{"$match": {"phone": {"$in": list({r["phone"] for r in rows})}, "lead_v": 1, "merged_into": None, "archived": {"$ne": True}}},
                                                                    {"$group": {"_id": "$phone", "n": {"$sum": 1}}}])}
    fams = {f["family"]["mobile"]: f["id"] async for f in db.projects.find({"kind": "family", "family.mobile": {"$in": list({r["phone"] for r in rows})}}, {"_id": 0, "id": 1, "family.mobile": 1})}
    return {"users": users, "shown": shown, "ests": ests, "phones": phones, "fams": fams, "hol": await holidays(), "today": today_ist().isoformat()}


def row(x, user, c):
    sc, band = score(x, c["shown"], c["ests"].get(x.get("estimate_id"), 0))
    fu = x.get("follow_up")
    open_ = x.get("stage") not in CLOSED
    fam = c["fams"].get(x["phone"])
    dups = c["phones"].get(x["phone"], 1) - 1 + (1 if fam and fam != x.get("family_id") else 0)
    return {"id": x["id"], "ref": x["id"][:8].upper(), "name": x["name"], "phone": x["phone"] if full_phone(user, x) else mask(x["phone"]), "phone_masked": not full_phone(user, x), "demo": bool(x.get("demo")),
            "source": x.get("lead_source"), "source_label": SOURCES.get(x.get("lead_source"), "—"), "society": x.get("society"), "flat": x.get("flat"), "visit_type": x.get("visit_type"),
            "city": x.get("city"), "stage": x.get("stage"), "lost_reason": x.get("lost_reason"), "created_at": x["created_at"], "created_label": ist_label(x["created_at"]),
            "assigned_to": x.get("assigned_to"), "assigned_name": c["users"].get(x.get("assigned_to")), "follow_up": fu,
            "overdue": bool(fu and open_ and fu < c["today"]), "due_today": bool(fu and open_ and fu == c["today"]), "timer": timer(x, c["hol"]),
            "score": sc, "score_band": band, "estimate_id": x.get("estimate_id"), "estimate_ref": x.get("estimate_ref"), "family_id": x.get("family_id"), "possible_duplicate": dups > 0}


async def visible_rows(user):
    await migrate()
    f = {"lead_v": 1, "merged_into": None, "archived": {"$ne": True}}
    if user["role"] == "Consultant":
        f["assigned_to"] = {"$in": [None, user["id"]]}
    return [x async for x in db.enquiries.find(f, {"_id": 0, "history": 0, "notes": 0, "calls": 0}).sort("created_at", -1).limit(1000)]


async def tiles(rows, out):
    import demo
    if not (await demo.settings()).get("include_demo"):
        rows, out = [r for r in rows if not r.get("demo")], [r for r in out if not r.get("demo")]
    now = datetime.now(timezone.utc).astimezone(IST)
    wk = datetime.combine(now.date() - timedelta(days=now.weekday()), time(0), IST)
    month = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    ids = [r["id"] for r in rows]
    visits = await db.visits.count_documents({"lead_id": {"$in": ids}, "status": {"$in": ["Booked", "Checked in", "Completed"]},
                                              "start": {"$gte": wk.astimezone(timezone.utc).isoformat(), "$lt": (wk + timedelta(days=7)).astimezone(timezone.utc).isoformat()}})
    return {"new": sum(r["stage"] == "New" for r in out), "overdue": sum(r["overdue"] or bool(r["timer"] and r["timer"]["breached"]) for r in out),
            "visits_this_week": visits, "won_this_month": sum(x.get("stage") == "Won" and x.get("stage_at", "") >= month.astimezone(timezone.utc).isoformat() for x in rows),
            "due_today": sum(r["due_today"] for r in out)}


# ---------- inbox ----------
@router.get("/leads", summary="Leads inbox (Owner / Front desk: all; Consultant: own + unassigned). Filters: q, stage, source, society, consultant (id | unassigned), overdue, today")
async def leads(q: str = "", stage: Optional[str] = None, source: Optional[str] = None, society: Optional[str] = None, consultant: Optional[str] = None,
                overdue: bool = False, today: bool = False, user=Depends(STAFF)):
    rows = await visible_rows(user)
    c = await context(rows)
    out = [row(x, user, c) for x in rows]
    t = await tiles(rows, out)
    societies = sorted({r["society"] for r in out if r["society"]})
    ql, qd = q.strip().lower(), re.sub(r"\D", "", q)
    raw = {x["id"]: x for x in rows}

    def keep(r):
        if ql and not (ql in f"{r['ref']} {r['name']} {r['society'] or ''} {r['flat'] or ''}".lower() or (len(qd) >= 4 and qd in raw[r["id"]]["phone"])):
            return False
        if stage and r["stage"] != stage or source and r["source"] != source or society and r["society"] != society:
            return False
        if consultant and (r["assigned_to"] or "unassigned") != consultant:
            return False
        if overdue and not (r["overdue"] or (r["timer"] and r["timer"]["breached"])):
            return False
        return not today or r["due_today"]
    consultants = [{"id": u["id"], "name": u["name"]} async for u in db.users.find({"role": "Consultant", "active": True, "name": {"$not": re.compile("tscheck", re.I)}}, {"_id": 0, "id": 1, "name": 1}).sort("name", 1)]
    return {"leads": [r for r in out if keep(r)], "tiles": t, "stages": STAGES, "lost_reasons": LOST_REASONS, "sources": [{"value": k, "label": v} for k, v in SOURCES.items()],
            "outcomes": OUTCOMES, "consultants": consultants, "societies": societies, "score_rule": SCORE_RULE, "templates": [{"key": k, "label": v[0]} for k, v in TEMPLATES.items()]}


class LeadIn(BaseModel):
    name: str = Field(default="", max_length=80)
    phone: str = Field(default="", max_length=20)
    source: str = "walk-in"
    society: str = Field(default="", max_length=80)
    flat: str = Field(default="", max_length=20)
    visit_type: Optional[str] = None
    note: str = Field(default="", max_length=600)


@router.post("/leads", summary="Add a walk-in or phone lead (name + 10-digit mobile required); same mobile → flagged Possible duplicate")
async def add_lead(b: LeadIn, user=Depends(STAFF)):
    if b.source not in ("walk-in", "phone"):
        raise AppError(400, "Choose walk-in or phone", fields=["source"])
    if not 2 <= len(b.name.strip()) <= 80:
        raise AppError(400, "Enter the name", fields=["name"])
    phone = ten_digits(b.phone)
    if b.visit_type and b.visit_type not in VISIT_TYPES:
        raise AppError(400, "Choose showroom, site or video visit", fields=["visit_type"])
    doc = lead_doc(b.name, phone, b.source, user, b.society.strip(), b.flat.strip(), b.visit_type, b.note.strip())
    at = doc["created_at"]
    doc.update(assigned_to=user["id"] if user["role"] == "Consultant" else None, first_contact_at=at if b.source == "walk-in" else None)
    if b.note.strip():
        doc["notes"].append({"at": at, "actor": user["name"], "text": b.note.strip()})
    await db.enquiries.insert_one(dict(doc))
    await audit(doc["id"], user, "created", f"Lead added ({SOURCES[b.source]})")
    return await detail(doc["id"], user)


@router.get("/leads/export.csv", summary="Owner only: CSV of all leads (masked mobiles by default; masked=false for full numbers)")
async def export(masked: bool = True, user=Depends(OWNER)):
    rows = await visible_rows(user)
    c = await context(rows)
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["Ref", "Created (IST)", "Name", "Mobile", "Source", "Society", "Flat", "Visit type", "Stage", "Lost reason", "Consultant", "Follow-up", "Score", "Estimate"])
    for x in rows:
        r = row(x, user, c)
        w.writerow([r["ref"], r["created_label"], r["name"], mask(x["phone"]) if masked else x["phone"], r["source_label"], r["society"] or "", r["flat"] or "", r["visit_type"] or "",
                    r["stage"], r["lost_reason"] or "", r["assigned_name"] or "", r["follow_up"] or "", r["score_band"], r["estimate_ref"] or ""])
    await audit(None, user, "export", f"CSV export ({len(rows)} leads, {'masked' if masked else 'full'} mobiles)")
    return Response(buf.getvalue(), media_type="text/csv", headers={"Content-Disposition": f'attachment; filename="vv-leads-{today_ist().isoformat()}.csv"'})


@router.get("/leads/audit", summary="Owner only: audit log of every lead change (newest first)")
async def audit_log(lead_id: Optional[str] = None, limit: int = Query(200, ge=1, le=1000), user=Depends(OWNER)):
    f = {"lead_id": lead_id} if lead_id else {}
    return {"entries": [{**a, "at_label": ist_label(a["at"])} async for a in db.lead_audit.find(f, {"_id": 0}).sort("at", -1).limit(limit)]}


@router.get("/leads/migration", summary="Owner only: lead migration runs (before/after enquiry counts)")
async def migration_log(user=Depends(OWNER)):
    return {"runs": [m async for m in db.lead_migrations.find({}, {"_id": 0}).sort("at", -1).limit(20)], "count": await db.enquiries.count_documents({})}


class BulkIn(BaseModel):
    ids: list[str] = Field(min_length=1, max_length=200)
    consultant_id: Optional[str] = None


async def consultant(cid):
    if cid is None:
        return None
    u = await db.users.find_one({"id": cid, "active": True, "role": {"$in": ["Consultant", "Owner"]}}, {"_id": 0})
    if not u:
        raise AppError(400, "Choose an active consultant", fields=["consultant_id"])
    return u


@router.post("/leads/bulk-assign", summary="Owner only: assign many leads to one consultant")
async def bulk_assign(b: BulkIn, user=Depends(OWNER)):
    u = await consultant(b.consultant_id)
    n = 0
    for lid in b.ids:
        x = await db.enquiries.find_one({"id": lid, "lead_v": 1}, {"_id": 0, "assigned_to": 1})
        if x and x.get("assigned_to") != b.consultant_id:
            await add_history(lid, user, "assign", f"Assigned to {u['name'] if u else 'nobody'} (bulk)", {"assigned_to": b.consultant_id})
            n += 1
    return {"assigned": n}


# ---------- lead detail ----------
async def detail(lid, user):
    x = await get_lead(lid, user)
    c = await context([x])
    r = row(x, user, c)
    dups = [{"id": d["id"], "ref": d["id"][:8].upper(), "name": d["name"], "stage": d["stage"], "created_label": ist_label(d["created_at"]), "source_label": SOURCES.get(d.get("lead_source"), "—")}
            async for d in db.enquiries.find({"phone": x["phone"], "lead_v": 1, "merged_into": None, "id": {"$ne": lid}}, {"_id": 0}) if visible(user, d)]
    fam = await db.projects.find_one({"kind": "family", "family.mobile": x["phone"]}, {"_id": 0, "id": 1, "ref": 1, "name": 1})
    visits = [v async for v in db.visits.find({"lead_id": lid}, {"_id": 0}).sort("start", -1)]
    return {**r, "note": x.get("note", ""), "history": sorted(x.get("history", []), key=lambda h: h["at"], reverse=True), "notes": x.get("notes", []), "calls": x.get("calls", []),
            "duplicates": dups, "existing_family": fam if fam and fam["id"] != x.get("family_id") else None, "merged_from": x.get("merged_from", []),
            "can_reveal": r["phone_masked"] and user["role"] == "Front desk", "can_assign": user["role"] in ("Owner", "Front desk") or (user["role"] == "Consultant" and not x.get("assigned_to")),
            "visits": [{"id": v["id"], "type": v["type"], "status": v["status"], "start_label": ist_label(v["start"]), "consultant_name": v.get("consultant_name")} for v in visits],
            "consultants": [{"id": u["id"], "name": u["name"]} async for u in db.users.find({"role": "Consultant", "active": True, "name": {"$not": re.compile("tscheck", re.I)}}, {"_id": 0, "id": 1, "name": 1}).sort("name", 1)],
            "stages": STAGES, "lost_reasons": LOST_REASONS, "outcomes": OUTCOMES, "templates": [{"key": k, "label": v[0]} for k, v in TEMPLATES.items()],
            "history_ist": [{**h, "at_label": ist_label(h["at"])} for h in sorted(x.get("history", []), key=lambda h: h["at"], reverse=True)]}


@router.get("/leads/{lid}", summary="Lead detail: timeline, notes, call log, duplicates, estimate + family links (403 if assigned to another consultant)")
async def lead(lid: str, user=Depends(STAFF)):
    return await detail(lid, user)


class PatchIn(BaseModel):
    stage: Optional[str] = None
    lost_reason: Optional[str] = None
    follow_up: Optional[str] = Field(default=None, description="YYYY-MM-DD (IST) or empty to clear")
    assigned_to: Optional[str] = Field(default=None, description="consultant id, or 'none' to unassign")
    society: Optional[str] = Field(default=None, max_length=80)
    flat: Optional[str] = Field(default=None, max_length=20)
    visit_type: Optional[str] = None


@router.patch("/leads/{lid}", summary="Update stage (Lost needs a reason from the list), follow-up date, assignment, society / flat / visit type")
async def patch(lid: str, b: PatchIn, user=Depends(STAFF)):
    x = await get_lead(lid, user)
    if b.stage is not None:
        if b.stage not in STAGES:
            raise AppError(400, "Choose a stage from the pipeline", fields=["stage"])
        if b.stage == "Lost" and b.lost_reason not in LOST_REASONS:
            raise AppError(400, "Choose a lost reason", fields=["lost_reason"])
    if b.assigned_to is not None:
        target = None if b.assigned_to in ("", "none") else b.assigned_to
        if user["role"] == "Consultant" and (x.get("assigned_to") or target != user["id"]):
            raise AppError(403, "Consultants can only take unassigned leads for themselves")
        if target != x.get("assigned_to"):
            u = await consultant(target)
            await add_history(lid, user, "assign", f"Assigned to {u['name']}" if u else "Unassigned", {"assigned_to": target})
    if b.follow_up is not None:
        fu = b.follow_up.strip() or None
        if fu:
            try:
                date.fromisoformat(fu)
            except ValueError:
                raise AppError(400, "Pick a follow-up date", fields=["follow_up"])
        if fu != x.get("follow_up"):
            await add_history(lid, user, "follow_up", f"Follow-up set for {date.fromisoformat(fu).strftime('%d %b %Y')}" if fu else "Follow-up cleared", {"follow_up": fu})
    tags = {k: v for k, v in (("society", b.society), ("flat", b.flat), ("visit_type", b.visit_type)) if v is not None}
    if tags.get("visit_type") and tags["visit_type"] not in VISIT_TYPES:
        raise AppError(400, "Choose showroom, site or video visit", fields=["visit_type"])
    tags = {k: (v.strip().upper() if k == "flat" else v.strip()) or None for k, v in tags.items()}
    if any(tags[k] != x.get(k) for k in tags):
        await add_history(lid, user, "details", "Details: " + ", ".join(f"{k.replace('_', ' ')} {v or '—'}" for k, v in tags.items()), tags)
    if b.stage is not None:
        await set_stage(lid, b.stage, user, b.lost_reason)
        if b.stage != "New" and not x.get("first_contact_at"):
            await db.enquiries.update_one({"id": lid}, {"$set": {"first_contact_at": now_iso()}})
    return await detail(lid, user)


class NoteIn(BaseModel):
    text: str = Field(min_length=1, max_length=1000)


@router.post("/leads/{lid}/notes", summary="Add a note")
async def note(lid: str, b: NoteIn, user=Depends(STAFF)):
    await get_lead(lid, user)
    at = now_iso()
    await db.enquiries.update_one({"id": lid}, {"$push": {"notes": {"at": at, "at_label": ist_label(at), "actor": user["name"], "text": b.text.strip()}}})
    await add_history(lid, user, "note", f"Note: {b.text.strip()[:120]}")
    return await detail(lid, user)


class CallIn(BaseModel):
    outcome: str
    duration_min: int = Field(default=0, ge=0, le=240)
    next_step: str = Field(default="", max_length=200)
    follow_up: Optional[str] = None


@router.post("/leads/{lid}/calls", summary="Log a call (outcome, duration, next step, optional follow-up date); stops the 1-working-day timer; Connected moves New → Contacted")
async def call(lid: str, b: CallIn, user=Depends(STAFF)):
    x = await get_lead(lid, user)
    if b.outcome not in OUTCOMES:
        raise AppError(400, "Choose the call outcome", fields=["outcome"])
    if b.follow_up:
        try:
            date.fromisoformat(b.follow_up)
        except ValueError:
            raise AppError(400, "Pick a follow-up date", fields=["follow_up"])
    at = now_iso()
    entry = {"at": at, "at_label": ist_label(at), "actor": user["name"], "outcome": b.outcome, "duration_min": b.duration_min, "next_step": b.next_step.strip(), "follow_up": b.follow_up}
    extra = {"first_contact_at": x.get("first_contact_at") or at}
    if b.follow_up:
        extra["follow_up"] = b.follow_up
    await db.enquiries.update_one({"id": lid}, {"$push": {"calls": entry}})
    await add_history(lid, user, "call", f"Call: {b.outcome}" + (f" · {b.duration_min} min" if b.duration_min else "") + (f" · next: {b.next_step.strip()}" if b.next_step.strip() else "")
                      + (f" · follow-up {date.fromisoformat(b.follow_up).strftime('%d %b')}" if b.follow_up else ""), extra)
    if b.outcome == "Connected" and x["stage"] == "New":
        await set_stage(lid, "Contacted", user)
    return await detail(lid, user)


@router.post("/leads/{lid}/reveal", summary="Front desk: show the full mobile (audited 'Show number')")
async def reveal(lid: str, user=Depends(STAFF)):
    x = await get_lead(lid, user)
    if not full_phone(user, x) and user["role"] != "Front desk":
        raise AppError(403, "Only the owner, the assigned consultant or front desk can see this number")
    await audit(lid, user, "show_number", "Show number")
    return {"phone": x["phone"]}


class MergeIn(BaseModel):
    other_id: str


@router.post("/leads/{lid}/merge", summary="Merge a duplicate (same mobile) into this lead; both timelines are kept")
async def merge(lid: str, b: MergeIn, user=Depends(STAFF)):
    x = await get_lead(lid, user)
    o = await get_lead(b.other_id, user)
    if lid == b.other_id or o.get("merged_into") or x.get("merged_into"):
        raise AppError(400, "Pick another open lead to merge")
    if o["phone"] != x["phone"]:
        raise AppError(400, "Only leads with the same mobile can be merged")
    ref = o["id"][:8].upper()
    moved = [{**h, "text": f"[{ref}] {h['text']}"} for h in o.get("history", [])]
    fill = {k: o[k] for k in ("estimate_id", "estimate_ref", "society", "flat", "visit_type", "family_id", "assigned_to", "follow_up") if not x.get(k) and o.get(k)}
    await db.enquiries.update_one({"id": lid}, {"$push": {"history": {"$each": moved}, "notes": {"$each": o.get("notes", [])}, "calls": {"$each": o.get("calls", [])}, "merged_from": ref},
                                                "$set": fill})
    await db.visits.update_many({"lead_id": o["id"]}, {"$set": {"lead_id": lid}})
    await add_history(lid, user, "merge", f"Merged duplicate lead {ref} ({o['name']}, {SOURCES.get(o.get('lead_source'))})")
    await add_history(o["id"], user, "merge", f"Merged into lead {lid[:8].upper()}", {"merged_into": lid})
    return await detail(lid, user)


async def find_unit(society, flat):
    if not society or not flat:
        return None
    s = await db.sites.find_one({"name": re.compile(f"^{re.escape(society)}$", re.I)}, {"_id": 0, "id": 1})
    u = s and await db.units.find_one({"site_id": s["id"], "label": flat.upper()}, {"_id": 0, "id": 1})
    return u and u["id"]


@router.post("/leads/{lid}/convert", summary="Convert to family: create one pre-filled with name, mobile, society / tower / flat and the linked estimate — or link the existing family with this mobile")
async def convert(lid: str, user=Depends(STAFF)):
    import families
    x = await get_lead(lid, user)
    if x.get("family_id"):
        f = await db.projects.find_one({"id": x["family_id"]}, {"_id": 0, "id": 1, "ref": 1})
        return {"family_id": f["id"], "ref": f["ref"], "created": False}
    f = await db.projects.find_one({"kind": "family", "family.mobile": x["phone"]}, {"_id": 0, "id": 1, "ref": 1})
    created = not f
    if created:
        f = await families.create_family(families.FamilyIn(name=x["name"], mobile=x["phone"], city=x.get("city") or "", unit_id=await find_unit(x.get("society"), x.get("flat")),
                                                           source=f"Lead · {SOURCES.get(x.get('lead_source'))}"), user)
    await db.projects.update_one({"id": f["id"]}, {"$set": {"lead_id": lid, **({"estimate_id": x["estimate_id"], "estimate_ref": x["estimate_ref"]} if x.get("estimate_id") else {})}})
    await families.log(f["id"], user["name"], f"{'Created from' if created else 'Linked to'} lead {lid[:8].upper()}" + (f" · estimate {x['estimate_ref']}" if x.get("estimate_ref") else ""))
    await add_history(lid, user, "convert", f"{'Converted to' if created else 'Linked to existing'} family {f['ref']}", {"family_id": f["id"]})
    return {"family_id": f["id"], "ref": f["ref"], "created": created}


class MsgIn(BaseModel):
    template: str


async def send_template(x, key, user, when=""):
    label, text = TEMPLATES[key]
    cons = await db.users.find_one({"id": x.get("assigned_to")}, {"_id": 0, "name": 1}) if x.get("assigned_to") else None
    body = text.format(name=x["name"].split()[0], consultant=(cons or user or {"name": "our studio"})["name"], when=when)
    d = bool(x.get("demo"))
    await db.outbox.insert_one({"id": uuid.uuid4().hex, "channel": "whatsapp", "to": x["phone"], "subject": f"{'[DEMO] ' if d else ''}{label} — {x['name']}", "body": body,
                                "status": "Not sent (outbox only)", "lead_id": x["id"], "created_at": now_iso(), **({"demo": True} if d else {})})
    await add_history(x["id"], user, "message", f"{label} message written to the test outbox (not sent)")
    return body


@router.post("/leads/{lid}/message", summary="Message template (call-back, visit confirmation, reminder) → test outbox only; nothing is sent")
async def message(lid: str, b: MsgIn, user=Depends(STAFF)):
    x = await get_lead(lid, user)
    if b.template not in TEMPLATES:
        raise AppError(400, "Choose a template", fields=["template"])
    v = await db.visits.find_one({"lead_id": lid, "status": "Booked"}, {"_id": 0, "start": 1}, sort=[("start", 1)])
    body = await send_template(x, b.template, user, f" for {ist_label(v['start'])}" if v else "")
    return {"outbox": "test outbox only", "body": body}
