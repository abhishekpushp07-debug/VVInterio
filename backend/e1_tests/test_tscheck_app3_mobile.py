"""APP3 phone app API lanes: heart parity (Kitchen pattern, cleaned up) + site camera role rejection."""
import io
from conftest import client_for

SID = "985f82a71102"          # Family R, Marine 101
KITCHEN = "03f2a69388"
CAM_SHELF = "5b7d71833e2a"    # COPY1 Model A · Living room · uitest Cam shelf


def test_heart_kitchen_pattern_visible_then_removed(owner):
    d = owner.get(f"/card1/{SID}/inspo", params={"space": KITCHEN}).json()
    assert d["vv"] is True
    assert not any(KITCHEN in (h.get("rooms") or []) for h in d["hearts"].values()), "kitchen already hearted — skip to avoid touching seed"
    c = d["space"]["patterns"][0]
    body = {"key": c["key"], "kind": c["kind"], "title": c["title"], "asset_id": c["asset_id"],
            "img": c.get("large") or c.get("img"), "rooms": [KITCHEN], "whole": False}
    r = owner.post(f"/card1/{SID}/heart", json=body)
    assert r.status_code == 200, r.text
    try:
        h = owner.get(f"/card1/{SID}/cards/rooms").json()["hearts"]
        assert KITCHEN in h[c["key"]]["rooms"]
    finally:
        u = owner.post(f"/card1/{SID}/unheart", json={"key": c["key"]})
        assert u.status_code == 200, u.text
    assert c["key"] not in owner.get(f"/card1/{SID}/cards/rooms").json()["hearts"]


def test_site_camera_upload_rejected_for_consultant():
    cl = client_for("consultant@vvinterio.test")
    r = cl.post(f"/vv/categories/{CAM_SHELF}/products",
                files={"files": ("tscheck-app3.jpg", io.BytesIO(b"\xff\xd8\xff\xd9"), "image/jpeg")})
    assert r.status_code in (401, 403), (r.status_code, r.text[:200])
