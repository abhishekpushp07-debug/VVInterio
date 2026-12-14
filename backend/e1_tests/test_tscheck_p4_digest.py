def test_digest_upgrade_mapping(designer, suffix):
    pr = designer.post("/projects", json={"name": f"tscheck-p4dig-{suffix}", "unit": "B-502", "theme": "royal"}).json()
    pid = pr["id"]
    d = designer.post(f"/projects/{pid}/digest", json={}).json()
    reads = [designer.get(f"/projects/{pid}/digests/{d['id']}").json() for _ in range(5)]
    assert all(x["content"] == reads[0]["content"] and x["sha256"] == d["sha256"] for x in reads)
    keys = {l["key"] for r in pr["resolution"]["rooms"] for l in r["lines"]}
    assert "BR02:bed" in keys and "BR02:bed" in str(reads[0]["content"])
    # upgrade to an older revision: must list conflicts, not apply
    down = designer.post(f"/projects/{pid}/upgrade", json={"rev": pr["package_rev"] - 1})
    assert down.status_code == 400
    from conftest import client_for
    pub = client_for("publisher@vvinterio.test")
    pk = designer.get("/packages", params={"layout": "L05", "theme": "royal"}).json()["packages"][0]
    full = designer.get(f"/packages/{pk['id']}").json()
    dr = next((x for x in full["revisions"] if x["status"] == "draft"), None)
    if dr is None:
        dr = designer.post(f"/packages/{pk['id']}/revisions", json={}).json()["revision"]
    drv = designer.get(f"/packages/{pk['id']}", params={"rev": dr["rev"]}).json()["revision"]
    liv = next(r for r in drv["rooms"] if r["room_id"] == "LIV")
    coffee = next(s for s in liv["slots"] if s["id"] == "coffee")
    alts = designer.get(f"/package-revs/{drv['id']}/rooms/LIV/slots/coffee/eligible").json()["items"]
    new = next(i["key"] for i in alts if i["key"] != coffee["included"]["item_key"])
    designer.post(f"/package-revs/{drv['id']}/rooms/LIV/slots", json={**{k: coffee[k] for k in ("id","name","families","required","count","unit","constraints","kind")}, "included": {"item_key": new}})
    act = pub.post(f"/package-revs/{drv['id']}/activate", json={})
    assert act.status_code == 200, act.text
    n = act.json()["revision"]["rev"]
    up = designer.post(f"/projects/{pid}/upgrade", json={"rev": n}).json()
    assert up["applied"] is False and any(c["key"] == "LIV:coffee" for c in up["conflicts"])
    assert designer.get(f"/projects/{pid}").json()["package_rev"] == pr["package_rev"]
    # mapping change (preview only then confirm+restore on B-502)
    pre = designer.post("/units/B-502/assign", json={"layout_key": "L05", "rev": 1}).json()
    assert not pre["applied"]
    try:
        designer.post("/units/B-502/assign", json={"layout_key": "L05", "rev": 1, "confirm": True})
        assert designer.get(f"/projects/{pid}").json()["flags"]
    finally:
        r = designer.post("/units/B-502/assign", json={"layout_key": "L05", "rev": 2, "confirm": True})
        assert r.status_code == 200
