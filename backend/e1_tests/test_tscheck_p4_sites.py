def test_sites_units(designer):
    s = designer.get("/sites", params={"q": "AH"}).json()["sites"]
    assert [x["name"] for x in s] == ["Aranya Heights"]
    v = designer.get(f"/sites/{s[0]['id']}").json()
    assert v["coverage"] == {"total": 528, "mapped": 462, "unmapped": 66}
    labels = [f["label"] for f in v["towers"][0]["floors"]]
    assert labels == ["G", "UG"] + [str(i) for i in range(1, 12)] + ["Ref"] + [str(i) for i in range(12, 23)]
    r = designer.get("/units/search", params={"number": "502"}).json()
    assert r["needs_tower"]
    u = designer.get("/units/search", params={"number": "502", "tower": "B"}).json()["units"][0]
    assert u["number"] == "0502" and u["layout_key"] == "L05" and u["layout_rev"] == 2
    for n in ("Sharma", "Northline"):
        sid = designer.get("/sites", params={"q": n}).json()["sites"][0]["id"]
        sv = designer.get(f"/sites/{sid}").json()
        assert sv["standalone_units"][0]["number"] is None
