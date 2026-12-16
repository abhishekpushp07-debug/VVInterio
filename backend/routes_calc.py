import io
import re
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends
from fastapi.responses import Response
from pydantic import BaseModel, Field
from pymongo.errors import DuplicateKeyError
from fastapi import Request

import pricing
from core import IST, AppError, current_user, db, ist_label, now_iso

public = APIRouter(prefix="/api/public", tags=["public calculator"])
staff = APIRouter(prefix="/api", tags=["calculator staff"], dependencies=[Depends(current_user)])
ENQ_ROLES = ("Owner", "Consultant", "Front desk")
EST_ROLES = ("Owner", "Consultant", "Front desk", "Estimator")
RATE_ROLES = ("Owner", "Estimator")
CONFIRMED = ("Own photo", "CC0", "Licensed")
THANKS = "Thank you — our designer will call you within one working day"
NOT_AVAILABLE = "This estimate link is not available"
FLOW_NAMES = {"kitchen": "Kitchen", "wardrobe": "Bedroom & wardrobe", "living": "Living & dining", "ceiling": "False ceiling", "full_home": "Full home"}
PHOTO_MAP = {"kitchen": (["kitchen"], ["Kitchen"]), "wardrobe": (["bedroom", "wardrobe"], ["Wardrobes", "Bedrooms"]),
             "living": (["living", "dining", "sofa"], ["Living", "Dining"]), "ceiling": (["ceiling"], ["Ceilings", "Living", "Dining", "Bedrooms"]),
             "full_home": (["living", "kitchen", "bedroom"], ["Living", "Kitchen", "Bedrooms"])}


HITS = {}


def limit(name, n, minutes=10):
    async def dep(request: Request):
        ip = (request.headers.get("x-forwarded-for") or (request.client.host if request.client else "?")).split(",")[0].strip()
        now = datetime.now(timezone.utc).timestamp()
        q = [t for t in HITS.get((name, ip), []) if now - t < minutes * 60]
        if len(q) >= n:
            raise AppError(429, "Too many requests from this device — please try again in a few minutes")
        HITS[(name, ip)] = q + [now]
    return dep


def roles(allowed, message):
    async def dep(user=Depends(current_user)):
        if user["role"] not in allowed:
            raise AppError(403, message)
        return user
    return dep


# ---------- rate book ----------
async def ensure_rate_book():
    if await db.rate_books.find_one({}, {"_id": 1}):
        return
    from importers.ceiling import parse
    from core import source_path
    path = source_path("VV-Interio_False-Ceiling-Catalogue.html")
    src = parse(path) if path else {"items": []}
    tl = pricing.STARTER["ceiling"]["tier_level"]
    designs = [{"key": f"falseceiling:{x['key']}", "code": x["key"], "title": x["title"], "family": x.get("family"), "tier": x["tier"],
                "level": tl[x["tier"]], "low": int(x["lo"]) * 100, "high": int(x["hi"]) * 100}
               for x in src["items"] if x.get("tier") in tl and x.get("lo") is not None]
    await db.rate_books.insert_one({"version": 1, "data": pricing.starter_with_ceiling(designs), "published_at": now_iso(),
                                    "published_by": "Starter seed", "note": "Starter market rates (Dec 2026) + Ceiling Studio ranges"})
    await db.rate_meta.update_one({"id": "rates"}, {"$setOnInsert": {"id": "rates", "current": 1, "reviewed": False}}, upsert=True)
    await db.rate_books.create_index("version", unique=True)
    await db.estimates.create_index("token", unique=True)
    await db.estimates.create_index("ref", unique=True)
    refs = [r["asset_id"] async for r in db.free_refs.find({"kind": "room", "licence": {"$regex": "^CC0"}}, {"asset_id": 1})]
    await db.assets.update_many({"id": {"$in": refs}}, {"$set": {"rights": "CC0", "audience": "Public"}})


