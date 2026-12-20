"""IND2 independent SDET pass — JRN-1608..1615 API side. Own fixture 'tscheck IND2 sdetb'; no paid AI."""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import client_for  # noqa: E402

NAME = "tscheck IND2 sdetb"


@pytest.fixture(scope="module")
def fx():
    from uitest_ind2_fixture import drop, make
    out = make(NAME, pre="68")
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


@pytest.mark.parametrize("which", ["older", "vv"])
def test_jrn1608_classic_has_designs(fx, c, which):
    fid, uid = (fx["older"]["family"], fx["older"]["unit"]) if which == "older" else (fx["vv"]["customer"], fx["vv"]["unit"])
    r = c.get(f"/families/{fid}/indesign", params={"theme": "minimal", "unit_id": uid})
    assert r.status_code == 200, r.text
    d = r.json()
    assert d.get("flat_type") and len(d["styles"]) >= 3


def test_jrn1609_view_setting(o, c):
    assert c.put("/studio/settings/indesign-view", json={"view": "cards"}).status_code == 403
    try:
        assert o.put("/studio/settings/indesign-view", json={"view": "cards"}).json()["view"] == "cards"
        assert c.get("/studio/settings/indesign-view").json()["view"] == "cards"
    finally:
        assert o.put("/studio/settings/indesign-view", json={"view": "classic"}).json()["view"] == "classic"


@pytest.mark.parametrize("which", ["older", "vv"])
def test_jrn1610_covers_unique(fx, c, which):
    fid, uid = (fx["older"]["family"], fx["older"]["unit"]) if which == "older" else (fx["vv"]["customer"], fx["vv"]["unit"])
    for th in ("minimal", "modern", "royal"):
        d = c.get(f"/families/{fid}/indesign", params={"theme": th, "unit_id": uid}).json()
        keys = []
        for s in d["styles"]:
            h = s.get("hero") or {}
            cov = (s["rooms"][0].get("cover") if s.get("rooms") else None) or {}
            assert "reference" not in cov
            k = h.get("asset_id") or h.get("id") or cov.get("asset_id") or "|".join(cov.get("products") or [])
            if k:
                keys.append(k)
        assert len(keys) == len(set(keys)), (th, keys)


def test_jrn1611_inspiration_curated(fx, c):
    sid = meet(c, fx, "vv")
    r = c.get(f"/card1/{sid}/cards/inspiration")
    assert r.status_code == 200, r.text
    kinds = {x["kind"] for x in r.json()["cards"]}
    assert kinds and "picture" not in kinds, kinds


def test_jrn1612_woa_aisles(fx, c):
    sid = meet(c, fx, "vv")
    d = c.get(f"/card1/{sid}/woa").json()
    # REL2: rows show WoA items first, then pictures (IND2 root follow-up), 12 per row — pictures live in the full rows
    full = [x for g in d["groups"] for x in c.get(f"/card1/{sid}/woa", params={"group": g["id"]}).json()["groups"][0]["cards"]]
    pics = [x for x in full if x["kind"] == "picture"]
    assert pics
    keys = [x["key"] for g in d["groups"] for x in g["cards"]]
    assert len(keys) == len(set(keys))


def test_jrn1613_heart_and_undo(fx, c):
    sid = meet(c, fx, "vv")
    sp = c.get(f"/card1/{sid}/heart-rooms").json()["spaces"]
    mbr = next(s for s in sp if s["name"] == "Master bedroom")
    key = "design:minimal-5"
    r = c.post(f"/card1/{sid}/heart", json={"key": key, "kind": "design", "title": "t", "rooms": [mbr["id"]]})
    assert r.status_code == 200, r.text
    assert r.json()["hearts"][key]["chip"] == "Master bedroom"
    u = c.post(f"/card1/{sid}/undo", json={"undo_id": r.json()["undo_id"]})
    assert u.status_code == 200, u.text
    assert key not in u.json()["hearts"]


def test_jrn1615_whole_home_vibe(fx, c):
    sid = meet(c, fx, "vv")
    r = c.post(f"/card1/{sid}/heart", json={"key": "vibe:tscheck-v", "kind": "vibe", "title": "v", "whole": True})
    assert r.status_code == 200, r.text
    assert r.json()["hearts"]["vibe:tscheck-v"]["chip"] == "Whole home"
    c.post(f"/card1/{sid}/unheart", json={"key": "vibe:tscheck-v"})
