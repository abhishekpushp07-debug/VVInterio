"""COST1: itemised quotation from the family's chosen design × rooms in scope × applied measurements × rate book (mid of the level's range).
Money in whole paise. Sales roles only (Owner / Consultant / Estimator); never on Present, TV, share links or selection PDFs."""
from datetime import datetime, timezone
from decimal import ROUND_HALF_UP, Decimal
from typing import Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

import selection as SEL
import selprice
from core import AppError, db, now_iso
from sites import uid
from cus2 import deal_calc
from families import log
from routes_studio import roles_only

router = APIRouter(prefix="/api", tags=["quotations (COST1)"])
quoters = roles_only(["Owner", "Consultant", "Estimator"], "Only sales staff can see quotations")
raters = ("Owner", "Estimator")
NOT_MEASURED = "Not measured yet"
STORAGE = {"Crockery Units": ("crockery", "crockery_height_ft"), "Display Cabinets": ("crockery", "crockery_height_ft"), "Shoe Cabinets": ("shoe", "shoe_height_ft")}


def P(x):
    return int(Decimal(x).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def mid(r, factor=1):
    """Middle of a rate book low–high range (paise per unit), × factor, rounded to ₹10."""
    return P(Decimal((r["low"] + r["high"]) * factor) / 2 / 1000) * 1000


def kind_of(category):
    if category in ("Full-Wall Wardrobes", "Wardrobes with Integrated Lofts"):
        return "wardrobe"
    if category == "Kitchen Base, Wall & Loft":
        return "counter"
    if category == "TV Consoles & Media Walls":
        return "tv"
    if category == "False ceiling":
        return "ceiling"
    if category in STORAGE:
        return "storage"
    return "item"


def measure(kind, room, h, rb, qty_n):
    """SPACE1 BASIS → (basis, quantity, spec). Wall-run items sit on the room's shorter wall (W); height = measured H, else the rate book default."""
    L, W = Decimal(str(room["L"])), Decimal(str(room["W"]))
    H = Decimal(str(h)) if h else Decimal(str(rb["wardrobe"]["assumptions"]["height_default_ft"]))
    two = lambda v: float(v.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))  # noqa: E731
    if kind == "wardrobe":
        run = min(W, Decimal(str(rb["wardrobe"]["assumptions"]["width_max_ft"])))
        return "sqft", two(run * H), f"{two(run):g} ft wide × {two(H):g} ft high"
    if kind == "counter":
        run = min(L + W, Decimal(str(rb["kitchen"]["assumptions"]["wall_max_ft"])))
        return "rft", two(run), f"{two(L):g} + {two(W):g} ft counter run"
    if kind == "tv":
        run = min(W, Decimal(10))
        return "rft", two(run), f"{two(run):g} ft along the TV wall"
    if kind == "storage":
        run = min(W, Decimal(6))
        return "rft", two(run), f"{two(run):g} ft along the wall"
    if kind == "ceiling":
        return "sqft", two(L * W), f"{two(L):g} × {two(W):g} ft room"
    return "nos", float(qty_n), f"{qty_n} no{'s' if qty_n != 1 else ''}"


def rate_of(kind, category, level, band, rb):
    if kind == "wardrobe":
        return mid(rb["wardrobe"]["shutter"][level])
    if kind == "counter":
        return mid(rb["kitchen"]["shutter"][level], Decimal(str(rb["kitchen"]["assumptions"]["base_sqft_per_rft"])))
    if kind == "tv":
        return mid(rb["tv_unit"][level], Decimal(str(rb["living"]["tv_heights_ft"]["low"])))
    if kind == "storage":
        k, hk = STORAGE[category]
        return mid(rb["living"][k][level], Decimal(str(rb["living"][hk])))
    if kind == "ceiling":
        return mid(rb["ceiling"]["levels"][level])
    return mid(band)


def totals(q):
    for x in q["lines"]:
        x["amount"] = P(Decimal(str(x["qty"])) * x["rate"])
    sub = sum(x["amount"] for x in q["lines"])
    c = deal_calc(sub, q.get("discount") or 0, q["gst_pct"], None)
    q.update({"subtotal": sub, "taxable": c["base"], "gst": c["gst"] or 0, "total": c["total"]})
    return q


async def number():
    y = datetime.now(timezone.utc).year
    c = await db.counters.find_one_and_update({"id": f"quotation-{y}"}, {"$inc": {"seq": 1}}, upsert=True, return_document=True)
    return f"Q-{y}-{c['seq']:04d}"


