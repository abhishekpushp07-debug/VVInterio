"""FOL1: quotation follow-ups for the sales desk (Owner / Consultant). A passive list in India time: links opened today, unopened links expiring
today or tomorrow, and sent quotations with no opened link for more than 7 days. Nothing is sent; Resend is the POL1 link flow + a WhatsApp tap."""
import uuid
from datetime import date, datetime, timedelta, timezone
from typing import Literal, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from core import IST, AppError, db, now_iso
from cus3 import fam_mobile
from families import log
from routes_studio import roles_only

router = APIRouter(prefix="/api", tags=["FOL1 quotation follow-ups"])
sales = roles_only(["Owner", "Consultant"], "Only the owner or a consultant can see follow-ups")
SILENT_DAYS, FRESH_HOURS = 7, 48


CHIPS = ("Called – no answer", "Spoke – thinking", "Asked for changes", "Call back on…")
NOTE_MAX = 280


class NoteIn(BaseModel):
    chip: Optional[Literal[CHIPS]] = None
    text: str = Field("", max_length=20000, description=f"free text, at most {NOTE_MAX} characters")
    callback_on: Optional[date] = Field(None, description="India date, today or later; required with the \"Call back on…\" chip")


def nice(d):
    return datetime.strptime(d, "%Y-%m-%d").strftime("%a %d %b").replace(" 0", " ")


def note_out(n):
    return {k: n.get(k) for k in ("id", "number", "chip", "text", "note", "callback_on", "by", "at")}


async def notes_by_number(numbers):
    out = {}
    async for n in db.followup_notes.find({"number": {"$in": list(numbers)}, "archived": {"$ne": True}}, {"_id": 0}).sort("at", -1):
        out.setdefault(n["number"], []).append(n)
    return out


async def live_number(number):
    q = await db.quotations.find_one({"number": number, "archived": {"$ne": True}}, {"_id": 0, "family_id": 1}, sort=[("version", -1)])
    if not q or not await db.projects.find_one({"id": q["family_id"], "archived": {"$ne": True}}, {"_id": 1}):
        raise AppError(404, "Quotation not found")
    return q


@router.post("/quotations/{number}/follow-up-notes", summary="FOL2: add a follow-up note to a quotation (Owner / Consultant): a chip and / or free text (max 280), optional call-back date (IST, today or later); one money-only Timeline line")
async def add_note(number: str, b: NoteIn, user=Depends(sales)):
    q = await live_number(number)
    text = b.text.strip()
    if not b.chip and not text:
        raise AppError(400, "Write a note or pick one of the quick notes", fields=["text"])
    if len(text) > NOTE_MAX:
        raise AppError(400, f"Keep the note to {NOTE_MAX} characters ({len(text)} now)", fields=["text"])
    today = datetime.now(IST).date()
    if b.chip == CHIPS[3] and not b.callback_on:
        raise AppError(400, "Pick the call-back date", fields=["callback_on"])
    if b.callback_on and b.callback_on < today:
        raise AppError(400, "The call-back date is in the past: pick today or a later date", fields=["callback_on"])
    if b.callback_on and b.callback_on > today + timedelta(days=366):
        raise AppError(400, "Pick a call-back date within the next year", fields=["callback_on"])
    cb = b.callback_on.isoformat() if b.callback_on else None
    head = f"Call back on {nice(cb)}" if b.chip == CHIPS[3] else b.chip
    note = " – ".join(x for x in (head, text) if x) if head else text
    if cb and b.chip != CHIPS[3]:
        note += f" (call back {nice(cb)})"
    n = {"id": uuid.uuid4().hex[:12], "number": number, "family_id": q["family_id"], "chip": b.chip, "text": text, "note": note, "callback_on": cb, "by": user["name"], "at": now_iso()}
    await db.followup_notes.insert_one(dict(n))
    await log(q["family_id"], user["name"], f"Follow-up: {note} ({number})")
    return note_out(n)


@router.get("/quotations/{number}/follow-up-notes", summary="FOL2: every follow-up note on a quotation, newest first (Owner / Consultant)")
async def list_notes(number: str, user=Depends(sales)):
    await live_number(number)
    return {"number": number, "notes": [note_out(n) for n in (await notes_by_number([number])).get(number, [])]}


def ist_midnight(now, days=0):
    d = now.astimezone(IST).date() + timedelta(days=days)
    return datetime(d.year, d.month, d.day, tzinfo=IST).astimezone(timezone.utc).isoformat()


