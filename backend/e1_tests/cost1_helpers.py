"""COST1 test families: tscheck-cost1-* on Green Meadows C-1102 (3 BHK Type C) with a chosen design, an applied measurement, a retained item and a switched-off item."""
import random
import uuid

NS = "tscheck-cost1"
UNIT = "5c8e99951de3"
STYLE = "minimal-1"


def mobile():
    return str(random.SystemRandom().choice([7, 8, 9])) + "".join(random.SystemRandom().choice("0123456789") for _ in range(9))


def new_family(owner, tag="f", choose=True, style=STYLE, measure=True):
    r = owner.post("/families", json={"name": f"{NS}-{tag}-{uuid.uuid4().hex[:6]}", "mobile": mobile(), "consent": True})
    assert r.status_code == 200, r.text
    fid = r.json().get("id") or r.json()["family"]["id"]
    assert owner.post(f"/families/{fid}/flats", json={"unit_id": UNIT}).status_code == 200
    if choose:
        v = owner.get(f"/families/{fid}/customise").json()["version"]
        r = owner.patch(f"/families/{fid}/selection", json={"op": "choose", "version": v, "unit_id": UNIT, "style_id": style})
        assert r.status_code == 200, r.text
    if measure:  # Master bedroom measured on site: 15 × 12.5 ft, 9 ft high; the other rooms keep the plan size
        m = owner.post(f"/cus/families/{fid}/measurements", json={"unit_id": UNIT, "date": "2026-12-16", "measured_by": "tscheck", "rooms": [{"room_id": "MBR01", "L": 15, "W": 12.5, "H": 9}]})
        assert m.status_code == 200, m.text
        mid = m.json().get("id") or m.json()["measurement"]["id"]
        assert owner.post(f"/cus/measurements/{mid}/apply").status_code == 200
    return fid


def retain_and_switch_off(owner, fid):
    """Bedroom 2 keeps its own bed (retained → ₹0); one Living item is switched off (left out)."""
    assert owner.patch(f"/families/{fid}/rooms", json={"unit_id": UNIT, "room_id": "BED01", "retained": "bed"}).status_code == 200
    cz = owner.get(f"/families/{fid}/customise").json()
    living = next(r for r in cz["rooms"] if r["room_id"] == "LIV01")
    slot = next(s for s in living["lines"] if s.get("included"))
    key = slot["key"]
    r = owner.patch(f"/families/{fid}/selection", json={"op": "item_off", "version": cz["version"], "unit_id": UNIT, "target_id": key})
    assert r.status_code == 200, r.text
    return {"name": slot["slot"], "key": key}
