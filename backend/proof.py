"""Cycle 10.3 slice 2 · Society proof (F-61), testimonials + referrals (F-70)."""
import re
import secrets
import uuid
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from core import AppError, db, ist_label, now_iso
from routes_studio import roles_only

router = APIRouter(prefix="/api", tags=["society proof · testimonials · referrals"])
OWNER = roles_only(["Owner"], "Only the owner can do this")
STAFF = roles_only(["Owner", "Consultant", "Designer", "Front desk"], "Only studio staff can see this")
MIN_PROOF = 3
NOT_REAL = re.compile(r"^\s*TEST\b|tscheck", re.I)
YT = re.compile(r"^https://(www\.)?(youtube\.com/watch\?v=|youtu\.be/)([\w-]{11})")


# ---------- society proof ----------
async def proof_for(site):
    towers = {t["id"]: t for t in [x async for x in db.towers.find({"site_id": site["id"]}, {"_id": 0, "id": 1, "code": 1, "name": 1})]}
    by_code = {t["code"].upper(): tid for tid, t in towers.items()}
    seen, per = set(), {}
    import demo
    real = await demo.real_filter()
    async for f in db.projects.find({"kind": "family", "status": "Confirmed", "archived": {"$ne": True}, **real}, {"_id": 0, "id": 1, "name": 1, "flats": 1}):
        if NOT_REAL.search(f.get("name") or ""):
            continue
        for fl in f.get("flats", []):
            u = await db.units.find_one({"id": fl.get("unit_id"), "site_id": site["id"]}, {"_id": 0, "tower_id": 1})
            if u:
                seen.add(f["id"])
                per[u.get("tower_id")] = per.get(u.get("tower_id"), 0) + 1
                break
    async for x in db.enquiries.find({"lead_v": 1, "stage": "Won", "merged_into": None, "archived": {"$ne": True}, **real, "society": re.compile(f"^{re.escape(site['name'])}$", re.I)},
                                     {"_id": 0, "name": 1, "family_id": 1, "flat": 1}):
        if NOT_REAL.search(x.get("name") or "") or (x.get("family_id") in seen):
            continue
        tid = by_code.get((x.get("flat") or "").split("-")[0].upper())
        per[tid] = per.get(tid, 0) + 1
    total = sum(per.values())
    return {"society": site["name"], "count": total if total >= MIN_PROOF else None,
            "towers": [{"code": towers[t]["code"], "name": towers[t]["name"], "count": n} for t, n in sorted(per.items(), key=lambda kv: -kv[1]) if t in towers and n >= MIN_PROOF],
            "rule": f"Confirmed selections + won leads; shown only when {MIN_PROOF} or more"}


@router.get("/societies/{site_id}/proof", summary="Society proof (staff / Present): families per society and tower, hidden below 3")
async def staff_proof(site_id: str, user=Depends(STAFF)):
    s = await db.sites.find_one({"id": site_id}, {"_id": 0, "id": 1, "name": 1})
    if not s:
        raise AppError(404, "Society not found")
    return await proof_for(s)


