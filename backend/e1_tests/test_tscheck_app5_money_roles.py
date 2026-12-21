"""APP5 JRN-1927: owner records a payment with GST and gets a receipt; Front desk sees no money."""
import random
import datetime
from conftest import client_for


def _family(o):
    sfx = random.randint(100000, 999999)
    r = o.post("/families", json={"name": f"tscheck-app5-money-{sfx}", "mobile": f"9{random.randint(100000000, 999999999)}"})
    assert r.status_code in (200, 201), r.text[:300]
    j = r.json()
    return j.get("id") or j.get("family", {}).get("id")


def test_owner_payment_gst_receipt_then_cancel():
    o = client_for("owner@vvinterio.test")
    fid = _family(o)
    assert fid
    d = o.put(f"/cus2/families/{fid}/deal", json={"value": 500000, "scope": "tscheck app5 scope"})
    assert d.status_code == 200, d.text[:300]
    p = o.post(f"/cus2/families/{fid}/payments", json={
        "date": datetime.date.today().isoformat(), "amount": 11800, "mode": "UPI",
        "reference": "tscheck-app5", "received_by": "Meera Kapoor", "gst_pct": 18})
    assert p.status_code in (200, 201), p.text[:300]
    pj = p.json()
    pay = pj.get("payment", pj)
    print("payment keys", list(pj)[:12], str(pj)[:400])
    pid = pay["id"]
    assert "gst" in str(pj).lower() and ("18" in str(pj))
    rc = o.get(f"/cus2/payments/{pid}/receipt.pdf")
    assert rc.status_code == 200 and rc.content[:4] == b"%PDF", rc.status_code
    c = o.post(f"/cus2/payments/{pid}/cancel", json={"reason": "tscheck cleanup"})
    assert c.status_code == 200, c.text[:300]


def test_frontdesk_no_money():
    o = client_for("owner@vvinterio.test")
    fid = _family(o)
    fd = client_for("frontdesk@vvinterio.test")
    for path in (f"/cus2/families/{fid}/money", f"/cus2/families/{fid}/deal", f"/cus2/families/{fid}/agreements"):
        r = fd.get(path) if not path.endswith("/deal") else fd.put(path, json={"value": 1, "scope": "x"})
        print(path, r.status_code)
        assert r.status_code in (401, 403, 404, 405), (path, r.status_code, r.text[:200])
    r = fd.post(f"/cus2/families/{fid}/payments", json={"date": "2026-01-01", "amount": 1, "mode": "UPI", "received_by": "x"})
    assert r.status_code in (401, 403), r.status_code
