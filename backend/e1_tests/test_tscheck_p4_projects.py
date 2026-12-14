def lines(v):
    return {l["key"]: l for r in v["resolution"]["rooms"] for l in r["lines"]}

def test_project_resolution(designer, suffix):
    pr = designer.post("/projects", json={"name": f"tscheck-p4proj-{suffix}", "unit": "B-502", "theme": "modern"}).json()
    pid = pr["id"]
    assert pr["layout_rev"] == 2 and pr["package_rev"]
    L = lines(pr)
    assert all(l["status"] == "Included · Modern" for l in L.values() if l.get("default_item_key"))
    beds = [k for k in L if k.endswith(":bed")]
    assert len(beds) == 5
    rev = designer.get("/packages", params={"layout": "L05", "theme": "modern"}).json()["packages"][0]
    rid = designer.get(f"/packages/{rev['id']}").json()["revision"]["id"]
    alt = designer.get(f"/package-revs/{rid}/rooms/BR02/slots/bed/eligible").json()["items"]
    other = next(i["key"] for i in alt if i["key"] != L["BR02:bed"]["default_item_key"])
    r = designer.post(f"/projects/{pid}/overrides", json={"line_key": "BR02:bed", "action": "replace", "item_key": other})
    assert r.status_code == 200
    ch = r.json()["changes"][-1]
    assert ch["before"] and ch["after"] and ch["actor"] and ch.get("at") or ch.get("at_label")
    v = designer.post(f"/projects/{pid}/overrides", json={"line_key": "BR05:bed", "action": "retain"}).json()
    est = designer.get(f"/projects/{pid}/estimator-lines").json()
    assert est["counts"]["Bed"]["supplied_pieces"] == 4
    v = designer.post(f"/projects/{pid}/overrides", json={"line_key": "LIV:sofa", "action": "retain"}).json()
    assert lines(v)["LIV:sofa"]["supplied_pieces"] == 0 and lines(v)["LIV:coffee"]["supplied_pieces"] > 0
    v = designer.post(f"/projects/{pid}/overrides", json={"line_key": "LIV:coffee", "action": "omit"}).json()
    assert lines(v)["LIV:coffee"]["status"] == "Omitted"
    v = designer.post(f"/projects/{pid}/scope", json={"room_id": "BAL", "in_scope": False}).json()
    assert all(l["supplied_pieces"] == 0 for k, l in lines(v).items() if k.startswith("BAL:"))
