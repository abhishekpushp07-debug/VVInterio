"""CUS4 — accountant month pack + staff-tapped WhatsApp (REQ-1079..1087). Nothing is ever sent by the system: the API only
builds a wa.me link for a tap and logs it on the family Timeline. Receipt bytes are read, never re-rendered."""
import asyncio
import os
import secrets
import tempfile
import zipfile
from datetime import datetime, timedelta, timezone
from typing import Optional
from urllib.parse import quote

from fastapi import APIRouter, Depends, Query
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, Response
from starlette.background import BackgroundTask
from pydantic import BaseModel

from core import AppError, db
from cus2 import allocate, inr, money, settings, today_ist
from families import get_family, log
from cus3 import MONTH, csv_text, fam_mobile, month_lines

router = APIRouter(prefix="/api/cus4", tags=["CUS4 month pack & WhatsApp share"])
SHARE_DAYS = 7
NO_MOBILE = "Add a mobile number first"




def nice_date(iso):
    return datetime.strptime(iso, "%Y-%m-%d").strftime("%-d %b %Y") if iso else "—"


async def studio():
    from brand import brand
    b = await brand()
    s = await settings()
    return s.get("legal_name") or b.get("studio_name") or "VV Interio", s.get("studio_phone") or b.get("phone") or "", s.get("sign_off") or ""


async def stored_pdf(p):
    from storage import get_object
    return (await run_in_threadpool(get_object, p["pdf_path"]))[0]


# ---------- month pack ----------
@router.get("/pack.zip", summary="Accountant month pack: GST CSV + frozen receipt PDFs + summary.txt; cancelled receipts in cancelled/ (Owner / Consultant)")
async def pack(month: str = Query(..., pattern=MONTH), user=Depends(money)):
    lines = await month_lines(month)
    if not lines:
        raise AppError(404, "No receipts this month")
    pays = {p["id"]: p async for p in db.payments.find({"id": {"$in": [x["id"] for x in lines]}}, {"_id": 0, "id": 1, "pdf_path": 1})}
    ok = [x for x in lines if x["status"] == "Received"]
    withg = [x for x in ok if x["gst"] is not None]
    tmp = tempfile.NamedTemporaryFile(prefix="vv-pack-", suffix=".zip", delete=False)  # TST1: built on disk, ≤ 8 PDFs in memory (a ~690 MB month restarted the 8 GB pod)
    with tmp, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(f"VV-GST-{month}.csv", (await csv_text(month)).encode("utf-8"))
        gate = asyncio.Semaphore(8)

        async def one(x):
            async with gate:
                p = pays.get(x["id"]) or {}
                return x, (await stored_pdf(p) if p.get("pdf_path") else None)  # REL3: a receipt whose PDF isn't stored is listed, never a 500
        no_pdf = []
        for done in asyncio.as_completed([one(x) for x in lines]):
            x, pdf = await done
            if pdf is None:
                no_pdf.append(x["receipt_no"])
                continue
            z.writestr(f"{'receipts' if x['status'] == 'Received' else 'cancelled'}/{x['receipt_no']}.pdf", pdf)
        name, _, _ = await studio()
        z.writestr("summary.txt", "\n".join([
            f"{name} — accounts pack for {datetime.strptime(month, '%Y-%m').strftime('%B %Y')}",
            f"Prepared {today_ist().isoformat()} (India time) by {user['name']}", "",
            f"Receipts (received): {len(ok)}",
            f"Amount received: {inr(sum(x['amount'] for x in ok))}",
            f"Receipts with GST: {len(withg)}",
            f"Taxable value: {inr(sum(x['taxable'] for x in withg))}",
            f"GST collected: {inr(sum(x['gst'] for x in withg))}",
            f"Cancelled receipts (not counted, see cancelled/): {len(lines) - len(ok)}", "",
            *([f"Receipt PDFs not stored yet (not in this pack): {', '.join(sorted(no_pdf))}", ""] if no_pdf else []),
            "Receipt PDFs are the frozen originals, named by receipt number. Amounts are as stored on each receipt.", ""]).encode("utf-8"))
    return FileResponse(tmp.name, media_type="application/zip", background=BackgroundTask(os.unlink, tmp.name),
                        headers={"Content-Disposition": f'attachment; filename="VV-Accounts-{month}.zip"', "Cache-Control": "no-store"})