async def measured_rooms(fid, unit_id):
    """CUS1: rooms whose sizes came from an applied site measurement (+ that visit's H when it was taken)."""
    own, h = set(), {}
    async for m in db.measurements.find({"family_id": fid, "unit_id": unit_id, "deleted_at": None, "applied_at": {"$ne": None}}, {"_id": 0, "rooms": 1}).sort("applied_at", 1):
        own |= {r["room_id"] for r in m["rooms"]}
        h.update({r["room_id"]: r.get("H") for r in m["rooms"] if r.get("H")})
    return own, h


async def build(fid, unit_id=None):
    c = await SEL.context(fid, unit_id)
    rev = await selprice.chosen_rev(c["sel"])
    if not rev:
        raise AppError(400, "Choose a design first")
    e = await selprice.engine(c)
    rb = (await db.rate_books.find_one({"version": await selprice.rb_version()}, {"_id": 0, "data": 1}))["data"]
    level = rev["theme"] if rev["theme"] in selprice.LEVELS else "modern"
    own, heights = await measured_rooms(fid, c["u"]["id"])
    lines = []
    for x in e["lines"]:
        room = c["rooms"][x["room_id"]]
        kind = kind_of(x["category"])
        basis, qty, spec = measure(kind, room, heights.get(x["room_id"]), rb, x["qty"])
        rate = 0 if x["kind"] == "retained" else rate_of(kind, x["category"], level if kind != "item" else x["band_meta"]["level"], x["band"], rb)
        lines.append({"id": uid()[:10], "room_id": x["room_id"], "room": x["room"], "slot": x["slot"], "item": x["item"], "category": x["category"],
                      "kind": x["kind"], "basis": basis, "qty": qty, "spec": spec, "rate": rate, "rate_default": rate, "measured": x["room_id"] in own,
                      "note": "" if x["room_id"] in own else NOT_MEASURED, "band": x["band"], "band_meta": x["band_meta"], "edits": []})
    return {"family_id": fid, "unit_id": c["u"]["id"], "flat": c["u"].get("label"), "level": level, "level_label": selprice.LABEL.get(level, level),
            "design": (await db.indesign_styles.find_one({"id": (c["sel"].get("chosen") or {}).get("style_id")}, {"_id": 0, "name": 1}) or {}).get("name") or rev.get("name"), "lines": lines, "discount": 0, "gst_pct": rb["gst_pct"],
            "rate_book_version": e["rate_book_version"]}


async def get_q(qid):
    q = await db.quotations.find_one({"id": qid}, {"_id": 0})
    if not q:
        raise AppError(404, "Quotation not found")
    return q


def view(q):
    return {**q, "frozen": q["status"] == "sent"}


@router.get("/families/{fid}/quotations", summary="COST1: the family's quotation versions, newest first (sales roles only)")
async def list_q(fid: str, user=Depends(quoters)):
    return {"quotations": [view(q) async for q in db.quotations.find({"family_id": fid, "archived": {"$ne": True}}, {"_id": 0}).sort([("created_at", -1), ("version", -1)])]}


def state(q):
    return "Used as deal" if q.get("used_as_deal_at") else "Sent" if q["status"] == "sent" else "Draft"


@router.get("/quotations", summary="POL2: every live quotation, latest version per number, newest first (sales roles only). Family name and flat only: no deal, payment or receipt data")
async def all_q(user=Depends(quoters)):
    fams = {f["id"]: f.get("name") or "" async for f in db.projects.find({"kind": "family", "archived": {"$ne": True}}, {"_id": 0, "id": 1, "name": 1})}
    top = {}
    async for q in db.quotations.find({"archived": {"$ne": True}, "family_id": {"$in": list(fams)}}, {"_id": 0, "lines": 0, "removed": 0}):
        if q["number"] not in top or q["version"] > top[q["number"]]["version"]:
            top[q["number"]] = q
    rows = [{"id": q["id"], "number": q["number"], "version": q["version"], "family_id": q["family_id"], "family": fams[q["family_id"]], "flat": q.get("flat"),
             "design": q.get("design"), "level": q.get("level_label"), "status": state(q), "total": q["total"], "updated_at": q.get("updated_at") or q.get("sent_at") or q["created_at"]}
            for q in top.values()]
    seen = {}
    async for s in db.quote_links.find({"number": {"$in": list(top)}, "archived": {"$ne": True}}, {"_id": 0, "number": 1, "opened_at": 1}):
        n = seen.setdefault(s["number"], {"links": 0, "opened_at": None})
        n["links"] += 1
        n["opened_at"] = max(filter(None, (n["opened_at"], s.get("opened_at"))), default=None)
    for r in rows:
        r.update(seen.get(r["number"], {"links": 0, "opened_at": None}))
    return {"quotations": sorted(rows, key=lambda r: r["updated_at"], reverse=True)}


