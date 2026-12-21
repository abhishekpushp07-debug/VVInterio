"""Cycle 10.3 slice 2 · Family microsite (F-67): private 14-day revocable link; seen tracking, in-app notice + outbox; +2 d / +5 d reminders."""
import re
import secrets
import uuid
from datetime import datetime, timedelta, timezone

from urllib.parse import urlencode

from fastapi import APIRouter, Depends, Request

from core import COOKIE, AppError, db, ist_label, now_iso, public_origin
from routes_studio import roles_only

router = APIRouter(prefix="/api", tags=["family microsite"])
STAFF = roles_only(["Owner", "Consultant", "Front desk"], "Only the owner, consultants or front desk can share a family page")
OWNER = roles_only(["Owner"], "Only the owner can run this")
DAYS = 14
GONE = "This page has expired — ask your VV Interio consultant for a new link"
REMIND = (("2d", 2), ("5d", 5))


def first(name):
    return (name or "").replace(" family", "").split()[0] if name else "there"


async def family(fid):
    f = await db.projects.find_one({"id": fid, "kind": "family"}, {"_id": 0})
    if not f:
        raise AppError(404, "Family not found")
    return f


def status(m):
    if not m:
        return None
    live = not m["revoked"] and m["expires_at"] > now_iso()
    return {"token": m["token"], "url": f"{m.get('origin') or public_origin()}/f/{m['token']}", "live": live, "revoked": m["revoked"],
            "expires_label": ist_label(m["expires_at"]), "seen_count": len(m.get("seen", [])), "last_seen_label": ist_label(m["seen"][-1]) if m.get("seen") else None,
            "reminders": m.get("reminders", {}), "booked": bool(m.get("booked_at"))}


@router.get("/families/{fid}/microsite", summary="Current family page link (seen count, expiry, reminders)")
async def get_site(fid: str, user=Depends(STAFF)):
    await family(fid)
    return {"microsite": status(await db.microsites.find_one({"family_id": fid, "revoked": False}, {"_id": 0}, sort=[("created_at", -1)]))}


@router.post("/families/{fid}/microsite", summary="Create a private 14-day link (revokes the previous one) + WhatsApp text in the test outbox")
async def make_site(fid: str, request: Request, user=Depends(STAFF)):
    f = await family(fid)
    await db.microsites.update_many({"family_id": fid, "revoked": False}, {"$set": {"revoked": True, "revoked_at": now_iso()}})
    m = {"id": uuid.uuid4().hex, "token": secrets.token_urlsafe(18), "family_id": fid, "created_at": now_iso(), "created_by": user["name"],
         "expires_at": (datetime.now(timezone.utc) + timedelta(days=DAYS)).isoformat(), "revoked": False, "seen": [], "reminders": {}, "origin": public_origin(request)}
    await db.microsites.insert_one(dict(m))
    s = status(m)
    mob = re.sub(r"\D", "", (f.get("family") or {}).get("mobile", ""))[-10:]
    await db.outbox.insert_one({"id": uuid.uuid4().hex, "channel": "whatsapp", "to": f"+91{mob}", "subject": f"Family page — {f['name']}", "microsite_id": m["id"],
                                "body": f"Namaste {first(f['name'])}! Your VV Interio page with your looks and selection: {s['url']} (private, valid {DAYS} days).",
                                "status": "Not sent (outbox only)", "created_at": now_iso()})
    return {"microsite": s}


@router.post("/families/{fid}/microsite/revoke", summary="Revoke the family page link now")
async def revoke(fid: str, user=Depends(STAFF)):
    r = await db.microsites.update_many({"family_id": fid, "revoked": False}, {"$set": {"revoked": True, "revoked_at": now_iso(), "revoked_by": user["name"]}})
    return {"revoked": r.modified_count}


async def live(token):
    m = await db.microsites.find_one({"token": token}, {"_id": 0})
    if not m or m["revoked"] or m["expires_at"] <= now_iso():
        raise AppError(410, GONE)
    return m, await family(m["family_id"])


async def flat_info(f):
    for fl in f.get("flats", []):
        u = await db.units.find_one({"id": fl.get("unit_id")}, {"_id": 0, "label": 1, "site_id": 1})
        s = u and await db.sites.find_one({"id": u["site_id"]}, {"_id": 0, "name": 1})
        if u:
            return {"flat": u["label"], "society": (s or {}).get("name"), "unit_id": fl.get("unit_id")}
    return {}


