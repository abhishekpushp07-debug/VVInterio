import asyncio
import logging
import re
import time as _time
import uuid
from datetime import date, datetime, time, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel, Field

import leads
from core import IST, AppError, db, now_iso
from routes_studio import roles_only
from slots import (BLOCK, DEFAULTS, TEST_BRANCH, TYPES, TAKEN, blocks, branch, candidates_at, claim_first, claim_ids, claimed, day_label, engine, hm, limit,
                   on_leave, pool, release, settings, t12, utc, when_label, works)

log = logging.getLogger("vv.visits")
router = APIRouter(prefix="/api", tags=["visits & front desk"])
STAFF = roles_only(["Owner", "Consultant", "Front desk"], "Only the owner, consultants or front desk can manage visits")
DESK = roles_only(["Owner", "Front desk"], "Only the owner or front desk can do this")
OWNER = roles_only(["Owner"], "Only the owner can change visit settings")


# ---------- seed + settings ----------
async def setup():
    await db.slot_claims.create_index("block")
    await db.slot_claims.create_index("visit_id")
    await db.visits.create_index([("start", 1)])
    await db.visits.create_index([("status", 1), ("hold_until", 1)])
    await db.visits.create_index([("status", 1), ("start", 1)])
    await db.concepts.create_index([("family", 1), ("archived", 1)])
    await db.visits.create_index("lead_id")
    await db.visit_settings.update_one({"id": "default"}, {"$setOnInsert": {"id": "default", **DEFAULTS}}, upsert=True)
    hours = [{"open": "10:00", "close": "19:00"}] * 6 + [None]
    await db.branches.update_one({"id": TEST_BRANCH}, {"$setOnInsert": {
        "id": TEST_BRANCH, "name": "VV Interio Studio — TEST", "test": True, "address": "", "city": "", "active": True, "hours": hours, "holidays": [],
        "rooms": [{"id": "room-test-1", "name": "Meeting room 1 (TEST)"}, {"id": "room-test-2", "name": "Meeting room 2 (TEST)"}], "created_at": now_iso()}}, upsert=True)
    c = await db.users.find_one({"email": "consultant@vvinterio.test"}, {"_id": 0, "id": 1})
    if c:
        await db.availability.update_one({"user_id": c["id"]}, {"$setOnInsert": {"id": f"avail-{c['id']}", "user_id": c["id"], "branch_id": TEST_BRANCH, "test": True,
                                                                                "weekly": [{"from": "10:00", "to": "19:00"}] * 6 + [None], "leave": []}}, upsert=True)
    asyncio.create_task(scheduler())


# ---------- visit helpers ----------
async def vlog(v, user, text):
    at = now_iso()
    await db.visits.update_one({"id": v["id"]}, {"$push": {"history": {"at": at, "actor": user["name"] if user else "System", "text": text}}, "$set": {"updated_at": at}})
    if v.get("lead_id"):
        await leads.add_history(v["lead_id"], user, "visit", text)
    if v.get("family_id"):
        import families
        await families.log(v["family_id"], user["name"] if user else "System", text)


def rooms_of(b):
    return {r["id"]: r["name"] for r in b.get("rooms", [])}


def vrow(v, user=None, rooms=None):
    show = user and (user["role"] == "Owner" or v.get("consultant_id") == user["id"])
    return {"id": v["id"], "ref": v["ref"], "type": v["type"], "type_label": TYPES[v["type"]], "status": v["status"], "start": v["start"], "end": v["end"], "duration": v["duration"],
            "start_label": when_label(v["start"]), "time_label": t12(datetime.fromisoformat(v["start"])), "end_label": t12(datetime.fromisoformat(v["end"])),
            "date": datetime.fromisoformat(v["start"]).astimezone(IST).date().isoformat(), "minute": (lambda d: d.hour * 60 + d.minute)(datetime.fromisoformat(v["start"]).astimezone(IST)),
            "consultant_id": v.get("consultant_id"), "consultant_name": v.get("consultant_name"), "room_id": v.get("room_id"), "room_name": (rooms or {}).get(v.get("room_id")),
            "branch_id": v["branch_id"], "name": v["name"], "phone": v["phone"] if show else leads.mask(v["phone"]), "phone_masked": not show, "demo": bool(v.get("demo")),
            "lead_id": v.get("lead_id"), "family_id": v.get("family_id"), "address": v.get("address"), "video_link": v.get("video_link"), "source": v.get("source"),
            "reason": v.get("reason"), "history": v.get("history", [])}


async def get_visit(vid, user):
    v = await db.visits.find_one({"id": vid}, {"_id": 0})
    if not v or v["status"] in ("Held", "Expired"):
        raise AppError(404, "Visit not found")
    if user["role"] == "Consultant" and v.get("consultant_id") != user["id"]:
        lead = v.get("lead_id") and await db.enquiries.find_one({"id": v["lead_id"]}, {"_id": 0, "assigned_to": 1})
        if not lead or lead.get("assigned_to") not in (None, user["id"]):
            raise AppError(403, "This visit belongs to another consultant")
    return v


