"""FM2 JRN-616 — a chosen picture is reused in rooms within ±4″ ('Also used in N rooms'), not in a room 6″ off."""
import pytest
from fm2_helpers import layout_opt, undo
from fm2_lock import fm2_serial  # noqa: F401,E402  (autouse: FM2 suites run one at a time across xdist workers)


def _layout(owner, suffix, L, W):
    r = owner.post("/flat-type-library", json={"code": f"TSCHK-{suffix}-{int(L*12)}", "name": f"tscheck-fm2reuse-{suffix}",
                                               "bhk": "1 BHK", "carpet_sqft": 500, "rooms": [{"name": "Bed", "area_type": "bedroom", "L": L, "W": W}]})
    assert r.status_code == 200, r.text
    lid = r.json()["id"]
    MADE.append(lid)
    r = owner.get(f"/fit/layouts/{lid}")
    if r.status_code == 401:  # QA1: another worker may have signed the shared owner session out — sign in again
        from conftest import client_for
        r = client_for("owner@vvinterio.test").get(f"/fit/layouts/{lid}")
    assert r.status_code == 200, r.text
    return lid, r.json()["rooms"][0]


MADE = []


@pytest.fixture(autouse=True)
def _drop_layouts(owner):
    yield  # QA1 (isolation): tests/test_fm2_retest checks no tscheck-fm2 layout is left behind, even when this test fails early
    while MADE:
        r = owner.post(f"/trash/delete/flat_type/{MADE.pop()}")
        assert r.status_code == 200, r.text


def test_reuse_within_4in(owner, suffix):
    near, rn = _layout(owner, suffix, 13 + 8 / 12, 12.5)   # 13′8″ × 12′6″ — 2″ off a 13′6″ × 12′6″ group
    far, rf = _layout(owner, suffix, 14 + 2 / 12, 12.5)    # 14′2″ — 8″ off that group
    gid = rn["group_id"]
    assert rf["group_id"] != gid
    opt = next(o for o in rn["categories"][0]["options"] if o["picture"] is None)
    oid = opt["id"]
    far_oid = oid.replace(gid, rf["group_id"])
    far_before = layout_opt(owner, far, far_oid)
    pid = owner.get("/fm2/library", params={"room": "bedroom", "kind": "bed", "option": oid}).json()["cards"][0]["id"]
    ch = owner.post(f"/fm2/options/{oid}/choose", json={"picture_id": pid})
    assert ch.status_code == 200, ch.text
    try:
        assert ch.json()["also_used"] >= 2, ch.json()
        assert owner.get(f"/fm2/options/{oid}/history").json()["also_used"] == ch.json()["also_used"]
        o = layout_opt(owner, near, oid)
        assert o["picture"]["id"] == pid and o["chosen"]
        f = layout_opt(owner, far, far_oid)
        assert (f or {}).get("picture", {}) is None or (f["picture"] or {}).get("id") != pid
        assert (f or {}).get("picture") == (far_before or {}).get("picture")
    finally:
        undo(owner, oid)
    assert layout_opt(owner, near, oid)["picture"] is None
