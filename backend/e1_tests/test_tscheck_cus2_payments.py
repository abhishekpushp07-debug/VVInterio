import concurrent.futures as cf
import hashlib

from cus2_helpers import PAY, new_family, pdf_text


def test_payment_receipt_and_reprints(owner):
    fid = new_family(owner, "pay")
    owner.put(f"/cus2/families/{fid}/deal", json={"value": 850000, "discount": 50000, "gst_pct": 18, "milestones": []})
    r = owner.post(f"/cus2/families/{fid}/payments", json=dict(PAY, amount=94400, gst_pct=18))
    assert r.status_code == 200, r.text
    pid, no = r.json()["id"], r.json()["receipt_no"]
    assert no.startswith("VV-R-2026-")
    pdfs = [owner.get(f"/cus2/payments/{pid}/receipt.pdf").content for _ in range(3)]
    assert len({hashlib.sha256(b).hexdigest() for b in pdfs}) == 1
    t = pdf_text(pdfs[0]).lower()
    assert "ninety-four thousand four hundred" in t and "utr123" in t and "upi" in t and "gst" in t
    m = owner.get(f"/cus2/families/{fid}/money").json()
    assert m["paid"] == 9440000 and m["balance"] == 94400000 - 9440000
    # no GST payment
    r2 = owner.post(f"/cus2/families/{fid}/payments", json=dict(PAY, amount=1000))
    t2 = pdf_text(owner.get(f"/cus2/payments/{r2.json()['id']}/receipt.pdf").content)
    assert "GST" not in t2.replace("GSTIN", "")
    # over balance asks first
    big = owner.post(f"/cus2/families/{fid}/payments", json=dict(PAY, amount=10_000_000))
    assert big.status_code in (400, 409, 422) and "advance" in big.text.lower(), big.text
    assert owner.get(f"/cus2/families/{fid}/money").json()["paid"] == 9440000 + 100000
    ok = owner.post(f"/cus2/families/{fid}/payments", json=dict(PAY, amount=10_000_000, extra=True))
    assert ok.status_code == 200


def test_cancel_numbering_overdue(owner):
    fid = new_family(owner, "cancel")
    ms = [{"name": "Booking", "pct": 10, "due": "2026-01-01"}, {"name": "Rest", "pct": 90}]
    owner.put(f"/cus2/families/{fid}/deal", json={"value": 100000000, "milestones": ms})
    with cf.ThreadPoolExecutor(20) as ex:
        res = list(ex.map(lambda i: owner.post(f"/cus2/families/{fid}/payments", json=dict(PAY, amount=100 + i)), range(20)))
    assert all(r.status_code == 200 for r in res), [r.text for r in res if r.status_code != 200][:2]
    nos = [r.json()["receipt_no"] for r in res]
    assert len(set(nos)) == 20
    pid = res[0].json()["id"]
    assert owner.post(f"/cus2/payments/{pid}/cancel", json={"reason": ""}).status_code in (400, 422)
    assert owner.post(f"/cus2/payments/{pid}/cancel", json={"reason": "tscheck wrong entry"}).status_code == 200
    m = owner.get(f"/cus2/families/{fid}/money").json()
    p = next(x for x in m["payments"] if x["id"] == pid)
    assert p["status"] == "Cancelled"
    assert m["paid"] == sum(range(100, 120)) * 100 - 10000
    nxt = owner.post(f"/cus2/families/{fid}/payments", json=dict(PAY, amount=5)).json()["receipt_no"]
    assert nxt not in nos
    assert m["deal"]["milestones"][0]["overdue"] is True and m["deal"]["milestones"][1]["overdue"] is False
