import csv
import io
import uuid

import httpx

from conftest import client_for, BASE
from cus2_helpers import mobile

NS = "tscheck-cus3t"
PAY = {"date": "2026-12-15", "mode": "UPI", "reference": "UTR-CUS3", "received_by": "tscheck"}


def fam(owner, tag):
    r = owner.post("/families", json={"name": f"{NS}-{tag}-{uuid.uuid4().hex[:6]}", "mobile": mobile(), "consent": True})
    assert r.status_code == 200, r.text
    j = r.json()
    return j.get("id") or j["family"]["id"]


def deal(owner, fid, value=200000, ms=None):
    ms = ms or [{"name": "Booking", "pct": 50, "due": "2026-12-01"}, {"name": "Final", "pct": 50, "due": "2026-12-20"}]
    r = owner.put(f"/cus2/families/{fid}/deal", json={"value": value, "gst_pct": 18, "milestones": ms})
    assert r.status_code == 200, r.text


def row(owner, fid):
    rows = [x for x in owner.get("/cus3/collections").json()["rows"] if x["family_id"] == fid]
    assert len(rows) == 1
    return rows[0]


def test_collections_row_matches_payments(owner):
    fid = fam(owner, "col")
    deal(owner, fid)
    p = owner.post(f"/cus2/families/{fid}/payments", json=dict(PAY, amount=94400, gst_pct=18))
    assert p.status_code == 200, p.text
    j = owner.get("/cus3/collections").json()
    assert set(j["totals"]) >= {"deals", "collected", "balance", "overdue", "month"}
    r = row(owner, fid)
    m = owner.get(f"/cus2/families/{fid}/money").json()
    assert r["total"] == m["total"] and r["paid"] == m["paid"] and r["balance"] == m["balance"]
    assert r["paid"] == 9440000 and r["next"]["due"] == "2026-12-01" and r["overdue"] > 0
    assert r["fully_paid"] is False
    # fully paid family
    fid2 = fam(owner, "full")
    deal(owner, fid2, value=10000, ms=[{"name": "All", "pct": 100, "due": "2026-12-30"}])
    owner.post(f"/cus2/families/{fid2}/payments", json=dict(PAY, amount=11800))
    assert row(owner, fid2)["fully_paid"] is True


def test_gst_summary_and_csv(owner):
    month = "2026-12"
    # Parallel-safe ("serial" w.r.t. other workers): deltas exclude receipts other tests create meanwhile
    b0 = owner.get(f"/cus3/gst?month={month}").json()
    before, seen = b0["summary"], {x["id"] for x in b0["receipts"]}
    fid = fam(owner, "gst")
    deal(owner, fid)
    p = owner.post(f"/cus2/families/{fid}/payments", json=dict(PAY, amount=94400, gst_pct=18)).json()
    c = owner.post(f"/cus2/families/{fid}/payments", json=dict(PAY, amount=500)).json()
    assert owner.post(f"/cus2/payments/{c['id']}/cancel", json={"reason": "tscheck wrong"}).status_code == 200
    g = owner.get(f"/cus3/gst?month={month}").json()
    s = g["summary"]
    others = [x for x in g["receipts"] if x["id"] not in seen and x["family_id"] != fid]
    o = lambda k: sum(x[k] or 0 for x in others if k in ("amount",) or x["gst"] is not None)  # noqa: E731
    assert s["receipts"] - before["receipts"] - len(others) == 1
    assert s["received"] - before["received"] - o("amount") == 9440000
    assert s["taxable"] - before["taxable"] - o("taxable") == 8000000
    assert s["gst"] - before["gst"] - o("gst") == 1440000
    mine = {x["receipt_no"]: x for x in g["receipts"] if x["family_id"] == fid}
    assert mine[p["receipt_no"]]["taxable"] == 8000000
    cancelled_listed = any(x.get("receipt_no") == c["receipt_no"] for k, v in g.items() if isinstance(v, list) and k != "receipts" for x in v if isinstance(x, dict)) \
        or (c["receipt_no"] in mine and mine[c["receipt_no"]]["status"] == "Cancelled")
    assert cancelled_listed, list(g.keys())
    r = owner.get(f"/cus3/gst.csv?month={month}")
    assert r.status_code == 200 and f"VV-GST-{month}.csv" in r.headers["content-disposition"]
    lines = list(csv.reader(io.StringIO(r.text.lstrip("\ufeff"))))
    hdr = lines[0]
    for col in ["Receipt no.", "Date", "Family", "Amount (INR)", "Taxable (INR)", "GST %", "GST (INR)", "Mode", "Reference", "Status"]:
        assert col in hdr
    listed = {x["receipt_no"] for x in g["receipts"]}  # same receipt set as the summary above
    recv = [l for l in lines[1:] if len(l) == len(hdr) and l[hdr.index("Status")] != "Cancelled" and l[0] in listed]
    tot = round(sum(float(l[hdr.index("Amount (INR)")]) for l in recv) * 100)
    gst = round(sum(float(l[hdr.index("GST (INR)")] or 0) for l in recv) * 100)
    assert tot == s["received"] and gst == s["gst"]
    assert any(l[0] == p["receipt_no"] and l[hdr.index("Taxable (INR)")] == "80000.00" for l in lines)


def test_privacy_roles():
    for email in ["designer@vvinterio.test", "frontdesk@vvinterio.test", "estimator@vvinterio.test"]:
        c = client_for(email)
        for path in ["/cus3/collections", "/cus3/gst", "/cus3/gst.csv?month=2026-12"]:
            assert c.get(path).status_code == 403, (email, path)
    for path in ["/cus3/collections", "/cus3/gst", "/cus3/gst.csv?month=2026-12"]:
        assert httpx.get(f"{BASE}{path}").status_code == 401