@router.get("/public/microsite/{token}", summary="Public family page: first name, flat, chosen look film, favourites, Selection PDF, live offer (no prices, notes, budget)")
async def public_site(token: str, request: Request):
    m, f = await live(token)
    seen = m.get("seen") or []
    staff = bool(request.cookies.get(COOKIE))
    recent = seen and (datetime.now(timezone.utc) - datetime.fromisoformat(seen[-1])).total_seconds() < 10
    if not staff and not recent:
        await db.microsites.update_one({"id": m["id"]}, {"$push": {"seen": now_iso()}})
    if not staff and not seen:
        await db.outbox.insert_one({"id": uuid.uuid4().hex, "channel": "internal", "to": "studio", "subject": f"Seen — {f['name']} opened their family page",
                                    "body": "The family opened their private page for the first time.", "status": "Not sent (outbox only)", "microsite_id": m["id"], "created_at": now_iso()})
        import families
        await families.log(f["id"], "System", "Family opened their private page (seen)")
    info = await flat_info(f)
    fav, pdf, look = [], None, None
    try:
        from selection import chosen_rev, context
        c = await context(f["id"], info.get("unit_id"))
        sel = c["sel"]
        items = {i["key"]: i for i in [x async for x in db.items.find({"key": {"$in": [x["item_key"] for x in sel.get("favourites", [])]}}, {"_id": 0, "key": 1, "name": 1, "title": 1})]}
        fav = [{"name": (items.get(x["item_key"]) or {}).get("name") or (items.get(x["item_key"]) or {}).get("title") or x["item_key"]} for x in sel.get("favourites", [])][:24]
        pdf = sel["versions"][-1]["ref"] if sel.get("versions") else None
        rev = await chosen_rev(sel)
        look = rev and {"theme": rev.get("theme"), "package_id": rev.get("package_id")}
    except (AppError, KeyError, TypeError):
        pass
    film = None
    if look:
        film = look["package_id"] if await db.look_films.find_one({"package_id": look["package_id"], "status": "ready"}, {"_id": 1}) else None
    import offers
    return {"name": first(f["name"]), **{k: info.get(k) for k in ("flat", "society")}, "look": look and {"theme": look["theme"]}, "film_pid": film,
            "favourites": fav, "selection_ref": pdf, "offer": await offers.live_for(f), "expires_label": ist_label(m["expires_at"]),
            "book_url": "/book-visit?" + urlencode({"society": info.get("society") or "", "flat": info.get("flat") or "", "fp": token})}


@router.get("/public/microsite/{token}/pdf", summary="The family's latest frozen Selection PDF through the family page link")
async def public_pdf(token: str):
    import meet3
    if not await meet3.pdf_in_meeting():  # MEET3: staff deliver the PDF from the profile; a family link gets none while the switch is off
        raise AppError(403, "The PDF is shared by your designer", code="pdf_off")
    m, f = await live(token)
    from selreview import pdf_bytes, pdf_response, version_of
    info = await flat_info(f)
    from selection import context
    sel = (await context(f["id"], info.get("unit_id")))["sel"]
    if not sel.get("versions"):
        raise AppError(404, "No confirmed selection yet")
    ref = sel["versions"][-1]["ref"]
    return pdf_response(await pdf_bytes(await version_of(f["id"], ref, info.get("unit_id"))), ref)


async def mark_booked(token, lead_id):
    if token:
        await db.microsites.update_one({"token": token, "booked_at": {"$exists": False}}, {"$set": {"booked_at": now_iso(), "booked_lead_id": lead_id}})


async def tick(now=None):
    now = now or datetime.now(timezone.utc)
    sent = 0
    async for m in db.microsites.find({"revoked": False, "booked_at": {"$exists": False}, "expires_at": {"$gt": now.isoformat()}}, {"_id": 0}):
        for key, days in REMIND:
            if m["reminders"].get(key) or datetime.fromisoformat(m["created_at"]) + timedelta(days=days) > now:
                continue
            r = await db.microsites.update_one({"id": m["id"], f"reminders.{key}": {"$exists": False}}, {"$set": {f"reminders.{key}": now.isoformat()}})
            if not r.modified_count:
                continue
            f = await db.projects.find_one({"id": m["family_id"]}, {"_id": 0, "name": 1, "family": 1})
            mob = re.sub(r"\D", "", ((f or {}).get("family") or {}).get("mobile", ""))[-10:]
            await db.outbox.insert_one({"id": uuid.uuid4().hex, "channel": "whatsapp", "to": f"+91{mob}", "subject": f"Family page reminder ({key}) — {(f or {}).get('name')}", "microsite_id": m["id"],
                                        "body": f"Namaste {first((f or {}).get('name'))}! Your VV Interio page is waiting — book your next step whenever you're ready.",
                                        "status": "Not sent (outbox only)", "created_at": now_iso()})
            sent += 1
    return {"reminders": sent}


@router.post("/microsites-tick", summary="Owner: run the family-page reminder job now (+2 d / +5 d without a booking)")
async def run_tick(user=Depends(OWNER)):
    return await tick()
