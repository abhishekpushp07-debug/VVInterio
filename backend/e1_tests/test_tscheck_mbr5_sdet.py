# MBR5 SDET acceptance (read-only; never toggles paid switches, never decides boards)
import httpx
import pytest

from conftest import BASE, client_for
from fm2_helpers import DB

REJ = {"MB-428", "MB-404", "MB-512", "MB-190", "MB-506", "MB-383", "MB-407", "MB-427", "MB-448", "MB-449", "MB-459", "MB-483", "MB-474", "MB-123"}  # + M5.7 full-resolution rejects


@pytest.fixture(scope="module")
def o():
    return client_for("owner@vvinterio.test")


def test_jrn910_held_spend(o):
    h = o.get("/mb23/held").json()
    s = h["mbr3"]
    assert h["held"] == 11 and not h["failed"]
    assert round(s["spent_inr"]) == 1984 and s["cap_inr"] == 2100
    assert [s["phases"][p]["calls"] for p in ("mbr3", "mbr4", "mbr5")] == [139, 100, 83]


def test_jrn912_counts(o):
    g = o.get("/inspiration/boards", params={"per": 1}).json()
    tog = DB.boards.count_documents({"mb23_review.reason": {"$regex": "^tscheck"}})  # mbr2_sdet may briefly un-approve one in parallel
    assert 423 - tog <= g["total"] <= 423 and not set(g["order"]) & REJ
    p = o.get("/families/1741ed7d2279/posters").json()["posters"]
    lib = {x["code"] for x in p if x.get("collection") == "Board library"}
    assert 423 - tog <= len(lib) <= 423 and not lib & REJ


def test_jrn911_ai_credit_text():
    for b in DB.boards.find({"mbr5": "rescued", "mb23_status": "approved"}, {"code": 1, "mb23_credits": 1}):
        for c in b.get("mb23_credits") or []:
            if c.get("source") == "AI (Gemini)":
                assert c["name"] == "AI-made picture · VV Interio", b["code"]


def test_jrn913_spend_safety(o):
    sw = o.get("/paid-ai").json()["switches"]
    assert sw.get("mbr3") is False and sw.get("mbr4") is False and sw.get("mbr5") is False
    assert DB.ai_calls.count_documents({}) == 1810


def test_review_rounds_and_rights(o):
    r = o.get("/mb23/review", params={"phase": "MBR5"}).json()
    assert r["rounds"] == [{"round": 1, "approved": 0, "rejected": 1}, {"round": 2, "approved": 3, "rejected": 1}, {"round": 3, "approved": 0, "rejected": 3}, {"round": 4, "approved": 5, "rejected": 7}, {"round": 5, "approved": 0, "rejected": 2}, {"round": 6, "approved": 1, "rejected": 0}]  # M5.7 moved 16 boards into rounds 3-4
    assert httpx.get(f"{BASE}/mb23/held").status_code == 401
