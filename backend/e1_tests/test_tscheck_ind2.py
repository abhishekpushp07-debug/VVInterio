"""IND2 — InDesign restored + one-tap room hearts (REQ-2130..2154). No paid AI; read-only on earlier reactions."""
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import client_for  # noqa: E402
from uitest_card1_fixture import db  # noqa: E402

NAME = "tscheck IND2"


@pytest.fixture(scope="module")
def fx():
    from uitest_ind2_fixture import drop, make
    out = make(NAME, pre="66")
    yield out
    drop(NAME)


@pytest.fixture(scope="module")
def o():
    return client_for("owner@vvinterio.test")


@pytest.fixture(scope="module")
def fd():
    return client_for("consultant@vvinterio.test")


def meet(c, fx, which):
    r = c.post(f"/families/{fx['older']['family']}/present") if which == "older" else c.post(f"/vv/customers/{fx['vv']['customer']}/present", json={})
    assert r.status_code == 200, r.text
    sid = r.json()["id"]
    c.patch(f"/present/{sid}", json={"chapter": "indesign"})
    return sid


def reactions(fid):
    return json.dumps((db.projects.find_one({"id": fid}, {"_id": 0, "sels": 1}) or {}).get("sels"), sort_keys=True, default=str)


def test_view_setting_owner_only(o, fd):  # REQ-2130/2131
    assert fd.get("/studio/settings/indesign-view").json()["view"] in ("classic", "cards")
    assert fd.put("/studio/settings/indesign-view", json={"view": "cards"}).status_code == 403
    assert o.put("/studio/settings/indesign-view", json={"view": "cards"}).json()["view"] == "cards"
    assert fd.get("/studio/settings/indesign-view").json()["view"] == "cards"
    assert o.put("/studio/settings/indesign-view", json={"view": "nope"}).status_code == 422
    assert o.put("/studio/settings/indesign-view", json={"view": "classic"}).json()["view"] == "classic"


def test_vv_model_type_guess_and_edit(fx, o, fd):  # REQ-2145/2146, JRN-1617
    mid = fx["vv"]["model"]
    t = o.get(f"/vv/models/{mid}/indesign-type").json()
    assert t["guessed"] and t["bedrooms"] == 3 and t["label"].startswith("3 BHK") and t["options"]
    sid = meet(fd, fx, "vv")
    d = fd.get(f"/families/{fx['vv']['customer']}/indesign", params={"theme": "minimal", "unit_id": fx["vv"]["unit"]}).json()
    assert d["flat_type"]["model_type"] and len(d["styles"]) >= 5
    assert db.units.find_one({"id": fx["vv"]["unit"]}, {"_id": 0, "layout_id": 1}).get("layout_id") is None  # never written to the flat
    other = next(x for x in t["options"] if x["label"].startswith("2 BHK"))
    assert o.put(f"/vv/models/{mid}/indesign-type", json={"layout_id": other["id"]}).json()["guessed"] is False
    d2 = fd.get(f"/families/{fx['vv']['customer']}/indesign", params={"theme": "minimal", "unit_id": fx["vv"]["unit"]}).json()
    assert d2["flat_type"]["name"] != d["flat_type"]["name"]
    assert o.put(f"/vv/models/{mid}/indesign-type", json={"layout_id": "nope"}).status_code == 400
    assert fd.put(f"/vv/models/{mid}/indesign-type", json={"layout_id": None}).status_code == 403
    assert o.put(f"/vv/models/{mid}/indesign-type", json={"layout_id": None}).json()["guessed"] is True
    assert fd.get(f"/families/{fx['vv']['customer']}/colours", params={"unit_id": fx["vv"]["unit"]}).json()["rooms"]


@pytest.mark.parametrize("which", ["older", "vv"])
def test_covers_real_and_never_repeated(fx, fd, which):  # REQ-2133/2134, Q-1926
    fid, uid = (fx["older"]["family"], fx["older"]["unit"]) if which == "older" else (fx["vv"]["customer"], fx["vv"]["unit"])
    for th in ("minimal", "modern", "royal"):  # Luxe = royal
        d = fd.get(f"/families/{fid}/indesign", params={"theme": th, "unit_id": uid}).json()
        keys = []
        for s in d["styles"]:
            assert all("reference" not in (r.get("cover") or {}) for r in s["rooms"])
            h, c = s.get("hero"), (s["rooms"][0]["cover"] if s["rooms"] else {})
            keys.append((h and (h.get("asset_id") or h.get("id"))) or c.get("asset_id") or "|".join(c.get("products") or []))
        keys = [k for k in keys if k]
        assert len(keys) == len(set(keys)), th


