# VIBE1 VB1: composer invariants over the stored vibe boards + coverage API rights
import os

import httpx
import pytest
from conftest import BASE
from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv("/app/backend/.env")
DB = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
import sys  # noqa: E402
sys.path.insert(0, "/app/backend")
import vibe1_compose as V  # noqa: E402


@pytest.fixture(scope="module")
def VBS():
    return list(DB.vibe_boards.find({"status": {"$ne": "source_held"}}, {"_id": 0}))  # MBR6: boards whose room board is Held are kept aside


def test_one_vibe_board_per_approved_board(VBS):
    codes = {b["code"] for b in DB.boards.find({"collection": "Board library", "mb23_status": "approved", "hidden": {"$ne": True}}, {"code": 1})}
    assert {v["source_code"] for v in VBS} == codes and len(VBS) == len(codes)


def test_source_held_only_for_held_room_boards():
    live = {b["code"] for b in DB.boards.find({"collection": "Board library", "mb23_status": "approved", "hidden": {"$ne": True}}, {"code": 1})}
    assert not [v["id"] for v in DB.vibe_boards.find({"status": "source_held"}, {"id": 1, "source_code": 1}) if v["source_code"] in live]


def test_composed_boards_meet_the_rules(VBS):
    for v in VBS:
        if v["status"] == "source_held":  # MBR6: room board Held → vibe board hidden, restorable
            continue
        if v["status"] in ("needs_more_rooms",):
            assert len(v["rows"]) < V.MIN_ROOMS or not v["rows"] or v["missing_rooms"]
            continue
        b = DB.boards.find_one({"code": v["source_code"]}, {"_id": 0, "name": 1, "story": 1, "mood_words": 1, "mb23_credits": 1, "poster_pool": 1})
        assert v["title"] == b["name"] and v["story"] == b.get("story") and v["mood_words"] == (b.get("mood_words") or [])
        assert len(v["rows"]) >= 4 and v["rows"][0]["source"] and v["rows"][0]["room"] == v["source_room"]
        own = {x.get("picture_id") for x in b.get("mb23_credits") or []} | set(b.get("poster_pool") or [])
        assert all(p["picture_id"] in own for p in v["rows"][0]["pictures"])  # the source room shows the board's own pictures
        ids = [p["picture_id"] for r in v["rows"] for p in r["pictures"]]
        assert len(ids) == len(set(ids))  # each picture once
        for r in v["rows"]:
            assert 1 <= len(r["pictures"]) <= 2
            for p in r["pictures"]:
                assert p["room_class"] in V.room_set(r["room"]) and p["credit"] and p["licence"] is not None and p["status"] in V.SHOWN
        others = [p for r in v["rows"][1:] for p in r["pictures"]]
        assert all(p["style"] in v["styles"] for p in others)


def test_needs_more_rooms_named_and_unpublished(owner, VBS):
    j = owner.get("/vibe/coverage").json()
    needs = [v for v in VBS if v["status"] == "needs_more_rooms"]
    assert len(j["needs_more_rooms"]) == len(needs) and all(x["missing_rooms"] for x in j["needs_more_rooms"])
    assert sum(v for k, v in j["counts"].items() if k != "source_held") == len(VBS)  # MBR6: held room boards' vibe boards are kept aside
    assert not any(v.get("review") and v["review"].get("decision") == "approved" for v in needs)


def test_usage_is_spread(VBS):
    from collections import Counter
    lead = Counter(r["pictures"][0]["picture_id"] for v in VBS if v["status"] != "needs_more_rooms" for r in v["rows"][1:])
    assert max(lead.values()) <= V.LEAD_CAP


def test_coverage_rights():
    assert httpx.get(f"{BASE}/vibe/coverage").status_code == 401
