"""PRES3 — options per slot w/ fit, on/off, + Add, custom items, Review depth, PDF carry, gaps, Delete family.
All mutations on a tscheck family created on P-101 (P-101 demo family read only)."""
import random
import httpx
import pytest
from conftest import BASE

DEMO = "64591245f038"
P101 = "fa5413d7c1a2"


@pytest.fixture(scope="module")
def fam(owner):
    r = owner.post("/families", json={"name": f"tscheck-pres3-{random.randint(100000, 999999)}",
                                      "mobile": f"9{random.randint(100000000, 999999999)}", "unit_id": P101})
    assert r.status_code == 200, r.text
    fid = r.json()["id"]
    r = op(owner, fid, op="choose", style_id="minimal-1")
    assert r.status_code == 200, r.text
    yield fid
    owner.post(f"/families/{fid}/delete")


def cz(owner, fid):
    return owner.get(f"/families/{fid}/customise").json()


def op(owner, fid, **b):
    return owner.patch(f"/families/{fid}/selection", json={"version": cz(owner, fid)["version"], **b})


def test_options_depth_and_fit(owner):
    for slot in [("LIV01", "sofa"), ("LIV01", "tv"), ("MBR01", "wardrobe")]:
        d = owner.get(f"/families/{DEMO}/customise/options", params={"room_id": slot[0], "slot_id": slot[1]}).json()
        assert len(d["matches"]) + len(d["more"]) >= 24, (slot, d["count"])
    b = owner.get(f"/families/{DEMO}/customise/options", params={"room_id": "BED01", "slot_id": "bed"}).json()
    assert b["hidden"] > 0
    offered = [o["title"].lower() for o in b["matches"] + b["more"]]
    import re
    bad = [t for t in offered if re.search(r"\b(king|queen)\b", t)]
    assert not bad, bad[:3]


def test_toggle_off_excluded_from_review(owner, fam):
    p0 = owner.get(f"/families/{fam}/price").json()["total"]
    assert op(owner, fam, op="item_off", target_id="LIV01:sofa", value="off").status_code == 200
    ln = next(l for r in cz(owner, fam)["rooms"] for l in r["lines"] if l["key"] == "LIV01:sofa")
    assert ln["off"] is True
    p1 = owner.get(f"/families/{fam}/price").json()["total"]
    assert p1 != p0
    assert op(owner, fam, op="item_off", target_id="LIV01:sofa", value="on").status_code == 200
    assert owner.get(f"/families/{fam}/price").json()["total"] == p0


def test_lib_add_and_custom(owner, fam):
    c = owner.get(f"/families/{fam}/catalogue", params={"room_id": "KIT01", "q": "fridge"}).json()
    assert c["count"] > 0
    items = c.get("items") or c.get("results") or []
    key = items[0]["key"] if items else None
    if key:
        r = op(owner, fam, op="lib_add", room_id="KIT01", item_key=key)
        assert r.status_code == 200, r.text
    r = op(owner, fam, op="custom_add", room_id="LIV01", value="tscheck Swing jhula", note="tscheck remarks")
    assert r.status_code == 200, r.text
    x = next(x for r_ in cz(owner, fam)["rooms"] for x in r_["custom"] if x["name"] == "tscheck Swing jhula")
    assert op(owner, fam, op="custom_edit", target_id=x["id"], value="tscheck Swing jhula", note="tscheck remarks 2").status_code == 200


def test_review_depth_groups(owner, fam):
    rv = owner.get(f"/families/{fam}/review").json()
    n = sum(len(g["items"]) for r in rv["rooms"] for g in r["groups"])
    assert n >= 40, n
    assert {g["group"] for r in rv["rooms"] for g in r["groups"]} >= {"Furniture", "Storage", "Finishing touches", "Custom items"}


def test_gaps_list(owner, consultant):
    g = owner.get("/customise/gaps").json()
    assert g["min"] == 30 and all(x["options"] < 30 for x in g["categories"]) and g["categories"]


def test_delete_family_owner_only_restore(owner, consultant):
    r = owner.post("/families", json={"name": f"tscheck-pres3-del-{random.randint(1000, 99999)}",
                                      "mobile": f"9{random.randint(100000000, 999999999)}", "unit_id": P101})
    fid = r.json()["id"]
    assert consultant.post(f"/families/{fid}/delete").status_code == 403
    assert owner.post(f"/families/{fid}/delete").status_code == 200
    assert owner.get(f"/families/{fid}").status_code == 404
    assert any(x["id"] == fid for x in owner.get("/families-deleted").json()["families"])
    assert owner.post(f"/families/{fid}/restore").status_code == 200
    assert owner.get(f"/families/{fid}").status_code == 200
    owner.post(f"/families/{fid}/delete")
    # confirmed selection blocks delete — REL2: on its own fixture family (the seeded TEST P7 Demo family was deleted)
    from uitest_card1_fixture import db
    r = owner.post("/families", json={"name": f"tscheck-pres3-conf-{random.randint(1000, 99999)}", "mobile": f"9{random.randint(100000000, 999999999)}", "unit_id": P101})
    cid = r.json()["id"]
    db.projects.update_one({"id": cid}, {"$set": {"sels.tscheck": {"versions": [{"v": 1, "confirmed_at": "2026-01-01T00:00:00+00:00"}]}}})
    try:
        r = owner.post(f"/families/{cid}/delete")
        if r.status_code == 200:
            owner.post(f"/families/{cid}/restore")
        assert r.status_code == 400
    finally:
        db.projects.update_one({"id": cid}, {"$unset": {"sels.tscheck": ""}})
        owner.post(f"/families/{cid}/delete")
