from conftest import new_cat, upload, png_bytes


def test_rights_variants_replace_restore_hide(owner, consultant, suffix):
    c = new_cat(owner, f"tscheck-rr-{suffix}", placements=[{"theme": "modern"}, {"theme": "royal"}])
    a = upload(owner, png_bytes(seed=suffix + "1"))
    r = owner.patch(f"/studio/assets/{a['asset_id']}", json={"audience": "Public"})
    assert r.status_code == 400 and "Rights must be confirmed before release" in r.text
    owner.patch(f"/studio/assets/{a['asset_id']}", json={"rights": "Own photo", "audience": "Public"})
    d1 = owner.post("/studio/designs", json={"category_id": c["id"], "title": "tscheck rr1", "views": [{"asset_id": a["asset_id"], "role": "Hero"}]}).json()
    d2 = owner.post("/studio/designs", json={"category_id": c["id"], "title": "tscheck rr2", "views": [{"asset_id": a["asset_id"], "role": "Hero"}]}).json()
    wu = owner.get(f"/studio/assets/{a['asset_id']}").json()["where_used"]
    assert {d1["key"], d2["key"]} <= {w["key"] for w in wu}
    k = d1["key"]
    r = owner.patch(f"/studio/designs/{k}", json={"form": "tscheck form", "dimension_accuracy": "Approximate", "samples": [{"ref": "S1", "verified": False}]})
    assert r.json()["samples"][0]["verified"] is False
    for t in ("modern", "royal"):
        assert owner.post(f"/library/items/{k}/approve", json={"theme": t}).status_code == 200
    vid = d1["images"][0]["view_id"]
    nb = upload(owner, png_bytes(seed=suffix + "2"))
    assert owner.post(f"/studio/designs/{k}/replace", json={"view_id": vid, "asset_id": nb["asset_id"]}).json()["images"][0]["pending"] == nb["asset_id"]
    owner.post(f"/studio/designs/{k}/approve-replacement", json={"view_id": vid, "themes": ["modern"]})
    pv = lambda t: [x for x in owner.get("/client/preview", params={"theme": t, "segment": "Both"}).json()["categories"] if x["id"] == c["id"]]
    m = [d for d in pv("modern")[0]["designs"] if d["key"] == k][0]
    ry = [d for d in pv("royal")[0]["designs"] if d["key"] == k][0]
    assert m["images"][0]["asset_id"] == nb["asset_id"] and ry["images"][0]["asset_id"] == a["asset_id"]
    r = owner.post(f"/studio/designs/{k}/restore-version", json={"view_id": vid, "asset_id": nb["asset_id"]})
    assert r.status_code == 200 and r.json()["images"][0]["asset_id"] == nb["asset_id"]
    r = owner.post(f"/studio/designs/{k}/restore-version", json={"view_id": vid, "asset_id": a["asset_id"]})
    assert r.status_code == 200 and r.json()["images"][0]["asset_id"] == a["asset_id"]
    owner.patch(f"/studio/designs/{k}", json={"hidden_public": True})
    assert not [d for d in (pv("modern") or [{"designs": []}])[0]["designs"] if d["key"] == k]
    assert consultant.get(f"/library/items/{k}").status_code == 200
    owner.post(f"/studio/categories/{c['id']}/retire")