async def new_visit(vtype, b, start, dur, cand, status, source, user=None, hold_until=None, **kw):
    v = {"id": uuid.uuid4().hex, "ref": "VIS-" + uuid.uuid4().hex[:6].upper(), "type": vtype, "status": status, "branch_id": b["id"],
         "start": utc(start).isoformat(), "end": utc(start + timedelta(minutes=dur)).isoformat(), "duration": dur, "hold_until": hold_until,
         "consultant_id": None, "consultant_name": None, "room_id": None, "name": "", "phone": "", "lead_id": None, "family_id": None,
         "address": None, "video_link": None, "source": source, "reminders": {}, "history": [], "created_by": user["id"] if user else None, "created_at": now_iso(), **kw}
    await db.visits.insert_one(dict(v))
    try:
        c = await claim_first(v["id"], cand, start, dur, hold_until)
    except AppError:
        await db.visits.delete_one({"id": v["id"]})
        raise
    await db.visits.update_one({"id": v["id"]}, {"$set": {"consultant_id": c["consultant_id"], "consultant_name": c["consultant_name"], "room_id": c["room_id"]}})
    return {**v, **{k: c[k] for k in ("consultant_id", "consultant_name", "room_id")}}


async def link_lead(v, lead, user):
    await db.visits.update_one({"id": v["id"]}, {"$set": {"lead_id": lead["id"], "family_id": v.get("family_id") or lead.get("family_id")}})
    v.update(lead_id=lead["id"], family_id=v.get("family_id") or lead.get("family_id"))
    if lead.get("stage") in ("New", "Contacted"):
        await leads.set_stage(lead["id"], "Visit booked", user)
    if lead.get("stage") == "New" and not lead.get("first_contact_at"):
        await db.enquiries.update_one({"id": lead["id"]}, {"$set": {"first_contact_at": now_iso()}})


async def confirm_message(v, user):
    lead = v.get("lead_id") and await db.enquiries.find_one({"id": v["lead_id"]}, {"_id": 0})
    when = f" for {when_label(v['start'])} ({TYPES[v['type']]}" + (f", link {v['video_link']}" if v.get("video_link") else "") + ")"
    if lead:
        await leads.send_template(lead, "visit_confirmation", user, when)
    await db.outbox.insert_one({"id": uuid.uuid4().hex, "channel": "internal", "to": "studio", "subject": f"Visit booked — {v['name']} · {v['ref']}", "visit_id": v["id"],
                                "body": f"{TYPES[v['type']]} {when_label(v['start'])} with {v.get('consultant_name')}", "status": "Not sent (outbox only)", "created_at": now_iso()})


async def notify_waitlist(v):
    d = datetime.fromisoformat(v["start"]).astimezone(IST).date().isoformat()
    async for w in db.visit_waitlist.find({"date": d, "branch_id": v["branch_id"], "type": v["type"], "status": "Waiting"}, {"_id": 0}):
        await db.outbox.insert_one({"id": uuid.uuid4().hex, "channel": "whatsapp", "to": w["phone"], "subject": f"Waitlist — a slot opened on {day_label(date.fromisoformat(d))}",
                                    "body": f"Hello {w['name'].split()[0]}, a {TYPES[w['type']].lower()} slot opened on {day_label(date.fromisoformat(d))}. Reply to book it.",
                                    "status": "Not sent (outbox only)", "waitlist_id": w["id"], "lead_id": w.get("lead_id"), "created_at": now_iso()})
        await db.outbox.insert_one({"id": uuid.uuid4().hex, "channel": "internal", "to": "studio", "subject": f"Waitlist notice — {w['name']} · {d}", "body": "A slot freed on a waitlisted day",
                                    "status": "Not sent (outbox only)", "waitlist_id": w["id"], "created_at": now_iso()})
        await db.visit_waitlist.update_one({"id": w["id"]}, {"$set": {"status": "Notified", "notified_at": now_iso()}})


