"""CUS3 — Collections view + monthly GST summary (REQ-1065..1073). Read-only: figures are computed from existing deals,
payments and receipts with the same rules as the family Payments section (cus2.view); nothing is written."""
import csv
import io
import re
from datetime import timedelta

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response

from core import db
from cus2 import allocate, inr, money, settings, today_ist

router = APIRouter(prefix="/api/cus3", tags=["CUS3 collections & GST summary"])
MONTH = r"^\d{4}-(0[1-9]|1[0-2])$"


def wa_number(mobile):
    d = re.sub(r"\D", "", mobile or "")
    d = d[2:] if len(d) == 12 and d.startswith("91") else d[1:] if len(d) == 11 and d.startswith("0") else d
    return "91" + d if re.fullmatch(r"[6-9]\d{9}", d) else None


def fam_mobile(f):
    return wa_number(f.get("mobile") or (f.get("family") or {}).get("mobile"))


def row_for(d, live, today):
    """Same figures as the family Payments section: cus2.allocate() with India-time today."""
    paid = sum(p["amount"] for p in live)
    overdue, nxt = 0, None
    for m in allocate(d.get("milestones") or [], live, today):
        overdue += m["due_left"] if m["overdue"] else 0
        if m["due_left"] and nxt is None:
            nxt = {"name": m["name"], "due": m.get("due"), "amount": m["due_left"], "overdue": m["overdue"]}
    total = d.get("total", 0)
    return {"total": total, "paid": paid, "balance": total - paid, "overdue": overdue, "next": nxt}


@router.get("/collections", summary="Collections: every family with a deal — total, paid, balance, next due, overdue (Owner / Consultant)")
async def collections(user=Depends(money)):
    today = today_ist()
    t, week, month = today.isoformat(), (today + timedelta(days=7)).isoformat(), today.isoformat()[:7]
    deals = [d async for d in db.deals.find({}, {"_id": 0, "family_id": 1, "total": 1, "milestones": 1})]
    fams = {f["id"]: f async for f in db.projects.find({"kind": "family", "id": {"$in": [d["family_id"] for d in deals]}},
                                                       {"_id": 0, "id": 1, "name": 1, "ref": 1, "mobile": 1, "family.name": 1, "family.mobile": 1})}
    last = {x["_id"]: x["at"] async for x in db.wa_reminders.aggregate([{"$group": {"_id": "$family_id", "at": {"$max": "$at"}}}])}
    pays = {}
    month_in = 0
    async for p in db.payments.find({"status": "Received", "family_id": {"$in": list(fams)}}, {"_id": 0, "family_id": 1, "amount": 1, "milestone_id": 1, "date": 1}):
        pays.setdefault(p["family_id"], []).append(p)
        month_in += p["amount"] if (p.get("date") or "")[:7] == month else 0
    rows = []
    for d in deals:
        f = fams.get(d["family_id"])
        if not f:
            continue
        r = row_for(d, pays.get(d["family_id"], []), t)
        n = r["next"]
        r.update(family_id=f["id"], name=f.get("name") or (f.get("family") or {}).get("name"), ref=f.get("ref"), mobile_ok=bool(fam_mobile(f)), last_reminded=last.get(f["id"]),
                 fully_paid=r["total"] > 0 and r["balance"] <= 0, due_7=bool(n and not n["overdue"] and n["due"] and t <= n["due"] <= week),
                 label={"total": inr(r["total"]), "paid": inr(r["paid"]), "balance": inr(r["balance"]), "overdue": inr(r["overdue"]), "next": n and inr(n["amount"])})
        rows.append(r)
    tot = {"deals": sum(r["total"] for r in rows), "collected": sum(r["paid"] for r in rows), "balance": sum(max(0, r["balance"]) for r in rows),
           "overdue": sum(r["overdue"] for r in rows), "month": month_in}
    from brand import brand
    phone = (await settings()).get("studio_phone") or (await brand()).get("phone")
    return {"today": t, "month": month, "phone_missing": not phone, "totals": tot, "totals_label": {k: inr(v) for k, v in tot.items()}, "rows": rows,
            "counts": {"all": len(rows), "overdue": sum(1 for r in rows if r["overdue"]), "due_7": sum(1 for r in rows if r["due_7"]), "fully_paid": sum(1 for r in rows if r["fully_paid"])}}


