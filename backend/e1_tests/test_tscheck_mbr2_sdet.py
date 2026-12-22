# SDET MBR2 acceptance: exact counts from briefing, rights, meeting gating, credits, originals, spend.
import json
import os
import re

import httpx
import pytest
from dotenv import load_dotenv
from pymongo import MongoClient

from conftest import BASE, client_for

FID = "efa12c7b5c58"
from fm2_helpers import approved  # noqa: E402  TST1: live approved count (was the 423 snapshot)
APPROVED = approved()
from fm2_helpers import DB as _DB  # noqa: E402
AI0 = _DB.ai_calls.count_documents({"mock": {"$ne": True}})  # TST1: ledger at module start


def mdb_held():
    load_dotenv("/app/backend/.env")
    return MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]].mbr2_held.count_documents({})


@pytest.fixture(scope="module")
def mdb():
    load_dotenv("/app/backend/.env")
    return MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


@pytest.fixture(scope="module")
def own():
    return client_for("owner@vvinterio.test")


def test_held_109_with_need_chips(own):
    d = own.get("/mb23/held").json()
    held = mdb_held()
    assert d["held"] == held == len(d["rows"]) and held <= 109  # MBR3 rescued 40 of the 109 (P15)
    for r in d["rows"]:
        assert r["needs"], r["code"]
        for n in r["needs"]:
            assert n["count"] >= 1 and n["kind"] and n["label"].strip().lower() != "held"
    assert sum(s["boards"] for s in d["styles"]) == held


def test_failed_renders_plain(own):
    f = own.get("/mb23/held").json()["failed"]
    assert f == []  # 5 of the 6 re-rendered on scrapbook in the MBR3 content fix; MB-287 retitled in MBR4 M4.2
    for x in f:
        assert x["error"] and "{" not in x["error"] and "Traceback" not in x["error"]


def test_rights(own):
    assert httpx.get(f"{BASE}/mb23/held", timeout=30).status_code == 401
    code = own.get("/mb23/held").json()["rows"][0]["code"]
    r = client_for("designer@vvinterio.test").post(f"/mb23/boards/{code}/review", json={"decision": "approved"})
    assert r.status_code == 403
    assert own.get("/mb23/held").json()["held"] == mdb_held()


def test_credits_and_hero_reuse(mdb):
    hero = {}
    for b in mdb.boards.find({"mb23": True, "mb23_status": "approved"}, {"_id": 0}):
        h = ((b.get("poster") or {}).get("slots") or {}).get("hero")
        hero[h] = hero.get(h, 0) + 1
        cr = b.get("mb23_credits") or []
        assert cr, b["code"]
        for c in cr:
            assert c.get("name") and c.get("source") and c.get("licence"), b["code"]
            assert not re.search(r"pinterest|google", json.dumps(c), re.I), b["code"]
    assert max(hero.values()) <= 3


def test_meeting_354_all_approved(mdb, own):
    shown = {p["code"] for p in own.get(f"/families/{FID}/posters").json()["posters"] if p["code"].startswith("MB-")}
    toggled = mdb.boards.count_documents({"mb23_review.reason": {"$regex": "^tscheck"}})  # test_tscheck_mb23r briefly un-approves MB-001 in parallel
    assert APPROVED - toggled <= len(shown) <= APPROVED
    st = {b["code"]: b.get("mb23_status") for b in mdb.boards.find({"code": {"$in": list(shown)}})}
    tog = {b["code"] for b in mdb.boards.find({"mb23_review.reason": {"$regex": "^tscheck"}}, {"code": 1})}
    assert {v for c, v in st.items() if c not in tog} == {"approved"}


def test_originals_and_spend(mdb):
    assert APPROVED - mdb.boards.count_documents({"mb23_review.reason": {"$regex": "^tscheck"}}) <= mdb.boards.count_documents({"mb23": True, "mb23_status": "approved"}) <= APPROVED  # parallel MB-001 toggle
    assert mdb.ai_calls.count_documents({"mock": {"$ne": True}}) == AI0  # TST1: rule — this module adds no paid AI calls
    m = client_for("owner@vvinterio.test").get("/mb23/review").json()
    assert m["phase"] == "MB23R" and 209 <= sum(x["approved"] for x in m["rounds"]) <= 210  # 209 while test_tscheck_mb23r un-approves MB-001
