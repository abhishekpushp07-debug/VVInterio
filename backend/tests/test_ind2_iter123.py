# IND2 (iteration 123) — InDesign view setting, VV model InDesign type, one-tap room hearts, earlier reactions read-only, covers, TV
import json
import os
import subprocess

import pytest
import requests

BASE = (os.environ.get("REACT_APP_BACKEND_URL") or open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0]).rstrip("/") + "/api"
PW = "VVstudio#2026"
OLD_FAM, OLD_UNIT, OLD_SID = "6931e9b5b61d", "00195d2cdb2f", "33779df1ad10"
VV_SID, VV_MODEL, VV_CUST = "7687b48f8a74", "800a047f0112", "e58e5b3c3a68"
EXPECTED = {"minimal-1": "love", "minimal-2": "love", "minimal-3": "maybe", "minimal-4": "no"}


def client(email):
    s = requests.Session()
    r = s.post(f"{BASE}/auth/login", json={"email": email, "password": PW})
    assert r.status_code == 200, r.text
    s.headers["Authorization"] = "Bearer " + r.json()["token"]
    return s


@pytest.fixture(scope="module")
def o():
    return client("owner@vvinterio.test")


@pytest.fixture(scope="module")
def k():
    return client("consultant@vvinterio.test")


def mongo_reactions():
    env = dict(l.split("=", 1) for l in open("/app/backend/.env").read().splitlines() if "=" in l)
    url, dbn = env["MONGO_URL"].strip('"'), env["DB_NAME"].strip('"')
    out = subprocess.run(["mongosh", "--quiet", f"{url}/{dbn}", "--eval",
                          f'JSON.stringify((db.projects.findOne({{id:"{OLD_FAM}"}},{{_id:0,sels:1}})||{{}}).sels["{OLD_UNIT}"].reactions)'],
                         capture_output=True, text=True).stdout.strip().splitlines()[-1]
    return json.loads(out)


# view setting: Owner only, default classic
def test_view_setting(o, k):
    assert k.get(f"{BASE}/studio/settings/indesign-view").json()["view"] == "classic"
    assert k.put(f"{BASE}/studio/settings/indesign-view", json={"view": "cards"}).status_code == 403
    assert o.put(f"{BASE}/studio/settings/indesign-view", json={"view": "bogus"}).status_code == 422


# VV model InDesign type: guessed 3 BHK · 3C, edit, back to automatic, validation, role
def test_vv_model_type(o, k):
    t = o.get(f"{BASE}/vv/models/{VV_MODEL}/indesign-type").json()
    assert t["guessed"] is True and t["bedrooms"] == 3 and t["label"] == "3 BHK · 3C", t
    other = next(x for x in t["options"] if x["id"] != t["layout_id"] and x["label"].startswith("2 BHK"))
    assert o.put(f"{BASE}/vv/models/{VV_MODEL}/indesign-type", json={"layout_id": "nope"}).status_code == 400
    assert k.put(f"{BASE}/vv/models/{VV_MODEL}/indesign-type", json={"layout_id": other["id"]}).status_code == 403
    try:
        r = o.put(f"{BASE}/vv/models/{VV_MODEL}/indesign-type", json={"layout_id": other["id"]}).json()
        assert r["guessed"] is False and r["layout_id"] == other["id"]
    finally:
        r = o.put(f"{BASE}/vv/models/{VV_MODEL}/indesign-type", json={"layout_id": None}).json()
    assert r["guessed"] is True and r["label"] == "3 BHK · 3C"


# heart rooms picker data
def test_heart_rooms(k):
    for sid, first in ((OLD_SID, "Main bedroom"), (VV_SID, "Living room")):
        d = k.get(f"{BASE}/card1/{sid}/heart-rooms").json()
        assert d["spaces"] and d["spaces"][0]["name"] == first


