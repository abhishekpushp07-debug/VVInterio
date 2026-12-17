"""FOL1: quotation follow-ups for the sales desk (Owner / Consultant). A passive list in India time: links opened today, unopened links expiring
today or tomorrow, and sent quotations with no opened link for more than 7 days. Nothing is sent; Resend is the POL1 link flow + a WhatsApp tap."""
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends

from core import IST, db
from cus3 import fam_mobile
from routes_studio import roles_only

router = APIRouter(prefix="/api", tags=["FOL1 quotation follow-ups"])
sales = roles_only(["Owner", "Consultant"], "Only the owner or a consultant can see follow-ups")
SILENT_DAYS, FRESH_HOURS = 7, 48


def ist_midnight(now, days=0):
    d = now.astimezone(IST).date() + timedelta(days=days)
    return datetime(d.year, d.month, d.day, tzinfo=IST).astimezone(timezone.utc).isoformat()


@router.get("/quotations/follow-ups", summary="FOL1: follow-ups in India time — opened today, unopened links expiring today or tomorrow, sent 7+ days ago with no link opened (Owner / Consultant)")
async def follow_ups(user=Depends(sales)):
    now = datetime.now(timezone.utc)
    nowz, today, day_after = now.isoformat(), ist_midnight(now), ist_midnight(now, 2)
    fams = {f["id"]: f async for f in db.projects.find({"kind": "family", "archived": {"$ne": True}}, {"_id": 0, "id": 1, "name": 1, "mobile": 1, "family": 1})}
    qs = {q["id"]: q async for q in db.quotations.find({"archived": {"$ne": True}, "status": "sent", "family_id": {"$in": list(fams)}},
                                                       {"_id": 0, "id": 1, "number": 1, "version": 1, "family_id": 1, "flat": 1, "sent_at": 1, "used_as_deal_at": 1, "total": 1})}
    links = [s async for s in db.quote_links.find({"archived": {"$ne": True}, "quotation_id": {"$in": list(qs)}}, {"_id": 0, "token_hash": 0})]

    def card(q, **extra):
        f = fams[q["family_id"]]
        num = fam_mobile(f)
        return {"quotation_id": q["id"], "number": q["number"], "version": q["version"], "family_id": q["family_id"], "family": f.get("name"), "flat": q.get("flat"),
                "sent_at": q.get("sent_at"), "total": q.get("total"), "tel": f"+{num}" if num else None, **extra}
    latest_open = {}
    for s in links:
        n = qs[s["quotation_id"]]["number"]
        if (s.get("opened_at") or "") >= today and s["opened_at"] > latest_open.get(n, {}).get("opened_at", ""):
            latest_open[n] = s
    opened = sorted((card(qs[s["quotation_id"]], link_id=s["id"], opened_at=s["opened_at"]) for s in latest_open.values()), key=lambda x: x["opened_at"], reverse=True)
    latest = {}
    for q in qs.values():
        if q["number"] not in latest or q["version"] > latest[q["number"]]["version"]:
            latest[q["number"]] = q
    dealt = {q["number"] for q in qs.values() if q.get("used_as_deal_at")}  # any version used as the deal: no chasing
    newest, opened_numbers = {}, {qs[s["quotation_id"]]["number"] for s in links if s.get("opened_at")}
    for s in links:  # per number: its newest unrevoked link; the card (and Resend) is always the latest sent version
        n = qs[s["quotation_id"]]["number"]
        if not s.get("revoked_at") and s["created_at"] > newest.get(n, {}).get("created_at", ""):
            newest[n] = s
    expiring = sorted((card(latest[n], link_id=s["id"], link_version=qs[s["quotation_id"]]["version"], expires_at=s["expires_at"], link_created_at=s["created_at"])
                       for n, s in newest.items() if n not in dealt and n not in opened_numbers and nowz < s["expires_at"] < day_after),
                      key=lambda x: x["expires_at"])
    newest_link = {}
    for s in links:
        n = qs[s["quotation_id"]]["number"]
        newest_link[n] = max(newest_link.get(n, ""), s["created_at"])
    silent_before, fresh = (now - timedelta(days=SILENT_DAYS)).isoformat(), (now - timedelta(hours=FRESH_HOURS)).isoformat()
    skip = {x["number"] for x in expiring}
    silent = sorted((card(q, last_link_at=newest_link.get(n)) for n, q in latest.items() if n not in dealt and (q.get("sent_at") or "9") < silent_before
                     and n not in opened_numbers and n not in skip and newest_link.get(n, "") < fresh), key=lambda x: x["sent_at"])
    return {"today": now.astimezone(IST).date().isoformat(), "timezone": "Asia/Kolkata",
            "groups": [{"id": "opened_today", "label": "Opened today", "items": opened},
                       {"id": "expiring", "label": "Expiring, not opened", "items": expiring},
                       {"id": "silent", "label": f"No response in {SILENT_DAYS} days", "items": silent}]}
