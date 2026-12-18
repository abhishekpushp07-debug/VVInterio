# MOVE2 M1: "Where is this used" — read only, any staff, fast for busy pictures
import time


def test_busy_picture_lists_room_boards_fast(consultant):
    t = time.time()
    r = consultant.get("/move2/where/picture/514fe960ac6f")
    assert r.status_code == 200, r.text
    assert time.time() - t < 2.0
    d = r.json()
    assert d["used"] and d["counts"]["room_boards"] >= 7 and len(d["uses"]) >= 7
    assert all(u["where"] in ("Room board", "Vibe board", "Design", "Specific") or "code" in u for u in d["uses"])


def test_design_hero_picture_lists_design(owner):
    d = owner.get("/move2/where/picture/vv-b3c808ae-2f8").json()
    assert any(u["where"] == "Design" and u["id"] == "minimal-1" and u["as"] == "hero" for u in d["uses"])


def test_specific_item_lists_place_with_flat_count(owner):
    d = owner.get("/move2/where/specific/sp-275c3e22c993").json()
    sp = [u for u in d["uses"] if u["where"] == "Specific"]
    assert len(sp) == 1 and isinstance(sp[0]["flats"], int) and d["counts"]["specific_flats"] == sp[0]["flats"]


def test_board_and_missing(owner):
    assert owner.get("/move2/where/board/MB-001").status_code == 200
    assert owner.get("/move2/where/picture/nope-404").status_code == 404
    assert owner.get("/move2/where/thing/x").status_code == 422
