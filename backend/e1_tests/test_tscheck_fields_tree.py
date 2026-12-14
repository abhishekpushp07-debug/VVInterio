from conftest import new_cat, upload, png_bytes


def test_fields_validation_required_conditional(owner, suffix):
    c = new_cat(owner, f"tscheck-fld-{suffix}", supply="Fixed supply")
    c = owner.post(f"/studio/categories/{c['id']}/fields", json={"label": "Profile", "type": "choice", "options": ["Channel", "Flat"]}).json()
    prof = c["fields"][0]["id"]
    c = owner.post(f"/studio/categories/{c['id']}/fields", json={"label": "Width", "type": "number", "unit": "mm", "min": 1, "required_quote": True}).json()
    w = c["fields"][1]["id"]
    c = owner.post(f"/studio/categories/{c['id']}/fields", json={"label": "Channel depth", "type": "text", "condition_field": prof, "condition_value": "Channel", "internal": True}).json()
    cd = c["fields"][2]["id"]
    a = upload(owner, png_bytes(seed=suffix))
    d = owner.post("/studio/designs", json={"category_id": c["id"], "title": "tscheck fld", "views": [{"asset_id": a["asset_id"]}]}).json()
    assert "Width" in d["missing_required"]
    r = owner.patch(f"/studio/designs/{d['key']}", json={"field_values": {w: -50}})
    assert r.status_code == 400 and "Width must be at least 1 mm" in r.text
    r = owner.patch(f"/studio/designs/{d['key']}", json={"field_values": {w: 20, prof: "Flat", cd: "9"}})
    assert r.status_code == 200 and cd not in r.json()["field_values"]
    r = owner.patch(f"/studio/designs/{d['key']}", json={"field_values": {w: 20, prof: "Channel", cd: "9"}})
    assert r.json()["field_values"][cd] == "9" and r.json()["missing_required"] == []
    # Fixed supply: replace rejected
    r = owner.post(f"/studio/designs/{d['key']}/replace", json={"view_id": d["images"][0]["view_id"], "asset_id": a["asset_id"]})
    assert r.status_code == 400 and "Fixed-supply" in r.text
    owner.post(f"/studio/categories/{c['id']}/retire")


def test_order_clone_merge_retire_impact(owner, suffix):
    p = new_cat(owner, f"tscheck-par-{suffix}")
    a1 = new_cat(owner, f"tscheck-a1-{suffix}", parent_id=p["id"])
    a2 = new_cat(owner, f"tscheck-a2-{suffix}", parent_id=p["id"])
    assert owner.post("/studio/categories/order", json={"ids": [a2["id"], a1["id"]]}).status_code == 200
    assert owner.get(f"/studio/categories/{a2['id']}").json()["order"] == 0
    img = upload(owner, png_bytes(seed=suffix + "c"))
    owner.patch(f"/studio/assets/{img['asset_id']}", json={"rights": "Licensed", "audience": "Showroom"})
    owner.post("/studio/designs", json={"category_id": a1["id"], "title": "tscheck cl", "views": [{"asset_id": img["asset_id"]}]})
    cl = owner.post(f"/studio/categories/{a1['id']}/clone").json()
    assert cl["state"] == "Draft" and len(cl["designs"]) == 1
    da = owner.get(f"/studio/designs/{cl['designs'][0]['key']}").json()
    asset = owner.get(f"/studio/assets/{da['images'][0]['asset_id']}").json()
    assert asset["rights"] == "Licensed" and asset["audience"] == "Showroom"
    m = owner.post(f"/studio/categories/{cl['id']}/merge", json={"into": a2["id"]})
    assert m.status_code == 200
    res = owner.get(f"/studio/categories/{cl['id']}").json()
    assert res["id"] == a2["id"] and res["resolved_from"] == cl["id"]
    imp = owner.get(f"/studio/categories/{p['id']}/impact").json()
    assert set(imp["children"]) >= {a1["name"], a2["name"]}
    for x in (a1, a2, p):
        owner.post(f"/studio/categories/{x['id']}/retire")


def test_tree_versions_listed(owner):
    r = owner.get("/studio/tree/versions")
    assert r.status_code == 200 and "versions" in r.json()
    # restore not exercised destructively: it would retire categories created by other users after v1