async def rate_book(version=None):
    meta = await db.rate_meta.find_one({"id": "rates"}, {"_id": 0})
    rb = await db.rate_books.find_one({"version": version or meta["current"]}, {"_id": 0})
    if not rb:
        raise AppError(404, "Rate book version not found")
    return rb, meta


# ---------- photos ----------
async def level_photos(flow, theme, used=None):
    used = used if used is not None else set()
    words, areas = PHOTO_MAP[flow]
    rx = "|".join(words)
    out = []
    q = {"approved_themes": theme.lower(), "status": {"$ne": "draft"}, "category_retired": {"$ne": True}, "hero_asset": {"$ne": None},
         "$or": [{k: {"$regex": rx, "$options": "i"}} for k in ("source_room", "rooms", "family_name", "category_name", "context.room")]}
    async for it in db.items.find(q, {"_id": 0, "key": 1, "title": 1, "hero_asset": 1, "images": 1}).limit(30):
        a = await db.assets.find_one({"id": it["hero_asset"], "audience": "Public", "rights": {"$in": list(CONFIRMED)}}, {"_id": 0, "id": 1, "width": 1, "height": 1})
        if a and a["id"] not in used:
            used.add(a["id"])
            alt = next((im.get("alt") for im in it.get("images", []) if im.get("asset_id") == a["id"] and im.get("alt")), None)
            out.append({"url": f"/api/public/media/{a['id']}/card", "title": it["title"], "alt": alt or it["title"], "label": "VV catalogue design",
                        "w": a.get("width"), "h": a.get("height")})
        if len(out) == 3:
            return out
    if len(out) >= 2:
        return out
    refs = [r async for r in db.free_refs.find({"kind": "room", "area": {"$in": areas}}, {"_id": 0})]
    area_first = flow == "ceiling"
    refs.sort(key=lambda r: (areas.index(r["area"]), r.get("suggested_theme") != theme, r["code"]) if area_first
              else (r.get("suggested_theme") != theme, areas.index(r["area"]), r["code"]))
    for r in refs:
        if len(out) == 3:
            break
        if r["asset_id"] in used and not area_first:
            continue
        if not await db.assets.find_one({"id": r["asset_id"], "audience": "Public", "rights": {"$in": list(CONFIRMED)}}, {"_id": 1}):
            continue
        used.add(r["asset_id"])
        out.append({"url": f"/api/public/media/{r['asset_id']}/card", "title": r["name"], "alt": r["name"], "label": "Illustrative reference",
                    "credit": r.get("chip"), "code": r["code"], "w": (r.get("original_size") or [None, None])[0], "h": (r.get("original_size") or [None, None])[1]})
    return out


async def with_photos(result):
    used = set()
    for col in result["levels"]:
        col["photos"] = await level_photos(result["flow"], col["theme"], used)
    return result


# ---------- public ----------
class CalcIn(BaseModel):
    flow: str
    inputs: dict = Field(default_factory=dict)


@public.get("/rates", summary="Published rate book (public, no sign-in). Money in paise")
async def public_rates():
    rb, _ = await rate_book()
    return {"version": rb["version"], "published_at": rb["published_at"], "data": rb["data"]}


@public.get("/hub", summary="Calculator hub cards with one public-safe image each")
async def hub():
    out = []
    for f, theme in (("kitchen", "Modern"), ("wardrobe", "Modern"), ("living", "Royal"), ("ceiling", "Modern"), ("full_home", "Minimal")):
        ph = await level_photos(f, theme)
        out.append({"flow": f, "name": FLOW_NAMES[f], "photo": ph[0] if ph else None})
    rb, _ = await rate_book()
    return {"flows": out, "cities": rb["data"]["cities"], "default_city": rb["data"]["default_city"], "disclaimer": pricing.DISCLAIMER}


@public.post("/calc", summary="Price a calculator flow on the published rate book (three levels)")
async def calc(b: CalcIn):
    rb, _ = await rate_book()
    res = pricing.compute(rb["data"], b.flow, b.inputs)
    res["rate_version"] = rb["version"]
    return await with_photos(res)


