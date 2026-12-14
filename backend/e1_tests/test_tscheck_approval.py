from conftest import new_cat, upload, png_bytes


def test_theme_approval(owner, publisher, designer, suffix):
    c = new_cat(owner, f"tscheck-ap-{suffix}", placements=[{"theme": "modern"}, {"theme": "royal"}])
    a = upload(owner, png_bytes(seed=suffix))
    owner.patch(f"/studio/assets/{a['asset_id']}", json={"rights": "CC0", "audience": "Public"})
    d = owner.post("/studio/designs", json={"category_id": c["id"], "title": "tscheck ap", "views": [{"asset_id": a["asset_id"]}]}).json()
    k = d["key"]
    r = publisher.post(f"/library/items/{k}/approve", json={"theme": "modern"})
    assert r.status_code == 400 and "Add a form description first" in r.text
    rd = owner.get(f"/library/items/{k}/readiness").json()["themes"]
    assert any("Add a form description first" in x for t in rd for x in t["reasons"])
    owner.patch(f"/studio/designs/{k}", json={"form": "tscheck form"})
    assert designer.post(f"/library/items/{k}/approve", json={"theme": "modern"}).status_code == 403
    r = publisher.post(f"/library/items/{k}/approve", json={"theme": "modern"})
    assert r.status_code == 200 and r.json()["approved_themes"] == ["modern"]
    pv = lambda t: [x["id"] for x in owner.get("/client/preview", params={"theme": t, "segment": "Both"}).json()["categories"]]
    assert c["id"] in pv("modern") and c["id"] not in pv("royal")
    assert publisher.post(f"/library/items/{k}/approve", json={"theme": "royal"}).json()["approved_themes"] == ["modern", "royal"]
    assert owner.get("/library/items/sofas:1/readiness").status_code == 200
    owner.post(f"/studio/categories/{c['id']}/retire")