# ---------- scheduler: expire holds + 24 h / 2 h reminders (outbox) ----------
async def tick():
    now = datetime.now(timezone.utc)
    expired = 0
    async for v in db.visits.find({"status": "Held", "hold_until": {"$lt": now.isoformat()}}, {"_id": 0}):
        await release(v["id"])
        await db.visits.update_one({"id": v["id"], "status": "Held"}, {"$set": {"status": "Expired"}})
        await notify_waitlist(v)
        expired += 1
    sent = 0
    async for v in db.visits.find({"status": "Booked", "start": {"$gt": now.isoformat(), "$lte": (now + timedelta(hours=24)).isoformat()}}, {"_id": 0}):
        left = datetime.fromisoformat(v["start"]) - now
        key = "2h" if left <= timedelta(hours=2) else "24h"
        if v["reminders"].get(key) or (key == "24h" and v["reminders"].get("2h")):
            continue
        r = await db.visits.update_one({"id": v["id"], f"reminders.{key}": {"$exists": False}}, {"$set": {f"reminders.{key}": now.isoformat(), **({"reminders.24h": "skipped"} if key == "2h" and not v["reminders"].get("24h") else {})}})
        if not r.modified_count:
            continue
        lead = v.get("lead_id") and await db.enquiries.find_one({"id": v["lead_id"]}, {"_id": 0})
        body = f"Hello {v['name'].split()[0]}, a reminder: your VV Interio {TYPES[v['type']].lower()} is {'in 2 hours' if key == '2h' else 'tomorrow'} — {when_label(v['start'])}."
        await db.outbox.insert_one({"id": uuid.uuid4().hex, "channel": "whatsapp", "to": v["phone"], "subject": f"Reminder ({key}) — {v['name']} · {v['ref']}", "body": body,
                                    "status": "Not sent (outbox only)", "visit_id": v["id"], "lead_id": v.get("lead_id"), "created_at": now_iso()})
        if lead:
            await leads.add_history(lead["id"], None, "message", f"{key} visit reminder written to the test outbox (not sent)")
        sent += 1
    return {"expired_holds": expired, "reminders": sent}


async def scheduler():
    while True:
        try:
            await tick()
            import microsite
            await microsite.tick()
        except Exception:
            log.exception("visit scheduler tick failed")
        await asyncio.sleep(60)


# ---------- public booking ----------
def pub_branch(b):
    return {"id": b["id"], "name": b["name"], "city": b.get("city"), "test": b.get("test", False)}


@router.get("/public/visits/options", summary="Public: visit types with durations and branches")
async def pub_options():
    st = await settings()
    return {"types": [{"key": k, "label": v, "minutes": st["durations"][k]} for k, v in TYPES.items()], "hold_minutes": st["hold_minutes"],
            "branches": [pub_branch(b) async for b in db.branches.find({"active": True}, {"_id": 0}).sort("created_at", 1)]}


@router.get("/public/visits/slots", summary="Public: free slots for the next 21 days (IST labels; times are UTC ISO). Closed / holiday / fully booked days flagged")
async def pub_slots(req: Request, type: str = "showroom", branch_id: Optional[str] = None):
    limit(req, "slots", 60)
    if type not in TYPES:
        raise AppError(400, "Choose showroom, site or video visit", fields=["type"])
    b = await branch(branch_id)
    st = await settings()
    days, dur = await engine(type, b, datetime.now(timezone.utc).astimezone(IST).date(), st["horizon_days"], notice=st["public_notice_minutes"])
    for d in days:
        d["slots"] = [{"start": s["start"], "label": s["label"]} for s in d["slots"]]
    return {"type": type, "minutes": dur, "branch": pub_branch(b), "days": days, "timezone": "IST (UTC+05:30)"}


class HoldIn(BaseModel):
    type: str
    start: str
    branch_id: Optional[str] = None


@router.post("/public/visits/hold", summary="Public: hold a free slot for 10 minutes (409 'That time was just taken — pick another')")
async def pub_hold(b: HoldIn, req: Request):
    limit(req, "hold", 20)
    if b.type not in TYPES:
        raise AppError(400, "Choose showroom, site or video visit", fields=["type"])
    br = await branch(b.branch_id)
    st = await settings()
    cands, s, dur = await candidates_at(b.type, br, b.start, notice=st["public_notice_minutes"])
    if not cands:
        raise AppError(409, TAKEN, code="slot_taken")
    until = (datetime.now(timezone.utc) + timedelta(minutes=st["hold_minutes"])).isoformat()
    v = await new_visit(b.type, br, s, dur, cands, "Held", "public", hold_until=until)
    return {"hold_id": v["id"], "hold_until": until, "start_label": when_label(v["start"]), "minutes": dur}


class ConfirmIn(BaseModel):
    hold_id: str
    name: str = Field(default="", max_length=80)
    phone: str = Field(default="", max_length=20)
    society: str = Field(default="", max_length=80)
    flat: str = Field(default="", max_length=20)
    estimate_token: Optional[str] = Field(default=None, max_length=80)
    website: str = Field(default="", max_length=200, description="Honeypot — leave empty")
    referral_code: str = Field(default="", max_length=20)
    family_page: str = Field(default="", max_length=60)
    look: str = Field(default="", max_length=12, description="ID3 'Get this look': design code like MIN-06 or style id minimal-6 (Live designs only; others ignored)")


