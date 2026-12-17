"""POL1 P1.2: a sent quotation goes out as a private 7-day link (only its hash is stored), revocable, opened from a staff WhatsApp tap (wa.me, no API).
The public page shows the client-facing quotation and its PDF only: no staff names, no edit history, no rate reasons."""
import hashlib
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from urllib.parse import quote

from fastapi import APIRouter, Depends, Response

from core import AppError, db, now_iso
from cus3 import fam_mobile
from cus4 import NO_MOBILE, nice_date, public_base, studio
from families import get_family, log
from quotes import get_q, quoters

router = APIRouter(prefix="/api", tags=["POL1 quotation links"])
DAYS = 7
GONE = "This link is no longer active"
PRIVATE = {"Cache-Control": "no-store, private", "X-Robots-Tag": "noindex, nofollow", "Referrer-Policy": "no-referrer"}
CLIENT_LINE = ("room", "item", "category", "spec", "basis", "qty", "rate", "amount", "note")


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def row(s):
    live = not s.get("revoked_at") and s["expires_at"] > now_iso()
    return {"id": s["id"], "quotation_id": s["quotation_id"], "number": s["number"], "version": s["version"], "created_at": s["created_at"], "created_by": s["created_by"],
            "expires_at": s["expires_at"], "revoked_at": s.get("revoked_at"), "status": "Active" if live else ("Revoked" if s.get("revoked_at") else "Expired"),
            "opens": s.get("opens", 0), "active": live, "opened_at": s.get("opened_at")}


@router.post("/quotations/{qid}/links", summary="POL1: private 7-day link to this sent quotation + a wa.me message for a staff tap (nothing is sent); logged on the Timeline. The token is shown once")
async def create_link(qid: str, user=Depends(quoters)):
    q = await get_q(qid)
    if q["status"] != "sent":
        raise AppError(400, "Send the quotation first")
    f = await get_family(q["family_id"])
    num = fam_mobile(f)
    if not num:
        raise AppError(400, NO_MOBILE)
    token = secrets.token_urlsafe(24)
    now = datetime.now(timezone.utc)
    s = {"id": uuid.uuid4().hex[:12], "token_hash": digest(token), "quotation_id": qid, "number": q["number"], "version": q["version"], "family_id": q["family_id"],
         "created_at": now.isoformat(), "created_by": user["name"], "expires_at": (now + timedelta(days=DAYS)).isoformat(), "opens": 0}
    await db.quote_links.insert_one(dict(s))
    link = f"{public_base()}/q/{token}"
    name, phone, sign = await studio()
    who = (f.get("family") or {}).get("name") or f.get("name")
    from cus2 import inr
    en = f"Namaste {who}, here is your quotation {q['number']} (v{q['version']}) from {name} for {inr(q['total'])}, dated {nice_date((q.get('sent_at') or '')[:10])}: {link}"
    hi = f"नमस्ते {who}, {name} की ओर से आपका कोटेशन {q['number']} (v{q['version']}), राशि {inr(q['total'])}: {link}"
    msg = (f"{en}\n(This private link works for {DAYS} days.)" + (f" Questions? Call us on {phone}." if phone else "")
           + f"\n\n{hi}\n(यह निजी लिंक {DAYS} दिन तक चलेगा।)" + (f" कोई सवाल? हमें {phone} पर कॉल करें।" if phone else "") + (f"\n\n{sign}" if sign else ""))
    await log(q["family_id"], user["name"], f"Quotation {q['number']} v{q['version']} link opened in WhatsApp (private, expires in {DAYS} days)")
    return {**row(s), "token": token, "path": f"/q/{token}", "link": link, "url": f"https://wa.me/{num}?text={quote(msg)}", "message": msg}


@router.get("/quotations/{qid}/links", summary="POL1: private links made for this quotation version (active / expired / revoked)")
async def list_links(qid: str, user=Depends(quoters)):
    await get_q(qid)
    return {"links": [row(s) async for s in db.quote_links.find({"quotation_id": qid}, {"_id": 0}).sort("created_at", -1)]}


