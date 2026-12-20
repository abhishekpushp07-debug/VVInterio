# INSP2 Inspiration chapter: chapter key + order, Specific data for the family flat, hearts → Summary, TV mirror (picture + caption only), hide from this flat, no prices
import json

import httpx
import pytest
from conftest import BASE, client_for
from insp2_helpers import world


@pytest.fixture(scope="module")
def W(owner):
    return world(owner)


def test_chapter_accepted_and_tv_title(owner, W):
    r = owner.patch(f"/present/{W['session']}", json={"chapter": "inspiration"})
    assert r.status_code == 200 and r.json()["chapter"] == "inspiration"
    assert owner.patch(f"/present/{W['session']}", json={"chapter": "nope"}).status_code in (400, 422)
    src = open("/app/backend/families.py").read()
    assert '"indesign", "inspiration", "jewels", "customise"' in src  # HJ3 put Home Jewels between Inspiration and Heart


def test_specific_for_family_flat(owner, consultant, W):
    for c in (owner, consultant, client_for("frontdesk@vvinterio.test")):
        d = c.get(f"/spec/flats/{W['unit']}/resolved").json()
        assert d["count"] == 4 and {g["category"] for g in d["groups"]} == {"Wardrobe", "False ceiling"}
        assert "₹" not in json.dumps(d) and "price" not in json.dumps(d).lower()
    wardrobe = next(g for g in d["groups"] if g["category"] == "Wardrobe")
    assert sum(len(r["items"]) for r in wardrobe["rooms"]) == 3 and all(i["from"] == "From tower T1" for r in wardrobe["rooms"] for i in r["items"])


def test_heart_specific_lands_in_summary(owner, consultant, W):
    fam, unit, iid = W["fam"], W["unit"], W["tower_items"][0]
    h = consultant.get(f"/insp2/families/{fam}/hearts", params={"unit_id": unit}).json()
    assert h["keys"] == [] and h["unit_id"] == unit
    v = json.dumps({"kind": "specific", "id": iid, "title": "tscheck walnut wardrobe", "asset_id": "x"})
    r = consultant.patch(f"/families/{fam}/selection", json={"unit_id": unit, "version": h["version"], "op": "insp_heart", "value": v})
    assert r.status_code == 200, r.text
    assert owner.get(f"/insp2/families/{fam}/hearts", params={"unit_id": unit}).json()["keys"] == [f"specific:{iid}"]
    rv = owner.get(f"/families/{fam}/review", params={"unit_id": unit}).json()
    assert any(x["kind"] == "specific" and x["title"] == "tscheck walnut wardrobe" for x in rv["hearts"])
    h = owner.get(f"/insp2/families/{fam}/hearts", params={"unit_id": unit}).json()
    owner.patch(f"/families/{fam}/selection", json={"unit_id": unit, "version": h["version"], "op": "insp_heart", "note": "off", "value": v})
    assert owner.get(f"/insp2/families/{fam}/hearts", params={"unit_id": unit}).json()["keys"] == []
    assert httpx.get(f"{BASE}/insp2/families/{fam}/hearts").status_code == 401


def test_show_on_tv_picture_and_caption_only(owner, W):
    sid = W["session"]
    code = owner.post(f"/present/{sid}/tv").json()["code"]
    tok = httpx.post(f"{BASE}/public/tv/claim", json={"code": code}).json()["token"]
    item = owner.get(f"/spec/flats/{W['unit']}/resolved").json()["groups"][0]["rooms"][0]["items"][0]
    owner.patch(f"/present/{sid}", json={"chapter": "inspiration", "viewer": {"asset_id": item["asset_id"], "caption": "tscheck on TV"}})
    st = httpx.get(f"{BASE}/public/tv/state", params={"token": tok}).json()
    assert st["chapter"] == "inspiration" and st["viewer"]["asset_id"] == item["asset_id"] and st["viewer"]["caption"] == "tscheck on TV"
    assert httpx.get(f"{BASE}/public/tv/media/{item['asset_id']}/large", params={"token": tok}).status_code == 200
    blob = json.dumps(st)
    assert "₹" not in blob and "hide" not in blob.lower() and "category_id" not in blob
    owner.patch(f"/present/{sid}", json={"viewer": {}})
    assert "viewer" not in httpx.get(f"{BASE}/public/tv/state", params={"token": tok}).json()
    owner.post(f"/present/{sid}/tv/end")


def test_hide_from_this_flat_only(owner, designer, consultant, W):
    iid, unit = W["tower_items"][1], W["unit"]
    assert consultant.post(f"/spec/items/{iid}/hide", json={"flats": [unit]}).status_code == 403
    assert designer.post(f"/spec/items/{iid}/hide", json={"flats": [unit]}).status_code == 200
    ids = lambda f: {x["id"] for g in owner.get(f"/spec/flats/{f}/resolved").json()["groups"] for r in g["rooms"] for x in r["items"]}  # noqa: E731
    other = [f for f in owner.get(f"/spec/items/{iid}/flats").json()["towers"][0]["flats"] if f["id"] != unit][0]
    assert iid not in ids(unit) and iid in ids(other["id"])
    marks = {f["id"]: f["hidden"] for f in owner.get(f"/spec/items/{iid}/flats").json()["towers"][0]["flats"]}
    assert marks[unit] is True and marks[other["id"]] is False
    designer.post(f"/spec/items/{iid}/hide", json={"flats": [unit], "hidden": False})
    assert iid in ids(unit)


def test_empty_flat_family(owner):
    w = world(owner, wardrobe=0, ceiling=0)
    assert owner.get(f"/spec/flats/{w['unit']}/resolved").json()["count"] == 0
    assert owner.patch(f"/present/{w['session']}", json={"chapter": "inspiration"}).status_code == 200
