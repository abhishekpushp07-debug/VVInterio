# MBR4 acceptance (read-only; never toggles paid switches, never decides boards, never generates)
import asyncio
import json
import os
import sys

import pytest

from conftest import client_for
from fm2_helpers import DB

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
REJECTED = {"MB-159", "MB-193", "MB-290", "MB-321", "MB-406"}


@pytest.fixture(scope="module")
def o():
    return client_for("owner@vvinterio.test")


def test_qa1_blocks_mbr4_calls():
    from dotenv import load_dotenv
    load_dotenv("/app/backend/.env")
    import mbr3_ai
    from core import AppError
    with pytest.raises(AppError) as e:
        asyncio.run(mbr3_ai.guard("mbr4"))
    assert e.value.status == 423 and "QA1" in e.value.message


def test_shared_cap_spend_and_held(o):
    h = o.get("/mb23/held").json()
    s = h["mbr3"]
    assert s["cap_inr"] >= 1500 and s["spent_inr"] <= s["cap_inr"] and s["images"] >= 239  # scoped to MBR4: the shared total only grows with later phases
    assert s["phases"]["mbr4"] == {"spent_inr": 616.0, "calls": 100, "images": 100}
    assert round(sum(x["spent_inr"] for x in s["phases"].values()), 2) == s["spent_inr"]  # the shared total is the sum of every phase
    assert h["held"] - DB.mbr2_held.count_documents({"source": "MBR6"}) <= 34 and h["failed"] == []  # scoped to MBR4: later phases rescue more


def test_switches_off(o):
    sw = o.get("/paid-ai").json()["switches"]
    assert sw["mbr3"] is False and sw["mbr4"] is False


def test_review_phase_mbr4(o):
    r = o.get("/mb23/review", params={"phase": "MBR4"}).json()
    assert r["rounds"] == [{"round": 1, "approved": 30, "rejected": 5}]
    for c in REJECTED:
        b = DB.boards.find_one({"code": c}, {"mb23_status": 1, "hidden": 1, "mb23_review": 1})
        assert b["mb23_status"] == "rejected" and b["hidden"] is True and b["mb23_review"]["reason"], c


def test_mbr4_boards_credited_and_visible(o):
    bs = list(DB.boards.find({"mbr4": "rescued", "mb23_status": "approved"}, {"code": 1, "mb23_credits": 1}))
    assert len(bs) + DB.boards.count_documents({"mbr4": "rescued", "mbr6": {"$regex": "^held"}}) == 30  # MBR6 held some for a truth fix
    ai = {p["id"] for p in DB.pictures.find({"source": "AI (Gemini)"}, {"id": 1})}
    n = 0
    for b in bs:
        for c in b["mb23_credits"]:
            if c.get("picture_id") in ai:
                n += 1
                assert c["name"] in ("AI-made picture · VV Interio", "AI-made for VV Interio") and c["source"] == "AI (Gemini)", b["code"]  # MBR6 may place VIBE AI photos
    assert n >= 30
    lib = {x["code"] for x in o.get("/families/efa12c7b5c58/posters").json()["posters"] if x.get("collection") == "Board library"}
    assert {b["code"] for b in bs} <= lib and not lib & REJECTED and len(lib) + DB.boards.count_documents({"mbr6": {"$regex": "^held"}}) >= 415  # MBR6 held boards leave the library


def test_footer_number_not_doubled():
    from dotenv import load_dotenv
    load_dotenv("/app/backend/.env")
    import posters
    assert posters.board_number("MB-063") == "MB-063" and posters.board_number("E09") == "MB-E09"


def test_mb287_retitled_and_rendered():
    b = DB.boards.find_one({"code": "MB-287"}, {"name": 1, "name_was": 1})
    assert b["name"] == "Pondy French Quarter" and b["name_was"] == "Pondicherry French Quarter"
    assert DB.poster_renders.find_one({"board_code": "MB-287", "outdated": {"$ne": True}})


def test_pack_v11_add_only():
    from dotenv import load_dotenv
    load_dotenv("/app/backend/.env")
    import prod_pack
    p = prod_pack.read_pack()
    assert p["version"] >= 11 and [f["code"] for f in p["fixes"]][:1] == ["MB-002"]  # v12 (FOOT1) builds on v11; v15 adds the M5.7h fixes
    d = json.load(open("/app/memory/product/mbr4/pack_diff_v10_v11.json"))
    assert all(v["removed"] == 0 == v["changed"] for v in d.values()) and d["boards"]["added"] == 30
    g = json.load(open("/app/memory/product/mbr2/guard_diff_mbr4_before_mbr4_after.json"))
    assert g["approved"] == 0 == g["non_library"] and g["approved_now"] >= 415
