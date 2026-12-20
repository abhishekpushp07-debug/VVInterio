"""VB1 pockets 1–3: room-fit hook (category → room kinds; space name → kinds) and the source merge (every Inspirational board this environment
shows is either a vibe's room board or a collapsed duplicate; the counts are never hard-coded; boards are never altered). Read only, 0 paid calls."""
import hashlib
import json

from pymongo import MongoClient
from conftest import client_for

_E = __import__("dotenv").dotenv_values("/app/backend/.env")
__import__("os").environ.update({k: v for k, v in _E.items() if v is not None})
import vb1  # noqa: E402
db = MongoClient(_E["MONGO_URL"])[_E["DB_NAME"]]


def test_space_kinds_and_fits():
    assert vb1.space_kinds("Bedroom 2") == ["Bedroom"]
    assert vb1.space_kinds("Master bedroom")[0] == "Master bedroom"
    assert "Kids room" in vb1.space_kinds("Kids bedroom")
    assert vb1.space_kinds("Living & Dining") == ["Living", "Dining"]
    assert vb1.space_kinds("Common washroom") == ["Bathroom"]
    assert vb1.space_kinds("Storeroom XYZ") == []
    for space in ("Master bedroom", "Bedroom", "Kids bedroom", "Guest bedroom", "Parents bedroom"):
        assert vb1.fits("bed", space), space
    assert not vb1.fits("bed", "Living")
    assert vb1.fits("sofa", "Living & Dining") and vb1.fits("dining_table", "Living & Dining")
    assert not vb1.fits("not_a_category", "Living")


def _boards_sha():
    return hashlib.sha256(json.dumps(list(db.boards.find({}, {"_id": 0}).sort("code", 1)), sort_keys=True, default=str).encode()).hexdigest()


def test_merge_covers_every_shown_board_and_alters_nothing():
    before = _boards_sha()
    o = client_for("owner@vvinterio.test")
    d = o.get("/vb1/boards").json()
    assert _boards_sha() == before
    rows = [v for s in d["sections"] for v in s["boards"]]
    assert d["count"] == len(rows) and d["by_source"]["inspirational"] == sum(v["source"] == "inspirational" for v in rows)
    codes = [b["code"] for v in rows for b in v["boards"]] + [c for v in rows for c in v["dupes"]]
    assert len(codes) == len(set(codes))
    gallery, page = set(), 0
    while True:
        g = o.get("/inspiration/boards", params={"per": 120, "page": page}).json()
        got = g.get("boards") or g.get("items") or []
        gallery |= {b["code"] for b in got}
        if len(got) < 120:
            break
        page += 1
    assert gallery and gallery <= set(codes)  # every board the Inspirational tab shows is a room board or a collapsed duplicate
    for v in rows:
        rooms = [b["room"].lower() for b in v["boards"]]
        assert len(rooms) == len(set(rooms)) or v["source"] == "inspirational"
    assert "/api/vb1/boards" in o.get("/openapi.json").json()["paths"]