@router.post("/public/visits/confirm", summary="Public: confirm a held slot with name + 10-digit mobile → visit Booked, lead created or linked, confirmation in the test outbox")
async def pub_confirm(b: ConfirmIn, req: Request):
    limit(req, "confirm", 20)
    if not 2 <= len(b.name.strip()) <= 80:
        raise AppError(400, "Enter your name", fields=["name"])
    phone = leads.ten_digits(b.phone)
    v = await db.visits.find_one({"id": b.hold_id, "status": "Held"}, {"_id": 0})
    if not v:
        raise AppError(409, "Your hold ended — pick the time again", code="hold_expired")
    if b.website.strip():
        return {"ok": True}
    now = now_iso()
    expect = await db.slot_claims.count_documents({"visit_id": v["id"]})
    r = await db.slot_claims.update_many({"visit_id": v["id"], "hold_until": {"$gte": now}}, {"$set": {"hold_until": None}})
    if not expect or r.modified_count != expect:
        await release(v["id"])
        await db.visits.update_one({"id": v["id"]}, {"$set": {"status": "Expired"}})
        raise AppError(409, "Your 10-minute hold ended — pick the time again", code="hold_expired")
    est = None
    if b.estimate_token:
        est = await db.estimates.find_one({"token": b.estimate_token, "revoked": {"$ne": True}}, {"_id": 0, "id": 1, "ref": 1})
    lead, _ = await leads.ensure_lead(b.name, phone, "calculator" if est else "website", None, b.society.strip() or None, b.flat.strip().upper() or None, v["type"])
    import proof
    await proof.link_referral(lead["id"], b.referral_code)
    import microsite
    await microsite.mark_booked(b.family_page, lead["id"])
    if est and not lead.get("estimate_id"):
        await db.enquiries.update_one({"id": lead["id"]}, {"$set": {"estimate_id": est["id"], "estimate_ref": est["ref"]}})
        await db.estimates.update_one({"id": est["id"]}, {"$set": {"enquiry_id": lead["id"]}})
    lk = b.look.strip() and await db.indesign_styles.find_one({"$or": [{"code": b.look.strip().upper()}, {"id": b.look.strip().lower()}], "code": {"$exists": True}, "status": "Live"},
                                                          {"_id": 0, "code": 1, "name": 1})  # design code (MIN-06) or style id (minimal-6) from the flat page
    if lk:
        await db.enquiries.update_one({"id": lead["id"]}, {"$set": {"look_code": lk["code"]}})
        await leads.add_history(lead["id"], None, "look", f"Wants the look {lk['code']} · {lk['name']} (public design page)")
    await db.visits.update_one({"id": v["id"]}, {"$set": {"status": "Booked", "hold_until": None, "name": " ".join(b.name.split()), "phone": phone}})
    v.update(status="Booked", name=" ".join(b.name.split()), phone=phone)
    await link_lead(v, lead, None)
    await vlog(v, None, f"{TYPES[v['type']]} booked online for {when_label(v['start'])}")
    await confirm_message(v, None)
    br = await branch(v["branch_id"])
    return {"ok": True, "ref": v["ref"], "message": "Visit booked", "type_label": TYPES[v["type"]], "start_label": when_label(v["start"]), "minutes": v["duration"], "branch": pub_branch(br)}


class WaitIn(BaseModel):
    type: str
    date: str
    branch_id: Optional[str] = None
    name: str = Field(default="", max_length=80)
    phone: str = Field(default="", max_length=20)
    society: str = Field(default="", max_length=80)
    flat: str = Field(default="", max_length=20)


@router.post("/public/visits/waitlist", summary="Public: join the waitlist for a fully booked day; staff are told (outbox) when a slot frees")
async def pub_wait(b: WaitIn, req: Request):
    limit(req, "waitlist", 10)
    if b.type not in TYPES:
        raise AppError(400, "Choose showroom, site or video visit", fields=["type"])
    if not 2 <= len(b.name.strip()) <= 80:
        raise AppError(400, "Enter your name", fields=["name"])
    phone = leads.ten_digits(b.phone)
    try:
        date.fromisoformat(b.date)
    except ValueError:
        raise AppError(400, "Pick a day", fields=["date"])
    br = await branch(b.branch_id)
    lead, _ = await leads.ensure_lead(b.name, phone, "website", None, b.society.strip() or None, b.flat.strip().upper() or None, b.type)
    w = {"id": uuid.uuid4().hex, "date": b.date, "type": b.type, "branch_id": br["id"], "name": " ".join(b.name.split()), "phone": phone, "lead_id": lead["id"], "status": "Waiting", "created_at": now_iso()}
    await db.visit_waitlist.insert_one(dict(w))
    await leads.add_history(lead["id"], None, "waitlist", f"Joined the waitlist for {day_label(date.fromisoformat(b.date))} ({TYPES[b.type]})")
    return {"ok": True, "message": "You're on the waitlist — we'll message you if a slot opens"}


# ---------- staff: slots + booking ----------
@router.get("/visits/slots", summary="Staff: free slots (21 days) for a type, optionally for one consultant / room; Q-409 ≤1.5 s")
async def staff_slots(type: str = "showroom", branch_id: Optional[str] = None, consultant_id: Optional[str] = None, room_id: Optional[str] = None,
                      start: Optional[str] = None, days: int = Query(21, ge=1, le=31), user=Depends(STAFF)):
    if type not in TYPES:
        raise AppError(400, "Choose showroom, site or video visit", fields=["type"])
    b = await branch(branch_id)
    first = date.fromisoformat(start) if start else datetime.now(timezone.utc).astimezone(IST).date()
    t0 = _time.perf_counter()
    out, dur = await engine(type, b, first, days, consultant_id, room_id)
    return {"type": type, "minutes": dur, "branch_id": b["id"], "days": out, "rooms": b["rooms"], "consultants": await pool(b), "ms": round((_time.perf_counter() - t0) * 1000, 1)}


