from conftest import new_cat, upload, png_bytes


def test_category_create_similar_draft_placements(owner, suffix):
    base = f"tscheck-cat-{suffix}"
    c = new_cat(owner, base, segment="Office", placements=[
        {"theme": "modern", "label": f"{base}-M", "rooms_include": ["Office"]},
        {"theme": "royal", "label": f"{base}-R"}])
    assert c["state"] == "Draft" and c["design_count"] == 0
    sim = owner.get("/studio/categories/similar", params={"name": base}).json()["similar"]
    assert any(x["id"] == c["id"] for x in sim)
    r = owner.post("/studio/categories", json={"name": base})
    assert r.status_code == 409 and "similar" in r.text.lower()
    child = new_cat(owner, f"tscheck-child-{suffix}", parent_id=c["id"])
    assert child["parents"][0]["id"] == c["id"]
    # draft hidden from client preview
    p = owner.get("/client/preview", params={"theme": "modern", "segment": "Both"}).json()
    assert c["id"] not in [x["id"] for x in p["categories"]]
    # add an approved design -> active; per theme labels; office-only hidden in Home
    a = upload(owner, png_bytes(seed=suffix + "a"))
    owner.patch(f"/studio/assets/{a['asset_id']}", json={"rights": "Own photo", "audience": "Public"})
    d = owner.post("/studio/designs", json={"category_id": c["id"], "title": f"{base}-d", "views": [{"asset_id": a["asset_id"], "role": "Hero"}]}).json()
    owner.patch(f"/studio/designs/{d['key']}", json={"form": "tscheck form"})
    assert owner.post(f"/library/items/{d['key']}/approve", json={"theme": "modern"}).status_code == 200
    office = owner.get("/client/preview", params={"theme": "modern", "segment": "Office"}).json()
    row = [x for x in office["categories"] if x["id"] == c["id"]]
    assert row and row[0]["label"] == f"{base}-M"
    home = owner.get("/client/preview", params={"theme": "modern", "segment": "Home"}).json()
    assert c["id"] not in [x["id"] for x in home["categories"]]
    # room matrix: Office included, Living excluded
    assert c["id"] not in [x["id"] for x in owner.get("/client/preview", params={"theme": "modern", "segment": "Office", "room": "Living"}).json()["categories"]]
    for cid in (child["id"], c["id"]):
        owner.post(f"/studio/categories/{cid}/retire")


def test_consultant_cannot_create_category(consultant, suffix):
    r = consultant.post("/studio/categories", json={"name": f"tscheck-x-{suffix}", "confirm_new": True})
    assert r.status_code == 403
