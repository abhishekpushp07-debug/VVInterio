"""VB1 pockets 4–9 API: the old InDesign sub-tabs are a hidden Owner setting; board detail groups ("In this board" = own crops + seen products,
"Also in this vibe" = listed items with a look-alike / name tile); palettes carry colours only; flagged boards still work; the board file is never
altered; no prices; 'Use this vibe' state per room. 0 paid calls."""
import hashlib
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import client_for  # noqa: E402
from uitest_card1_fixture import db  # noqa: E402
import uitest_vb1_fixture as fxm  # noqa: E402


@pytest.fixture(scope="module")
def o():
    return client_for("owner@vvinterio.test")


@pytest.fixture(scope="module")
def rows(o):
    d = o.get("/vb1/boards").json()
    return {v["code"]: v for s in d["sections"] for v in s["boards"]}, d


def test_rows_and_counts_are_live(o, rows):
    by, d = rows
    keys = [s["key"] for s in d["sections"]]
    assert keys[0] == "whole" and keys[-1] == "palette" and "price" not in json.dumps(d).lower()
    assert d["by_source"]["inspirational"] == sum(1 for v in by.values() if v["source"] == "inspirational")
    assert all(s["count"] == len(s["boards"]) for s in d["sections"])


def test_settings_hidden_tabs_owner_only(o):
    assert o.get("/vb1/settings").json()["legacy_tabs"] in (False, True)
    fd = client_for("frontdesk@vvinterio.test")
    assert fd.patch("/vb1/settings", json={"legacy_tabs": True}).status_code == 403
    cur = o.get("/vb1/settings").json()["legacy_tabs"]
    assert o.patch("/vb1/settings", json={"legacy_tabs": not cur}).json()["legacy_tabs"] is (not cur)
    assert o.patch("/vb1/settings", json={"legacy_tabs": cur}).json()["legacy_tabs"] is cur


def _sha(aid):
    a = db.assets.find_one({"id": aid}, {"_id": 0, "sha256": 1, "variants": 1})
    return hashlib.sha256(json.dumps(a, sort_keys=True, default=str).encode()).hexdigest()


def test_detail_groups_and_board_unaltered(o, rows):
    by, _ = rows
    v = next(v for v in by.values() if v["source"] == "inspirational" and v["whole_home"])
    before = _sha(v["asset_id"])
    d = o.get(f"/vb1/boards/{v['code']}").json()
    assert _sha(v["asset_id"]) == before and d["board"]["large_url"].endswith("/large")
    assert d["in_board"] or d["also"]
    assert all(p["kind"] in ("listed", "seen") for p in d["in_board"]) and all(p["kind"] == "listed" for p in d["also"])
    assert all(p["asset_id"] for p in d["in_board"])  # own crops / seen products always have their picture
    assert all(p["how"] != "board picture" for p in d["also"])  # a whole board picture never stands in for a product
    assert "price" not in json.dumps(d).lower()
    assert {b["code"] for b in d["boards"]} == set(v["board_codes"])


def test_flagged_board_still_works(o):
    r = db.lib1_board_results.find_one({"flag": {"$nin": [None, ""]}, "board": {"$regex": "^MB-"}}, {"_id": 0, "board": 1})
    d = o.get(f"/vb1/boards/{r['board']}")
    if d.status_code == 404:
        pytest.skip("that flagged board is not on the Vibe Board in this environment")
    d = d.json()
    assert d["flag"] and all(p["kind"] == "seen" for p in d["in_board"]) and d["also"]


def test_palette_is_colours_only(o, rows):
    by, _ = rows
    p = next(v for v in by.values() if v["colours_only"])
    d = o.get(f"/vb1/boards/{p['code']}").json()
    assert d["vibe"]["palette"] and not d["in_board"] and not d["also"] and d["empty"] is None


def test_empty_board_message(o):
    db.boards.delete_many({"code": "UVB1E"})
    try:
        from vb1 import _cache
        db.boards.insert_one({"id": "uitest-vb1-empty", "code": "UVB1E", "name": "uitest Empty", "status": "approved", "collection": "Editorial", "test_only": True,
                              "furniture": [], "lighting": [], "decor": []})
        _cache.update(v=None)
        assert o.get("/vb1/boards/UVB1E").status_code == 404  # test-only boards never reach the Vibe Board
    finally:
        db.boards.delete_many({"code": "UVB1E"})


def test_use_this_vibe_state_per_room(o):
    f = fxm.make(o, own="S")
    try:
        sid, living = f["moonlight"]["session"], f["moonlight"]["rooms"]["Living room"]
        st = o.get(f"/vb1/{sid}/state").json()
        assert st["use"]["whole"]["code"] == f["board"] and {s["name"] for s in st["spaces"]} >= set(fxm.SPACES)
        r = o.post(f"/card1/{sid}/heart", json={"key": "board:MB-010", "kind": "board", "title": "Japandi", "rooms": [living], "look": True, "planner": "vb1"})
        assert r.status_code == 200
        st = o.get(f"/vb1/{sid}/state").json()
        assert st["use"][living]["code"] == "MB-010" and st["use"]["whole"]["code"] == f["board"] and st["use"][living]["planner"] == "vb1"
        assert o.post(f"/card1/{sid}/undo", json={"undo_id": r.json()["undo_id"]}).status_code == 200
        assert living not in o.get(f"/vb1/{sid}/state").json()["use"]
    finally:
        fxm.drop(f)


def test_openapi_lists_vb1(o):
    paths = o.get("/openapi.json").json()["paths"]
    assert {"/api/vb1/boards", "/api/vb1/boards/{code}", "/api/vb1/settings", "/api/vb1/{sid}/state"} <= set(paths)


def test_flag_note_is_true_for_the_board(o):
    d = o.get("/vb1/boards/MB-089").json()  # flagged, and the board reader saw nothing in its picture
    if not d.get("flag"):
        pytest.skip("MB-089 is not flagged in this environment")
    assert not d["in_board"] and d["flag_note"] == "This board's list doesn't match its picture; pieces are shown as listed."
    d = o.get("/vb1/boards/MB-004").json()
    if d.get("flag") and d["in_board"]:
        assert "above" in d["flag_note"]
