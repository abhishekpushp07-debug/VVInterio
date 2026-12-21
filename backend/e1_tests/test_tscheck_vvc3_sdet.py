"""SDET VVC3: payment+receipt (GST), agreement draft/send/signed, front-desk 403 — on a borrowed VV family; cleaned after."""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import client_for  # noqa: E402
from uitest_card1_fixture import db  # noqa: E402

PDF = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n"


@pytest.fixture(scope="module")
def fx():
    o = client_for("owner@vvinterio.test")
    sys.path.insert(0, "/app/backend")
    import gal2_borrow
    b = gal2_borrow.borrow(o, "tscheck-vvc3-sdet", model=True)
    cid = b["Olive"]["customer"]
    try:
        yield {"o": o, "cid": cid}
    finally:
        pays = db.payments.distinct("id", {"family_id": cid})
        for c in ("deals", "payments", "agreements", "family_docs", "receipts"):
            db[c].delete_many({"family_id": cid})
        db.store_files.delete_many({"ref_id": {"$in": pays}})
        gal2_borrow.give_back(b)


def test_payment_receipt_and_agreement(fx):
    o, cid = fx["o"], fx["cid"]
    r = o.put(f"/cus2/families/{cid}/deal", json={"value": 654321, "gst_pct": 18, "scope": "tscheck-vvc3 scope"})
    assert r.status_code == 200, r.text
    r = o.post(f"/cus2/families/{cid}/payments", json={"date": "2026-12-20", "amount": 54321, "mode": "UPI", "received_by": "tscheck"})
    assert r.status_code == 200, r.text
    pid = r.json()["id"]
    m = o.get(f"/cus2/families/{cid}/money").json()
    p = [x for x in m["payments"] if x["id"] == pid][0]
    assert p["receipt_no"].startswith("VV-R-"), p
    rp = o.get(f"/cus2/payments/{pid}/receipt.pdf")
    assert rp.status_code == 200 and rp.content[:4] == b"%PDF"
    a = o.post(f"/cus2/families/{cid}/agreements")
    assert a.status_code == 200, a.text
    aid = a.json()["id"]
    assert o.get(f"/cus2/agreements/{aid}/pdf").content[:4] == b"%PDF"
    assert o.post(f"/cus2/agreements/{aid}/send").status_code == 200
    s = o.post(f"/cus2/agreements/{aid}/signed", files={"file": ("tscheck-signed.pdf", PDF, "application/pdf")})
    assert s.status_code == 200, s.text
    m = o.get(f"/cus2/families/{cid}/money").json()
    ag = [x for x in m.get("agreements", []) if x["id"] == aid][0]
    assert ag["status"] == "Signed"


def test_frontdesk_money_403(fx):
    f = client_for("frontdesk@vvinterio.test")
    cid = fx["cid"]
    assert f.get(f"/cus2/families/{cid}/money").status_code == 403
    assert f.post(f"/cus2/families/{cid}/payments", json={"date": "2026-12-20", "amount": 1, "mode": "UPI", "received_by": "x"}).status_code == 403
    assert f.post(f"/cus2/families/{cid}/agreements").status_code == 403
    assert f.put(f"/cus2/families/{cid}/deal", json={"value": 1}).status_code == 403
