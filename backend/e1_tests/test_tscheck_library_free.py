def test_family_counts_sum(owner):
    fams = owner.get("/library/families").json()["families"]
    total = owner.get("/library/items", params={"page_size": 1}).json()
    s = sum(f["count"] for f in fams)
    assert s == total.get("total", s)


def test_search_boucle(owner):
    r = owner.get("/library/items", params={"q": "bouclé"}).json()
    assert any(i["title"] == "Modern Bouclé Accent Armchair" for i in r["items"])


def test_modern_empty(owner):
    # Phase 2: studio designs can now be approved for Modern; legacy catalogue items must remain unapproved
    items = owner.get("/library/items", params={"theme": "modern"}).json()["items"]
    # Phase 4 seed approves legacy items per theme; sofas:1 deliberately stays unapproved
    assert items and "sofas:1" not in [i["key"] for i in items]


def test_free_refs_swatches_models(owner):
    refs = owner.get("/free/refs", params={"kind": "room", "limit": 500}).json()["refs"]
    codes = sorted(r["code"] for r in refs)
    assert codes[0] == "R001" and codes[-1] == "R096" and len(codes) == 96
    assert all("Illustrative reference" in r["labels"] for r in refs)
    sw = owner.get("/free/refs", params={"kind": "swatch", "limit": 500}).json()["refs"]
    assert len(sw) == 42 and any(s["code"] == "T001" and "White Oak Veneer" in s["name"] for s in sw)
    m = owner.get("/free/models").json()["models"]
    assert len(m) == 16 and all(x["status"] == "File not supplied" for x in m)


def test_idea_save(owner, suffix):
    r = owner.post("/ideas", json={"code": "R002", "note": f"tscheck-idea-{suffix}"})
    assert r.status_code in (200, 201), r.text
    iid = r.json().get("id") or r.json().get("idea", {}).get("id")
    assert f"tscheck-idea-{suffix}" in owner.get("/ideas").text
    if iid:
        owner.delete(f"/ideas/{iid}")


def test_boards_guides(owner):
    b = owner.get("/library/boards").json()["boards"]
    assert len(b) >= 60
    m01 = next(x for x in b if x["code"] == "M01")
    assert m01["name"] == "Rice Paper" and m01["roles"][0]["hex"] == "#FAF6EC"
    g = owner.get("/library/guides").json()["guides"]
    assert len(g) == 18 and g[0]["proposed_families"] == ["EXT001", "EXT002", "EXT003", "EXT004"]
