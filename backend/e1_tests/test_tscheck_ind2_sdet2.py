"""IND2 SDET retest — iteration_123 bugs + JRN-1616..1620, 1622, 1624, 1625 API side. Own fixture 'tscheck IND2 sdetd'; no paid AI."""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import client_for  # noqa: E402

NAME = "tscheck IND2 sdetd"


@pytest.fixture(scope="module")
def fx():
    from uitest_ind2_fixture import drop, make
    out = make(NAME, pre="67")
    yield out
    drop(NAME)


@pytest.fixture(scope="module")
def o():
    return client_for("owner@vvinterio.test")


@pytest.fixture(scope="module")
def c():
    return client_for("consultant@vvinterio.test")


def meet(c, fx, which):
    r = c.post(f"/families/{fx['older']['family']}/present") if which == "older" else c.post(f"/vv/customers/{fx['vv']['customer']}/present", json={})
    assert r.status_code == 200, r.text
    sid = r.json()["id"]
    c.patch(f"/present/{sid}", json={"chapter": "indesign"})
    return sid


def test_woa_unique_aisle_ids(fx, c):
    d = c.get(f"/card1/{meet(c, fx, 'vv')}/woa").json()
    ids = [g["id"] for g in d["groups"]]
    assert ids and len(ids) == len(set(ids)), ids
    labels = [g.get("label") or g.get("title") or g.get("name") for g in d["groups"]]
    assert not ("Bed" in labels and "Beds" in labels), labels


def test_jrn1616_1617_palette_living_and_hub(fx, c):
    sid = meet(c, fx, "vv")
    sp = c.get(f"/card1/{sid}/heart-rooms").json()["spaces"]
    living = next(s for s in sp if s["name"].lower().startswith("living"))
    hearts = [("design:minimal-6", "design", {"rooms": [living["id"]]}), ("board:TSCHECK-B", "board", {"rooms": [living["id"]]}),
              ("vibe:tscheck-vibe", "vibe", {"whole": True}), ("palette:MBR01-E19", "palette", {"rooms": [living["id"]]})]
    try:
        for key, kind, body in hearts:
            r = c.post(f"/card1/{sid}/heart", json={"key": key, "kind": kind, "title": key, "source": "InDesign", **body})
            assert r.status_code == 200, r.text
            assert r.json()["hearts"][key]["chip"] == ("Whole home" if body.get("whole") else living["name"])
        hub = c.get(f"/card1/{sid}/hub").json()
        assert any(x["key"] == "vibe:tscheck-vibe" for x in hub["whole"])
        s = next(x for x in hub["spaces"] if x["id"] == living["id"])
        assert {"design:minimal-6", "board:TSCHECK-B", "palette:MBR01-E19"} <= {x["key"] for x in s["looks"] + s["extras"]}
    finally:
        for k, _, _ in hearts:
            c.post(f"/card1/{sid}/unheart", json={"key": k})


def test_jrn1618_earlier_reactions(fx, c):
    d = c.get(f"/families/{fx['older']['family']}/indesign", params={"theme": "minimal", "unit_id": fx["older"]["unit"]}).json()
    r = {s["style_id"]: s.get("reaction") for s in d["styles"]}
    assert [r[x] for x in fx["older"]["love"]] == ["love", "love"] and r[fx["older"]["maybe"]] == "maybe" and r[fx["older"]["no"]] == "no"


def test_jrn1619_refused_save_not_stored(fx, c):
    sid = meet(c, fx, "vv")
    r = c.post(f"/card1/{sid}/heart", json={"key": "design:minimal-7", "kind": "design", "title": "x", "rooms": ["tscheck-nope"]})
    assert r.status_code == 400, r.text
    assert "design:minimal-7" not in c.get(f"/card1/{sid}/heart-rooms").json()["hearts"]


def test_jrn1620_indesign_type(fx, o, c):
    mid = fx["vv"]["model"]
    t = o.get(f"/vv/models/{mid}/indesign-type").json()
    assert t["guessed"] and t["label"].startswith("3 BHK")
    q = {"theme": "minimal", "unit_id": fx["vv"]["unit"]}
    a = c.get(f"/families/{fx['vv']['customer']}/indesign", params=q).json()["flat_type"]["name"]
    other = next(x for x in t["options"] if x["label"].startswith("2 BHK"))
    try:
        assert o.put(f"/vv/models/{mid}/indesign-type", json={"layout_id": other["id"]}).json()["guessed"] is False
        assert c.get(f"/families/{fx['vv']['customer']}/indesign", params=q).json()["flat_type"]["name"] != a
    finally:
        assert o.put(f"/vv/models/{mid}/indesign-type", json={"layout_id": None}).json()["guessed"] is True


def test_jrn1622_tv_no_prices(fx, c):
    sid = meet(c, fx, "vv")
    code = c.post(f"/present/{sid}/tv").json()["code"]
    tok = c.post("/public/tv/claim", json={"code": code}).json()["token"]
    try:
        c.patch(f"/present/{sid}", json={"chapter": "indesign", "sub": "designs", "focus": {"theme": "minimal", "style_id": "minimal-2"}})
        st = c.get("/public/tv/state", params={"token": tok}).json()
        assert st["indesign"] and all(not s.get("price") for s in st["indesign"].get("styles", []))
        assert "₹" not in str(st)
    finally:
        c.post(f"/present/{sid}/tv/end")


def test_jrn1624_loopback_refused_in_production(fx, o):
    assert os.environ.get("GAL1_ALLOW_LOOPBACK", "1") == "1"
    r = o.post(f"/vv/models/{fx['vv']['model']}/gallery/import", json={"url": "http://127.0.0.1:8765/olive/"}, headers={"X-Forwarded-Host": "vvinterio.com"})
    assert r.status_code == 422, r.text
    assert "Couldn't read photos" in r.json()["error"]["message"]


def test_jrn1625_tv_waiting_state(fx, c):
    sid = meet(c, fx, "older")
    c.patch(f"/present/{sid}", json={"chapter": "welcome"})
    code = c.post(f"/present/{sid}/tv").json()["code"]
    tok = c.post("/public/tv/claim", json={"code": code}).json()["token"]
    try:
        st = c.get("/public/tv/state", params={"token": tok})
        assert st.status_code == 200, st.text
        assert "tscheck IND2 sdetd" in str(st.json())
    finally:
        c.post(f"/present/{sid}/tv/end")
