# SEL1 room plan retest (iteration 140): untick after VV Confirm flips 'Changed since', pre-SEL1 versions, skip validation, roles, clean titles + iter139 regression.
import hashlib
import json
import sys

import pytest
import requests
from dotenv import dotenv_values

sys.path.insert(0, "/app/backend/e1_tests")
sys.path.insert(0, "/app/backend")

BASE_URL = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"
PW = dotenv_values("/app/backend/.env")["SEED_STAFF_PASSWORD"]
FX = json.load(open("/app/memory/product/sel1/fixture.json"))
VV_SID, LIVING = FX["vv"]["session"], FX["vv"]["living"]
OLD_SID, OLD_FAM = FX["older"]["session"], FX["older"]["family"]


def login(email):
    r = requests.post(f"{BASE_URL}/auth/login", json={"email": email, "password": PW}, timeout=30)
    if r.status_code != 200:
        pytest.skip(f"login failed {email}")
    ss = requests.Session()
    ss.headers["Authorization"] = f"Bearer {r.json()['token']}"
    return ss


@pytest.fixture(scope="module")
def s():
    return login("owner@vvinterio.test")


def _db():
    from pymongo import MongoClient
    env = dotenv_values("/app/backend/.env")
    return MongoClient(env["MONGO_URL"])[env["DB_NAME"]]


def living(plan, name="Living room"):
    return {p["category"]: p for p in next(r for r in plan["rooms"] if r["name"] == name)["products"]}


def hub_changed(s, sid=VV_SID):
    return s.get(f"{BASE_URL}/card1/{sid}/hub").json()["version"]["changed"]


def ensure_fixture_state(s):
    """coffee table ticked, rug unticked."""
    s.post(f"{BASE_URL}/roomplan/{VV_SID}/tick", json={"room_id": LIVING, "category": "coffee table"})
    s.post(f"{BASE_URL}/roomplan/{VV_SID}/skip", json={"room_id": LIVING, "category": "rug"})


# Clean titles + labels
def test_vv_plan_titles_clean(s):
    ensure_fixture_state(s)
    d = s.get(f"{BASE_URL}/roomplan/{VV_SID}").json()
    p = living(d)
    print({k: (v["label"], v["title"], v.get("replaces")) for k, v in p.items()})
    assert p["sofa"]["title"] == "Uitest Specific sofa" and p["sofa"]["label"] == "You chose ♥"
    assert p["coffee table"]["label"] == "From your vibe" and p["rug"]["label"] == "Not included"
    assert "price" not in json.dumps(d).lower()


# HIGH: untick after VV Confirm → changed; tick back → not changed
def test_untick_after_vv_confirm_flips_changed(s):
    ensure_fixture_state(s)
    r = s.post(f"{BASE_URL}/card1/{VV_SID}/confirm", json={"anyway": True}, timeout=180)
    assert r.status_code == 200, r.text[:300]
    n = r.json()["version"]["n"]
    h = s.get(f"{BASE_URL}/card1/{VV_SID}/hub").json()
    assert h["version"]["n"] == n and h["version"]["changed"] is False
    try:
        r = s.post(f"{BASE_URL}/roomplan/{VV_SID}/skip", json={"room_id": LIVING, "category": "coffee table"})
        assert r.status_code == 200 and living(r.json())["coffee table"]["label"] == "Not included"
        assert hub_changed(s) is True
    finally:
        r = s.post(f"{BASE_URL}/roomplan/{VV_SID}/tick", json={"room_id": LIVING, "category": "coffee table"})
    assert living(r.json())["coffee table"]["label"] == "From your vibe"
    assert hub_changed(s) is False
    # the version keeps its plan
    db = _db()
    fid = db.present_sessions.find_one({"id": VV_SID}, {"_id": 0, "family_id": 1})["family_id"]
    v = db.pre5_versions.find_one({"family_id": fid, "n": n}, {"_id": 0, "plan": 1, "plan_sig": 1})
    assert v and v["plan_sig"] and v["plan"]


# Pre-SEL1 version (no plan_sig): not changed by the release; only an edit after it
def test_pre_sel1_version_rule(s):
    db = _db()
    sess = db.present_sessions.find_one({"id": VV_SID}, {"_id": 0, "family_id": 1})
    last = db.pre5_versions.find_one({"family_id": sess["family_id"]}, sort=[("n", -1)])
    assert last.get("plan_sig")
    db.pre5_versions.update_one({"id": last["id"]}, {"$unset": {"plan_sig": ""}})
    try:
        e = db.roomplan_edits.find_one({"family_id": sess["family_id"]}, {"_id": 0, "at": 1})
        print("edit at", e, "version at", last["at"])
        if not e or e["at"] <= last["at"]:
            assert hub_changed(s) is False
        s.post(f"{BASE_URL}/roomplan/{VV_SID}/skip", json={"room_id": LIVING, "category": "coffee table"})
        assert hub_changed(s) is True
        s.post(f"{BASE_URL}/roomplan/{VV_SID}/tick", json={"room_id": LIVING, "category": "coffee table"})
        print("after tick back on pre-SEL1 version: changed =", hub_changed(s))
    finally:
        db.pre5_versions.update_one({"id": last["id"]}, {"$set": {"plan_sig": last["plan_sig"]}})
        ensure_fixture_state(s)
    assert hub_changed(s) is False