def test_card_view_inspiration_is_curated(fx, fd):  # REQ-2135, Q-1927
    sid = meet(fd, fx, "vv")
    r = fd.get(f"/card1/{sid}/cards/inspiration")
    assert r.status_code == 200, r.text
    cards = r.json()["cards"]
    assert cards and {c["kind"] for c in cards} == {"poster"}


def test_woa_has_category_aisles_from_the_pool(fx, fd):  # REQ-2136
    sid = meet(fd, fx, "vv")
    d = fd.get(f"/card1/{sid}/woa").json()
    opened = [(g, fd.get(f"/card1/{sid}/woa", params={"group": g["id"]}).json()) for g in d["groups"][:12]]  # INSP5: merged aisles show items first, pictures inside the opened row
    pics = [c for _, o in opened for g in o["groups"] for c in g["cards"] if c["kind"] in ("picture", "specific")]
    assert pics and all(g["id"].startswith("c:") for g in d["groups"] if any(c["kind"] == "picture" for c in g["cards"]))
    keys = [c["key"] for g in d["groups"] for c in g["cards"]]
    assert len(keys) == len(set(keys))


@pytest.mark.parametrize("which", ["older", "vv"])
def test_one_tap_hearts_land_in_card1(fx, fd, which):  # REQ-2137..2142/2147, JRN-1610..1616
    sid = meet(fd, fx, which)
    fid = fx["older"]["family"] if which == "older" else fx["vv"]["customer"]
    before = reactions(fid)
    rooms = fd.get(f"/card1/{sid}/heart-rooms").json()
    assert rooms["spaces"]
    room = rooms["spaces"][-1]["id"]
    style = fx["older"]["maybe"] if which == "older" else "minimal-1"
    for key, kind, body in ((f"design:{style}", "design", {"rooms": [room]}), ("board:KERALA-TEST", "board", {"rooms": [room]}),
                            ("vibe:test-vibe", "vibe", {"whole": True}), ("palette:MBR01-E19", "palette", {"rooms": [room]})):
        r = fd.post(f"/card1/{sid}/heart", json={"key": key, "kind": kind, "title": key, "source": "InDesign", **body})
        assert r.status_code == 200, r.text
        assert r.json()["hearts"][key]["chip"] == ("Whole home" if body.get("whole") else rooms["spaces"][-1]["name"])
    hub = fd.get(f"/card1/{sid}/hub").json()
    if which == "vv":  # older families have no hub; their picks strip / Summary read the same selections
        assert any(x["key"] == "vibe:test-vibe" for x in hub["whole"])
        sp = next(s for s in hub["spaces"] if s["id"] == room)
        assert {f"design:{style}", "palette:MBR01-E19"} <= {x["key"] for x in sp["looks"] + sp["extras"]}
    assert {"design", "board", "palette"} <= {x["kind"] for x in fd.get(f"/card1/{sid}/selections").json()["selections"]}
    assert fd.post(f"/card1/{sid}/unheart", json={"key": "board:KERALA-TEST"}).status_code == 200  # Undo
    assert "board:KERALA-TEST" not in fd.get(f"/card1/{sid}/heart-rooms").json()["hearts"]
    assert reactions(fid) == before  # earlier Love / Maybe never rewritten (Q-1928)
    for k in (f"design:{style}", "vibe:test-vibe", "palette:MBR01-E19"):
        fd.post(f"/card1/{sid}/unheart", json={"key": k})


def test_earlier_reactions_read(fx, fd):  # REQ-2143/2144
    d = fd.get(f"/families/{fx['older']['family']}/indesign", params={"theme": "minimal", "unit_id": fx["older"]["unit"]}).json()
    r = {s["style_id"]: s.get("reaction") for s in d["styles"]}
    assert [r[x] for x in fx["older"]["love"]] == ["love", "love"] and r[fx["older"]["maybe"]] == "maybe" and r[fx["older"]["no"]] == "no"


