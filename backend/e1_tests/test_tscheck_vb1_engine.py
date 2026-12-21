"""VB1 engine answer keys (pockets 10–13): Whole home spreads by room fit; a room board beats Whole home; a hearted product replaces the board's
product of the same category in THAT room only (3 hearted beds in 3 bedrooms); untick stays per room. Own run copies (exact IDs), dropped after. 0 paid calls."""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import arun, client_for  # noqa: E402
import uitest_vb1_fixture as fxm  # noqa: E402
from uitest_card1_fixture import db  # noqa: E402

KEY = {  # the answer key: room → {category: board item} from the Moonlight whole-home vibe
    "Living room": {"sofa": "Moonlight curved sofa", "light": "Moonlight paper pendant", "rug": "Moonlight jute rug"},
    "Dining": {"dining table": "Moonlight oak dining table", "light": "Moonlight paper pendant", "rug": "Moonlight jute rug"},
    **{b: {"bed": fxm.MOON_BED, "bedside": "Moonlight bedside table", "light": "Moonlight paper pendant", "rug": "Moonlight jute rug"} for b in fxm.BEDROOMS},
}


@pytest.fixture(scope="module")
def o():
    return client_for("owner@vvinterio.test")


@pytest.fixture(scope="module")
def fx(o):
    f = fxm.make(o, own="T")
    yield f
    db.boards.delete_many({"code": "UVB1LT", "test_only": True})
    fxm.drop(f)


def vibe_rows(plan):
    return {r["name"]: {p["category"]: p for p in r["products"] if p["source"] in ("vibe", "hearted", "skipped")} for r in plan["rooms"]}


def check_key(rows, key, hearted=None):
    """→ list of broken (room, category) against the answer key; hearted = {room: hearted title} for beds."""
    bad = []
    for room, cats in key.items():
        got = rows[room]
        for c, item in cats.items():
            p = got.get(c)
            if c == "bed" and hearted and room in hearted:
                ok = p and p["source"] == "hearted" and p["title"].lower() == hearted[room].lower() and p.get("replaces") == item
            else:
                ok = p and p["source"] == "vibe" and p["board_item"] == item
            if not ok:
                bad.append((room, c, p and (p["source"], p.get("board_item") or p["title"])))
        extra = {c for c, p in got.items() if p["source"] == "vibe"} - set(cats)
        bad += [(room, c, "not in the key") for c in extra]
    return bad


def test_moonlight_whole_home_spreads_by_room_fit(o, fx):
    d = o.get(f"/roomplan/{fx['moonlight']['session']}").json()
    assert all(r["vibe"] and r["vibe"]["whole_home"] and r["vibe"]["key"] == f"board:{fx['board']}" for r in d["rooms"])
    assert check_key(vibe_rows(d), KEY) == []


def test_three_hearted_beds_each_replace_only_their_room(o, fx):
    rows = vibe_rows(o.get(f"/roomplan/{fx['beds3']['session']}").json())
    hearted = {room: f"uitest Hearted bed {n}" for n, room in enumerate(fxm.BEDROOMS, 1)}
    assert check_key(rows, KEY, hearted) == []
    assert rows["Master bedroom"]["bed"]["label"] == "You chose ♥"


def test_bed_hearted_in_master_only_keeps_moonlight_bed_elsewhere(o, fx):
    f = fx["moonlight"]
    fxm.heart_bed(o, f, "Master bedroom", 9, fx["pic"])
    try:
        rows = vibe_rows(o.get(f"/roomplan/{f['session']}").json())
        assert check_key(rows, KEY, {"Master bedroom": "uitest Hearted bed 9"}) == []
    finally:
        assert o.post(f"/card1/{f['session']}/unheart", json={"key": "specific:uvb1-bed-9"}).status_code == 200
    assert check_key(vibe_rows(o.get(f"/roomplan/{f['session']}").json()), KEY) == []


def test_room_board_beats_whole_home_and_undo_restores(o, fx):
    f = fx["moonlight"]
    db.boards.delete_many({"code": "UVB1LT"})
    db.boards.insert_one({"id": "uitest-vb1-lagoon-t", "code": "UVB1LT", "name": "uitest Lagoon", "hidden": True, "test_only": True, "status": "hidden", "collection": "uitest",
                          "furniture": ["Lagoon low sofa", "Lagoon cane coffee table"], "lighting": [], "decor": []})
    r = o.post(f"/card1/{f['session']}/heart", json={"key": "board:UVB1LT", "kind": "board", "title": "uitest Lagoon", "rooms": [f["rooms"]["Living room"]], "look": True, "planner": "vb1"})
    assert r.status_code == 200, r.text
    d = o.get(f"/roomplan/{f['session']}").json()
    rows = vibe_rows(d)
    living = next(x for x in d["rooms"] if x["name"] == "Living room")
    assert living["vibe"]["key"] == "board:UVB1LT" and not living["vibe"]["whole_home"]
    assert {c: p["board_item"] for c, p in rows["Living room"].items()} == {"sofa": "Lagoon low sofa", "coffee table": "Lagoon cane coffee table"}
    assert check_key(rows, {k: v for k, v in KEY.items() if k != "Living room"}) == []
    assert o.post(f"/card1/{f['session']}/unheart", json={"key": "board:UVB1LT"}).status_code == 200  # Undo of "Use this vibe" for Living
    assert check_key(vibe_rows(o.get(f"/roomplan/{f['session']}").json()), KEY) == []


