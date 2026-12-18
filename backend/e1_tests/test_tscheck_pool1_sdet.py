# SDET POOL1: JRN-1029 speed + no prices; JRN-1027 hearting a linked library photo lands in Summary with image
import json, time
import pytest
from insp2_helpers import world


@pytest.fixture(scope="module")
def W(owner):
    return world(owner, wardrobe=1, ceiling=0)


def test_first_page_fast_no_prices(owner, W):
    t = time.time()
    r = owner.get(f"/pool/flats/{W['unit']}", params={"per": 24, "family_id": W["fam"]})
    dt = time.time() - t
    assert r.status_code == 200 and len(r.json()["items"]) == 24
    assert dt < 3, dt
    assert "₹" not in r.text


def test_heart_linked_library_photo(consultant, owner, W):
    items = owner.get(f"/pool/flats/{W['unit']}", params={"view": "pictures", "source": "library", "family_id": W["fam"], "per": 96}).json()["items"]
    x = next((i for i in items if i.get("credit")), items[0])  # linked (credited) library photo
    h = consultant.get(f"/insp2/families/{W['fam']}/hearts", params={"unit_id": W["unit"]}).json()
    v = json.dumps({"kind": "picture", "id": x["key"], "title": x["title"], "asset_id": x["asset_id"], "img": None if x["asset_id"] else x["large"]})
    assert consultant.patch(f"/families/{W['fam']}/selection", json={"unit_id": W["unit"], "version": h["version"], "op": "insp_heart", "value": v}).status_code == 200
    rows = [r for r in owner.get(f"/families/{W['fam']}/review", params={"unit_id": W["unit"]}).json()["hearts"] if r["title"] == x["title"]]
    assert rows, "heart missing from Summary"
    assert any(r.get("img") or r.get("thumb") or r.get("image") or r.get("asset_id") for r in rows), rows
