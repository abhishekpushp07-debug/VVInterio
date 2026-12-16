# MB23R: review decisions (Owner only, reason to reject), only approved library boards reach the meeting / colours / /library/boards, credits travel.
import json
import os
import re

import httpx
import pytest
from dotenv import load_dotenv
from pymongo import MongoClient

from conftest import BASE, client_for

FID = "1741ed7d2279"  # the suites' own Present test family
CODE = "tscheck-MB-1"


@pytest.fixture(scope="module")
def mdb():
    load_dotenv("/app/backend/.env")
    d = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    d.boards.replace_one({"code": CODE}, {"id": "tscheck-mb23r-1", "code": CODE, "name": "tscheck board", "type": "library", "mb23": True, "mb23_status": "draft", "hidden": True,
                         "style": "tscheck", "hero_room": "Living room", "level": "modern", "status": "concept",
                         "mb23_review": {"decision": "rejected", "reason": "tscheck", "round": 99, "by": "tscheck", "at": "2026-12-16T00:00:00Z"}}, upsert=True)  # reuse the one tscheck board
    yield d
    d.boards.update_one({"code": CODE}, {"$set": {"archived": True, "mb23_status": "rejected", "hidden": True, "mb23_review.decision": "rejected", "mb23_review.reason": "tscheck residue"}})  # archived, never deleted


@pytest.fixture(scope="module")
def owner():
    return client_for("owner@vvinterio.test")


def test_review_rules(mdb, owner):
    assert owner.post(f"/mb23/boards/{CODE}/review", json={"decision": "rejected"}).status_code == 400  # a reason is required
    assert client_for("designer@vvinterio.test").post(f"/mb23/boards/{CODE}/review", json={"decision": "approved"}).status_code == 403
    assert httpx.post(f"{BASE}/mb23/boards/{CODE}/review", json={"decision": "approved"}, timeout=30).status_code == 401
    r = owner.post(f"/mb23/boards/{CODE}/review", json={"decision": "rejected", "reason": "tscheck: off-style hero"})
    assert r.status_code == 200 and mdb.boards.find_one({"code": CODE})["hidden"] is True
    rv = owner.get("/mb23/review", params={"round": 99}).json()
    assert any(b["code"] == CODE and b["reason"] == "tscheck: off-style hero" for b in rv["boards"])
    lib = owner.get("/library/boards").json()
    assert CODE not in json.dumps(lib)
    assert owner.post(f"/mb23/boards/{CODE}/review", json={"decision": "approved"}).status_code == 200
    assert CODE in json.dumps(owner.get("/library/boards").json())  # approved → listed


def test_meeting_only_approved_with_credits(mdb, owner):
    ps = owner.get(f"/families/{FID}/posters").json()
    txt = json.dumps(ps)
    codes = set(re.findall(r'"code": "(MB-\d+)"', txt))
    # a parallel test may briefly un-approve one board with a "tscheck" reason (posters cache 60s); everything else must be approved
    toggled = {b["code"] for b in mdb.boards.find({"mb23_review.reason": {"$regex": "^tscheck"}, "code": {"$regex": "^MB-"}}, {"code": 1})}
    st = {b["code"]: b.get("mb23_status") for b in mdb.boards.find({"code": {"$in": list(codes - toggled)}}, {"code": 1, "mb23_status": 1})}
    assert codes and set(st.values()) == {"approved"}
    assert abs(mdb.boards.count_documents({"mb23": True, "mb23_status": "approved", "code": {"$regex": "^MB-"}}) - len(codes)) <= len(toggled)
    cols = json.dumps(owner.get(f"/families/{FID}/colours").json())
    bad = [c for c in set(re.findall(r'"(MB-\d+)"', cols)) if c not in toggled and (mdb.boards.find_one({"code": c}, {"mb23_status": 1}) or {}).get("mb23_status") != "approved"]
    assert not bad
    for p in (x for x in ps["posters"] if x["code"].startswith("MB-")):
        assert p["credits"] and all(c["licence"] for c in p["credits"])
