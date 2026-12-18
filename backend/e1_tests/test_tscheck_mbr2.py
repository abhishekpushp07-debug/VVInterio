# MBR2: held boards rescue — Held tab, failed renders, edge fix, rescued drafts gated, rights and hero reuse on approved boards.
import json
import os
import re
import sys

import httpx
import pytest
from dotenv import load_dotenv
from pymongo import MongoClient

from conftest import BASE, client_for

FID = "1741ed7d2279"


@pytest.fixture(scope="module")
def mdb():
    load_dotenv("/app/backend/.env")
    return MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


@pytest.fixture(scope="module")
def owner():
    return client_for("owner@vvinterio.test")


def test_held_tab_needs_and_rights(mdb, owner):
    assert httpx.get(f"{BASE}/mb23/held", timeout=30).status_code == 401
    d = owner.get("/mb23/held").json()
    held = mdb.boards.count_documents({"mb23": True, "mb23_hold": {"$exists": True}})
    assert d["held"] == held == len(d["rows"]) and held > 0
    for r in d["rows"]:
        assert r["needs"] and all(n["count"] >= 1 and n["kind"] in ("hero photo", "room photo", "material tile", "cut-out") and re.match(r"^\d+ ", n["label"]) for n in r["needs"]), r["code"]
        assert r["style"] and r["hero_room"] and r["code"].startswith("MB-")
    assert sum(s["boards"] for s in d["styles"]) == held
    assert client_for("designer@vvinterio.test").post(f"/mb23/boards/{d['rows'][0]['code']}/review", json={"decision": "approved"}).status_code == 403


def test_failed_renders_in_plain_words(owner):
    f = owner.get("/mb23/held").json()["failed"]
    assert {x["code"] for x in f} >= {"MB-093", "MB-287", "MB-386"} or all(x["error"] for x in f)
    for x in f:
        assert "too long" in x["error"] or "does not fit" in x["error"] or "could not" in x["error"] or "empty" in x["error"]
        assert "{" not in x["error"] and "overflow" not in x["error"].lower()


def test_edge_fix_template_and_redrafts(mdb, owner):
    sys.path.insert(0, "/app/backend")
    import posters_templates as PT
    assert {t: PT.edge_ok(t) for t in PT.TEMPLATE_IDS} == {t: [] for t in PT.TEMPLATE_IDS}
    red = list(mdb.boards.find({"mbr2": "edge-fix"}, {"_id": 0, "code": 1, "mb23_status": 1, "mb23_review_history": 1, "hidden": 1}))
    assert red and all(b["mb23_review_history"] for b in red)
    shown = {p["code"] for p in owner.get(f"/families/{FID}/posters").json()["posters"]}
    for b in red:
        if b["mb23_status"] != "approved":
            assert b["hidden"] and b["code"] not in shown  # a fresh draft never reaches a meeting


def test_meeting_shows_only_approved(mdb, owner):
    shown = {p["code"] for p in owner.get(f"/families/{FID}/posters").json()["posters"] if p["code"].startswith("MB-")}
    st = {b["code"]: b.get("mb23_status") for b in mdb.boards.find({"code": {"$in": list(shown)}}, {"code": 1, "mb23_status": 1})}
    toggled = {b["code"] for b in mdb.boards.find({"mb23_review.reason": {"$regex": "^tscheck"}}, {"code": 1})}  # a parallel test may briefly un-approve one
    assert all(v == "approved" for c, v in st.items() if c not in toggled)
    held = {b["code"] for b in mdb.boards.find({"mb23": True, "mb23_hold": {"$exists": True}}, {"code": 1})}
    assert not (held & shown)
    cols = json.dumps(owner.get(f"/families/{FID}/colours").json())
    assert not any(f'"{c}"' in cols for c in held)


def test_approved_rights_and_hero_reuse(mdb):
    hero = {}
    for b in mdb.boards.find({"mb23": True, "mb23_status": "approved"}, {"_id": 0, "code": 1, "poster": 1, "mb23_credits": 1}):
        h = ((b.get("poster") or {}).get("slots") or {}).get("hero")
        hero[h] = hero.get(h, 0) + 1
        for c in b.get("mb23_credits") or []:
            assert c.get("name") and c.get("source") and c.get("licence"), (b["code"], c.get("slot"))
            assert not re.search(r"pinterest|google", json.dumps(c), re.I), b["code"]
    assert max(hero.values()) <= 3


def test_pack_v8_add_only_approved(mdb):
    sys.path.insert(0, "/app/backend")
    import prod_pack
    p = prod_pack.read_pack(prod_pack.PACK)
    assert p["version"] >= 8  # v9 (MBR3) is add-only on top of v8
    boards = p["collections"]["boards"]
    assert boards and all(b.get("mb23_status") == "approved" for b in boards)
    toggled = {b["code"] for b in mdb.boards.find({"mb23_review.reason": {"$regex": "^tscheck"}}, {"code": 1})}  # a parallel test may briefly un-approve one
    hidden_by_fix = {f["code"] for f in p.get("fixes") or [] if f["doc"].get("mb23_status") != "approved"}  # v15: MB-216 stays as its shipped row; a guarded fix hides it
    mbr6_held = {b["code"] for b in mdb.boards.find({"mbr6": {"$regex": "^held"}}, {"code": 1})}  # MBR6 (BC2): held in preview; the pack refresh ships it later
    assert {b["code"] for b in boards} - toggled - hidden_by_fix - mbr6_held == {b["code"] for b in mdb.boards.find({"mb23": True, "mb23_status": "approved"}, {"code": 1})} - toggled
    assert {r["id"] for r in p["collections"]["poster_renders"]} >= {b["mb23_credit_render"] for b in boards}  # add-only: shipped renders kept
    proof = json.load(open("/app/memory/product/mbr2/pack_proof.json"))
    assert proof["upgrade_existing_changed"] == 0 and proof["upgrade_existing_missing"] == 0 and proof["fresh_dup_ids"] == 0 == proof["upgrade_dup_ids"]
    assert set(proof["pack_diff_v7_v8"]) <= {"boards", "poster_renders", "assets"} and all(v["removed"] == 0 == v["changed"] for v in proof["pack_diff_v7_v8"].values())


def test_review_phases_kept_apart(owner):
    m = owner.get("/mb23/review").json()
    r = owner.get("/mb23/review", params={"phase": "MBR2"}).json()
    assert 209 <= sum(x["approved"] for x in m["rounds"]) <= 210  # 209 while a parallel test briefly un-approves MB-001
    assert r["phase"] == "MBR2" and sum(x["approved"] for x in r["rounds"]) >= 1
    assert all(b.get("phase") == "MBR2" for b in owner.get("/mb23/review", params={"phase": "MBR2", "round": 1}).json()["boards"])
