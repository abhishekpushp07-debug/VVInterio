"""VB1 pockets 14–23: allow-several keeps every hearted product; a palette is a colour choice that never replaces a room's board products; the book
puts 'Your vibe · Whole home' first and says what a heart replaces; the TV mirrors the Vibe Board; Vibe search with usage, role rules and masked
phones; no prices; speed. Own run copies (exact IDs), dropped after. 0 paid calls."""
import json
import os
import sys
import time

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import client_for  # noqa: E402
import uitest_vb1_fixture as fxm  # noqa: E402
from uitest_card1_fixture import db  # noqa: E402


@pytest.fixture(scope="module")
def o():
    return client_for("owner@vvinterio.test")


@pytest.fixture(scope="module")
def fx(o):
    f = fxm.make(o, own="P")
    yield f
    fxm.drop(f)


def room(o, f, name):
    return next(x for x in o.get(f"/roomplan/{f['session']}").json()["rooms"] if x["name"] == name)


def test_hearted_light_replaces_the_vibe_light_in_that_room_only(o, fx):
    """This VV flat has no MOD1 categories, so Lights is one-per-room here (allow-several is not exercised by this fixture)."""
    f = fx["moonlight"]
    for n in (1, 2):
        assert o.post(f"/card1/{f['session']}/heart", json={"key": f"specific:uvb1-light-{n}", "kind": "specific", "title": f"uitest Hearted light {n}", "asset_id": fx["pic"],
                                                            "rooms": [f["rooms"]["Living room"]], "category_name": "Lights"}).status_code == 200
    try:
        lights = [p for p in room(o, f, "Living room")["products"] if p["category"] == "light"]
        hearted = [p for p in lights if p["source"] == "hearted"]
        assert hearted and hearted[-1]["title"].lower() == "uitest hearted light 2" and hearted[-1]["replaces"] == "Moonlight paper pendant"
        assert not [p for p in lights if p["source"] == "vibe"]
        assert any(p["source"] == "vibe" and p["category"] == "light" for p in room(o, f, "Dining")["products"])
    finally:
        for n in (1, 2):
            o.post(f"/card1/{f['session']}/unheart", json={"key": f"specific:uvb1-light-{n}"})


def test_palette_is_a_colour_choice_and_keeps_the_board_products(o, fx):
    f = fx["moonlight"]
    before = room(o, f, "Living room")
    r = o.post(f"/card1/{f['session']}/heart", json={"key": "colour:M01", "kind": "colour", "title": "Warm neutrals", "rooms": [f["rooms"]["Living room"]], "planner": "vb1"})
    assert r.status_code == 200
    try:
        st = o.get(f"/vb1/{f['session']}/state").json()
        assert st["colours"][f["rooms"]["Living room"]]["code"] == "M01" and st["use"]["whole"]["code"] == fx["board"]
        after = room(o, f, "Living room")
        assert after["vibe"] == before["vibe"] and [p["item_ref"] for p in after["products"]] == [p["item_ref"] for p in before["products"]]
    finally:
        o.post(f"/card1/{f['session']}/unheart", json={"key": "colour:M01"})


def test_book_shows_your_vibe_first_and_replacements(o, fx):
    b = o.get(f"/book2/{fx['beds3']['session']}/book").json()
    pages = b.get("pages") or b["book"]["pages"]
    loved = [p for p in pages if p["kind"] == "loved"]
    assert loved and loved[0]["title"].startswith("Your vibe · Whole home")
    labels = json.dumps(pages)
    assert "replaces Moonlight upholstered bed" in labels and "price" not in labels.lower() and "₹" not in labels


def test_tv_mirrors_the_vibe_board(o, fx):
    sid = fx["moonlight"]["session"]
    code = o.post(f"/present/{sid}/tv").json()["code"]
    tok = o.post("/public/tv/claim", json={"code": code}).json()["token"]
    st = lambda focus: (o.patch(f"/present/{sid}", json={"chapter": "indesign", "sub": "vibeboard", "focus": {"vb1": focus}}).raise_for_status(),
                        o.get("/public/tv/state", params={"token": tok}).json()["vb1"])[1]
    try:
        v = st({})
        assert v["mode"] == "rows" and v["sections"]
        first = v["sections"][0]
        v2 = st({"row": first["key"], "page": 0})
        assert v2["mode"] == "showall" and 0 < len(v2["boards"]) <= 25
        b = first["boards"][0]["code"]
        v3 = st({"board": b, "toast": "Living room now uses X"})
        assert v3["mode"] == "board" and v3["toast"] == "Living room now uses X" and v3["board"]["code"] == b
        assert o.get(f"/public/tv/media/{v3['board']['asset_id']}/card", params={"token": tok}).status_code == 200  # the TV may show exactly these pictures
        assert "price" not in json.dumps([v, v2, v3]).lower()
    finally:
        o.post(f"/present/{sid}/tv/end")


def test_vibe_search_usage_roles_and_masking(o, fx):
    d = o.get("/vb1/search", params={"q": "uitest"}).json()
    assert d["full"] is True
    d = o.get("/vb1/search", params={"q": "Japandi"}).json()
    assert d["results"] and d["results"][0]["title"] == "Japandi" and "usage" in d["results"][0]
    fd = client_for("frontdesk@vvinterio.test").get("/vb1/search", params={"q": "Japandi"}).json()
    assert fd["full"] is False
    for r in fd["results"]:
        for f in r["families"]:
            assert set(f) == {"family_id", "name", "phone"} and ("••••" in f["phone"] or not f["phone"])
    assert o.get("/vb1/search", params={"q": "sage"}).json()["count"] >= 1  # by colour / style words too


def test_speed_first_paint_and_detail(o):
    t = time.time()
    d = o.get("/vb1/boards").json()
    assert time.time() - t < 1.0
    code = d["sections"][0]["boards"][0]["code"]
    t = time.time()
    assert o.get(f"/vb1/boards/{code}").status_code == 200
    assert time.time() - t < 1.0


def test_usage_on_studio_cards_matches_vibe_search(o):
    u = o.get("/vb1/usage").json()["usage"]
    d = o.get("/vb1/search").json()
    for r in d["results"][:20]:
        codes = set(r["board_codes"]) | set(r["dupes"]) | {r["code"]}
        assert sum(u.get(c, 0) for c in codes) >= r["usage"]  # a family that chose two boards of one vibe counts once in search
        fams = {(f["family_id"]) for f in r["families"]}
        assert len(fams) <= r["usage"]
    assert client_for("consultant@vvinterio.test").get("/vb1/usage").status_code == 403
    assert client_for("consultant@vvinterio.test").get("/vb1/search").status_code == 403
    assert client_for("sales.manager@vvinterio.test").get("/vb1/usage").status_code == 200
    assert client_for("frontdesk@vvinterio.test").get("/vb1/usage").status_code == 200


def test_test_only_boards_never_in_search_or_usage(o, fx):
    u = o.get("/vb1/usage").json()["usage"]
    test = {b["code"] for b in db.boards.find({"$or": [{"test_only": True}, {"name": {"$regex": "^uitest", "$options": "i"}}]}, {"_id": 0, "code": 1})}
    assert fx["board"] in test and not (set(u) & test)
    for q in ("uitest", "Moonlight", fx["board"]):
        assert not [r for r in o.get("/vb1/search", params={"q": q}).json()["results"] if set(r["board_codes"]) & test or r["code"] in test]