# ---------- testimonials ----------
class TestimonialIn(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    society: str = Field(default="", max_length=80)
    text: str = Field(default="", max_length=600)
    youtube_url: str = Field(default="", max_length=200)
    consent: bool = False
    published: bool = True


def clean_t(b: TestimonialIn):
    if not b.text.strip() and not b.youtube_url.strip():
        raise AppError(400, "Add the words or a YouTube link", fields=["text"])
    if b.youtube_url.strip() and not YT.match(b.youtube_url.strip()):
        raise AppError(400, "Paste a full YouTube link (https://www.youtube.com/watch?v=… or https://youtu.be/…)", fields=["youtube_url"])
    return {**b.model_dump(), "name": b.name.strip(), "society": b.society.strip(), "text": b.text.strip(), "youtube_url": b.youtube_url.strip()}


@router.get("/testimonials", summary="Owner: all testimonials (consent flag decides if they are public)")
async def list_t(user=Depends(OWNER)):
    return {"testimonials": [t async for t in db.testimonials.find({"archived": {"$ne": True}}, {"_id": 0}).sort("created_at", -1)]}


@router.post("/testimonials", summary="Owner: add a testimonial (text or YouTube link, society, client consent)")
async def add_t(b: TestimonialIn, user=Depends(OWNER)):
    doc = {"id": uuid.uuid4().hex, **clean_t(b), "created_at": now_iso(), "created_by": user["name"]}
    await db.testimonials.insert_one(dict(doc))
    return await list_t(user)


@router.put("/testimonials/{tid}", summary="Owner: edit a testimonial")
async def put_t(tid: str, b: TestimonialIn, user=Depends(OWNER)):
    if not (await db.testimonials.update_one({"id": tid}, {"$set": {**clean_t(b), "updated_at": now_iso()}})).matched_count:
        raise AppError(404, "Testimonial not found")
    return await list_t(user)


@router.delete("/testimonials/{tid}", summary="Owner: remove a testimonial")
async def del_t(tid: str, user=Depends(OWNER)):
    await db.testimonials.delete_one({"id": tid})
    return await list_t(user)


async def public_testimonials(society=None):
    f = {"consent": True, "published": True, "archived": {"$ne": True}, **({"society": re.compile(f"^{re.escape(society)}$", re.I)} if society else {})}
    return [{"quote": t["text"], "name": t["name"], "place": t["society"], "youtube_url": t["youtube_url"] or None} async for t in db.testimonials.find(f, {"_id": 0}).sort("created_at", -1).limit(12)]


# ---------- referrals ----------
async def family(fid):
    f = await db.projects.find_one({"id": fid, "kind": "family"}, {"_id": 0})
    if not f:
        raise AppError(404, "Family not found")
    return f


async def referral_view(f):
    rows = [{**r, "at_label": ist_label(r["at"])} async for r in db.referrals.find({"family_id": f["id"]}, {"_id": 0}).sort("at", -1)]
    return {"code": f.get("referral_code"), "eligible": f.get("status") == "Confirmed", "referrals": rows}


@router.get("/families/{fid}/referral", summary="Referral code + referred leads (Pending → Earned when Won → Paid)")
async def get_ref(fid: str, user=Depends(STAFF)):
    return await referral_view(await family(fid))


@router.post("/families/{fid}/referral", summary="Create the family's referral code (confirmed families only)")
async def make_ref(fid: str, user=Depends(STAFF)):
    f = await family(fid)
    if f.get("status") != "Confirmed":
        raise AppError(400, "Referral codes are for families with a confirmed selection")
    if not f.get("referral_code"):
        code = "VV-" + "".join(secrets.choice("ABCDEFGHJKLMNPQRSTUVWXYZ23456789") for _ in range(6))
        await db.projects.update_one({"id": fid, "referral_code": {"$exists": False}}, {"$set": {"referral_code": code}})
        f = await family(fid)
    return await referral_view(f)


async def link_referral(lead_id, code):
    """Link a website / booking / calculator lead to a referral code; unknown codes and self-referrals are ignored."""
    code = (code or "").strip().upper()
    if not code:
        return None
    f = await db.projects.find_one({"kind": "family", "referral_code": code}, {"_id": 0, "id": 1, "name": 1, "family.mobile": 1})
    lead = await db.enquiries.find_one({"id": lead_id}, {"_id": 0, "phone": 1, "name": 1})
    if not f or not lead or lead["phone"] == (f.get("family") or {}).get("mobile") or await db.referrals.find_one({"lead_id": lead_id}):
        return None
    r = {"id": uuid.uuid4().hex, "code": code, "family_id": f["id"], "family_name": f["name"], "lead_id": lead_id, "lead_name": lead["name"], "status": "Pending", "at": now_iso()}
    await db.referrals.insert_one(dict(r))
    await db.enquiries.update_one({"id": lead_id}, {"$set": {"referral_code": code}, "$push": {"history": {"at": now_iso(), "actor": "System", "kind": "referral", "text": f"Referred by {f['name']} ({code})"}}})
    return r


async def on_won(lead_id):
    await db.referrals.update_many({"lead_id": lead_id, "status": "Pending"}, {"$set": {"status": "Earned", "earned_at": now_iso()}})


@router.get("/referrals", summary="Owner: all referrals with reward status")
async def referrals(user=Depends(OWNER)):
    return {"referrals": [{**r, "at_label": ist_label(r["at"])} async for r in db.referrals.find({"archived": {"$ne": True}}, {"_id": 0}).sort("at", -1)]}


class PaidIn(BaseModel):
    status: str


@router.patch("/referrals/{rid}", summary="Owner: mark an Earned reward Paid")
async def mark_paid(rid: str, b: PaidIn, user=Depends(OWNER)):
    r = await db.referrals.find_one({"id": rid}, {"_id": 0})
    if not r:
        raise AppError(404, "Referral not found")
    if b.status != "Paid" or r["status"] != "Earned":
        raise AppError(400, "Only an Earned reward can be marked Paid")
    await db.referrals.update_one({"id": rid}, {"$set": {"status": "Paid", "paid_at": now_iso(), "paid_by": user["name"]}})
    return await referrals(user)