def test_untick_rug_in_living_only(o, fx):
    f = fx["moonlight"]
    living = f["rooms"]["Living room"]
    o.post(f"/roomplan/{f['session']}/skip", json={"room_id": living, "category": "rug"})
    try:
        rows = vibe_rows(o.get(f"/roomplan/{f['session']}").json())
        assert rows["Living room"]["rug"]["label"] == "Not included"
        assert all(rows[r]["rug"]["source"] == "vibe" for r in ("Dining", *fxm.BEDROOMS))
    finally:
        o.post(f"/roomplan/{f['session']}/tick", json={"room_id": living, "category": "rug"})


def test_whole_home_of_a_real_vibe_uses_its_room_boards():
    import roomplan
    import vb1
    v = next(v for v in arun(vb1.merged(force=True)) if v["source"] == "inspirational" and any("bedroom" in b["room"].lower() for b in v["boards"])
             and any(b["room"].lower().startswith("living") for b in v["boards"]))
    first = v["boards"][0]["code"]
    b = db.boards.find_one({"code": first}, {"_id": 0})
    bed = arun(roomplan.vibe_texts(b, "Master bedroom", True))
    liv = arun(roomplan.vibe_texts(b, "Living room", True))
    import taxonomy as tx
    assert all(vb1.fits(tx.of(t), "Master bedroom") for _, t in bed) and all(vb1.fits(tx.of(t), "Living room") for _, t in liv)
    codes = {c for c, _ in bed + liv}
    assert codes <= {x["code"] for x in v["boards"]}


def test_pre_vb1_vibe_keeps_the_exact_sel1_reading(o, fx):
    """A board chosen before VB1 (no planner stamp) reads its own furniture + lighting list, unfiltered, never borrowing from the vibe's other
    room boards; a new 'Use this vibe' choice for that room moves it to the VB1 planner."""
    f = fx["beds3"]
    living = f["rooms"]["Living room"]
    b = db.boards.find_one({"code": "MB-010"}, {"_id": 0, "furniture": 1, "lighting": 1, "room_items": 1})
    r = o.post(f"/card1/{f['session']}/heart", json={"key": "board:MB-010", "kind": "board", "title": "Japandi", "rooms": [living], "look": True})
    assert r.status_code == 200
    rows = db.card1_selections.find_one({"family_id": f["family"], "room_id": living, "key": "board:MB-010"}, {"_id": 0})
    assert "planner" not in rows
    room = next(x for x in o.get(f"/roomplan/{f['session']}").json()["rooms"] if x["id"] == living)
    vibe = [p for p in room["products"] if p.get("board")]
    own = (b.get("room_items") or {}).get("Living room") or (b["furniture"] or []) + (b["lighting"] or [])
    assert {p["board_item"] for p in vibe} <= set(own) and "Platform bed" in {p["board_item"] for p in vibe}  # SEL1 reading: its own list, unfiltered (a bed in Living)
    assert {p["board"] for p in vibe} == {"MB-010"} and all(p["item_ref"].startswith("board:MB-010:") for p in vibe)
    r = o.post(f"/card1/{f['session']}/heart", json={"key": "board:MB-010", "kind": "board", "title": "Japandi", "rooms": [living], "look": True, "planner": "vb1"})
    assert r.status_code == 200
    assert db.card1_selections.find_one({"family_id": f["family"], "room_id": living, "key": "board:MB-010"}, {"_id": 0})["planner"] == "vb1"
    room = next(x for x in o.get(f"/roomplan/{f['session']}").json()["rooms"] if x["id"] == living)
    import taxonomy as tx
    import vb1
    assert all(vb1.fits(tx.of(p["board_item"]), "Living room") for p in room["products"] if p.get("board") and tx.of(p["board_item"]))
    assert "Platform bed" not in {p.get("board_item") for p in room["products"]}
    assert o.post(f"/card1/{f['session']}/unheart", json={"key": "board:MB-010"}).status_code == 200


def test_plain_fixture_run_restores_clean_state_same_ids(o, fx):
    f = fx["moonlight"]
    living = f["rooms"]["Living room"]
    o.post(f"/card1/{f['session']}/heart", json={"key": "board:MB-010", "kind": "board", "title": "Japandi", "rooms": [living], "look": True, "planner": "vb1"})
    o.post(f"/roomplan/{f['session']}/skip", json={"room_id": living, "category": "rug"})
    fxm.heart_bed(o, fx["beds3"], "Master bedroom", 7, fx["pic"])
    assert check_key(vibe_rows(o.get(f"/roomplan/{f['session']}").json()), KEY) != []
    fxm.restore(o, fx)
    assert check_key(vibe_rows(o.get(f"/roomplan/{f['session']}").json()), KEY) == []
    hearted = {room: f"uitest Hearted bed {n}" for n, room in enumerate(fxm.BEDROOMS, 1)}
    assert check_key(vibe_rows(o.get(f"/roomplan/{fx['beds3']['session']}").json()), KEY, hearted) == []
    assert db.present_sessions.find_one({"id": f["session"]}, {"_id": 0, "id": 1})  # same IDs
