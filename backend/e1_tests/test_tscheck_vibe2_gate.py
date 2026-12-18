# V2.9 poster gate: a Home vibe board is visible only when its exact current render passed a whole-poster check
import inspect
import os
import sys

import pytest
from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv("/app/backend/.env")
DB = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
sys.path.insert(0, "/app/backend")
VID = "VB-tscheck-gate1"


@pytest.fixture()
def board():
    src = DB.vibe_boards.find_one({"status": "approved", "render.asset_id": {"$ne": None}}, {"_id": 0})
    assert src
    DB.vibe_boards.delete_one({"id": VID})
    DB.vibe_boards.insert_one({**src, "id": VID, "source_code": "tscheck-gate1", "poster_checked_at": None, "poster_checked_render": None})
    yield src["render"]["asset_id"]
    DB.vibe_boards.delete_one({"id": VID})


def visible(owner):
    return VID in {v["id"] for v in owner.get("/vibe/boards").json()["items"]}


def test_unchecked_hidden_then_checked_shown(owner, board):
    assert not visible(owner) and owner.get(f"/vibe/boards/{VID}").status_code == 404
    DB.vibe_boards.update_one({"id": VID}, {"$set": {"poster_checked_at": "2026-12-19T00:00:00+00:00", "poster_checked_render": board}})
    assert visible(owner) and owner.get(f"/vibe/boards/{VID}").status_code == 200


def test_rerender_clears_check(owner, board):
    DB.vibe_boards.update_one({"id": VID}, {"$set": {"poster_checked_at": "2026-12-19T00:00:00+00:00", "poster_checked_render": board}})
    DB.vibe_boards.update_one({"id": VID}, {"$set": {"render.asset_id": "tscheck-new-render"}})  # a new render id without a new check
    assert not visible(owner) and owner.get(f"/vibe/boards/{VID}").status_code == 404
    import vibe1_worker as W
    src = inspect.getsource(W)
    assert '"poster_checked_at": None, "poster_checked_render": None' in src and 'doc["poster_checked_at"] = doc["poster_checked_render"] = None' in src


def test_pack_exports_only_checked(owner, board):
    assert VID not in {b["id"] for b in owner.get("/vibe/pack").json()["boards"]}
    DB.vibe_boards.update_one({"id": VID}, {"$set": {"poster_checked_at": "2026-12-19T00:00:00+00:00", "poster_checked_render": board}})
    assert VID in {b["id"] for b in owner.get("/vibe/pack").json()["boards"]}


def test_req1545_non_source_rows_only_reviewed_ai_pictures():  # BC1c supersedes V2.9 room-board allowance
    import vibe1_compose as V
    rb = V.room_board_pics(DB)
    for vb in DB.vibe_boards.find({"status": "approved"}, {"_id": 0, "id": 1, "rows": 1}):
        for r in vb["rows"]:
            if r.get("source"):
                continue
            for p in r["pictures"]:
                q = DB.pictures.find_one({"id": p["picture_id"]}, {"_id": 0, "id": 1, "kind": 1, "ai_made": 1, "status": 1})
                assert V.row_pic_ok(q, rb), (vb["id"], p["picture_id"])
