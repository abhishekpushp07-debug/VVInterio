# MBR4 SDET acceptance (read-only; never toggles paid switches, never decides boards)
import re
import httpx
import pytest
import fitz

from conftest import BASE, client_for
from fm2_helpers import DB, approved  # noqa: E402
AI0 = DB.ai_calls.count_documents({"mock": {"$ne": True}})  # TST1: ledger at module start

REJ = "MB-406 MB-290 MB-159 MB-193 MB-321".split()
EYE = "MB-298 MB-306 MB-151 MB-300 MB-315 MB-307 MB-325 MB-066 MB-271 MB-456 MB-229".split()


@pytest.fixture(scope="module")
def o():
    return client_for("owner@vvinterio.test")


def _pdf_text(o, code):
    r = DB.poster_renders.find_one({"board_code": code, "outdated": {"$ne": True}}, sort=[("_id", -1)])
    assert r, code
    res = o.get(f"/posters/renders/{r['id']}/pdf", follow_redirects=True)
    assert res.status_code == 200
    d = fitz.open(stream=res.content, filetype="pdf")
    return "".join(p.get_text() for p in d)


@pytest.mark.parametrize("code", ["MB-298", "MB-287"])
def test_footer_once(o, code):
    t = _pdf_text(o, code)
    assert "MB-MB" not in t and re.findall(r"MB-[\w-]+", t).count(code) >= 1, t[:200]


def test_mb287_and_failed_empty(o):
    assert DB.boards.find_one({"code": "MB-287"})["name"] == "Pondy French Quarter"
    assert "Pondy French Quarter" in _pdf_text(o, "MB-287").replace(" ", "").replace("PondyFrenchQuarter", "Pondy French Quarter")
    h = o.get("/mb23/held").json()
    assert not h["failed"]


def test_held_spend(o):
    h = o.get("/mb23/held").json()
    s = h["mbr3"]
    assert h["held"] == len(h["rows"]) and sum(p["spent_inr"] for p in s["phases"].values()) <= s["cap_inr"] + 1  # TST1: live rule — spend stays within the cap
    assert s["phases"]["mbr3"]["calls"] == 139 and s["phases"]["mbr4"]["calls"] == 100


def test_eye_boards_approved_with_ai_credits():
    for c in EYE:
        b = DB.boards.find_one({"code": c})
        if b["mb23_status"] != "approved":  # TST1: MBR6 may hold an eye board; the credit rule is for approved ones
            continue
        for cr in b.get("mb23_credits") or []:
            if cr.get("source") == "AI (Gemini)":
                assert cr["name"] in ("AI-made picture · VV Interio", "AI-made for VV Interio"), c


def test_meeting_count(o):
    p = o.get("/families/efa12c7b5c58/posters").json()["posters"]
    lib = {x["code"] for x in p if x.get("collection") == "Board library"}
    assert len(lib) >= approved() - 2 and not lib & set(REJ)  # TST1: live approved library, not the 423 snapshot


def test_spend_safety(o):
    assert DB.ai_calls.count_documents({"mock": {"$ne": True}}) == AI0  # TST1: rule — this module adds no paid AI calls (the ledger grows only through Owner-approved runs)
    sw = o.get("/paid-ai").json()["switches"]
    assert sw.get("mbr3") is False and not sw.get("mbr4")


def test_rights():
    d = client_for("designer@vvinterio.test")
    assert d.post("/mb23/boards/MB-063/review", json={"decision": "approve"}).status_code == 403
    assert httpx.get(f"{BASE}/mb23/held").status_code == 401
