"""MB23R: board review, reject reason, credits, gating, toggle, rights, originals & spend."""
import os
import time
import httpx
from pymongo import MongoClient
from dotenv import dotenv_values
from conftest import BASE, client_for

ENV = dotenv_values("/app/backend/.env")
db = MongoClient(ENV["MONGO_URL"])[ENV["DB_NAME"]]
FAM = "efa12c7b5c58"
REJ = ["MB-010", "MB-057", "MB-098", "MB-170"]


def test_m1_review_rounds(owner):
    r = owner.get("/mb23/review")
    assert r.status_code == 200, r.text
    d = r.json()
    assert [x["round"] for x in d["rounds"]] == [1, 2, 3, 4, 5]
    assert sum(x["approved"] for x in d["rounds"]) == 210
    assert d["unreviewed"] == db.boards.count_documents({"mb23": True, "mb23_review": {"$exists": False}})  # MBR2 (P8) re-reviewed the edge-cut rejects and rescued held boards
    b = owner.get("/mb23/review?round=1").json()["boards"]
    assert 50 <= len(b) <= 60 and all("decision" in x and "asset_id" in x for x in b)  # MBR2 moved round-1 edge-cut rejects into its own rounds
    assert all(x["reason"] for x in b if x["decision"] == "rejected")


def test_m1_reject_requires_reason(owner):
    r = owner.post("/mb23/boards/tscheck-MB-1/review", json={"decision": "rejected"})
    assert r.status_code == 400, r.text
    r = owner.post("/mb23/boards/tscheck-MB-1/review", json={"decision": "rejected", "reason": "  "})
    assert r.status_code == 400, r.text


def test_m2_credits_and_palette(owner):
    ps = owner.get(f"/families/{FAM}/posters").json()["posters"]
    mb = [p for p in ps if p["code"].startswith("MB-")]
    assert mb
    for p in mb:
        assert p["credits"], p["code"]
        assert all(c.get("licence") for c in p["credits"]), p["code"]
        assert p["colours"] and all(c.get("name") for c in p["colours"]), p["code"]


def test_m3_gating(owner):
    ps = owner.get(f"/families/{FAM}/posters").json()["posters"]
    codes = {p["code"] for p in ps}
    mb = {c for c in codes if c.startswith("MB-")}
    approved = {b["code"] for b in db.boards.find({"mb23": True, "mb23_status": "approved"}, {"code": 1})}
    assert len(mb) == len(approved) >= 210, len(mb)  # 210 from MB23R + MBR2's rescued / edge-fixed approvals
    assert mb <= approved
    rejected = {b["code"] for b in db.boards.find({"mb23": True, "mb23_status": "rejected"}, {"code": 1})}
    assert not (rejected & codes) and not ({c for c in REJ if c in rejected} & codes)
    for path in (f"/families/{FAM}/colours", f"/families/{FAM}/inspiration", "/library/boards"):
        r = owner.get(path)
        assert r.status_code == 200, (path, r.text[:200])
        for c in REJ:
            if c in rejected:  # MBR2 fixed the edge cut on some of these and approved them again
                assert f'"{c}"' not in r.text, (path, c)
    drafts = [b["code"] for b in db.boards.find({"mb23": True, "mb23_status": "draft"}, {"code": 1}).limit(50)]
    assert not (set(drafts) & codes)


def test_m3_toggle_restores_exact(owner):
    code = "MB-001"
    keys = {"mb23_review": 1, "mb23_status": 1, "hidden": 1, "_id": 0}
    import json as _json
    heal = "/app/.vv_local/mb23r_toggle_snap.json"  # REL3: a killed run once left MB-001 rejected — the snapshot is on disk first, and healed next run
    if os.path.exists(heal):
        db.boards.update_one({"code": code}, {"$set": _json.load(open(heal))})
    snap = db.boards.find_one({"code": code}, keys)
    assert snap["mb23_status"] == "approved"
    os.makedirs(os.path.dirname(heal), exist_ok=True)
    _json.dump(snap, open(heal, "w"))
    try:
        r = owner.post(f"/mb23/boards/{code}/review", json={"decision": "rejected", "reason": "tscheck toggle"})
        assert r.status_code == 200, r.text
        time.sleep(62)  # posters cache 60s
        codes = {p["code"] for p in owner.get(f"/families/{FAM}/posters").json()["posters"]}
        assert code not in codes
        r = owner.post(f"/mb23/boards/{code}/review", json={"decision": "approved"})
        assert r.status_code == 200, r.text
        time.sleep(62)
        codes = {p["code"] for p in owner.get(f"/families/{FAM}/posters").json()["posters"]}
        assert code in codes
    finally:
        db.boards.update_one({"code": code}, {"$set": snap})
        os.remove(heal)
    assert db.boards.find_one({"code": code}, keys) == snap


def test_m4_rights():
    d = client_for("designer@vvinterio.test")
    r = d.post("/mb23/boards/tscheck-MB-1/review", json={"decision": "rejected", "reason": "x"})
    assert r.status_code == 403, r.text
    r = httpx.post(f"{BASE}/mb23/boards/tscheck-MB-1/review", json={"decision": "rejected", "reason": "x"})
    assert r.status_code == 401, r.text
    assert httpx.get(f"{BASE}/mb23/review").status_code == 401


def test_m5_m6_originals_and_spend(owner):
    assert db.ai_calls.count_documents({"kind": {"$nin": ["mbr3_image", "mbr4_image", "mbr5_image", "vibe2_image", "vibe3_image", "mbr6_image", "mbr6b_image", "hj1_judge", "lib1_board", "hj2_tag", "lib1_tag", "pdf_ai", "vb1_lookalike", "hj5_judge"]}}) == 1488  # own ledgers (VIBE2/3, MBR6; REL3: + HJ1/2/5, LIB1, PDF2, VB1 — each has its own cap) excluded;  # MBR3 (P15) + MBR4 (P16) spend under their shared ₹1,500 cap
    s = sum(x.get("cost_inr") or 0 for x in db.ai_calls.find({"kind": {"$nin": ["mbr3_image", "mbr4_image", "mbr5_image", "vibe2_image", "vibe3_image", "mbr6_image", "mbr6b_image", "hj1_judge", "lib1_board", "hj2_tag", "lib1_tag", "pdf_ai", "vb1_lookalike", "hj5_judge"]}}, {"cost_inr": 1}))
    assert round(s, 2) == 1446.05
    orig = list(db.boards.find({"mb23": {"$ne": True}, "code": {"$not": {"$regex": "^tscheck"}}}, {"updated_at": 1, "code": 1}))
    print("originals", len(orig))
    r = owner.post(f"/families/{FAM}/present", json={})
    assert r.status_code in (200, 201), r.text