async def flat_address(lead=None, fam=None):
    unit_id = None
    if fam and fam.get("flats"):
        unit_id = fam["flats"][0]["unit_id"]
    elif lead:
        unit_id = await leads.find_unit(lead.get("society"), lead.get("flat"))
    if not unit_id:
        return None
    u = await db.units.find_one({"id": unit_id}, {"_id": 0})
    s = await db.sites.find_one({"id": u["site_id"]}, {"_id": 0, "name": 1, "address": 1, "city": 1})
    t = await db.towers.find_one({"id": u.get("tower_id")}, {"_id": 0, "name": 1})
    return ", ".join(x for x in [f"Flat {u['label']}", (t or {}).get("name"), s.get("name"), s.get("address"), s.get("city")] if x)


@router.get("/visits/prefill", summary="Staff: name, masked mobile and site address (from the flat profile) for a lead or family")
async def prefill(lead_id: Optional[str] = None, family_id: Optional[str] = None, user=Depends(STAFF)):
    lead = await leads.get_lead(lead_id, user) if lead_id else None
    fam = await db.projects.find_one({"id": family_id or (lead or {}).get("family_id"), "kind": "family"}, {"_id": 0}) if (family_id or (lead or {}).get("family_id")) else None
    if family_id and not fam:
        raise AppError(404, "Family not found")
    name = (lead or {}).get("name") or (fam or {}).get("name")
    ph = (lead or {}).get("phone") or (fam or {}).get("family", {}).get("mobile")
    full = user["role"] == "Owner" or (lead and leads.full_phone(user, lead))
    return {"lead_id": lead_id, "family_id": (fam or {}).get("id"), "name": name, "phone": ph if full else leads.mask(ph),
            "address": await flat_address(lead, fam), "visit_type": (lead or {}).get("visit_type")}


class BookIn(BaseModel):
    type: str
    start: str
    branch_id: Optional[str] = None
    consultant_id: Optional[str] = None
    room_id: Optional[str] = None
    lead_id: Optional[str] = None
    family_id: Optional[str] = None
    name: str = Field(default="", max_length=80)
    phone: str = Field(default="", max_length=20)
    address: str = Field(default="", max_length=300)
    video_link: str = Field(default="", max_length=300)


def check_link(link):
    link = (link or "").strip()
    if link and not re.match(r"^https://[^\s]+$", link):
        raise AppError(400, "Paste the full https:// video-call link", fields=["video_link"])
    return link or None


@router.post("/visits", summary="Staff: book a visit for a lead / family / new contact with consultant + room; atomic — 409 'That time was just taken — pick another'")
async def book(b: BookIn, user=Depends(STAFF)):
    if b.type not in TYPES:
        raise AppError(400, "Choose showroom, site or video visit", fields=["type"])
    link = check_link(b.video_link) if b.type == "video" else None
    lead = await leads.get_lead(b.lead_id, user) if b.lead_id else None
    fam = await db.projects.find_one({"id": b.family_id, "kind": "family"}, {"_id": 0}) if b.family_id else None
    if b.family_id and not fam:
        raise AppError(404, "Family not found")
    if not lead:
        name = b.name.strip() or (fam or {}).get("name") or ""
        if not 2 <= len(name) <= 80:
            raise AppError(400, "Enter the name", fields=["name"])
        phone = (fam or {}).get("family", {}).get("mobile") or leads.ten_digits(b.phone)
        lead, _ = await leads.ensure_lead(name, phone, "phone", user, visit_type=b.type)
        if fam and not lead.get("family_id"):
            await db.enquiries.update_one({"id": lead["id"]}, {"$set": {"family_id": fam["id"]}})
            lead["family_id"] = fam["id"]
    br = await branch(b.branch_id)
    cands, s, dur = await candidates_at(b.type, br, b.start, b.consultant_id, b.room_id)
    if not cands:
        raise AppError(409, TAKEN, code="slot_taken")
    address = b.address.strip() or (await flat_address(lead, fam) if b.type == "site" else None)
    v = await new_visit(b.type, br, s, dur, cands, "Booked", "staff", user, name=lead["name"], phone=lead["phone"], address=address, video_link=link,
                        family_id=(fam or {}).get("id") or lead.get("family_id"))
    await link_lead(v, lead, user)
    if v.get("family_id"):  # VVC2: a VV customer at Lead → Visit booked
        import vvc2
        await vvc2.booked_visit(v["family_id"], v["id"])
    await vlog(v, user, f"{TYPES[b.type]} booked for {when_label(v['start'])} with {v['consultant_name']}" + (f" · {rooms_of(br).get(v['room_id'])}" if v.get("room_id") else ""))
    await confirm_message(v, user)
    return vrow(await db.visits.find_one({"id": v["id"]}, {"_id": 0}), user, rooms_of(br))