# Skip validation
def test_skip_validation(s):
    db = _db()
    r = s.post(f"{BASE_URL}/roomplan/{VV_SID}/skip", json={"room_id": "nope-room", "category": "rug"})
    assert r.status_code == 404 and "That room isn't part of this flat" in r.text, r.text
    for cat in ("zz-test", "sofa"):
        r = s.post(f"{BASE_URL}/roomplan/{VV_SID}/skip", json={"room_id": LIVING, "category": cat})
        assert r.status_code == 400 and "Nothing from the vibe to leave out there" in r.text, r.text
    assert not db.card1_vibe_skips.find_one({"category": {"$in": ["zz-test", "sofa", "rug"]}, "room_id": {"$in": ["nope-room"]}})
    assert not db.card1_vibe_skips.find_one({"category": {"$in": ["zz-test", "sofa"]}, "room_id": LIVING})
    r = s.post(f"{BASE_URL}/roomplan/{VV_SID}/skip", json={"room_id": "x" * 41, "category": "rug"})
    assert r.status_code in (400, 422)


# Roles
def test_front_desk_can_skip_and_tick(s):
    fd = login("frontdesk@vvinterio.test")
    r = fd.post(f"{BASE_URL}/roomplan/{VV_SID}/skip", json={"room_id": LIVING, "category": "coffee table"})
    try:
        assert r.status_code == 200, r.text[:200]
    finally:
        r = fd.post(f"{BASE_URL}/roomplan/{VV_SID}/tick", json={"room_id": LIVING, "category": "coffee table"})
    assert r.status_code == 200 and living(r.json())["coffee table"]["label"] == "From your vibe"


def test_estimator_forbidden(s):
    es = login("estimator@vvinterio.test")
    for path in ("skip", "tick"):
        r = es.post(f"{BASE_URL}/roomplan/{VV_SID}/{path}", json={"room_id": LIVING, "category": "coffee table"})
        assert r.status_code == 403, (path, r.status_code)
    assert es.get(f"{BASE_URL}/roomplan/{VV_SID}").status_code == 403
    assert living(s.get(f"{BASE_URL}/roomplan/{VV_SID}").json())["coffee table"]["label"] == "From your vibe"


# Regression: older plan + Confirm + book2
def test_older_plan_regression(s):
    d = s.get(f"{BASE_URL}/roomplan/{OLD_SID}").json()
    p = living(d, "Living")
    print({k: (v["label"], v["title"]) for k, v in p.items()})
    assert p["coffee table"]["label"] == "You chose ♥" and p["sofa"]["label"] == "Your swap" and p["tv unit"]["label"] == "Not included"


def test_older_confirm_regression(s):
    r = s.post(f"{BASE_URL}/card1/{OLD_SID}/confirm", json={"anyway": False}, timeout=180)
    assert r.status_code == 200, r.text[:300]
    n = r.json()["version"]["n"]
    assert hub_changed(s, OLD_SID) is False
    v = s.get(f"{BASE_URL}/card1/{OLD_SID}/versions/{n}").json()
    labels = [i.get("label") for p in v["pages"] if p["kind"] == "selections" for i in p["items"]]
    assert "Coffee table · You chose ♥" in labels and "Sofa · Your swap" in labels
    pdf = s.get(f"{BASE_URL}/card1/{OLD_SID}/versions/{n}/pdf", timeout=120)
    assert pdf.content[:4] == b"%PDF" and hashlib.sha256(pdf.content).hexdigest() == pdf.headers.get("X-Content-SHA256")


def test_book2_regression(s):
    b = s.get(f"{BASE_URL}/book2/{VV_SID}/book").json()
    labels = [i.get("label") for p in b["pages"] if p["kind"] == "selections" and p["title"].startswith("Living room") for i in p["items"]]
    print(labels)
    assert "Sofa · You chose ♥" in labels and "Coffee table · From your vibe" in labels
    assert not any(l and l.lower().startswith("rug") for l in labels)
    assert any(p["kind"] == "planpage" for p in b["pages"])
