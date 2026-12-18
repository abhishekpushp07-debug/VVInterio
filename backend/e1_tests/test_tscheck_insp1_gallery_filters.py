# INSP1 matrix: filters narrow and every board matches; jaipur search; no held/draft codes; signed-out 401.
import httpx
from conftest import BASE, client_for
from fm2_helpers import DB


def test_filters_match_and_search():
    o = client_for("owner@vvinterio.test")
    allr = o.get("/inspiration/boards", params={"per": 100}).json()
    assert 0 < allr["total"] <= DB.boards.count_documents({"mb23_status": "approved"})  # REL1: live — the gallery is the approved library boards with a render
    p = {"room": "Living room", "style": "Jaipur Pink City", "level": "royal", "per": 100}
    r = o.get("/inspiration/boards", params=p).json()
    assert 0 < r["total"] < allr["total"] and len(r["boards"]) == r["total"]
    for b in r["boards"]:
        assert b["room"] == "Living room" and b["style"] == "Jaipur Pink City" and b["level"] == "royal"
    j = o.get("/inspiration/boards", params={"q": "jaipur"}).json()
    assert 10 <= j["total"] <= 16


def test_no_hidden_codes_under_any_filter():
    o = client_for("owner@vvinterio.test")
    hidden = {b["code"] for b in DB.boards.find({"mb23_status": {"$in": ["held", "rejected", "draft"]}}, {"code": 1})}
    for params in ({}, {"q": "pondy"}, {"level": "royal"}, {"level": "minimal"}, {"level": "modern"}):
        r = o.get("/inspiration/boards", params={**params, "per": 100}).json()
        assert not (set(r["order"]) & hidden), params


def test_signed_out():
    with httpx.Client(base_url=BASE) as c:
        assert c.get("/inspiration/boards").status_code == 401
        assert c.get("/cards/rooms").status_code == 401