def line(p, names):
    rule = None if p.get("gst") is None else (p.get("gst_rule") or "on top (old receipt)")
    taxable = p.get("taxable") if p.get("taxable") is not None else (p["amount"] if p.get("gst") is not None else None)  # old GST-on-top receipts: exactly as stored
    return {"id": p["id"], "receipt_no": p["receipt_no"], "date": p["date"], "family_id": p["family_id"], "family": names.get(p["family_id"], "Archived family"),
            "amount": p["amount"], "taxable": taxable, "gst_pct": p.get("gst_pct"), "gst": p.get("gst"), "mode": p["mode"], "reference": p.get("reference") or "",
            "status": p["status"], "rule": rule or "no GST", "cancel_reason": p.get("cancel_reason")}


async def month_lines(month):
    q = {"date": {"$regex": f"^{month}-"}}
    pays = [p async for p in db.payments.find(q, {"_id": 0, "pdf_path": 0}).sort([("date", 1), ("receipt_no", 1)])]
    names = {f["id"]: f.get("name") async for f in db.projects.find({"kind": "family", "id": {"$in": list({p["family_id"] for p in pays})}}, {"_id": 0, "id": 1, "name": 1})}
    return [line(p, names) for p in pays]


@router.get("/gst", summary="GST summary for a month: receipts, received, taxable, GST collected; cancelled listed separately (Owner / Consultant)")
async def gst(month: str = Query(None, pattern=MONTH), user=Depends(money)):
    month = month or today_ist().isoformat()[:7]
    lines = await month_lines(month)
    ok = [x for x in lines if x["status"] == "Received"]
    withg = [x for x in ok if x["gst"] is not None]
    s = {"receipts": len(ok), "received": sum(x["amount"] for x in ok), "with_gst": len(withg), "taxable": sum(x["taxable"] for x in withg),
         "gst": sum(x["gst"] for x in withg), "old_rule": sum(1 for x in withg if x["rule"].startswith("on top"))}
    t = today_ist()
    last12 = {f"{t.year - (t.month - 1 - i < 0)}-{(t.month - 1 - i) % 12 + 1:02d}" for i in range(12)}  # empty months stay pickable (CUS5)
    months = sorted({d[:7] for d in await db.payments.distinct("date") if d} | {month} | last12, reverse=True)
    return {"month": month, "months": months, "summary": s, "summary_label": {k: inr(s[k]) for k in ("received", "taxable", "gst")},
            "receipts": ok, "cancelled": [x for x in lines if x["status"] != "Received"]}


def rupees(p):
    return "" if p is None else f"{p / 100:.2f}"


async def csv_text(month):
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["Receipt no.", "Date", "Family", "Amount (INR)", "Taxable (INR)", "GST %", "GST (INR)", "Mode", "Reference", "Status", "GST rule"])
    for x in await month_lines(month):
        w.writerow([x["receipt_no"], x["date"], x["family"], rupees(x["amount"]), rupees(x["taxable"]), "" if x["gst_pct"] is None else f"{x['gst_pct']:g}",
                    rupees(x["gst"]), x["mode"], x["reference"], x["status"], x["rule"]])
    return "\ufeff" + buf.getvalue()


@router.get("/gst.csv", summary="Download the month's receipt lines as CSV (Owner / Consultant)")
async def gst_csv(month: str = Query(..., pattern=MONTH), user=Depends(money)):
    return Response(await csv_text(month), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="VV-GST-{month}.csv"', "Cache-Control": "no-store"})
