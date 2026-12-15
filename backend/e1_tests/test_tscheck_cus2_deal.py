from cus2_helpers import new_family


def test_settings_roundtrip_and_gstin(owner, consultant):
    s = owner.get("/cus2/settings").json()
    body = {k: s[k] for k in ["legal_name", "address", "gstin", "receipt_prefix", "milestones", "terms"]}
    r = owner.put("/cus2/settings", json=body)  # same values back: no change to real settings
    assert r.status_code == 200, r.text
    assert [m["pct"] for m in s["milestones"]] == [10, 40, 40, 10]
    bad = dict(body, gstin="ABC")
    assert owner.put("/cus2/settings", json=bad).status_code == 400
    assert consultant.put("/cus2/settings", json=body).status_code == 403


def test_deal_gst_variants(owner):
    fid = new_family(owner, "deal")
    r = owner.put(f"/cus2/families/{fid}/deal", json={"value": 850000, "discount": 50000, "gst_pct": 18, "milestones": []})
    assert r.status_code == 200, r.text
    d = r.json()["deal"]
    assert d["gst"] == 14400000 and d["total"] == 94400000
    d = owner.put(f"/cus2/families/{fid}/deal", json={"value": 850000, "discount": 50000, "gst": 40000, "milestones": []}).json()["deal"]
    assert round(d["gst_pct"], 2) == 5.00 and d["total"] == 84000000
    d = owner.put(f"/cus2/families/{fid}/deal", json={"value": 850000, "discount": 50000, "milestones": []}).json()["deal"]
    assert not d.get("gst") and d["total"] == 80000000
    for bad in [{"value": 100, "discount": 200}, {"value": 1000, "gst_pct": 30}, {"value": -5}]:
        r = owner.put(f"/cus2/families/{fid}/deal", json=dict(bad, milestones=[]))
        assert r.status_code in (400, 422) and "Check this amount" in r.text, (bad, r.text)
    # plan at 90% still saves
    ms = [{"name": "Booking", "pct": 10}, {"name": "Design", "pct": 40}, {"name": "Material", "pct": 40}]
    r = owner.put(f"/cus2/families/{fid}/deal", json={"value": 800000, "milestones": ms})
    assert r.status_code == 200
    assert r.json()["deal"]["plan_sum"] == 72000000
    hist = owner.get(f"/cus2/families/{fid}/money").json()["deal"]["history"]
    assert len(hist) >= 4 and hist[-1]["by"] and hist[-1]["changes"][0].get("field")
