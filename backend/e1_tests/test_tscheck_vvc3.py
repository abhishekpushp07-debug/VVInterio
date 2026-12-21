"""VVC3 API on a borrowed VV family (exact IDs, dropped after; 0 paid calls): the VV customer IS the family record (same id → the Families
profile's deal / payments / receipts / agreement work on it); a payment recorded there is the one both profiles read; amounts never reach the
meeting hub, the book or the TV; renamed VV messages; API names unchanged."""
import json
import os
import sys

import httpx
import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import BASE, client_for  # noqa: E402
from uitest_card1_fixture import db  # noqa: E402

VALUE, PAID = 873421, 123457


@pytest.fixture(scope="module")
def fx():
    o = client_for("owner@vvinterio.test")
    sys.path.insert(0, "/app/backend")
    import gal2_borrow
    b = gal2_borrow.borrow(o, "VVC3", model=True)
    cid = b["Olive"]["customer"]
    try:
        yield {"o": o, "cid": cid, "unit": b["Olive"]["unit"]}
    finally:
        pays = db.payments.distinct("id", {"family_id": cid})
        for c in ("deals", "payments", "agreements", "family_docs", "receipts"):
            db[c].delete_many({"family_id": cid})
        db.store_files.delete_many({"ref_id": {"$in": pays}})
        gal2_borrow.give_back(b)


def test_same_record_and_payment_on_both_profiles(fx):
    o, cid = fx["o"], fx["cid"]
    vv = o.get(f"/vv/customers/{cid}").json()
    fam = o.get(f"/families/{cid}")
    assert fam.status_code == 200 and vv["id"] == fam.json()["id"] == cid and fam.json().get("project_scope")
    r = o.put(f"/cus2/families/{cid}/deal", json={"value": VALUE, "scope": "uitest VVC3 scope"})
    assert r.status_code == 200, r.text[:300]
    r = o.post(f"/cus2/families/{cid}/payments", json={"date": "2026-12-21", "amount": PAID, "mode": "UPI", "reference": "uitest-vvc3", "received_by": "uitest"})
    assert r.status_code == 200, r.text[:300]
    money = o.get(f"/cus2/families/{cid}/money").json()
    assert any(p["amount"] == PAID * 100 for p in money["payments"]) and money["deal"]["value"] == VALUE * 100  # stored in paise
    rec = next(p for p in money["payments"] if p["amount"] == PAID * 100)
    pdf = o.get(f"/cus2/payments/{rec['id']}/receipt.pdf")
    assert pdf.status_code == 200 and pdf.content[:4] == b"%PDF"
    assert client_for("frontdesk@vvinterio.test").get(f"/cus2/families/{cid}/money").status_code == 403  # CUS2 gate as on the Families profile


def test_amounts_never_in_meeting_book_or_tv(fx):
    o, cid = fx["o"], fx["cid"]
    sid = o.post(f"/vv/customers/{cid}/present", json={"unit_id": fx["unit"]}).json()["id"]
    code = o.post(f"/present/{sid}/tv").json()["code"]
    tok = httpx.post(f"{BASE}/public/tv/claim", json={"code": code}, timeout=30).json()["token"]
    seen = {"hub": o.get(f"/card1/{sid}/hub").text, "book": o.get(f"/book2/{sid}/book", timeout=120).text, "tv": httpx.get(f"{BASE}/public/tv/state?token={tok}", timeout=60).text,
            "session": o.get(f"/present/{sid}").text}
    for k, t in seen.items():
        for amount in (VALUE, PAID):
            for s in (str(amount), str(amount * 100), f"{amount:,}", "8,73,421", "1,23,457"):
                assert s not in t, (k, s)


def test_renamed_messages_api_unchanged(fx):
    o = fx["o"]
    r = o.get("/vv/customers/uitest-nope")
    assert r.status_code == 404 and r.json()["error"]["message"] == "Family not found in Veena Vatika"
    paths = o.get("/openapi.json").json()["paths"]
    assert "/api/vv/customers/{fid}" in paths and "/api/vv/customers" in paths
