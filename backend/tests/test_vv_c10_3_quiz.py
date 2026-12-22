"""Cycle 10.3 · Style quiz (JRN-377): 6 contrasting public pairs, scoring rule, saved on family, staff only."""
import sys

sys.path[:0] = ["/app/backend", "/app/backend/tests"]
import pytest
import requests
from smoke_api import A, call, login
from p7_fixture import db
SERIAL = "c10_3"  # REL3: shares the C10.3 family / pitch settings with other modules (conftest.serial_shared_state)

FID = "c2e14e50a00b"


@pytest.fixture(scope="module")
def tok():
    snap = db.projects.find_one({"id": FID}, {"_id": 0, "timeline": 1, "style_quiz": 1})
    yield {r: login(f"{r}@vvinterio.test") for r in ("consultant", "estimator")}
    db.projects.update_one({"id": FID}, {"$set": {"timeline": snap.get("timeline", [])}, **({"$unset": {"style_quiz": 1}} if "style_quiz" not in snap else {})})


def test_jrn377_pairs_contrast_and_public_images(tok):
    s, d = call("GET", f"/families/{FID}/quiz", token=tok["consultant"])
    assert s == 200 and len(d["pairs"]) == 6
    ids = [x["board_id"] for p in d["pairs"] for x in p]
    assert len(set(ids)) == 12
    lv = {b["id"]: b["level"] for b in db.boards.find({"id": {"$in": ids}})}
    assert all(lv[a["board_id"]] != lv[b["board_id"]] for a, b in d["pairs"])
    assert all(requests.get(f"{A[:-4]}{x['img']}", timeout=30).status_code == 200 for x in d["pairs"][0])
    assert call("GET", f"/families/{FID}/quiz", token=tok["estimator"])[0] == 403


def test_scoring_saved_with_reason(tok):
    pairs = call("GET", f"/families/{FID}/quiz", token=tok["consultant"])[1]["pairs"]
    lv = {b["id"]: b["level"] for b in db.boards.find({"type": "editorial"})}
    picks = [next((x for x in p if lv[x["board_id"]] == "royal"), p[0])["board_id"] for p in pairs]
    assert call("POST", f"/families/{FID}/quiz", {"picks": picks[:5]}, tok["consultant"])[0] in (400, 422)
    assert call("POST", f"/families/{FID}/quiz", {"picks": ["nope"] + picks[1:]}, tok["consultant"])[0] == 400
    s, r = call("POST", f"/families/{FID}/quiz", {"picks": picks}, tok["consultant"])
    res = r["result"]
    n = sum(lv[p] == "royal" for p in picks)
    assert s == 200 and res["level"] == "royal" and res["reason"].startswith(f"You chose {n} of 6 royal rooms") and lv[res["style_board_id"]] == "royal"
    assert db.projects.find_one({"id": FID})["style_quiz"]["style"] == res["style"]
    assert call("GET", f"/families/{FID}/quiz", token=tok["consultant"])[1]["result"]["level"] == "royal"