# covers: no duplicate cover per theme page; no reference covers
@pytest.mark.parametrize("theme", ["minimal", "modern", "royal"])
def test_covers_unique(k, theme):
    d = k.get(f"{BASE}/families/{OLD_FAM}/indesign", params={"theme": theme, "unit_id": OLD_UNIT}).json()
    assert d["styles"], f"no styles for {theme}"
    keys = []
    for s in d["styles"]:
        h = s.get("hero") or {}
        if h:
            assert h.get("kind") != "reference" and "reference" not in json.dumps(h).lower(), h
            keys.append(h.get("asset_id") or h.get("id"))
        else:
            cov = next((r.get("cover") for r in s.get("rooms") or [] if r.get("cover")), None) or {}
            keys.append(cov.get("asset_id") or "|".join(cov.get("products") or []))
    keys = [x for x in keys if x]
    assert len(keys) == len(set(keys)), [x for x in keys if keys.count(x) > 1]


# earlier reactions surfaced in API
def test_earlier_reactions_read(k):
    d = k.get(f"{BASE}/families/{OLD_FAM}/indesign", params={"theme": "minimal", "unit_id": OLD_UNIT}).json()
    r = {s["style_id"]: s.get("reaction") for s in d["styles"]}
    assert {x: r.get(x) for x in EXPECTED} == EXPECTED


# heart minimal-3 (maybe) → room; DB reactions unchanged; unheart → still unchanged
def test_heart_maybe_keeps_reactions(k):
    before = mongo_reactions()
    assert before == EXPECTED
    r = k.post(f"{BASE}/card1/{OLD_SID}/heart", json={"key": "design:minimal-3", "kind": "design", "title": "TEST_minimal-3", "rooms": ["LIV"]})
    try:
        assert r.status_code == 200, r.text
        assert r.json()["hearts"]["design:minimal-3"]["chip"] == "Living"
        assert mongo_reactions() == EXPECTED
    finally:
        u = k.post(f"{BASE}/card1/{OLD_SID}/unheart", json={"key": "design:minimal-3"})
    assert u.status_code == 200 and "design:minimal-3" not in u.json()["hearts"]
    assert mongo_reactions() == EXPECTED


# VV: hearts of all 4 kinds land in selections; TV chip + no prices
def test_vv_hearts_all_kinds_and_tv(k):
    sp = k.get(f"{BASE}/card1/{VV_SID}/heart-rooms").json()["spaces"]
    living = sp[0]["id"]
    cards = [("design:minimal-1", "design", {"rooms": [living]}), ("vibe:TEST_v", "vibe", {"whole": True}),
             ("board:TEST_b", "board", {"rooms": [living]}), ("palette:TEST_p", "palette", {"rooms": [sp[1]["id"]]})]
    try:
        for key, kind, extra in cards:
            r = k.post(f"{BASE}/card1/{VV_SID}/heart", json={"key": key, "kind": kind, "title": f"TEST_{kind}", **extra})
            assert r.status_code == 200, (kind, r.text)
        sel = k.get(f"{BASE}/card1/{VV_SID}/selections").json()
        kinds = {x.get("kind") for x in sel["selections"]}
        assert {"design", "vibe", "board", "palette"} <= kinds, kinds
        assert sel["hearts"]["vibe:TEST_v"]["chip"] == "Whole home"
        # TV
        code = k.post(f"{BASE}/present/{VV_SID}/tv").json()["code"]
        tok = requests.post(f"{BASE}/public/tv/claim", json={"code": code}).json()["token"]
        k.patch(f"{BASE}/present/{VV_SID}", json={"chapter": "indesign", "sub": "designs"})
        st = requests.get(f"{BASE}/public/tv/state", params={"token": tok}).json()
        txt = json.dumps(st)
        assert "indesign" in st, list(st.keys())
        assert st["indesign"]["styles"], "TV InDesign empty for VV flat"
        assert '"price' not in txt.lower() and "₹" not in txt
        k.post(f"{BASE}/present/{VV_SID}/tv/end")
    finally:
        for key, *_ in cards:
            k.post(f"{BASE}/card1/{VV_SID}/unheart", json={"key": key})
    assert k.get(f"{BASE}/card1/{VV_SID}/selections").json()["selections"] == []


