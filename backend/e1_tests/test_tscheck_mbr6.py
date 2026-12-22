"""BC2 / MBR6 tscheck: mbr6 AI path never spends under tests (own switch/ledger/₹800 cap); no approved room board shows a known-rejected picture;
every MBR6 change is logged with old/new pictures and the old render, and is restorable; boards held by MBR6 are hidden drafts with needs."""
import asyncio
import os
import sys

import pytest

sys.path.insert(0, "/app/backend")
__import__("dotenv").load_dotenv("/app/backend/.env")
import vibe1_compose as V  # noqa: E402

D = V.db()


def test_mbr6_switch_listed_and_off(owner):
    sw = owner.get("/paid-ai").json()["switches"]
    assert sw["mbr6"] is False and not any(sw[k] for k in ("vibe2", "vibe3", "mbr3", "mbr4", "mbr5"))


def test_mbr6_guard_refuses_under_tests():
    import mbr6_ai as A
    from core import AppError
    assert os.environ.get("VV_TESTS") == "1"
    with pytest.raises(AppError) as e:
        asyncio.run(A.guard())
    assert "MBR6" in str(getattr(e.value, "detail", e.value))


def test_mbr6_ledger_and_cap():
    import mbr6_ai as A
    assert (A.KIND, A.SWITCH, A.CAP_INR) == ("mbr6_image", "mbr6", 800.0)
    assert sum(x.get("cost_inr", 0) for x in D.ai_calls.find({"kind": "mbr6_image"})) <= 800


def _shown(b):
    r = D.poster_renders.find_one({"id": b.get("mb23_credit_render")}, {"_id": 0, "used": 1}) or {}
    return {v[8:] for v in (r.get("used") or {}).values() if v.startswith("picture:")}


def test_no_known_rejected_picture_on_approved_room_boards():
    vo = {x["picture_id"] for x in D.vibe_rejects.find({"vibe_id": "*", "scope": "vibe_only"}, {"_id": 0, "picture_id": 1})}
    bad = {x["picture_id"] for x in D.vibe_rejects.find({"vibe_id": "*", "scope": {"$ne": "vibe_only"}}, {"_id": 0, "picture_id": 1})}
    bad |= {p["id"] for p in D.pictures.find({"status": "Rejected"}, {"_id": 0, "id": 1})} - vo  # REQ-1589: room boards exclude only `all`
    hits = [(b["code"], sorted(_shown(b) & bad)) for b in D.boards.find({"collection": "Board library", "mb23_status": "approved"}, {"_id": 0, "code": 1, "mb23_credit_render": 1})
            if _shown(b) & bad]
    assert not hits, hits[:5]


def test_changes_logged_and_restorable():
    n = 0
    for c in D.mbr6_changes.find({"kind": {"$in": ["replace", "cap", "held_done"]}}, {"_id": 0}):
        assert c["old"].get("poster") and c["old"].get("mb23_credit_render") is not None or c["kind"] == "held_done"
        assert all(x.get("new_picture") and x.get("reason") for x in c["changes"])
        n += 1
    assert n > 0


def test_held_boards_hidden_with_needs():
    for b in D.boards.find({"mbr6": "held:flaw"}, {"_id": 0, "code": 1, "mb23_status": 1, "hidden": 1, "mbr6_needs": 1, "mb23_hold": 1}):
        assert b["mb23_status"] == "draft" and b["hidden"] is True and b["mbr6_needs"] and b["mb23_hold"].startswith("MBR6")


def test_bc2b_rejection_scope():  # REQ-1589: every rejection has a scope; vibe posters keep excluding both
    assert D.vibe_rejects.count_documents({"scope": {"$nin": ["all", "vibe_only"]}}) == 0
    assert D.vibe_rejects.count_documents({"scope": "vibe_only"}) > 0
    vo = {x["picture_id"] for x in D.vibe_rejects.find({"vibe_id": "*", "scope": "vibe_only"}, {"_id": 0, "picture_id": 1})}
    shown = {p["picture_id"] for v in D.vibe_boards.find({"status": "approved"}, {"_id": 0, "rows": 1}) for r in v["rows"] for p in r["pictures"]}
    assert not shown & vo
    for c in D.mbr6_changes.find({"kind": "restore_tierb"}, {"_id": 0}):
        assert c["old"].get("poster") and all(x.get("reason") for x in c["changes"])


def test_bc2c_mbr6b_switch_ledger_cap_and_never_under_tests():  # BC2c: portrait / square AI on its own switch, ledger and ₹800 cap
    import asyncio
    import mbr6b_ai
    import paid_ai
    assert (mbr6b_ai.KIND, mbr6b_ai.SWITCH, mbr6b_ai.CAP_INR) == ("mbr6b_image", "mbr6b", 800.0) and "mbr6b" in paid_ai.FEATURES
    sw = D.paid_ai_switch.find_one({"id": "owner"}) or {}
    assert not any(sw.get(k) for k in ("vibe2", "vibe3", "mbr3", "mbr4", "mbr5", "mbr6", "mbr6b"))
    spent = sum(c["cost_inr"] for c in D.ai_calls.find({"kind": "mbr6b_image"}, {"cost_inr": 1}))
    assert spent <= 800.0
    n = D.ai_calls.count_documents({"mock": {"$ne": True}})
    try:
        asyncio.run(mbr6b_ai.gen("x", "test"))
        raise AssertionError("mbr6b ran under tests")
    except Exception as e:  # noqa: BLE001
        assert "never made under tests" in str(e)
    assert D.ai_calls.count_documents({"mock": {"$ne": True}}) == n


def test_bc2c_checks_and_blocks():  # BC2c: room-board review passes stored per render; a board block never fills that board's slots
    assert D.mbr6_checks.count_documents({"by": "tester iteration_86–92"}) >= 200
    for b in D.boards.find({"mbr6_block": {"$exists": True}, "mb23_status": "approved"}, {"_id": 0, "code": 1, "mbr6_block": 1, "mb23_credit_render": 1}):
        used = set(((D.poster_renders.find_one({"id": b["mb23_credit_render"]}, {"used": 1}) or {}).get("used") or {}).values())
        assert not used & {x["ref"] for x in b["mbr6_block"]}, b["code"]


def test_bc2c_render_bookkeeping():  # BC2c (MB-038 / MB-271): no live render newer than the board's poster; an approved board credits its current poster's render
    for b in D.boards.find({"collection": "Board library", "mb23": True}, {"_id": 0, "code": 1, "poster": 1, "mb23_status": 1, "mb23_credit_render": 1}):
        pv = (b.get("poster") or {}).get("version") or 0
        assert not D.poster_renders.find_one({"board_code": b["code"], "version": {"$gt": pv}, "outdated": {"$ne": True}}), b["code"]
        if b.get("mb23_status") == "approved":
            assert (D.poster_renders.find_one({"id": b["mb23_credit_render"]}, {"version": 1}) or {}).get("version") == pv, b["code"]


def test_bc2c_queue_only_unchecked_current_renders():  # BC2c: the queue lists only boards changed or never passed, each with its CURRENT render
    import json
    q = json.load(open("/app/memory/product/mbr6/review_queue.json"))["rows"]
    passed = {(c["code"], c["render_id"]) for c in D.mbr6_checks.find({}, {"_id": 0})}
    for r in q:
        assert r["render_id"] and (r["board"], r["render_id"]) not in passed
        assert D.poster_renders.find_one({"id": r["render_id"], "outdated": {"$ne": True}}), r
