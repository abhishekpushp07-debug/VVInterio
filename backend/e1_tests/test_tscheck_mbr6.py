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
