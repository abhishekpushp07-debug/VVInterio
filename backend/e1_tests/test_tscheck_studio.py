def test_studio_roundtrip_and_validation(owner):
    cur = owner.get("/studio").json()
    payload = {k: cur[k] for k in ("name", "branches", "business_hours", "issuer")}
    # save unchanged values back (no change to seeded data) and confirm persistence
    r = owner.put("/studio", json=payload)
    assert r.status_code == 200, r.text
    again = owner.get("/studio").json()
    assert again["name"] == cur["name"] and again["branches"] == cur["branches"]
    bad = dict(payload, name="")
    r = owner.put("/studio", json=bad)
    assert r.status_code in (400, 422)
    assert "Studio name is required" in r.text
    assert owner.get("/studio").json()["name"] == cur["name"]