# ---------- WhatsApp: reminder ----------
class ReminderIn(BaseModel):
    milestone_id: Optional[str] = None


@router.get("/families/{fid}/whatsapp", summary="Can this family be messaged on WhatsApp (valid mobile)?")
async def wa_status(fid: str, user=Depends(money)):
    f = await get_family(fid)
    ok = bool(fam_mobile(f))
    _, phone, _ = await studio()
    rem = {}
    async for r in db.wa_reminders.find({"family_id": fid}, {"_id": 0, "milestone_id": 1, "at": 1}):
        rem[r["milestone_id"]] = max(rem.get(r["milestone_id"], ""), r["at"])
    return {"ok": ok, "message": None if ok else NO_MOBILE, "phone_missing": not phone, "reminders": rem, "last_at": max(rem.values(), default=None)}


@router.post("/families/{fid}/whatsapp/reminder", summary="Build a wa.me reminder link for a staff tap and log it on the Timeline (nothing is sent)")
async def reminder(fid: str, b: ReminderIn, user=Depends(money)):
    f = await get_family(fid)
    num = fam_mobile(f)
    if not num:
        raise AppError(400, NO_MOBILE)
    d = await db.deals.find_one({"family_id": fid}, {"_id": 0})
    if not d:
        raise AppError(400, "Add a deal first")
    live = [p async for p in db.payments.find({"family_id": fid, "status": "Received"}, {"_id": 0, "amount": 1, "milestone_id": 1})]
    ms = [m for m in allocate(d["milestones"], live, today_ist().isoformat()) if m["due_left"]]
    m = next((x for x in ms if x["id"] == b.milestone_id), None) if b.milestone_id else (ms[0] if ms else None)
    if not m:
        raise AppError(400, "Nothing is due on this plan")
    name, phone, sign = await studio()
    who = (f.get("family") or {}).get("name") or f.get("name")
    amt, due = inr(m["due_left"]), nice_date(m.get("due"))
    late = m["overdue"]
    en = (f"Namaste {who}, this is a gentle reminder from {name}. The {m['name']} payment of {amt} "
          + (f"was due on {due}." if late else f"is due on {due}.") + " If it is already paid, please ignore this message. Thank you!"
          + (f" Questions? Call us on {phone}." if phone else ""))
    hi = (f"नमस्ते {who}, {name} की ओर से एक विनम्र याद दिलाना: {m['name']} का भुगतान {amt} "
          + (f"{due} को देय था।" if late else f"{due} को देय है।") + " अगर भुगतान हो चुका है तो कृपया इस संदेश को अनदेखा करें। धन्यवाद!"
          + (f" कोई सवाल? हमें {phone} पर कॉल करें।" if phone else ""))
    msg = f"{en}\n\n{hi}" + (f"\n\n{sign}" if sign else "")
    await db.wa_reminders.insert_one({"family_id": fid, "milestone_id": m["id"], "at": datetime.now(timezone.utc).isoformat(), "by": user["name"]})
    await log(fid, user["name"], f"Reminder opened in WhatsApp ({m['name']}, {amt})")
    return {"url": f"https://wa.me/{num}?text={quote(msg)}", "message": msg, "milestone": m["name"]}


# ---------- WhatsApp: receipt share with a private 7-day link ----------
def public_base():
    return (os.environ.get("PUBLIC_BASE_URL") or "").rstrip("/")


def nowz():
    return datetime.now(timezone.utc).isoformat()


def share_out(s):
    return {"id": s["id"], "created_at": s["created_at"], "expires_at": s["expires_at"], "revoked": bool(s.get("revoked")), "by": s.get("by"),
            "active": not s.get("revoked") and s["expires_at"] > nowz()}