async def next_ref():
    year = datetime.now(IST).year
    c = await db.counters.find_one_and_update({"id": f"est-{year}"}, {"$inc": {"n": 1}}, upsert=True, return_document=True)
    return f"EST-{year}-{c['n']:06d}"


async def create_estimate(flow, inputs, user=None, enquiry_id=None):
    rb, _ = await rate_book()
    res = pricing.compute(rb["data"], flow, inputs)
    doc = {"id": uuid.uuid4().hex, "ref": await next_ref(), "token": secrets.token_urlsafe(18), "revoked": False, "flow": flow,
           "enquiry_id": enquiry_id, "source": "studio" if user else "public", "created_at": now_iso(),
           "created_by": user["id"] if user else None, "current_rev": 1,
           "revisions": [{"rev": 1, "inputs": inputs, "rate_version": rb["version"], "result": res, "created_at": now_iso(),
                          "created_by": user["name"] if user else "Website visitor"}]}
    await db.estimates.insert_one(dict(doc))
    return doc


def public_estimate(e):
    r = e["revisions"][-1]
    return {"ref": e["ref"], "token": e["token"], "flow": e["flow"], "flow_name": FLOW_NAMES[e["flow"]], "rev": r["rev"],
            "inputs": r["inputs"], "rate_version": r["rate_version"], "result": r["result"], "created_label": ist_label(r["created_at"])}


async def by_token(token):
    e = await db.estimates.find_one({"token": token}, {"_id": 0})
    if not e or e.get("revoked"):
        raise AppError(404, NOT_AVAILABLE)
    return e


@public.post("/estimates", summary="Save an estimate → reference EST-YYYY-NNNNNN + private share token", dependencies=[Depends(limit("save", 60))])
async def save_public(b: CalcIn):
    e = await create_estimate(b.flow, b.inputs)
    return {**public_estimate(e), "share_path": f"/estimate/{e['token']}"}


@public.get("/estimates/{token}", summary="Open a shared estimate (stored inputs, rate-book version and totals; never re-priced)")
async def open_shared(token: str):
    e = public_estimate(await by_token(token))
    e["result"] = await with_photos(e["result"])
    return e


def inr(paise):
    r = int(round(paise / 100))
    s = str(abs(r))
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        head = re.sub(r"(\d)(?=(\d{2})+$)", r"\1,", head)
        s = f"{head},{tail}"
    return f"₹{s}"


def qty_str(x):
    return f"{x:,.2f}".rstrip("0").rstrip(".")


