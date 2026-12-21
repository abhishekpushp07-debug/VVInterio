"""CUS2 — Deal, manual payments with optional GST, receipts (atomic numbers, frozen PDFs) and the agreement.
Owner + Consultants (Sales Managers included) only. Money is integer paise; nothing here is read by meetings, TV, public pages or the Selection PDF."""
import hashlib
import io
from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo
from decimal import ROUND_HALF_UP, Decimal
from typing import List, Optional

import pymupdf
from fastapi import APIRouter, Depends, File, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import Response
from pydantic import BaseModel, Field
from pymongo import ReturnDocument

from core import AppError, db, now_iso
from families import get_family, log
from routes_studio import roles_only
from selreview import FONTS, esc
from sites import uid

router = APIRouter(prefix="/api/cus2", tags=["CUS2 payments & agreement"])
money = roles_only(["Owner", "Consultant"], "Only the owner or a consultant can see payments and the agreement")
owner = roles_only(["Owner"], "Only the owner can change these settings")
MODES = ["Cash", "UPI", "Bank transfer", "Cheque", "Card"]
DEFAULTS = {"id": "cus2", "legal_name": "VV Interio", "address": "", "gstin": "", "receipt_prefix": "VV-R", "studio_phone": "", "sign_off": "",
            "milestones": [{"name": "Booking", "pct": 10}, {"name": "Design sign-off", "pct": 40}, {"name": "Material at site", "pct": 40}, {"name": "Handover", "pct": 10}],
            "terms": "1. The scope is as listed in this agreement; changes are agreed in writing.\n2. Payments follow the plan above; work moves to the next stage once the milestone is paid.\n3. Timelines start after design sign-off and site readiness.\n4. Materials and finishes are as per the chosen design; equivalent substitutes need the family's approval.\n5. Warranty and service as per VV Interio's standard terms."}


