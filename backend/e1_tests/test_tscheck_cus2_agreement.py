import hashlib

from cus2_helpers import new_family, pdf_text


def test_agreement_lifecycle(owner):
    fid = new_family(owner, "agr")
    owner.put(f"/cus2/families/{fid}/deal", json={"value": 850000, "discount": 50000, "gst_pct": 18, "scope": "tscheck scope", "milestones": [{"name": "Booking", "pct": 100}]})
    a = owner.post(f"/cus2/families/{fid}/agreements")
    assert a.status_code == 200, a.text
    aid = a.json()["id"]
    assert a.json()["status"] == "Draft"
    assert owner.patch(f"/cus2/agreements/{aid}", json={"extra_terms": "tscheck extra"}).status_code == 200
    t = pdf_text(owner.get(f"/cus2/agreements/{aid}/pdf").content)
    for s in ["tscheck scope", "9,44,000", "8,50,000", "Booking"]:
        assert s in t, s
    assert owner.post(f"/cus2/agreements/{aid}/send").status_code == 200
    h = {hashlib.sha256(owner.get(f"/cus2/agreements/{aid}/pdf").content).hexdigest() for _ in range(2)}
    assert len(h) == 1
    assert owner.post(f"/cus2/families/{fid}/agreements").status_code == 409  # no deal change
    s = owner.post(f"/cus2/agreements/{aid}/signed", files={"file": ("signed.pdf", b"%PDF-1.4 tscheck", "application/pdf")})
    assert s.status_code == 200, s.text
    m = owner.get(f"/cus2/families/{fid}/money").json()
    ag = next(x for x in m["agreements"] if x["id"] == aid)
    assert ag["status"] == "Signed"
    assert owner.patch(f"/cus2/agreements/{aid}", json={"extra_terms": "x"}).status_code in (400, 409, 423)
    docs = owner.get(f"/cus/families/{fid}/docs")
    assert "Agreement" in docs.text, docs.text[:300]
    owner.put(f"/cus2/families/{fid}/deal", json={"value": 900000, "milestones": [{"name": "Booking", "pct": 100}]})
    v2 = owner.post(f"/cus2/families/{fid}/agreements")
    assert v2.status_code == 200 and v2.json()["v"] == 2
    assert owner.get(f"/cus2/agreements/{aid}/pdf").status_code == 200
    hist = owner.get(f"/cus2/families/{fid}/money").json()["deal"]["history"]
    vch = [c for e in hist for c in e["changes"] if c["field"] == "value"]
    assert vch[-1]["old"] == 85000000 and vch[-1]["new"] == 90000000