@router.get("/quotations/follow-ups", summary="FOL1 + FOL2: follow-ups in India time — call back today (FOL2, first), opened today, unopened links expiring today or tomorrow, sent 7+ days ago with no link opened, waiting for a future call-back (FOL2, last, collapsed). A card with a call-back date is only in the call-back groups (Owner / Consultant)")  # noqa: E501
async def follow_ups(user=Depends(sales)):
    now = datetime.now(timezone.utc)
    nowz, today, day_after = now.isoformat(), ist_midnight(now), ist_midnight(now, 2)
    fams = {f["id"]: f async for f in db.projects.find({"kind": "family", "archived": {"$ne": True}}, {"_id": 0, "id": 1, "name": 1, "mobile": 1, "family": 1})}
    qs = {q["id"]: q async for q in db.quotations.find({"archived": {"$ne": True}, "status": "sent", "family_id": {"$in": list(fams)}},
                                                       {"_id": 0, "id": 1, "number": 1, "version": 1, "family_id": 1, "flat": 1, "sent_at": 1, "used_as_deal_at": 1, "total": 1})}
    links = [s async for s in db.quote_links.find({"archived": {"$ne": True}, "quotation_id": {"$in": list(qs)}}, {"_id": 0, "token_hash": 0})]

    notes = await notes_by_number({q["number"] for q in qs.values()})

    def card(q, **extra):
        f = fams[q["family_id"]]
        num = fam_mobile(f)
        ns = notes.get(q["number"], [])
        return {"quotation_id": q["id"], "number": q["number"], "version": q["version"], "family_id": q["family_id"], "family": f.get("name"), "flat": q.get("flat"),
                "sent_at": q.get("sent_at"), "total": q.get("total"), "tel": f"+{num}" if num else None,
                "last_note": note_out(ns[0]) if ns else None, "notes_count": len(ns), "callback_on": ns[0]["callback_on"] if ns else None, **extra}
    latest_open = {}
    for s in links:
        n = qs[s["quotation_id"]]["number"]
        if (s.get("opened_at") or "") >= today and s["opened_at"] > latest_open.get(n, {}).get("opened_at", ""):
            latest_open[n] = s
    latest = {}
    for q in qs.values():
        if q["number"] not in latest or q["version"] > latest[q["number"]]["version"]:
            latest[q["number"]] = q
    dealt = {q["number"] for q in qs.values() if q.get("used_as_deal_at")}  # any version used as the deal: no chasing
    ist_today = now.astimezone(IST).date().isoformat()
    cbs = {n: notes[n][0]["callback_on"] for n in latest if n not in dealt and notes.get(n) and notes[n][0].get("callback_on")}  # FOL2: the latest note's date rules
    due = sorted((card(latest[n], overdue=d < ist_today) for n, d in cbs.items() if d <= ist_today), key=lambda x: x["callback_on"])
    waiting = sorted((card(latest[n]) for n, d in cbs.items() if d > ist_today), key=lambda x: x["callback_on"])
    opened = sorted((card(qs[s["quotation_id"]], link_id=s["id"], opened_at=s["opened_at"]) for n, s in latest_open.items() if n not in cbs),
                    key=lambda x: x["opened_at"], reverse=True)
    newest, opened_numbers = {}, {qs[s["quotation_id"]]["number"] for s in links if s.get("opened_at")}
    for s in links:  # per number: its newest unrevoked link; the card (and Resend) is always the latest sent version
        n = qs[s["quotation_id"]]["number"]
        if not s.get("revoked_at") and s["created_at"] > newest.get(n, {}).get("created_at", ""):
            newest[n] = s
    expiring = sorted((card(latest[n], link_id=s["id"], link_version=qs[s["quotation_id"]]["version"], expires_at=s["expires_at"], link_created_at=s["created_at"])
                       for n, s in newest.items() if n not in dealt and n not in cbs and n not in opened_numbers and nowz < s["expires_at"] < day_after),
                      key=lambda x: x["expires_at"])
    newest_link = {}
    for s in links:
        n = qs[s["quotation_id"]]["number"]
        newest_link[n] = max(newest_link.get(n, ""), s["created_at"])
    silent_before, fresh = (now - timedelta(days=SILENT_DAYS)).isoformat(), (now - timedelta(hours=FRESH_HOURS)).isoformat()
    skip = {x["number"] for x in expiring}
    silent = sorted((card(q, last_link_at=newest_link.get(n)) for n, q in latest.items() if n not in dealt and n not in cbs and (q.get("sent_at") or "9") < silent_before
                     and n not in opened_numbers and n not in skip and newest_link.get(n, "") < fresh), key=lambda x: x["sent_at"])
    return {"today": ist_today, "timezone": "Asia/Kolkata",
            "groups": [{"id": "callback_today", "label": "Call back today", "items": due},
                       {"id": "opened_today", "label": "Opened today", "items": opened},
                       {"id": "expiring", "label": "Expiring, not opened", "items": expiring},
                       {"id": "silent", "label": f"No response in {SILENT_DAYS} days", "items": silent},
                       {"id": "waiting", "label": "Waiting for call-back", "items": waiting, "collapsed": True}]}