async def make_share(pid, user, thanks=False):
    p = await db.payments.find_one({"id": pid}, {"_id": 0})
    if not p:
        raise AppError(404, "Receipt not found")
    f = await get_family(p["family_id"])
    num = fam_mobile(f)
    if not num:
        raise AppError(400, NO_MOBILE)
    if p["status"] != "Received":
        raise AppError(400, "A cancelled receipt can't be shared")
    now = datetime.now(timezone.utc)
    s = {"id": secrets.token_hex(6), "token": secrets.token_urlsafe(24), "payment_id": pid, "family_id": p["family_id"], "by": user["name"],
         "created_at": now.isoformat(), "expires_at": (now + timedelta(days=SHARE_DAYS)).isoformat(), "revoked": False, "kind": "thanks" if thanks else "share"}
    await db.receipt_shares.insert_one(dict(s))
    link = f"{public_base()}/api/cus4/r/{s['token']}"
    name, phone, sign = await studio()
    who = (f.get("family") or {}).get("name") or f.get("name")
    amt, on = inr(p["amount"]), nice_date(p["date"])
    if thanks:
        en = f"Namaste {who}, thank you! We have received your payment of {amt} on {on}. Your receipt {p['receipt_no']} from {name}: {link}"
        hi = f"नमस्ते {who}, धन्यवाद! {on} को आपका {amt} का भुगतान हमें मिल गया है। {name} की रसीद {p['receipt_no']}: {link}"
    else:
        en = f"Namaste {who}, thank you for your payment. Receipt {p['receipt_no']} for {amt} dated {on} from {name}: {link}"
        hi = f"नमस्ते {who}, भुगतान के लिए धन्यवाद। {name} की रसीद {p['receipt_no']}, राशि {amt}, दिनांक {on}: {link}"
    msg = (f"{en}\n(This private link works for {SHARE_DAYS} days.)" + (f" Questions? Call us on {phone}." if phone else "")
           + f"\n\n{hi}\n(यह निजी लिंक {SHARE_DAYS} दिन तक चलेगा।)" + (f" कोई सवाल? हमें {phone} पर कॉल करें।" if phone else "") + (f"\n\n{sign}" if sign else ""))
    await log(p["family_id"], user["name"], f"{'Thank-you' if thanks else 'Receipt'} {'opened' if thanks else 'shared'} on WhatsApp ({p['receipt_no']})")
    return {"url": f"https://wa.me/{num}?text={quote(msg)}", "message": msg, "link": link, "share": share_out(s)}


@router.post("/payments/{pid}/share", summary="Create a private 7-day link to this one receipt PDF and a wa.me message for a staff tap; logged on the Timeline")
async def share(pid: str, user=Depends(money)):
    return await make_share(pid, user)


@router.post("/payments/{pid}/thanks", summary="CUS5: one-tap thank-you after a payment (EN + HI) with the private receipt link; logged; never automatic")
async def thanks(pid: str, user=Depends(money)):
    return await make_share(pid, user, thanks=True)


@router.get("/payments/{pid}/shares", summary="Receipt links made for this receipt (active / expired / revoked)")
async def shares(pid: str, user=Depends(money)):
    return {"shares": [share_out(s) async for s in db.receipt_shares.find({"payment_id": pid}, {"_id": 0}).sort("created_at", -1)]}


@router.post("/payments/{pid}/shares/{sid}/revoke", summary="Revoke a receipt link at once")
async def revoke(pid: str, sid: str, user=Depends(money)):
    r = await db.receipt_shares.update_one({"id": sid, "payment_id": pid}, {"$set": {"revoked": True, "revoked_at": nowz(), "revoked_by": user["name"]}})
    if not r.matched_count:
        raise AppError(404, "Link not found")
    p = await db.payments.find_one({"id": pid}, {"_id": 0, "family_id": 1, "receipt_no": 1})
    await log(p["family_id"], user["name"], f"Receipt link revoked ({p['receipt_no']})")
    return await shares(pid, user)


@router.get("/r/{token}", include_in_schema=False)
async def open_share(token: str):
    s = await db.receipt_shares.find_one({"token": token}, {"_id": 0})
    p = s and await db.payments.find_one({"id": s["payment_id"]}, {"_id": 0, "pdf_path": 1, "receipt_no": 1, "status": 1})
    if not s or s.get("revoked") or s["expires_at"] <= nowz() or not p or p["status"] != "Received":
        return Response("This receipt link has expired or was revoked. Please ask VV Interio for a new one.", status_code=410,
                        media_type="text/plain; charset=utf-8", headers={"Cache-Control": "no-store", "X-Robots-Tag": "noindex, nofollow"})
    return Response(await stored_pdf(p), media_type="application/pdf",
                    headers={"Content-Disposition": f'inline; filename="{p["receipt_no"]}.pdf"', "Cache-Control": "no-store, private",
                             "X-Robots-Tag": "noindex, nofollow", "Referrer-Policy": "no-referrer"})
