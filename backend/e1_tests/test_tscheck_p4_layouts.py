def test_layouts(designer, suffix):
    g = designer.get("/layouts").json()["groups"]
    assert any(len(x["layouts"]) > 1 for x in g)
    lay = designer.get("/layouts/L05").json()
    assert lay["provisional_banner"] and lay["revision"]["plan"]["source"] and lay["revision"]["plan"]["orientation"]
    w = next(x for x in lay["revision"]["walls"] if x["id"] == "W01")
    assert len(w["rooms"]) == 2
    v = designer.post("/layouts/L05/variants", json={"project_name": f"tscheck-p4lay-{suffix}"}).json()
    vk = v["key"]
    r = designer.patch(f"/layouts/{vk}/revisions/1/rooms/BR02", json={"display_name": "tscheck Study"}).json()
    assert r["id"] == "BR02" and r["display_name"] == "tscheck Study"
    m = designer.post(f"/layouts/{vk}/revisions/1/measurements", json={"target": "LIV", "value": 4100, "unit": "mm", "status": "Measured"}).json()
    assert m["status"] == "Estimated"
    c = designer.post(f"/layouts/{vk}/revisions/1/measurements/{m['id']}/confirm", json={}).json()
    assert c["status"] == "Measured"
    after = designer.get("/layouts/L05").json()
    assert after["revision"]["rooms"] == lay["revision"]["rooms"]
    assert designer.get("/layout-grid").json()["cell_count"] == 75