@router.get("/quotations/{qid}/versions", summary="POL2: every version of this quotation's number, newest first, with the family name and flat (sales roles only; no deal data)")
async def versions(qid: str, user=Depends(quoters)):
    q = await get_q(qid)
    f = await db.projects.find_one({"id": q["family_id"]}, {"_id": 0, "name": 1})
    hide = {"_id": 0, **({"used_as_deal_at": 0, "used_as_deal_by": 0} if user["role"] == "Estimator" else {})}
    vs = [view(x) async for x in db.quotations.find({"number": q["number"], "archived": {"$ne": True}}, hide).sort("version", -1)]
    return {"number": q["number"], "family_id": q["family_id"], "family": (f or {}).get("name"), "flat": q.get("flat"), "quotations": vs}


class MakeIn(BaseModel):
    unit_id: Optional[str] = None


@router.post("/families/{fid}/quotations", summary="COST1: make a draft Q-YYYY-NNNN v1 from the chosen design, rooms in scope and applied measurements")
async def make(fid: str, b: MakeIn, user=Depends(quoters)):
    q = totals({**await build(fid, b.unit_id), "id": uid(), "number": await number(), "version": 1, "status": "draft",
                "created_at": now_iso(), "created_by": user["name"]})
    await db.quotations.insert_one(dict(q))
    await log(fid, user["name"], f"Quotation {q['number']} v1 made")
    return view(q)


@router.get("/quotations/{qid}", summary="COST1: one quotation version")
async def one(qid: str, user=Depends(quoters)):
    return view(await get_q(qid))


async def editable(q, user):
    """A sent version is frozen: the edit goes to the next version (v2, v3 …), the sent one stays as it was."""
    if q["status"] != "sent":
        return q
    newer = await db.quotations.find_one({"number": q["number"], "status": "draft"}, {"_id": 0})
    if newer:
        return newer
    top = await db.quotations.find_one({"number": q["number"]}, {"_id": 0, "version": 1}, sort=[("version", -1)])
    n = {**{k: v for k, v in q.items() if k not in ("sent_at", "sent_by", "used_as_deal_at", "used_as_deal_by")}, "id": uid(), "version": top["version"] + 1,
         "status": "draft", "based_on": q["version"], "created_at": now_iso(), "created_by": user["name"]}
    await db.quotations.insert_one(dict(n))
    await log(q["family_id"], user["name"], f"Quotation {q['number']} v{n['version']} started from sent v{q['version']}")
    return n


async def save(q):
    totals(q)
    await db.quotations.update_one({"id": q["id"]}, {"$set": {k: q[k] for k in ("lines", "discount", "subtotal", "taxable", "gst", "total")} | {"updated_at": now_iso()}})
    return view(q)


class LineIn(BaseModel):
    qty: Optional[float] = Field(None, ge=0, le=100000)
    rate: Optional[float] = Field(None, ge=0, le=10000000, description="₹ per unit")
    reason: str = Field("", max_length=300)


@router.patch("/quotations/{qid}/lines/{lid}", summary="COST1: change a line's quantity (old → new recorded) or rate (Owner / Estimator, with a reason)")
async def edit_line(qid: str, lid: str, b: LineIn, user=Depends(quoters)):
    if b.rate is not None and user["role"] not in raters:
        raise AppError(403, "Only the owner or an estimator can change a rate")
    if b.rate is not None and not b.reason.strip():
        raise AppError(400, "Give a reason for the new rate", fields=["reason"])
    q = await editable(await get_q(qid), user)
    x = next((x for x in q["lines"] if x["id"] == lid), None)
    if not x:
        raise AppError(404, "Line not found")
    if b.qty is not None and round(b.qty, 2) != x["qty"]:
        x["edits"].append({"field": "qty", "old": x["qty"], "new": round(b.qty, 2), "by": user["name"], "at": now_iso()})
        x["qty"] = round(b.qty, 2)
    if b.rate is not None and P(Decimal(str(b.rate)) * 100) != x["rate"]:
        new = P(Decimal(str(b.rate)) * 100)
        x["edits"].append({"field": "rate", "old": x["rate"], "new": new, "reason": b.reason.strip(), "by": user["name"], "at": now_iso()})
        x.update({"rate": new, "rate_reason": b.reason.strip()})
    return await save(q)


