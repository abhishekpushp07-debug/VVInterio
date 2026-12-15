import concurrent.futures as cf
import hashlib

from cus2_helpers import PAY, new_family, pdf_text


def test_gst_inclusive(owner):
    fid = new_family(owner, "r-gst")
    d = owner.put(f"/cus2/families/{fid}/deal", json={"value": 800000, "gst_pct": 18, "milestones": []}).json()
    assert d["deal"]["total"] == 94400000  # deal GST still on top
    p = owner.post(f"/cus2/families/{fid}/payments", json=dict(PAY, amount=94400, gst_pct=18)).json()["payments"][-1]
    assert p["taxable"] == 8000000 and p["gst"] == 1440000 and p["amount"] == 9440000
    t = pdf_text(owner.get(f"/cus2/payments/{p['id']}/receipt.pdf").content)
    assert "Taxable value" in t and "GST @ 18% (included)" in t, t
    r = owner.post(f"/cus2/families/{fid}/payments", json=dict(PAY, amount=11800, gst=1800))
    assert r.status_code == 200, r.text
    q = next(x for x in r.json()["payments"] if x["id"] == r.json()["id"])
    assert q["gst"] == 180000 and q["taxable"] == 1000000 and q["amount"] == 1180000, q


def test_concurrent_over_balance_and_cancel(owner):
    fid = new_family(owner, "r-conc")
    owner.put(f"/cus2/families/{fid}/deal", json={"value": 100000, "milestones": []})
    with cf.ThreadPoolExecutor(5) as ex:
        res = list(ex.map(lambda i: owner.post(f"/cus2/families/{fid}/payments", json=dict(PAY, amount=60000)), range(5)))
    codes = sorted(r.status_code for r in res)
    assert codes == [200, 409, 409, 409, 409], codes
    m = owner.get(f"/cus2/families/{fid}/money").json()
    assert m["paid"] == 6000000 and m["balance"] == 4000000
    pid = next(r.json()["id"] for r in res if r.status_code == 200)
    assert owner.post(f"/cus2/payments/{pid}/cancel", json={"reason": "tscheck cus2r"}).status_code == 200
    m = owner.get(f"/cus2/families/{fid}/money").json()
    assert m["paid"] == 0 and m["balance"] == 10000000
    assert owner.post(f"/cus2/families/{fid}/payments", json=dict(PAY, amount=60000)).status_code == 200


def test_receipt_reprint_identical(owner):
    fid = new_family(owner, "r-frozen")
    owner.put(f"/cus2/families/{fid}/deal", json={"value": 100000, "milestones": []})
    pid = owner.post(f"/cus2/families/{fid}/payments", json=dict(PAY, amount=500)).json()["id"]
    hs = {hashlib.sha256(owner.get(f"/cus2/payments/{pid}/receipt.pdf").content).hexdigest() for _ in range(3)}
    assert len(hs) == 1