@router.get("/visits/{vid}", summary="Visit detail")
async def visit(vid: str, user=Depends(STAFF)):
    v = await get_visit(vid, user)
    return vrow(v, user, rooms_of(await branch(v["branch_id"])))


class LinkIn(BaseModel):
    video_link: str = Field(max_length=300)


@router.patch("/visits/{vid}/video-link", summary="Staff: paste the video-call link (no Meet/Zoom integration)")
async def set_link(vid: str, b: LinkIn, user=Depends(STAFF)):
    v = await get_visit(vid, user)
    if v["type"] != "video":
        raise AppError(400, "Only video visits have a call link")
    await db.visits.update_one({"id": vid}, {"$set": {"video_link": check_link(b.video_link)}})
    await vlog(v, user, "Video-call link added")
    return await visit(vid, user)


class ReasonIn(BaseModel):
    reason: str = Field(default="", max_length=300)
    start: Optional[str] = None
    consultant_id: Optional[str] = None
    room_id: Optional[str] = None


def need_reason(r):
    if len(r.strip()) < 3:
        raise AppError(400, "Give a reason", fields=["reason"])
    return r.strip()


@router.post("/visits/{vid}/reschedule", summary="Reschedule (reason required): claims the new time atomically, frees the old slot, logs it")
async def reschedule(vid: str, b: ReasonIn, user=Depends(STAFF)):
    v = await get_visit(vid, user)
    reason = need_reason(b.reason)
    if v["status"] != "Booked":
        raise AppError(400, "Only booked visits can be rescheduled")
    if not b.start:
        raise AppError(400, "Pick the new time", fields=["start"])
    br = await branch(v["branch_id"])
    cands, s, dur = await candidates_at(v["type"], br, b.start, b.consultant_id or v["consultant_id"], b.room_id, ignore=vid)
    if not cands:
        raise AppError(409, TAKEN, code="slot_taken")
    c = await claim_first(vid, cands, s, dur)
    new_ids = [i for i, _ in claim_ids(c["consultant_id"], c["room_id"], s, dur)]
    await release(vid, keep=new_ids)
    old = when_label(v["start"])
    await db.visits.update_one({"id": vid}, {"$set": {"start": utc(s).isoformat(), "end": utc(s + timedelta(minutes=dur)).isoformat(), "duration": dur, "reminders": {},
                                                      "consultant_id": c["consultant_id"], "consultant_name": c["consultant_name"], "room_id": c["room_id"], "reason": reason}})
    await vlog(v, user, f"Visit rescheduled from {old} to {when_label(utc(s).isoformat())} — {reason}")
    await notify_waitlist(v)
    return await visit(vid, user)


@router.post("/visits/{vid}/cancel", summary="Cancel (reason required): frees the slot, logs it, tells the waitlist (outbox)")
async def cancel(vid: str, b: ReasonIn, user=Depends(STAFF)):
    v = await get_visit(vid, user)
    reason = need_reason(b.reason)
    if v["status"] != "Booked":
        raise AppError(400, "Only booked visits can be cancelled")
    await release(vid)
    await db.visits.update_one({"id": vid}, {"$set": {"status": "Cancelled", "reason": reason, "cancelled_at": now_iso()}})
    await vlog(v, user, f"Visit {v['ref']} cancelled — {reason}")
    if v.get("family_id"):  # VVC2: undo an automatic Visit booked
        import vvc2
        await vvc2.cancelled_visit(v)
    await notify_waitlist(v)
    return await visit(vid, user)


@router.post("/visits/{vid}/check-in", summary="Front desk check-in: opens (creates or links) the family ready for Present; lead → Visited")
async def check_in(vid: str, user=Depends(STAFF)):
    v = await get_visit(vid, user)
    if v["status"] not in ("Booked", "Waiting"):
        raise AppError(400, f"This visit is {v['status'].lower()}")
    fid = v.get("family_id")
    if not fid and v.get("lead_id"):
        fid = (await leads.convert(v["lead_id"], user))["family_id"]
    await db.visits.update_one({"id": vid}, {"$set": {"status": "Checked in", "checked_in_at": now_iso(), "family_id": fid}})
    v["family_id"] = fid
    if v.get("lead_id"):
        lead = await db.enquiries.find_one({"id": v["lead_id"]}, {"_id": 0, "stage": 1})
        if lead and lead["stage"] in ("New", "Contacted", "Visit booked"):
            await leads.set_stage(v["lead_id"], "Visited", user)
    await vlog(v, user, f"Checked in for {TYPES[v['type']].lower()} ({v['ref']})")
    return {"family_id": fid, "visit": await visit(vid, user)}