class AddIn(BaseModel):
    room: str = Field(min_length=1, max_length=80)
    item: str = Field(min_length=1, max_length=120)
    basis: str = Field("nos", pattern="^(sqft|rft|nos)$")
    qty: float = Field(gt=0, le=100000)
    rate: float = Field(ge=0, le=10000000, description="₹ per unit")
    reason: str = Field("", max_length=300)


def need_reason(user, reason):
    if user["role"] not in raters:
        raise AppError(403, "Only the owner or an estimator can add or remove lines")
    if not reason.strip():
        raise AppError(400, "Give a reason (kept with the quotation)", fields=["reason"])
    return reason.strip()


@router.post("/quotations/{qid}/lines", summary="POL1: add a line by hand (Owner / Estimator, with a reason); a sent version saves as the next version")
async def add_line(qid: str, b: AddIn, user=Depends(quoters)):
    why = need_reason(user, b.reason)
    q = await editable(await get_q(qid), user)
    room = next((x for x in q["lines"] if x["room"] == b.room.strip()), None)
    rate = P(Decimal(str(b.rate)) * 100)
    q["lines"].append({"id": uid()[:10], "room_id": room and room["room_id"], "room": b.room.strip(), "slot": None, "item": b.item.strip(), "category": "Added by hand",
                       "kind": "added", "basis": b.basis, "qty": round(b.qty, 2), "spec": "", "rate": rate, "rate_default": None, "measured": True, "note": "",
                       "rate_reason": why, "edits": [{"field": "added", "new": rate, "reason": why, "by": user["name"], "at": now_iso()}]})
    await log(q["family_id"], user["name"], f"Quotation {q['number']} v{q['version']}: line added ({b.item.strip()})")
    return await save(q)


@router.delete("/quotations/{qid}/lines/{lid}", summary="POL1: remove a line (Owner / Estimator, with a reason); a sent version saves as the next version")
async def remove_line(qid: str, lid: str, reason: str = "", user=Depends(quoters)):
    why = need_reason(user, reason)
    q = await editable(await get_q(qid), user)
    x = next((x for x in q["lines"] if x["id"] == lid), None)
    if not x:
        raise AppError(404, "Line not found")
    q["lines"].remove(x)
    await db.quotations.update_one({"id": q["id"]}, {"$push": {"removed": {**x, "removed_by": user["name"], "removed_at": now_iso(), "removed_reason": why}}})
    await log(q["family_id"], user["name"], f"Quotation {q['number']} v{q['version']}: line removed ({x['item']})")
    return await save(q)


def side(q):
    return {k: q.get(k) for k in ("id", "number", "version", "status", "subtotal", "discount", "taxable", "gst", "total")}


@router.get("/quotations/{qid}/compare/{other}", summary="POL1: line-by-line differences between two versions of one quotation (added, removed, quantity, rate, totals)")
async def compare(qid: str, other: str, user=Depends(quoters)):
    a, b = await get_q(qid), await get_q(other)
    if a["number"] != b["number"]:
        raise AppError(400, "Pick two versions of the same quotation")
    if a["version"] > b["version"]:
        a, b = b, a
    old, new = {x["id"]: x for x in a["lines"]}, {x["id"]: x for x in b["lines"]}
    rows = []
    for x in b["lines"]:
        o = old.get(x["id"])
        base = {"id": x["id"], "room": x["room"], "item": x["item"], "basis": x["basis"]}
        if not o:
            rows.append({**base, "change": "added", "qty_new": x["qty"], "rate_new": x["rate"], "amount_new": x["amount"], "diff": x["amount"]})
            continue
        ch = [k for k in ("qty", "rate") if o[k] != x[k]]
        if ch:
            rows.append({**base, "change": "changed", "fields": ch, "qty_old": o["qty"], "qty_new": x["qty"], "rate_old": o["rate"], "rate_new": x["rate"],
                         "amount_old": o["amount"], "amount_new": x["amount"], "diff": x["amount"] - o["amount"], "reason": x.get("rate_reason") if "rate" in ch else None})
    rows += [{"id": o["id"], "room": o["room"], "item": o["item"], "basis": o["basis"], "change": "removed", "qty_old": o["qty"], "rate_old": o["rate"],
              "amount_old": o["amount"], "diff": -o["amount"]} for o in a["lines"] if o["id"] not in new]
    tot = {k: {"old": a[k] or 0, "new": b[k] or 0, "diff": (b[k] or 0) - (a[k] or 0)} for k in ("subtotal", "discount", "taxable", "gst", "total")}
    count = lambda f: sum(1 for r in rows if f(r))  # noqa: E731
    return {"from": side(a), "to": side(b), "lines": rows, "totals": tot, "same": sum(1 for x in b["lines"] if x["id"] in old) - count(lambda r: r["change"] == "changed"),
            "summary": {"added": count(lambda r: r["change"] == "added"), "removed": count(lambda r: r["change"] == "removed"),
                        "qty_changed": count(lambda r: "qty" in r.get("fields", [])), "rate_changed": count(lambda r: "rate" in r.get("fields", []))}}


