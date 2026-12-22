"""APP3 phone app API lanes: heart parity (Kitchen pattern, cleaned up) + site camera role rejection."""
import io

import pytest
from conftest import client_for

CAM_SHELF = "5b7d71833e2a"    # COPY1 Model A · Living room · uitest Cam shelf
FX = "tscheck APP3 hearts"  # REL3: own exact-name fixture (was the seed session 985f82a71102 'Family R, Marine 101', gone since VVC3)


@pytest.fixture(scope="module")
def fx():
    from uitest_card1_fixture import drop
    from uitest_fix1_fixture import make
    drop(FX)
    out = make(FX, family=True, catalogue=False, complex=False)
    yield out
    drop(FX)


def test_heart_kitchen_pattern_visible_then_removed(owner, fx):
    # superseded by MEET3: VV flats are regular family profiles (VVC3); a flat without a model confirms from the plan, Confirm never needs a selection
    sid = fx["session"]
    spaces = owner.get(f"/card1/{sid}/inspo").json()["spaces"]
    kitchen = next(x["id"] for x in spaces if x["name"] == "Kitchen")
    d = owner.get(f"/card1/{sid}/inspo", params={"space": kitchen}).json()
    assert d["vv"] is True and d["space"]["patterns"]
    c = d["space"]["patterns"][0]
    body = {"key": c["key"], "kind": c["kind"], "title": c["title"], "asset_id": c["asset_id"],
            "img": c.get("large") or c.get("img"), "rooms": [kitchen], "whole": False}
    r = owner.post(f"/card1/{sid}/heart", json=body)
    assert r.status_code == 200, r.text
    try:
        h = owner.get(f"/card1/{sid}/cards/rooms").json()["hearts"]
        assert kitchen in h[c["key"]]["rooms"]
    finally:
        u = owner.post(f"/card1/{sid}/unheart", json={"key": c["key"]})
        assert u.status_code == 200, u.text
    assert c["key"] not in owner.get(f"/card1/{sid}/cards/rooms").json()["hearts"]


def test_site_camera_upload_rejected_for_consultant():
    cl = client_for("consultant@vvinterio.test")
    r = cl.post(f"/vv/categories/{CAM_SHELF}/products",
                files={"files": ("tscheck-app3.jpg", io.BytesIO(b"\xff\xd8\xff\xd9"), "image/jpeg")})
    assert r.status_code in (401, 403), (r.status_code, r.text[:200])