@public.get("/estimates/{token}/pdf", summary="Branded A4 PDF of a shared estimate")
async def estimate_pdf(token: str):
    e = public_estimate(await by_token(token))
    from pdf_estimate import build
    from fastapi.concurrency import run_in_threadpool
    data = await run_in_threadpool(build, e, inr, qty_str)
    return Response(content=data, media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="{e["ref"]}.pdf"'})


class SendIn(BaseModel):
    email: str


@public.post("/estimates/{token}/send", summary="'Send me this estimate' → written to the in-app test outbox only", dependencies=[Depends(limit("send", 20))])
async def send_estimate(token: str, b: SendIn):
    e = await by_token(token)
    email = b.email.strip().lower()
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[a-z]{2,}", email):
        raise AppError(400, "Enter a valid email address", fields=["email"])
    await db.outbox.insert_one({"id": uuid.uuid4().hex, "channel": "email", "to": email, "subject": f"Your VV Interio estimate {e['ref']}",
                                "body": f"Your {FLOW_NAMES[e['flow']]} estimate {e['ref']} is at /estimate/{e['token']}. {pricing.DISCLAIMER}",
                                "status": "Not sent — outbound disabled", "created_at": now_iso(), "estimate_ref": e["ref"]})
    return {"message": "Estimate queued — it will arrive from our studio shortly", "outbox": "test outbox only"}


class EnquiryIn(BaseModel):
    name: str = ""
    phone: str = ""
    city: str = ""
    referral_code: str = Field(default="", max_length=20)
    estimate_token: Optional[str] = None
    note: str = ""


def clean_phone(p):
    d = re.sub(r"\D", "", p or "")
    if len(d) == 12 and d.startswith("91"):
        d = d[2:]
    elif len(d) == 11 and d.startswith("0"):
        d = d[1:]
    if not re.fullmatch(r"[6-9]\d{9}", d):
        raise AppError(400, "Enter a valid 10-digit mobile number", fields=["phone"])
    return d


async def make_enquiry(b: EnquiryIn, estimate=None, source="website", user=None):
    name = b.name.strip()
    if not 2 <= len(name) <= 80:
        raise AppError(400, "Enter your name", fields=["name"])
    phone = clean_phone(b.phone)
    if not b.city.strip():
        raise AppError(400, "Choose your city", fields=["city"])
    since = (datetime.now(timezone.utc) - timedelta(minutes=10)).isoformat()
    dup = await db.enquiries.find_one({"phone": phone, "created_at": {"$gte": since}, "archived": {"$ne": True}}, {"_id": 0})  # QA1: never merge into an archived row
    if dup:
        if estimate and estimate["id"] != dup.get("estimate_id"):
            await db.enquiries.update_one({"id": dup["id"]}, {"$addToSet": {"other_estimates": estimate["ref"]}})
            if not dup.get("estimate_id"):
                await db.enquiries.update_one({"id": dup["id"]}, {"$set": {"estimate_id": estimate["id"], "estimate_ref": estimate["ref"]}})
        return dup, True
    doc = {"id": uuid.uuid4().hex, "name": name, "phone": phone, "city": b.city.strip(), "note": b.note.strip()[:500],
           "estimate_id": estimate["id"] if estimate else None, "estimate_ref": estimate["ref"] if estimate else None,
           "status": "New", "source": source, "created_at": now_iso(), "created_by": user["id"] if user else None}
    await db.enquiries.insert_one(dict(doc))
    import leads
    await leads.attach(doc["id"])
    import proof
    await proof.link_referral(doc["id"], b.referral_code)
    if estimate:
        await db.estimates.update_one({"id": estimate["id"]}, {"$set": {"enquiry_id": doc["id"]}})
    return doc, False


@public.post("/enquiries", summary="Book a free consultation (10-digit Indian mobile; same phone within 10 min kept as one enquiry)", dependencies=[Depends(limit("enquiry", 30))])
async def public_enquiry(b: EnquiryIn):
    est = await by_token(b.estimate_token) if b.estimate_token else None
    doc, dup = await make_enquiry(b, est)
    return {"message": THANKS, "enquiry_ref": doc["id"][:8].upper(), "duplicate": dup}


# ---------- staff: estimates & enquiries ----------
def mask(p):
    return f"•••••• {p[-4:]}"


def est_row(e):
    r = e["revisions"][-1]
    pk = next(c for c in r["result"]["levels"] if c["key"] == r["result"]["picked"])
    return {"id": e["id"], "ref": e["ref"], "flow": e["flow"], "flow_name": FLOW_NAMES[e["flow"]], "revisions": len(e["revisions"]),
            "rate_version": r["rate_version"], "picked": pk["label"], "total": pk["total"], "source": e["source"], "revoked": e.get("revoked", False),
            "enquiry_id": e.get("enquiry_id"), "token": e["token"], "created_label": ist_label(e["created_at"]), "updated_label": ist_label(r["created_at"])}


class StaffEstimateIn(CalcIn):
    enquiry_id: Optional[str] = None
    enquiry: Optional[EnquiryIn] = None


@staff.post("/estimates", summary="Staff: save an estimate, optionally to a new or existing enquiry")
async def staff_save(b: StaffEstimateIn, user=Depends(roles(EST_ROLES, "Only owner, consultant, front desk or estimator can save estimates"))):
    if (b.enquiry_id or b.enquiry) and user["role"] not in ENQ_ROLES:
        raise AppError(403, "Only owner, consultant or front desk can link enquiries")
    if b.enquiry_id and not await db.enquiries.find_one({"id": b.enquiry_id}, {"_id": 1}):
        raise AppError(404, "Enquiry not found")
    if b.enquiry:
        clean_phone(b.enquiry.phone)
    e = await create_estimate(b.flow, b.inputs, user, b.enquiry_id)
    if b.enquiry:
        enq, _ = await make_enquiry(b.enquiry, e, "studio", user)
        e["enquiry_id"] = enq["id"]
    elif b.enquiry_id:
        await db.enquiries.update_one({"id": b.enquiry_id}, {"$addToSet": {"other_estimates": e["ref"]}})
    return est_row(e)


@staff.get("/estimates", summary="Staff: estimates list with revisions")
async def list_estimates(user=Depends(roles(EST_ROLES, "Only owner, consultant, front desk or estimator can open estimates"))):
    return {"estimates": [est_row(e) async for e in db.estimates.find({}, {"_id": 0}).sort("created_at", -1).limit(300)]}


@staff.get("/estimates/{eid}", summary="Staff: estimate with every revision")
async def get_estimate(eid: str, user=Depends(roles(EST_ROLES, "Only owner, consultant, front desk or estimator can open estimates"))):
    e = await db.estimates.find_one({"$or": [{"id": eid}, {"ref": eid}]}, {"_id": 0})
    if not e:
        raise AppError(404, "Estimate not found")
    enq = await db.enquiries.find_one({"id": e.get("enquiry_id")}, {"_id": 0}) if e.get("enquiry_id") else None
    for r in e["revisions"]:
        r["created_label"] = ist_label(r["created_at"])
    return {**est_row(e), "revisions": e["revisions"], "enquiry": {**enq, "phone": mask(enq["phone"])} if enq else None}


class ReviseIn(BaseModel):
    inputs: dict


@staff.put("/estimates/{eid}", summary="Staff: edit an estimate → new revision on the current rate book; earlier revisions kept")
async def revise(eid: str, b: ReviseIn, user=Depends(roles(EST_ROLES, "Only owner, consultant, front desk or estimator can edit estimates"))):
    e = await db.estimates.find_one({"id": eid}, {"_id": 0})
    if not e:
        raise AppError(404, "Estimate not found")
    rb, _ = await rate_book()
    res = pricing.compute(rb["data"], e["flow"], b.inputs)
    rev = {"rev": len(e["revisions"]) + 1, "inputs": b.inputs, "rate_version": rb["version"], "result": res, "created_at": now_iso(), "created_by": user["name"]}
    await db.estimates.update_one({"id": eid}, {"$push": {"revisions": rev}, "$set": {"current_rev": rev["rev"]}})
    return await get_estimate(eid, user)


@staff.post("/estimates/{eid}/revoke", summary="Staff: revoke the private share link")
async def revoke(eid: str, user=Depends(roles(("Owner", "Consultant"), "Only owner or consultant can revoke estimate links"))):
    r = await db.estimates.update_one({"id": eid}, {"$set": {"revoked": True, "revoked_at": now_iso(), "revoked_by": user["id"]}})
    if not r.matched_count:
        raise AppError(404, "Estimate not found")
    return {"revoked": True}


def enq_row(x, full=False):
    return {"id": x["id"], "name": x["name"], "phone": x["phone"] if full else mask(x["phone"]), "city": x["city"], "status": x["status"],
            "estimate_ref": x.get("estimate_ref"), "estimate_id": x.get("estimate_id"), "source": x.get("source"), "note": x.get("note", ""),
            "society": x.get("society"), "flat": x.get("flat"), "visit_type": x.get("visit_type"), "channel": x.get("channel"),
            "created_label": ist_label(x["created_at"])}


enq_dep = roles(ENQ_ROLES, "Only owner, consultant or front desk can open enquiries")


@staff.get("/enquiries", summary="Enquiries inbox (Owner / Consultant / Front desk); phones masked to last 4 digits")
async def enquiries(user=Depends(enq_dep)):
    return {"enquiries": [enq_row(x) async for x in db.enquiries.find({"archived": {"$ne": True}}, {"_id": 0}).sort("created_at", -1).limit(300)],
            "statuses": ["New", "Contacted", "Closed"]}


@staff.get("/enquiries/{qid}", summary="Enquiry detail (full phone)")
async def enquiry(qid: str, user=Depends(enq_dep)):
    x = await db.enquiries.find_one({"id": qid}, {"_id": 0})
    if not x:
        raise AppError(404, "Enquiry not found")
    return enq_row(x, True)


class StatusIn(BaseModel):
    status: str


@staff.patch("/enquiries/{qid}", summary="Set enquiry status New / Contacted / Closed")
async def set_status(qid: str, b: StatusIn, user=Depends(enq_dep)):
    if b.status not in ("New", "Contacted", "Closed"):
        raise AppError(400, "Choose New, Contacted or Closed", fields=["status"])
    r = await db.enquiries.update_one({"id": qid}, {"$set": {"status": b.status, "updated_at": now_iso()}})
    if not r.matched_count:
        raise AppError(404, "Enquiry not found")
    return await enquiry(qid, user)


# ---------- staff: rate book ----------
@staff.get("/rates", summary="Rate book: current version, review state and version history")
async def rates():
    rb, meta = await rate_book()
    versions = [{"version": v["version"], "published_label": ist_label(v["published_at"]), "published_by": v["published_by"], "note": v.get("note", "")}
                async for v in db.rate_books.find({}, {"_id": 0, "data": 0}).sort("version", -1)]
    return {"version": rb["version"], "data": rb["data"], "reviewed": meta.get("reviewed", False), "versions": versions,
            "banner": None if meta.get("reviewed") else "Starter rates — review before sharing with customers"}


@staff.get("/rates/versions/{n}", summary="One rate-book version")
async def rate_version(n: int):
    rb, _ = await rate_book(n)
    return rb


class RatesIn(BaseModel):
    data: dict
    note: str = ""
    expected_version: Optional[int] = None


@staff.put("/rates", summary="Owner / Estimator: edit rates and publish a new rate-book version")
async def publish_rates(b: RatesIn, user=Depends(roles(RATE_ROLES, "Only the owner or an estimator can edit the rate book"))):
    rb, meta = await rate_book()
    if set(b.data) != set(rb["data"]):
        raise AppError(400, "The rate book sections do not match the current version", fields=sorted(set(b.data) ^ set(rb["data"])))
    bad = pricing.validate_rates(b.data)
    if bad:
        raise AppError(400, "Low rate must not exceed high rate", fields=bad)
    try:
        pricing.compute(b.data, "kitchen", {"shape": "l", "walls": {"a": 10, "b": 8}})
    except AppError:
        raise
    except Exception:
        raise AppError(400, "The rate book is incomplete — a required rate is missing")
    if b.expected_version is not None and b.expected_version != rb["version"]:
        raise AppError(409, f"The rate book changed to version {rb['version']} while you were editing — reload and try again")
    n = rb["version"] + 1
    try:
        await db.rate_books.insert_one({"version": n, "data": b.data, "published_at": now_iso(), "published_by": user["name"], "note": b.note[:200]})
    except DuplicateKeyError:
        raise AppError(409, "Someone published the rate book at the same moment — reload and try again")
    await db.rate_meta.update_one({"id": "rates"}, {"$set": {"current": n}})
    return await rates()


@staff.post("/rates/review", summary="Owner: mark starter rates reviewed (removes the banner)")
async def review(user=Depends(roles(("Owner",), "Only the owner can mark the rates reviewed"))):
    await db.rate_meta.update_one({"id": "rates"}, {"$set": {"reviewed": True, "reviewed_at": now_iso(), "reviewed_by": user["name"]}})
    return await rates()
