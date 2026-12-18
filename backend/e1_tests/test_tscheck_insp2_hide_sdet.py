"""INSP2 JRN-1005 (SDET): Hide from this flat hides only that flat; consultant cannot hide; undo restores."""
from conftest import client_for
from insp2_helpers import world
from spec1_helpers import resolved_ids


def test_hide_from_one_flat_and_undo():
    o = client_for("owner@vvinterio.test")
    d = client_for("designer@vvinterio.test")
    c = client_for("consultant@vvinterio.test")
    S = world(o)
    f101, f201 = S["flats"]["T1"]["101"], S["flats"]["T1"]["201"]
    iid = S["tower_items"][0]
    assert iid in resolved_ids(o, f101) and iid in resolved_ids(o, f201)
    assert c.post(f"/spec/items/{iid}/hide", json={"flats": [f101], "hidden": True}).status_code in (401, 403)
    r = d.post(f"/spec/items/{iid}/hide", json={"flats": [f101], "hidden": True})
    assert r.status_code == 200, r.text
    assert iid not in resolved_ids(o, f101) and iid in resolved_ids(o, f201)
    flats = {f["code"]: f["hidden"] for f in o.get(f"/spec/items/{iid}/flats").json()["towers"][0]["flats"]}
    assert flats == {"101": True, "201": False}
    assert d.post(f"/spec/items/{iid}/hide", json={"flats": [f101], "hidden": False}).status_code == 200
    assert iid in resolved_ids(o, f101)