class DiscountIn(BaseModel):
    discount: float = Field(ge=0, le=1000000000, description="₹")


@router.patch("/quotations/{qid}", summary="COST1: set the discount (never more than the subtotal)")
async def edit_discount(qid: str, b: DiscountIn, user=Depends(quoters)):
    q = await get_q(qid)
    d = P(Decimal(str(b.discount)) * 100)
    if d > q["subtotal"]:
        raise AppError(400, "Discount cannot exceed the subtotal", fields=["discount"])
    q = await editable(q, user)
    q["discount"] = d
    return await save(q)


@router.post("/quotations/{qid}/send", summary="COST1: send — freezes this version (lines, rates and totals never change again)")
async def send(qid: str, user=Depends(quoters)):
    q = await get_q(qid)
    if q["status"] == "sent":
        return view(q)
    await db.quotations.update_one({"id": qid}, {"$set": {"status": "sent", "sent_at": now_iso(), "sent_by": user["name"]}})
    await log(q["family_id"], user["name"], f"Quotation {q['number']} v{q['version']} sent · total {selprice_inr(q['total'])}")
    return view(await get_q(qid))


def selprice_inr(p):
    from cus2 import inr
    return inr(p)


@router.get("/quotations/{qid}/pdf", summary="COST1: the quotation as a PDF (A4, page n of N, totals at the end)")
async def pdf(qid: str, user=Depends(quoters)):
    from fastapi.responses import Response
    from starlette.concurrency import run_in_threadpool

    import pdf_quote
    from cus2 import inr
    q = await get_q(qid)
    f = await db.projects.find_one({"id": q["family_id"]}, {"_id": 0, "name": 1})
    data = await run_in_threadpool(pdf_quote.build, q, inr, (f or {}).get("name", ""))
    return Response(data, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{q["number"]}-v{q["version"]}.pdf"'})


class UseIn(BaseModel):
    confirm: bool = False


@router.post("/quotations/{qid}/use-as-deal", summary="COST1: copy this version's subtotal, discount and GST % into the CUS2 deal (existing deal rules; receipts never change)")
async def use_as_deal(qid: str, b: UseIn, user=Depends(quoters)):
    import cus2
    if user["role"] not in ("Owner", "Consultant"):
        raise AppError(403, "Only the owner or a consultant can change the deal")
    q = await get_q(qid)
    fid = q["family_id"]
    paid = await db.payments.count_documents({"family_id": fid, "status": {"$ne": "Cancelled"}})
    if paid and not b.confirm:
        raise AppError(409, f"This family already has {paid} receipt{'s' if paid != 1 else ''}. The deal value will change; the receipts will not. Confirm to go ahead")
    old = await db.deals.find_one({"family_id": fid}, {"_id": 0}) or {}
    miles = [cus2.MileIn(name=m["name"], pct=m.get("pct"), amount=None if m.get("pct") is not None else (m.get("amount") or 0) / 100, due=m.get("due")) for m in old.get("milestones") or []]
    await cus2.put_deal(fid, cus2.DealIn(unit_id=q["unit_id"], scope=f"Quotation {q['number']} v{q['version']}", value=q["subtotal"] / 100,
                                         discount=(q["discount"] or 0) / 100, gst_pct=q["gst_pct"], milestones=miles), user)
    await db.quotations.update_one({"id": qid}, {"$set": {"used_as_deal_at": now_iso(), "used_as_deal_by": user["name"]}})
    await log(fid, user["name"], f"Quotation {q['number']} v{q['version']} used as the deal value · total {cus2.inr(q['total'])}")
    return {"quotation": view(await get_q(qid)), "deal": await cus2.view(fid)}