# ---------- money ----------
def paise(x):
    """Rupees (number / string, up to 2 decimals) → integer paise, rounded half-up."""
    if x is None or x == "":
        return None
    try:
        d = Decimal(str(x))
    except Exception:  # noqa: BLE001
        raise AppError(400, "Check this amount")
    if not d.is_finite() or abs(d) > Decimal("100000000000"):  # up to ₹10,000 crore
        raise AppError(400, "Check this amount")
    return int((d * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def pct_of(base, pct):
    if pct is not None and not Decimal(str(pct)).is_finite():
        raise AppError(400, "Check this amount")
    return int((Decimal(base) * Decimal(str(pct)) / 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def inr(p):
    """₹ in Indian grouping: 1234567.5 → ₹12,34,567.50 (paise shown only when non-zero)."""
    neg, p = p < 0, abs(int(p or 0))
    r, ps = divmod(p, 100)
    s = str(r)
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        head = ",".join([head[max(0, i - 2):i] for i in range(len(head), 0, -2)][::-1])
        s = f"{head},{tail}"
    return f"{'−' if neg else ''}₹{s}" + (f".{ps:02d}" if ps else "")


ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()


def _w(n):
    if n < 20:
        return ONES[n]
    if n < 100:
        return TENS[n // 10] + ("" if n % 10 == 0 else "-" + ONES[n % 10])
    return ONES[n // 100] + " hundred" + ("" if n % 100 == 0 else " " + _w(n % 100))


def words(p):
    """Indian style: 1,25,000.50 → 'Rupees one lakh twenty-five thousand and fifty paise only'."""
    r, ps = divmod(abs(int(p or 0)), 100)
    parts = []
    for size, name in ((10 ** 7, "crore"), (10 ** 5, "lakh"), (10 ** 3, "thousand")):
        if r >= size:
            parts.append(f"{_w(r // size) if r // size < 1000 else words(r // size * 100)[7:-5]} {name}")
            r %= size
    if r or not parts:
        parts.append(_w(r))
    out = "Rupees " + " ".join(parts)
    return (out + (f" and {_w(ps)} paise" if ps else "") + " only").replace("  ", " ")


def gst_of(base, pct, amt):
    """Optional GST: amount wins; % fills the amount; both empty → no GST."""
    if amt is not None:
        return amt, (round(amt * 100 / base, 2) if base else None)
    if pct is not None:
        return pct_of(base, pct), round(float(pct), 2)
    return None, None


def gst_in(amt, pct, g):
    """Payment GST is INCLUSIVE: the amount received already contains it. ₹94,400 @ 18% → taxable ₹80,000 + GST ₹14,400."""
    if g is not None:
        check(g < amt)
        return g, round(g * 100 / (amt - g), 2)
    if pct is not None:
        if not Decimal(str(pct)).is_finite():
            raise AppError(400, "Check this amount")
        return int((Decimal(amt) * Decimal(str(pct)) / (100 + Decimal(str(pct)))).quantize(Decimal("1"), rounding=ROUND_HALF_UP)), round(float(pct), 2)
    return None, None


def check(ok):
    if not ok:
        raise AppError(400, "Check this amount")


# ---------- settings ----------
async def settings():
    s = await db.settings.find_one({"id": "cus2"}, {"_id": 0}) or {}
    return {**DEFAULTS, **s}


class MileIn(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    pct: Optional[float] = Field(None, ge=0, le=100)
    amount: Optional[float] = Field(None, ge=0)
    due: Optional[str] = Field(None, pattern=r"^\d{4}-\d{2}-\d{2}$")


class SettingsIn(BaseModel):
    legal_name: str = Field(min_length=1, max_length=120)
    address: str = Field("", max_length=400)
    gstin: str = Field("", max_length=20)
    receipt_prefix: str = Field(min_length=1, max_length=12, pattern=r"^[A-Za-z0-9-]+$")
    milestones: List[MileIn] = Field(min_length=1)
    terms: str = Field("", max_length=20000)
    studio_phone: str = Field("", max_length=20, description="CUS5: phone shown in WhatsApp reminders / receipt messages (falls back to the brand phone)")
    sign_off: str = Field("", max_length=200, description="CUS5: closing line for WhatsApp messages")


@router.get("/settings", summary="Payments & agreement settings (company, GSTIN, receipt prefix, default milestones, terms)")
async def get_settings(user=Depends(money)):
    return await settings()


@router.put("/settings", summary="Owner: save the payments & agreement settings")
async def put_settings(b: SettingsIn, user=Depends(owner)):
    import re
    if b.gstin.strip() and not re.fullmatch(r"[0-9A-Z]{15}", b.gstin.strip().upper()):
        raise AppError(400, "GSTIN must be 15 letters or digits", fields=["gstin"])
    b.gstin = b.gstin.strip()
    ph = re.sub(r"[\s-]", "", b.studio_phone or "")
    if ph and not re.fullmatch(r"(\+?91)?[6-9]\d{9}|0\d{9,11}", ph):
        raise AppError(400, "Enter a 10-digit phone number", fields=["studio_phone"])
    b.studio_phone, b.sign_off = (b.studio_phone or "").strip(), (b.sign_off or "").strip()
    d = {"id": "cus2", **b.model_dump(), "gstin": b.gstin.upper(), "receipt_prefix": b.receipt_prefix.upper(), "updated_at": now_iso(), "updated_by": user["name"]}
    await db.settings.update_one({"id": "cus2"}, {"$set": d}, upsert=True)
    return await settings()


# ---------- deal ----------
class DealIn(BaseModel):
    unit_id: Optional[str] = None
    scope: str = Field("", max_length=4000)
    value: float = Field(description="Deal value in ₹")
    discount: Optional[float] = None
    gst_pct: Optional[float] = None
    gst: Optional[float] = Field(None, description="GST amount in ₹ — wins over gst_pct when both are given")
    milestones: List[MileIn] = []


def deal_calc(value, discount, gst_pct, gst):
    base = value - (discount or 0)
    g, pct = gst_of(base, gst_pct, gst)
    return {"base": base, "gst": g, "gst_pct": pct, "total": base + (g or 0)}


def miles(ms, total):
    out = []
    for m in ms:
        amt = paise(m.amount) if m.amount is not None else pct_of(total, m.pct or 0)
        out.append({"id": getattr(m, "id", None) or uid(), "name": m.name.strip(), "pct": m.pct, "amount": amt, "due": m.due})
    return out


DEAL_KEYS = ("unit_id", "scope", "value", "discount", "gst_pct", "gst", "total")


@router.put("/families/{fid}/deal", summary="Save the deal (value, discount, optional GST % or amount, scope) and the payment plan")
async def put_deal(fid: str, b: DealIn, user=Depends(money)):
    await get_family(fid)
    value, disc, gp, ga = paise(b.value), paise(b.discount), b.gst_pct, paise(b.gst)
    check(value is not None and value >= 0 and (disc or 0) >= 0 and (disc or 0) <= value and (ga or 0) >= 0 and (gp is None or 0 <= gp <= 28))
    c = deal_calc(value, disc, gp, ga)
    check(c["gst_pct"] is None or c["gst_pct"] <= 28)
    for m in b.milestones:
        check((m.amount is None or m.amount >= 0) and (m.pct is None or 0 <= m.pct <= 100))
    old = await db.deals.find_one({"family_id": fid}, {"_id": 0}) or {}
    new = {"unit_id": b.unit_id, "scope": b.scope.strip(), "value": value, "discount": disc, "gst_pct": c["gst_pct"], "gst": c["gst"], "total": c["total"],
           "gst_mode": "amt" if ga is not None else "pct" if gp is not None else None, "milestones": miles(b.milestones, c["total"])}
    olds, used = list(old.get("milestones") or []), set()
    names = {m["name"].lower() for m in new["milestones"]}
    for i, m in enumerate(new["milestones"]):  # keep milestone ids stable (same name, else same place) so payments stay attached
        hit = next((o for o in olds if o["name"].lower() == m["name"].lower() and o["id"] not in used), None)
        if not hit and i < len(olds) and olds[i]["id"] not in used and olds[i]["name"].lower() not in names:
            hit = olds[i]
        if hit:
            m["id"] = hit["id"]
            used.add(hit["id"])
    changes = [{"field": k, "old": old.get(k), "new": new[k]} for k in DEAL_KEYS if old.get(k) != new[k]]
    plan = lambda ms: " · ".join(f"{m['name']} {m['pct']:g}% ({inr(m['amount'])})" if m.get("pct") is not None else f"{m['name']} {inr(m['amount'])}" for m in ms) or "—"  # noqa: E731
    if [(m["name"], m["amount"], m["due"]) for m in old.get("milestones") or []] != [(m["name"], m["amount"], m["due"]) for m in new["milestones"]]:
        changes.append({"field": "payment plan", "old": plan(old.get("milestones") or []), "new": plan(new["milestones"])})
    if not changes and old:
        return await view(fid)
    hist = (old.get("history") or []) + [{"at": now_iso(), "by": user["name"], "changes": changes}]
    await db.deals.update_one({"family_id": fid}, {"$set": {**new, "family_id": fid, "history": hist, "updated_at": now_iso(), "updated_by": user["name"]},
                                                   "$setOnInsert": {"id": uid(), "created_at": now_iso()}}, upsert=True)
    names = {"value": "deal value", "discount": "discount", "gst_pct": "GST", "gst": "GST", "gst_mode": "GST", "total": "total", "scope": "scope", "unit_id": "home", "payment plan": "payment plan"}
    await log(fid, user["name"], "Deal saved" if not old else f"Deal changed ({', '.join(dict.fromkeys(names.get(c['field'], c['field']) for c in changes))})")
    return await view(fid)


IST = ZoneInfo("Asia/Kolkata")


def today_ist(now=None) -> date:
    """CUS3b: 'today', overdue, due-soon and month boundaries are India time; stored timestamps are unchanged."""
    return (now or datetime.now(timezone.utc)).astimezone(IST).date()


def allocate(milestones, live, today):
    """CUS3b (display only): payments tagged to a milestone stay on it; untagged ones fill the earliest-due unpaid
    milestones first come, first served (no due date = last, plan order breaks ties). Records are never rewritten."""
    ids = {m["id"] for m in milestones}
    got = {m["id"]: sum(p["amount"] for p in live if p.get("milestone_id") == m["id"]) for m in milestones}
    pool = sum(p["amount"] for p in live if p.get("milestone_id") not in ids)
    for i, m in sorted(enumerate(milestones), key=lambda x: (x[1].get("due") is None, x[1].get("due") or "", x[0])):
        take = min(max(0, m["amount"] - got[m["id"]]), pool)
        got[m["id"]] += take
        pool -= take
    out = []
    for m in milestones:
        due = max(0, m["amount"] - got[m["id"]])
        out.append({**m, "paid": got[m["id"]], "due_left": due, "overdue": bool(due and m.get("due") and m["due"] < today)})
    return out


async def view(fid):
    d = await db.deals.find_one({"family_id": fid}, {"_id": 0})
    pays = [p async for p in db.payments.find({"family_id": fid}, {"_id": 0, "pdf_path": 0}).sort("created_at", 1)]
    live = [p for p in pays if p["status"] == "Received"]
    paid = sum(p["amount"] for p in live)
    ms = allocate(d["milestones"], live, today_ist().isoformat()) if d else []
    ags = [a async for a in db.agreements.find({"family_id": fid}, {"_id": 0, "pdf_path": 0}).sort("v", 1)]
    for a in ags:
        a["deal_changed"] = bool(d and a["status"] in ("Sent", "Signed") and d.get("updated_at", "") > (a.get("sent_at") or ""))
    s = await settings()
    return {"deal": d and {**d, "milestones": ms, "plan_sum": sum(m["amount"] for m in d["milestones"])}, "payments": pays, "paid": paid,
            "total": (d or {}).get("total", 0), "balance": (d or {}).get("total", 0) - paid, "agreements": ags, "modes": MODES,
            "default_milestones": s["milestones"], "has_gstin": bool(s.get("gstin"))}


@router.get("/families/{fid}/money", summary="Deal, payment plan, payments, receipts, totals and agreement versions")
async def get_money(fid: str, user=Depends(money)):
    await get_family(fid)
    return await view(fid)


@router.get("/summary", summary="Families list: 'Paid ₹X of ₹Y' per family (Owner / Consultant only)")
async def summary(user=Depends(money)):
    paid = {}
    async for p in db.payments.aggregate([{"$match": {"status": "Received"}}, {"$group": {"_id": "$family_id", "n": {"$sum": "$amount"}}}]):
        paid[p["_id"]] = p["n"]
    return {"families": {d["family_id"]: {"paid": paid.get(d["family_id"], 0), "total": d["total"], "label": f"Paid {inr(paid.get(d['family_id'], 0))} of {inr(d['total'])}"}
                         async for d in db.deals.find({}, {"_id": 0, "family_id": 1, "total": 1})}}


# ---------- payments + receipts ----------
class PayIn(BaseModel):
    date: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    amount: float
    mode: str
    reference: str = Field("", max_length=120)
    received_by: str = Field(min_length=1, max_length=80)
    milestone_id: Optional[str] = None
    note: str = Field("", max_length=1000)
    gst_pct: Optional[float] = None
    gst: Optional[float] = None
    extra: bool = Field(False, description="Confirm recording more than the balance as advance / extra")


async def next_receipt(prefix, year):
    """Atomic per-year counter (find_one_and_update $inc) — two servers never get the same number."""
    c = await db.counters.find_one_and_update({"_id": f"receipt-{year}"}, {"$inc": {"n": 1}}, upsert=True, return_document=ReturnDocument.AFTER)
    return f"{prefix}-{year}-{c['n']:04d}"


@router.post("/families/{fid}/payments", summary="Record a payment (manual: Cash / UPI / Bank transfer / Cheque / Card) — makes a numbered receipt")
async def add_payment(fid: str, b: PayIn, user=Depends(money)):
    f = await get_family(fid)
    amt = paise(b.amount)
    check(amt is not None and amt > 0 and (b.gst is None or b.gst >= 0) and (b.gst_pct is None or 0 <= b.gst_pct <= 28))
    if b.mode not in MODES:
        raise AppError(400, "Choose how it was paid", fields=["mode"])
    v = await view(fid)
    if not v["deal"]:
        raise AppError(400, "Save the deal first")
    if b.milestone_id and b.milestone_id not in {m["id"] for m in v["deal"]["milestones"]}:
        raise AppError(400, "Choose a milestone from the plan", fields=["milestone_id"])
    g, gp = gst_in(amt, b.gst_pct, paise(b.gst))
    check(gp is None or gp <= 28)
    extra = await reserve(fid, amt, b.extra)
    try:
        return await record(fid, f, v, b, amt, g, gp, extra, user)
    except Exception:
        await db.deals.update_one({"family_id": fid}, {"$inc": {"paid_total": -amt}})  # give the reservation back
        raise


async def reserve(fid, amt, allow_extra):
    """Atomic over-balance check: paid_total on the deal moves with $inc only while it stays ≤ total, so two
    simultaneous payments can't both skip the 'advance / extra' question."""
    if not await db.deals.find_one({"family_id": fid, "paid_total": {"$exists": True}}, {"_id": 1}):
        paid = sum([p["amount"] async for p in db.payments.find({"family_id": fid, "status": "Received"}, {"_id": 0, "amount": 1})])
        await db.deals.update_one({"family_id": fid, "paid_total": {"$exists": False}}, {"$set": {"paid_total": paid}})
    r = await db.deals.find_one_and_update({"family_id": fid, "$expr": {"$lte": [{"$add": ["$paid_total", amt]}, "$total"]}}, {"$inc": {"paid_total": amt}})
    if r:
        return False
    if not allow_extra:
        d = await db.deals.find_one({"family_id": fid}, {"_id": 0, "paid_total": 1, "total": 1})
        raise AppError(409, f"This is {inr(amt - max(0, d['total'] - d['paid_total']))} more than the balance — record as advance / extra?", code="over")
    await db.deals.update_one({"family_id": fid}, {"$inc": {"paid_total": amt}})
    return True


async def record(fid, f, v, b, amt, g, gp, extra, user):
    s = await settings()
    no = await next_receipt(s["receipt_prefix"], b.date[:4])
    ms = next((m for m in v["deal"]["milestones"] if m["id"] == b.milestone_id), None)
    home = next((x for x in f.get("flats") or [] if x["unit_id"] == v["deal"].get("unit_id")), (f.get("flats") or [None])[0])
    p = {"id": uid(), "family_id": fid, "receipt_no": no, "date": b.date, "amount": amt, "mode": b.mode, "reference": b.reference.strip(), "received_by": b.received_by.strip(),
         "milestone_id": b.milestone_id, "milestone": ms and ms["name"], "note": b.note.strip(), "gst": g, "gst_pct": gp, "taxable": amt - g if g is not None else None, "gst_rule": "inclusive", "extra": extra,
         "status": "Received", "created_at": now_iso(), "created_by": user["name"]}
    pdf = receipt_pdf(p, s, f, home)
    from storage import APP_NAME, put_object
    path = (await run_in_threadpool(put_object, f"{APP_NAME}/receipts/{fid}/{no}.pdf", pdf, "application/pdf"))["path"]
    await db.payments.insert_one({**p, "pdf_path": path, "pdf_hash": hashlib.sha256(pdf).hexdigest()})
    await log(fid, user["name"], f"Payment recorded ({b.mode})")  # REQ-1049: no amounts / receipt numbers in the shared timeline
    return {"id": p["id"], "receipt_no": no, "message": f"Payment recorded · receipt {no}", **await view(fid)}


class CancelIn(BaseModel):
    reason: str = Field(min_length=3, max_length=400)


@router.post("/payments/{pid}/cancel", summary="Cancel a payment with a reason — it and its receipt stay visible as Cancelled; the number is never reused")
async def cancel(pid: str, b: CancelIn, user=Depends(money)):
    p = await db.payments.find_one({"id": pid}, {"_id": 0})
    if not p:
        raise AppError(404, "Payment not found")
    await get_family(p["family_id"])
    if p["status"] == "Cancelled":
        raise AppError(409, "This payment is already cancelled")
    r = await db.payments.update_one({"id": pid, "status": "Received"}, {"$set": {"status": "Cancelled", "cancel_reason": b.reason.strip(), "cancelled_at": now_iso(), "cancelled_by": user["name"]}})
    if not r.modified_count:
        raise AppError(409, "This payment is already cancelled")
    await db.deals.update_one({"family_id": p["family_id"], "paid_total": {"$exists": True}}, {"$inc": {"paid_total": -p["amount"]}})
    await log(p["family_id"], user["name"], "A payment was cancelled")
    return await view(p["family_id"])


@router.get("/payments/{pid}/receipt.pdf", summary="Receipt PDF — the stored bytes, so every reprint is byte-identical")
async def receipt(pid: str, user=Depends(money)):
    from storage import get_object
    p = await db.payments.find_one({"id": pid}, {"_id": 0})
    if not p:
        raise AppError(404, "Payment not found")
    await get_family(p["family_id"])
    data, _ = await run_in_threadpool(get_object, p["pdf_path"])
    return Response(data, media_type="application/pdf", headers={"Content-Disposition": f'inline; filename="{p["receipt_no"]}.pdf"', "Cache-Control": "private, no-store"})


# ---------- PDFs ----------
CSS = """
@font-face { font-family: Serif; src: url(Cormorant_Garamond_wght_500.ttf); }
@font-face { font-family: Sans; src: url(Manrope_wght_400.ttf); }
@font-face { font-family: Sans; font-weight: bold; src: url(Manrope_wght_600.ttf); }
body { font-variant-ligatures: none; font-family: Sans; font-size: 9.5pt; color: #1F2A37; line-height: 1.45; }
h1 { font-family: Serif; font-size: 30pt; font-weight: normal; margin: 0 0 4pt 0; } h2 { font-family: Serif; font-size: 17pt; font-weight: normal; margin: 12pt 0 4pt 0; }
.eyebrow { font-size: 7pt; letter-spacing: 2pt; text-transform: uppercase; color: #5E7A8C; font-weight: bold; } .muted { color: #5B6573; } .small { font-size: 8pt; }
table { border-collapse: collapse; width: 100%; } td, th { padding: 4pt; border-bottom: 0.5pt solid #D9E6EA; text-align: left; vertical-align: top; }
th { font-size: 7pt; letter-spacing: 1pt; text-transform: uppercase; color: #5B6573; } .right { text-align: right; } .big { font-family: Serif; font-size: 26pt; }
.rule { border-bottom: 0.6pt solid #B9CBD2; height: 26pt; }
"""


def letterhead(s):
    return (f'<p class="eyebrow">VV Interio</p><p style="font-family:Serif;font-size:15pt;margin:0">{esc(s["legal_name"])}</p>'
            f'<p class="small muted" style="margin:0">{esc(s.get("address") or "")}{" · GSTIN " + esc(s["gstin"]) if s.get("gstin") else ""}</p><p style="height:16pt"></p>')


def render(secs, title, footer):
    arch = pymupdf.Archive(FONTS)
    buf = io.BytesIO()
    w = pymupdf.DocumentWriter(buf)
    a4 = pymupdf.paper_rect("a4")
    for html in secs:
        story = pymupdf.Story(html=f"<body>{html}</body>", user_css=CSS, archive=arch)
        more = 1
        while more:
            dev = w.begin_page(a4)
            more, _ = story.place(a4 + (54, 64, -54, -60))
            story.draw(dev)
            w.end_page()
    w.close()
    doc = pymupdf.open("pdf", buf.getvalue())
    n = doc.page_count
    import brand
    try:
        mark = brand.mark_png_sync()  # LIVE2: receipts / agreements carry the VV Interio mark (new PDFs only)
    except Exception:  # noqa: BLE001
        mark = None
    for i, pg in enumerate(doc):
        if mark:
            pg.insert_image(pymupdf.Rect(a4.width - 54 - 34, 16, a4.width - 54, 50), stream=mark, keep_proportion=True)
        pg.draw_rect(pg.rect, color=None, fill=(0.992, 0.988, 0.980), overlay=False)
        pg.draw_rect(pymupdf.Rect(0, 0, a4.width, 6), color=None, fill=(0.62, 0.78, 0.86), overlay=False)
        pg.insert_text((54, a4.height - 30), f"VV Interio · {footer} · {i + 1} / {n}", fontsize=7, color=(0.36, 0.40, 0.45))
    doc.set_metadata({"title": title, "author": "VV Interio", "creator": "VV Interio", "producer": "VV Interio", "creationDate": "", "modDate": ""})
    return doc.tobytes(garbage=3, deflate=True, no_new_id=True)


def home_line(home):
    if not home:
        return "—"
    return " · ".join(x for x in (home.get("label"), (home.get("project") or {}).get("name")) if x)


def receipt_pdf(p, s, f, home):
    gl = f" @ {p['gst_pct']:g}%" if p.get("gst_pct") is not None else ""
    gst = (f"<tr><td>Taxable value</td><td class='right'>{inr(p['taxable'])}</td></tr><tr><td>GST{gl} (included)</td><td class='right'>{inr(p['gst'])}</td></tr>"
           if p.get("gst") is not None else "")
    rows = (f"<tr><td>Amount received</td><td class='right'><b>{inr(p['amount'])}</b></td></tr>{gst}"
            f"<tr><td>Mode</td><td class='right'>{esc(p['mode'])}{' · ' + esc(p['reference']) if p['reference'] else ''}</td></tr>"
            + (f"<tr><td>Milestone</td><td class='right'>{esc(p['milestone'])}</td></tr>" if p.get("milestone") else "")
            + (f"<tr><td>Note</td><td class='right'>{esc(p['note'])}</td></tr>" if p.get("note") else ""))
    html = (letterhead(s) + f"""<p class="eyebrow">Payment receipt</p><h1>{esc(p['receipt_no'])}</h1><p class="muted">Date {esc(p['date'])}</p><p style="height:10pt"></p>
      <table><tr><td style="width:36%">Received from</td><td><b>{esc(f['name'])}</b></td></tr><tr><td>Home</td><td>{esc(home_line(home))}</td></tr></table>
      <p style="height:12pt"></p><p class="big">{inr(p['amount'])}</p><p><i>{esc(words(p['amount']))}</i></p><p style="height:8pt"></p><table>{rows}</table>
      <p style="height:30pt"></p><table><tr><td style="border:none;width:50%"><div class="rule"></div><p class="small muted">Received by · {esc(p['received_by'])}</p></td>
      <td style="border:none;width:50%"></td></tr></table><p class="small muted">This is a receipt for a payment made to {esc(s['legal_name'])}.</p>""")
    return render([html], f"Receipt {p['receipt_no']}", p["receipt_no"])


# ---------- agreement ----------
class AgreeIn(BaseModel):
    scope: Optional[str] = Field(None, max_length=8000)
    timeline: Optional[str] = Field(None, max_length=4000)
    extra_terms: Optional[str] = Field(None, max_length=8000)


async def snapshot(fid):
    f = await get_family(fid)
    v = await view(fid)
    d = v["deal"]
    if not d:
        raise AppError(400, "Save the deal first")
    s = await settings()
    home = next((x for x in f.get("flats") or [] if x["unit_id"] == d.get("unit_id")), (f.get("flats") or [None])[0])
    return {"company": {k: s[k] for k in ("legal_name", "address", "gstin")}, "family": f["name"], "members": [m.get("name") for m in (f.get("family") or {}).get("members") or [] if m.get("name")],
            "phone": (f.get("family") or {}).get("mobile"), "home": home_line(home),
            "deal": {k: d.get(k) for k in ("value", "discount", "gst", "gst_pct", "total")}, "milestones": [{k: m[k] for k in ("name", "pct", "amount", "due")} for m in d["milestones"]],
            "terms": s["terms"]}, d


def agreement_pdf(a):
    sn, d = a["data"], a["data"]["deal"]
    gl = f" ({d['gst_pct']:g}%)" if d.get("gst_pct") is not None else ""
    money_rows = (f"<tr><td>Deal value</td><td class='right'>{inr(d['value'])}</td></tr>" + (f"<tr><td>Discount</td><td class='right'>− {inr(d['discount'])}</td></tr>" if d.get("discount") else "")
                  + (f"<tr><td>GST{gl}</td><td class='right'>{inr(d['gst'])}</td></tr>" if d.get("gst") is not None else "<tr><td>GST</td><td class='right'>No GST</td></tr>")
                  + f"<tr><td><b>Total</b></td><td class='right'><b>{inr(d['total'])}</b></td></tr>")
    plan = "".join(f"<tr><td>{esc(m['name'])}</td><td>{esc(m.get('due') or '—')}</td><td class='right'>{inr(m['amount'])}</td></tr>" for m in sn["milestones"])
    terms = "".join(f"<p>{esc(t)}</p>" for t in (sn["terms"] + ("\n" + a["extra_terms"] if a.get("extra_terms") else "")).split("\n") if t.strip())
    co = sn["company"]
    html = (letterhead({**co}) + f"""<p class="eyebrow">Interior design agreement · version {a['v']}</p><h1>{esc(sn['family'])}</h1>
      <p class="muted">{esc(sn['home'])}</p><h2>Parties</h2><p><b>{esc(co['legal_name'])}</b>{' (GSTIN ' + esc(co['gstin']) + ')' if co.get('gstin') else ''} and
      <b>{esc(', '.join(sn['members']) or sn['family'])}</b>{' · ' + esc(sn['phone']) if sn.get('phone') else ''}, for the home {esc(sn['home'])}.</p>
      <h2>Scope</h2>{''.join(f'<p>{esc(x)}</p>' for x in (a.get('scope') or '—').split(chr(10)) if x.strip())}
      <h2>Price</h2><table>{money_rows}</table><p class="small muted"><i>{esc(words(d['total']))}</i></p>
      <h2>Payment plan</h2><table><tr><th>Milestone</th><th>Due</th><th class="right">Amount</th></tr>{plan}</table>
      <h2>Timeline</h2>{''.join(f'<p>{esc(x)}</p>' for x in (a.get('timeline') or '—').split(chr(10)) if x.strip())}
      <h2>Terms</h2>{terms}
      <p style="height:30pt"></p><table><tr><td style="border:none;width:50%"><div class="rule"></div><p class="small muted">For {esc(co['legal_name'])}</p></td>
      <td style="border:none;width:50%"><div class="rule"></div><p class="small muted">{esc(sn['family'])} · signature &amp; date</p></td></tr></table>""")
    return render([html], f"Agreement v{a['v']} · {sn['family']}", f"Agreement v{a['v']}")


async def agreement(aid):
    a = await db.agreements.find_one({"id": aid}, {"_id": 0})
    if not a:
        raise AppError(404, "Agreement not found")
    await get_family(a["family_id"])
    return a


@router.post("/families/{fid}/agreements", summary="Make agreement (or 'Make version N' after the deal changed): a draft from the template filled with the deal")
async def make_agreement(fid: str, user=Depends(money)):
    draft = await db.agreements.find_one({"family_id": fid, "status": "Draft"}, {"_id": 0, "pdf_path": 0})
    if draft:
        return draft
    data, d = await snapshot(fid)
    last = await db.agreements.find_one({"family_id": fid}, {"_id": 0}, sort=[("v", -1)])
    if last and d.get("updated_at", "") <= (last.get("sent_at") or ""):
        raise AppError(409, "The deal hasn't changed since this version was sent")
    a = {"id": uid(), "family_id": fid, "v": (last or {}).get("v", 0) + 1, "status": "Draft", "data": data, "scope": (last["scope"] if last and last.get("deal_scope") == d.get("scope") else d.get("scope")) or "", "deal_scope": d.get("scope"),
         "timeline": (last or {}).get("timeline") or "Design 2–3 weeks after booking · Execution 8–10 weeks after design sign-off and site readiness.",
         "extra_terms": (last or {}).get("extra_terms") or "", "created_at": now_iso(), "created_by": user["name"]}
    await db.agreements.insert_one(dict(a))
    await log(fid, user["name"], f"Agreement version {a['v']} drafted")
    return a


@router.patch("/agreements/{aid}", summary="Edit the draft's scope, timeline and extra terms (refreshes the deal figures)")
async def edit_agreement(aid: str, b: AgreeIn, user=Depends(money)):
    a = await agreement(aid)
    if a["status"] != "Draft":
        raise AppError(409, "Sent agreements are frozen — make a new version to change it")
    data, _ = await snapshot(a["family_id"])
    await db.agreements.update_one({"id": aid}, {"$set": {**b.model_dump(exclude_none=True), "data": data, "updated_at": now_iso()}})
    return await agreement(aid)


@router.post("/agreements/{aid}/send", summary="Mark Sent: freezes this version's PDF (byte-identical reprints)")
async def send(aid: str, user=Depends(money)):
    from storage import APP_NAME, put_object
    a = await agreement(aid)
    if a["status"] != "Draft":
        raise AppError(409, "This version is already sent")
    data, _ = await snapshot(a["family_id"])
    a["data"] = data
    pdf = agreement_pdf(a)
    path = (await run_in_threadpool(put_object, f"{APP_NAME}/agreements/{a['family_id']}/v{a['v']}-{uid()}.pdf", pdf, "application/pdf"))["path"]
    await db.agreements.update_one({"id": aid}, {"$set": {"status": "Sent", "data": data, "pdf_path": path, "pdf_hash": hashlib.sha256(pdf).hexdigest(), "sent_at": now_iso(), "sent_by": user["name"]}})
    await log(a["family_id"], user["name"], f"Agreement version {a['v']} sent")
    return await agreement(aid)


@router.get("/agreements/{aid}/pdf", summary="Agreement PDF — a live preview while Draft; the frozen bytes once Sent / Signed")
async def agreement_file(aid: str, user=Depends(money)):
    from storage import get_object
    a = await agreement(aid)
    if a.get("pdf_path"):
        data, _ = await run_in_threadpool(get_object, a["pdf_path"])
    else:
        a["data"], _ = await snapshot(a["family_id"])
        data = agreement_pdf(a)
    return Response(data, media_type="application/pdf", headers={"Content-Disposition": f'inline; filename="agreement-v{a["v"]}.pdf"', "Cache-Control": "private, no-store"})


@router.post("/agreements/{aid}/signed", summary="Upload the signed copy: stored in Documents · Agreement; marks the version Signed and locks it")
async def signed(aid: str, file: UploadFile = File(...), user=Depends(money)):
    import cus1
    a = await agreement(aid)
    if a["status"] != "Sent":
        raise AppError(409, "Mark the agreement Sent first" if a["status"] == "Draft" else "This version is already signed")
    doc = await cus1.upload_doc(a["family_id"], file=file, category="Agreement", user=user)
    await db.agreements.update_one({"id": aid}, {"$set": {"status": "Signed", "signed_at": datetime.now(timezone.utc).date().isoformat(), "signed_doc_id": doc["id"], "locked": True}})
    await log(a["family_id"], user["name"], f"Agreement version {a['v']} signed")
    return await agreement(aid)