@router.post("/visits/{vid}/no-show", summary="Mark a visit No-show (only once its start time has passed)")
async def no_show(vid: str, user=Depends(STAFF)):
    v = await get_visit(vid, user)
    if v["status"] != "Booked":
        raise AppError(400, "Only booked visits can be marked no-show")
    if datetime.fromisoformat(v["start"]) > datetime.now(timezone.utc):
        raise AppError(400, "You can mark no-show once the visit time has started")
    await db.visits.update_one({"id": vid}, {"$set": {"status": "No-show", "no_show_at": now_iso()}})
    await vlog(v, user, f"No-show for {TYPES[v['type']].lower()} ({v['ref']})")
    return await visit(vid, user)


@router.post("/visits/{vid}/reveal", summary="Front desk: show the full mobile for check-in (audited 'Show number')")
async def reveal(vid: str, user=Depends(STAFF)):
    v = await get_visit(vid, user)
    if user["role"] not in ("Owner", "Front desk") and v.get("consultant_id") != user["id"]:
        raise AppError(403, "Only the owner, the visit's consultant or front desk can see this number")
    await leads.audit(v.get("lead_id"), user, "show_number", f"Show number (visit {v['ref']})")
    return {"phone": v["phone"]}


class WalkIn(BaseModel):
    name: str = Field(default="", max_length=80)
    phone: str = Field(default="", max_length=20)
    branch_id: Optional[str] = None
    consultant_id: Optional[str] = None
    society: str = Field(default="", max_length=80)
    flat: str = Field(default="", max_length=20)


@router.post("/visits/walk-in", summary="Front desk: add a walk-in (lead + showroom visit from now; 'Waiting' if nobody is free)")
async def walk_in(b: WalkIn, user=Depends(STAFF)):
    if not 2 <= len(b.name.strip()) <= 80:
        raise AppError(400, "Enter the name", fields=["name"])
    phone = leads.ten_digits(b.phone)
    br = await branch(b.branch_id)
    st = await settings()
    dur = st["durations"]["showroom"]
    now = datetime.now(timezone.utc).astimezone(IST)
    s = now.replace(minute=now.minute - now.minute % BLOCK, second=0, microsecond=0)
    lead, created = await leads.ensure_lead(b.name, phone, "walk-in", user, b.society.strip() or None, b.flat.strip().upper() or None, "showroom")
    avs = [a for a in await pool(br, b.consultant_id) if works(a, br, s.date(), s.hour * 60 + s.minute, dur)]
    taken = await claimed(s, s + timedelta(minutes=dur))
    bl = blocks(s, dur)
    rooms = [r["id"] for r in br["rooms"]]
    cands = [{"consultant_id": a["user_id"], "consultant_name": a["name"], "room_id": r} for a in avs if not any(f"c|{a['user_id']}|{k}" in taken for k in bl)
             for r in rooms if all(f"r|{r}|{k}" not in taken for k in bl)]
    try:
        v = await new_visit("showroom", br, s, dur, cands, "Booked", "walk-in", user, name=lead["name"], phone=phone, family_id=lead.get("family_id")) if cands else None
    except AppError:
        v = None
    if not v:
        v = {"id": uuid.uuid4().hex, "ref": "VIS-" + uuid.uuid4().hex[:6].upper(), "type": "showroom", "status": "Waiting", "branch_id": br["id"], "start": utc(s).isoformat(),
             "end": utc(s + timedelta(minutes=dur)).isoformat(), "duration": dur, "consultant_id": None, "consultant_name": None, "room_id": None, "name": lead["name"], "phone": phone,
             "lead_id": None, "family_id": lead.get("family_id"), "address": None, "video_link": None, "source": "walk-in", "reminders": {}, "history": [], "created_by": user["id"], "created_at": now_iso()}
        await db.visits.insert_one(dict(v))
    await link_lead(v, lead, user)
    await vlog(v, user, f"Walk-in at {br['name']} ({'waiting — nobody free' if v['status'] == 'Waiting' else v['consultant_name']})")
    return await visit(v["id"], user)


# ---------- agenda, calendar, utilisation ----------
async def visits_between(lo, hi, f=None):
    q = {"start": {"$gte": utc(lo).isoformat(), "$lt": utc(hi).isoformat()}, "status": {"$in": ["Booked", "Checked in", "No-show", "Completed", "Waiting"]}, "archived": {"$ne": True}, **(f or {})}
    return [v async for v in db.visits.find(q, {"_id": 0}).sort("start", 1)]


@router.get("/visits-today", summary="Front desk 'Today' agenda for a branch (IST day): visits, waitlist, walk-ins")
async def today(branch_id: Optional[str] = None, user=Depends(STAFF)):
    br = await branch(branch_id)
    d = datetime.now(timezone.utc).astimezone(IST).date()
    lo = datetime.combine(d, time(0), IST)
    f = {"branch_id": br["id"], **({"consultant_id": user["id"]} if user["role"] == "Consultant" else {})}
    rows = [vrow(v, user, rooms_of(br)) for v in await visits_between(lo, lo + timedelta(days=1), f)]
    wait = [{"id": w["id"], "name": w["name"], "type": w["type"], "status": w["status"]} async for w in db.visit_waitlist.find({"date": d.isoformat(), "branch_id": br["id"]}, {"_id": 0})]
    return {"date": d.isoformat(), "label": d.strftime("%A %d %B %Y"), "branch": br, "visits": rows, "waitlist": wait,
            "branches": [{"id": b["id"], "name": b["name"]} async for b in db.branches.find({"active": True}, {"_id": 0}).sort("created_at", 1)],
            "counts": {s: sum(r["status"] == s for r in rows) for s in ("Booked", "Checked in", "No-show", "Waiting")}}