def test_tv_heart_chip_no_prices(fx, fd, o):  # REQ-2148/2150
    sid = meet(fd, fx, "vv")
    code = fd.post(f"/present/{sid}/tv").json()["code"]
    tok = fd.post("/public/tv/claim", json={"code": code}).json()["token"]
    o.patch(f"/present/{sid}", json={"show_prices": True})  # even with prices on, InDesign on the TV shows none
    fd.patch(f"/present/{sid}", json={"chapter": "indesign", "sub": "designs", "focus": {"theme": "minimal", "heart": {"key": "design:minimal-1", "chip": "Master bedroom"}}})
    st = fd.get("/public/tv/state", params={"token": tok}).json()
    assert st["indesign"]["heart"]["chip"] == "Master bedroom"  # nothing open → the ♥ just made
    room = fd.get(f"/card1/{sid}/heart-rooms").json()["spaces"][1]
    fd.post(f"/card1/{sid}/heart", json={"key": "design:minimal-2", "kind": "design", "title": "x", "rooms": [room["id"]]})
    fd.patch(f"/present/{sid}", json={"focus": {"theme": "minimal", "style_id": "minimal-2", "heart": {"key": "design:minimal-1", "chip": "Master bedroom"}}})
    assert fd.get("/public/tv/state", params={"token": tok}).json()["indesign"]["heart"]["chip"] == room["name"]  # the design on screen
    fd.patch(f"/present/{sid}", json={"focus": {"theme": "minimal", "style_id": "minimal-3"}})
    assert fd.get("/public/tv/state", params={"token": tok}).json()["indesign"]["heart"] is None
    fd.post(f"/card1/{sid}/unheart", json={"key": "design:minimal-2"})
    assert all(not s.get("price") for s in st["indesign"]["styles"])
    o.patch(f"/present/{sid}", json={"show_prices": False})
    fd.post(f"/present/{sid}/tv/end")


def test_gal1_loopback_never_in_production(o):  # REQ-2152, JRN-1624
    import gal1

    class R:
        def __init__(self, h):
            self.headers = {"host": h}
    assert gal1.production(R("vvinterio.com")) and gal1.production(R("app.vvinterio.com"))
    assert not gal1.production(R("vv-interiors--x.preview.emergentagent.com")) and not gal1.production(R("localhost"))
    m = db.models.find_one({"gallery_items.0": {"$exists": True}, "deleted_at": None}, {"id": 1})
    r = o.post(f"/vv/models/{m['id']}/gallery/refresh", json={"url": "http://127.0.0.1:8765/olive/"}, headers={"X-Forwarded-Host": "vvinterio.com"})
    assert r.status_code == 422 and "Couldn't read photos" in r.json()["error"]["message"]


def test_woa_one_aisle_per_category_and_stock_covers_out(fx, fd):  # iteration_123 (root): Bed / Beds merge, stock heroes → collage
    import collections
    sid = meet(fd, fx, "vv")
    d = fd.get(f"/card1/{sid}/woa").json()
    ids = [g["id"] for g in d["groups"]]
    assert not [i for i, n in collections.Counter(ids).items() if n > 1]
    assert len({c["id"] for c in d["categories"]}) == len(d["categories"])
    import cont1
    for g in d["groups"]:
        cards = g["cards"]
        if cont1.is_cont1_group(g["name"]):  # CONT1 iter 167 (8b3b77f, CTO-approved): the AI-concept block leads Bedside / Bed / False ceiling aisles
            n = 0
            while n < len(cards) and str(cards[n].get("title") or "").startswith("AI concept"):
                n += 1
            cards = cards[n:]
        kinds = [c["kind"] for c in cards]
        assert kinds == sorted(kinds, key=lambda k: k != "item")  # WoA items first, then pictures
    s = fd.get(f"/families/{fx['older']['family']}/indesign", params={"theme": "minimal", "unit_id": fx["older"]["unit"]}).json()["styles"]
    assert all((x.get("hero") or {}).get("source") in (None, "vv") for x in s)
    assert all(x.get("cover_fallback") == "collage" for x in s if x["style_id"] in ("minimal-7", "minimal-8", "minimal-9"))
