def pkg(c, theme):
    p = c.get("/packages", params={"layout": "L05", "theme": theme}).json()["packages"][0]
    return c.get(f"/packages/{p['id']}").json()

def test_packages(designer):
    r = designer.post("/packages", json={"layout_key": "L05", "theme": "modern"})
    assert r.status_code == 409 and r.json()["error"]["message"] == "A package already exists for this layout and theme"
    p = pkg(designer, "modern")
    rooms = {x["room_id"]: x for x in p["revision"]["rooms"]}
    side = next(s for s in rooms["BR01"]["slots"] if s["id"] == "side-tables")
    assert side["count_label"] == "1 pair (2 pieces)"
    assert any(h["kind"] == "Decorative" for x in rooms.values() for h in x["hotspots"])
    wr = next(s for s in rooms["BR01"]["slots"] if "wardrobe" in s["id"])
    el = designer.get(f"/package-revs/{p['revision']['id']}/rooms/BR01/slots/{wr['id']}/eligible").json()
    assert all(i["spec"]["width_mm"] <= 1800 for i in el["items"])
    assert all(t["summary"] == "Ready" for t in designer.get("/layouts/L05/readiness").json()["themes"])
    pv = designer.get(f"/package-revs/{p['revision']['id']}/preview").json()
    assert len(pv["rooms"]) == 15
    active = next(x for x in p["revisions"] if x["status"] == "active")
    assert designer.post(f"/package-revs/{active['id']}/rooms/LIV/slots", json={"name": "x", "families": ["coffee"]}).status_code == 409
    roy = pkg(designer, "royal")
    draft = next((x for x in roy["revisions"] if x["status"] == "draft"), None) or designer.post(f"/packages/{roy['id']}/revisions", json={}).json()["revision"]
    assert designer.post(f"/package-revs/{draft['id']}/activate", json={}).status_code == 403
    cmp = designer.get(f"/packages/{roy['id']}/compare", params={"a": 1, "b": roy["active_rev"]})
    assert cmp.status_code == 200 and "changes" in cmp.json()