@router.get("/visits-calendar", summary="Day / week calendar in IST (Owner / Front desk: all, filter by consultant; Consultant: own calendar)")
async def calendar(view: str = "week", start: Optional[str] = None, consultant_id: Optional[str] = None, branch_id: Optional[str] = None, user=Depends(STAFF)):
    d = date.fromisoformat(start) if start else datetime.now(timezone.utc).astimezone(IST).date()
    if view == "week":
        d -= timedelta(days=d.weekday())
    n = 7 if view == "week" else 1
    lo = datetime.combine(d, time(0), IST)
    cid = user["id"] if user["role"] == "Consultant" else consultant_id
    f = {**({"consultant_id": cid} if cid else {}), **({"branch_id": branch_id} if branch_id else {})}
    rooms = {}
    async for b in db.branches.find({}, {"_id": 0, "rooms": 1}):
        rooms.update(rooms_of(b))
    rows = [vrow(v, user, rooms) for v in await visits_between(lo, lo + timedelta(days=n), f)]
    users = [{"id": a["user_id"], "name": a["name"]} for a in await pool(await branch(branch_id))] if user["role"] != "Consultant" else []
    return {"view": view, "start": d.isoformat(), "days": [{"date": (d + timedelta(days=i)).isoformat(), "label": day_label(d + timedelta(days=i))} for i in range(n)],
            "visits": rows, "consultants": users, "mine": user["role"] == "Consultant", "hours": {"from": 9, "to": 20}}


@router.get("/visits-utilisation", summary="Utilisation: booked vs available hours per consultant and room, no-show rate (IST date range, default this week)")
async def utilisation(start: Optional[str] = None, end: Optional[str] = None, user=Depends(DESK)):
    today_ = datetime.now(timezone.utc).astimezone(IST).date()
    a = date.fromisoformat(start) if start else today_ - timedelta(days=today_.weekday())
    z = date.fromisoformat(end) if end else a + timedelta(days=6)
    if z < a or (z - a).days > 92:
        raise AppError(400, "Pick a range of up to 92 days", fields=["end"])
    lo, hi = datetime.combine(a, time(0), IST), datetime.combine(z + timedelta(days=1), time(0), IST)
    import demo
    vs = await visits_between(lo, hi, await demo.real_filter())
    people, rooms = [], []
    async for br in db.branches.find({"active": True}, {"_id": 0}):
        hol = {h["date"] for h in br.get("holidays", [])}
        open_days = [a + timedelta(days=i) for i in range((z - a).days + 1) if br["hours"][(a + timedelta(days=i)).weekday()] and (a + timedelta(days=i)).isoformat() not in hol]
        for av in await pool(br):
            mins = 0
            for d in open_days:
                w, h = av["weekly"][d.weekday()], br["hours"][d.weekday()]
                if w and not on_leave(av, d):
                    mins += max(0, min(hm(w["to"]), hm(h["close"])) - max(hm(w["from"]), hm(h["open"])))
            mine = [v for v in vs if v.get("consultant_id") == av["user_id"]]
            people.append(stat(av["name"], av["user_id"], br["name"], mins, mine))
        for r in br["rooms"]:
            mins = sum(hm(br["hours"][d.weekday()]["close"]) - hm(br["hours"][d.weekday()]["open"]) for d in open_days)
            rooms.append(stat(r["name"], r["id"], br["name"], mins, [v for v in vs if v.get("room_id") == r["id"]]))
    return {"start": a.isoformat(), "end": z.isoformat(), "consultants": people, "rooms": rooms}


def stat(name, sid, bname, avail_min, vs):
    booked = sum(v["duration"] for v in vs if v["status"] != "Waiting")
    done = [v for v in vs if v["status"] in ("Checked in", "Completed", "No-show")]
    ns = sum(v["status"] == "No-show" for v in vs)
    return {"id": sid, "name": name, "branch": bname, "available_hours": round(avail_min / 60, 1), "booked_hours": round(booked / 60, 1),
            "utilisation_pct": round(100 * booked / avail_min) if avail_min else 0, "visits": len(vs), "no_shows": ns, "no_show_rate_pct": round(100 * ns / len(done)) if done else 0}


@router.post("/visits-tick", summary="Owner: run the visit scheduler now (expire 10-minute holds, write 24 h / 2 h reminders to the outbox)")
async def run_tick(user=Depends(OWNER)):
    return await tick()