@router.post("/quotations/{qid}/links/{lid}/revoke", summary="POL1: revoke a quotation link at once; logged on the Timeline")
async def revoke_link(qid: str, lid: str, user=Depends(quoters)):
    s = await db.quote_links.find_one({"id": lid, "quotation_id": qid}, {"_id": 0})
    if not s:
        raise AppError(404, "Link not found")
    if not s.get("revoked_at"):
        s["revoked_at"] = now_iso()
        await db.quote_links.update_one({"id": lid}, {"$set": {"revoked_at": s["revoked_at"], "revoked_by": user["name"]}})
        await log(s["family_id"], user["name"], f"Quotation {s['number']} v{s['version']} link revoked")
    return row(s)


async def first_open(s):
    """POL2: the family's first open is recorded once (atomic), with one Timeline line for the money roles."""
    if s.get("opened_at"):
        return
    r = await db.quote_links.update_one({"id": s["id"], "opened_at": None}, {"$set": {"opened_at": now_iso()}})
    if r.modified_count:
        await log(s["family_id"], "Family", f"Family opened quotation {s['number']} v{s['version']} link")


async def live(token):
    s = await db.quote_links.find_one({"token_hash": digest(token)}, {"_id": 0})
    q = s and await db.quotations.find_one({"id": s["quotation_id"], "status": "sent", "archived": {"$ne": True}}, {"_id": 0})
    if not s or s.get("revoked_at") or s["expires_at"] <= now_iso() or not q:
        raise AppError(410, GONE, code="link_inactive")
    return s, q


@router.get("/public/q/{token}", summary="POL1: the read-only client quotation behind a live private link (no sign-in). 410 once revoked, expired or unknown")
async def public_quote(token: str, response: Response):
    s, q = await live(token)
    await db.quote_links.update_one({"id": s["id"]}, {"$inc": {"opens": 1}, "$set": {"last_open": now_iso()}})
    await first_open(s)
    f = await db.projects.find_one({"id": q["family_id"]}, {"_id": 0, "name": 1})
    name, phone, _ = await studio()
    fam = ((f or {}).get("name") or "").replace(" family", "")
    newer = await db.quotations.find_one({"number": q["number"], "status": "sent", "version": {"$gt": q["version"]}, "archived": {"$ne": True}}, {"_id": 0, "version": 1}, sort=[("version", -1)])
    response.headers.update(PRIVATE)
    return {"studio": name, "phone": phone, "family": f"{fam.split(' ')[-1] if fam else 'Your'} family", "number": q["number"], "version": q["version"],
            "flat": q.get("flat"), "design": q.get("design"), "level": q.get("level_label"), "sent_on": (q.get("sent_at") or "")[:10],
            "lines": [{k: x.get(k) for k in CLIENT_LINE} | {"kept": x["kind"] == "retained"} for x in q["lines"]],
            **{k: q[k] for k in ("subtotal", "discount", "taxable", "gst_pct", "gst", "total")}, "expires_at": s["expires_at"],
            "newer_version": newer and newer["version"]}


@router.get("/public/q/{token}/pdf", summary="POL1: the quotation PDF behind a live private link (inline, noindex)")
async def public_pdf(token: str):
    from starlette.concurrency import run_in_threadpool

    import pdf_quote
    from cus2 import inr
    s, q = await live(token)
    await first_open(s)
    f = await db.projects.find_one({"id": q["family_id"]}, {"_id": 0, "name": 1})
    data = await run_in_threadpool(pdf_quote.build, q, inr, (f or {}).get("name", ""))
    return Response(data, media_type="application/pdf", headers={**PRIVATE, "Content-Disposition": f'inline; filename="{q["number"]}-v{q["version"]}.pdf"'})
