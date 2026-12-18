"""VIBE3 / BC1c tscheck: vibe3 AI path never spends under tests, own switch/ledger/cap; REQ-1545 AI-only non-source rows; source-flawed boards hidden."""
import asyncio
import os
import sys

import pytest

sys.path.insert(0, "/app/backend")
__import__("dotenv").load_dotenv("/app/backend/.env")
import vibe1_compose as V  # noqa: E402

D = V.db()


def test_vibe3_switch_listed_and_off(owner):
    sw = owner.get("/paid-ai").json()["switches"]
    assert sw["vibe3"] is False and sw["vibe2"] is False


def test_vibe3_guard_refuses_under_tests():
    import vibe3_ai as A
    from core import AppError
    assert os.environ.get("VV_TESTS") == "1"
    with pytest.raises(AppError) as e:
        asyncio.run(A.guard())
    assert "VIBE3" in str(getattr(e.value, "detail", e.value)) and "never made under tests" in str(getattr(e.value, "detail", e.value))


def test_vibe3_own_ledger_and_cap():
    import vibe2_ai
    import vibe3_ai as A
    assert (A.KIND, A.SWITCH, A.CAP_INR) == ("vibe3_image", "vibe3", 1500.0) and A.KIND != vibe2_ai.KIND
    spent = sum(x.get("cost_inr", 0) for x in D.ai_calls.find({"kind": "vibe3_image"}))
    assert spent <= 1500


def test_row_rule_ai_only():
    assert V.row_pic_ok({"id": "x", "kind": "ai", "status": "Approved"}, None)
    assert not V.row_pic_ok({"id": "x", "kind": "ai", "status": "Candidate"}, None)
    assert not V.row_pic_ok({"id": "x", "status": "Approved", "source": "Unsplash"}, {"x"})


def test_approved_boards_follow_rules():
    P = {p["id"]: p for p in D.pictures.find({}, {"_id": 0, "id": 1, "kind": 1, "ai_made": 1, "status": 1})}
    flawed = {x["vibe_id"] for x in D.vibe_source_flawed.find({}, {"_id": 0, "vibe_id": 1})}
    for vb in D.vibe_boards.find({"status": "approved"}, {"_id": 0, "id": 1, "rows": 1}):
        assert vb["id"] not in flawed
        for r in vb["rows"]:
            if not r.get("source"):
                assert all(V.row_pic_ok(P.get(x["picture_id"], {}), None) for x in r["pictures"]), (vb["id"], r["room"])
