from conftest import new_cat, upload, png_bytes


def test_untitled_draft_duplicate_bad_file_details(owner, suffix):
    c = new_cat(owner, f"tscheck-up-{suffix}")
    data = png_bytes(30, 60, seed=suffix)
    a = upload(owner, data, f"tscheck-{suffix}.png")
    assert a["height"] > a["width"] and not a["duplicate"]
    b = upload(owner, data, f"tscheck-{suffix}-again.png")
    assert b["duplicate"] and b["duplicate_message"] == "Same file already in library"
    bad = owner.post("/studio/uploads", files={"file": ("tscheck-bad.png", b"notanimage", "image/png")})
    assert bad.status_code == 400 and "not a readable" in bad.text
    d = owner.post("/studio/designs", json={"category_id": c["id"], "title": "", "views": [{"asset_id": a["asset_id"], "role": "Hero"}]}).json()
    assert d["status"] == "draft"
    lib = owner.get("/library/items", params={"q": d["id"]}).json()
    assert d["key"] not in str(lib)
    det = owner.get(f"/studio/assets/{a['asset_id']}").json()
    assert det["meta"]["filename"] == f"tscheck-{suffix}.png" and det["meta"]["uploader"] and det["sha256"] and det["uploaded_label"]
    owner.post(f"/studio/categories/{c['id']}/retire")
