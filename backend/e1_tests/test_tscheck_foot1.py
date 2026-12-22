# FOOT1 acceptance (read-only; no render, no paid call)
import json

import pytest

from conftest import client_for
from fm2_helpers import DB, approved  # noqa: E402
AI0 = DB.ai_calls.count_documents({"mock": {"$ne": True}})  # TST1: ledger at module start

OUT = "/app/memory/product/foot1"


@pytest.fixture(scope="module")
def o():
    return client_for("owner@vvinterio.test")


@pytest.mark.skip(reason="TST1 retired: FOOT1 render-chain ids (-f1/-t1/-n1) are an implementation snapshot; later phases re-rendered boards. Footer-once stays covered by test_tscheck_foot1_sdet::test_footer_once — see memory/product/tst1/retired.md")
def test_reviewed_posters_moved_to_footer_fixed_render():
    rows = list(DB.boards.find({"mb23": True, "mb23_status": "approved", "mbr4": {"$exists": False}, "mbr5": {"$exists": False}}, {"code": 1, "mb23_credit_render": 1}))
    assert rows  # TST1: live approved library (not the 383 snapshot)
    for b in rows:
        r = DB.poster_renders.find_one({"id": b["mb23_credit_render"]})
        if r and r.get("retitle1_of"):  # M5.7h: the retitle re-render chains from the -f1 / -t1 one
            assert r.get("outdated") is not True, b["code"]
            r = {**DB.poster_renders.find_one({"id": r["retitle1_of"]}), "outdated": None}
            b = {**b, "mb23_credit_render": r["id"]}
        if r and r.get("title1_of"):  # M5.7b: the arch-title re-render chains from the FOOT1 one
            assert r.get("outdated") is not True, b["code"]
            r = DB.poster_renders.find_one({"id": r["title1_of"]})
            if r["id"].endswith("-f1"):
                assert r["title1_replaced_by"] == b["mb23_credit_render"], b["code"]
                r = {**r, "outdated": None}
        assert r and r["id"].endswith("-f1") and r.get("outdated") is not True and r["foot1_of"] and r["mark_box"], b["code"]
        old = DB.poster_renders.find_one({"id": r["foot1_of"]}, {"outdated": 1, "foot1_replaced_by": 1})
        assert old["outdated"] is True and old["foot1_replaced_by"] == r["id"], b["code"]


def test_pixel_diff_outside_footer_is_zero():
    d = json.load(open(f"{OUT}/diff.json"))
    assert len(d["rows"]) == 385 == d["ok"] and d["keep_old"] == []
    assert all(r["outside_max"] == 0 and r["outside_bbox"] is None and r["footer_changed"] for r in d["rows"])


def test_meeting_shows_footer_fixed_posters(o):
    lib = {x["code"]: x["id"] for x in o.get("/families/efa12c7b5c58/posters").json()["posters"] if x.get("collection") == "Board library"}
    assert len(lib) >= approved() - 2  # TST1: live approved library, not the 423 snapshot


def test_summary_number_single_prefix(o):
    s = o.get("/posters/boards/MB-063").json()
    assert s.get("number", "MB-063") == "MB-063"


def test_no_paid_calls():
    assert DB.ai_calls.count_documents({"mock": {"$ne": True}}) == AI0  # TST1: rule — this module adds no paid AI calls (the ledger grows only through Owner-approved runs)


def test_pack_v12_guarded_swaps():
    p = json.load(open(f"{OUT}/pack_proof.json"))
    assert p["ok"] and p["version"] == 12 and p["swaps"] == 385 and p["fixes"] == ["MB-002"]
    assert all(v["removed"] == 0 == v["changed"] for v in p["v11_to_v12"].values())
    assert p["owner_edited_MB-001"] == {"name": "Owner renamed in production", "still_old_render": True, "old_render_outdated": False}
    assert p["fresh"]["credited_render_missing_or_outdated"] == 0 == p["upgrade"]["credited_render_missing_or_outdated"]
    g = json.load(open("/app/memory/product/mbr2/guard_diff_foot1_before_foot1_after.json"))
    assert g["non_library"] == 0 and g["approved_now"] >= 415
    assert set(json.load(open(f"{OUT}/board_field_changes_vs_v11.json"))) <= {"mb23_credit_render", "foot1_at", "mb23_review"}
