# ID1.26 Auto-approval v2: stats auto block, unsure filter, pre-approved chips data, report endpoint, role guards
import os
import uuid
import pytest
import requests
from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv("/app/frontend/.env")
load_dotenv("/app/backend/.env")
BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
PW = __import__("dotenv").dotenv_values("/app/backend/.env")["SEED_STAFF_PASSWORD"]
T = 60


def login(email):
    r = requests.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": PW}, timeout=T)
    if r.status_code != 200:
        pytest.skip(f"login failed {email}: {r.status_code}")
    return {"Authorization": f"Bearer {r.json()['token']}"}


@pytest.fixture(scope="module")
def owner():
    return login("owner@vvinterio.test")


@pytest.fixture(scope="module")
def designer():
    return login("designer@vvinterio.test")


@pytest.fixture(scope="module")
def consultant():
    return login("consultant@vvinterio.test")


@pytest.fixture(scope="module")
def mdb():
    c = MongoClient(os.environ.get("MONGO_URL"))
    yield c[os.environ.get("DB_NAME")]
    c.close()


@pytest.fixture
def test_pic(mdb):
    pid = "TEST_auto_" + uuid.uuid4().hex[:8]
    mdb.pictures.insert_one({"id": pid, "source": "test", "title": "TEST_ auto v2", "room_class": "living", "room_conf": 0.95, "style": None,
                             "status": "Pre-approved", "auto_approved": True, "decided_by": "Auto-approved by studio", "test_only": True, "rank": 9})
    yield pid
    mdb.pictures.delete_one({"id": pid})


# Stats auto block
class TestStats:
    def test_stats_auto_owner(self, owner):
        r = requests.get(f"{BASE_URL}/api/pictures/stats", headers=owner, timeout=T)
        assert r.status_code == 200
        a = r.json()["auto"]
        print("AUTO", {k: v for k, v in a.items() if k != "audits"}, a["audits"])
        # ID2 re-ran auto-approval (room-family rule, people / close-up / odd-photo guards) and added audits 3–7: counts are read live
        from pymongo import MongoClient
        m = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
        assert a["approved"] == m.pictures.count_documents({"auto_approved": True, "status": "Pre-approved", "test_only": {"$ne": True}})
        assert a["unsure"] == m.pictures.count_documents({"status": "Candidate", "unsure": True, "test_only": {"$ne": True}})
        assert isinstance(a["reported"], int)
        assert len(a["audits"]) >= 2
        assert [x["n"] for x in a["audits"]][:2] == [100, 100]
        assert [x["wrong"] for x in a["audits"]][:2] == [3, 2]
        assert a["precision"] >= 0.97

    def test_stats_designer(self, designer):
        r = requests.get(f"{BASE_URL}/api/pictures/stats", headers=designer, timeout=T)
        assert r.status_code == 200 and "auto" in r.json()

    def test_stats_consultant_forbidden(self, consultant):
        assert requests.get(f"{BASE_URL}/api/pictures/stats", headers=consultant, timeout=T).status_code == 403


# List filters
class TestList:
    def test_unsure_only(self, designer):
        # QA1 (stale after FM2/FM4 curation): the unsure Candidates were all reviewed, so seed one for the filter check
        from pymongo import MongoClient
        from dotenv import dotenv_values
        e = dotenv_values("/app/backend/.env")
        mdb = MongoClient(e["MONGO_URL"])[e["DB_NAME"]]
        c = mdb.pictures.find_one({"status": "Candidate", "unsure": {"$ne": True}}, {"id": 1, "unsure": 1, "unsure_reasons": 1})
        mdb.pictures.update_one({"id": c["id"]}, {"$set": {"unsure": True, "unsure_reasons": ["qa1 seed"]}})
        try:
            r = requests.get(f"{BASE_URL}/api/pictures", params={"status": "Candidate", "unsure": "true", "limit": 200}, headers=designer, timeout=T)
        finally:
            mdb.pictures.update_one({"id": c["id"]}, {"$set": {"unsure": c.get("unsure"), "unsure_reasons": c.get("unsure_reasons")}})
        assert r.status_code == 200
        d = r.json()
        assert d["total"] >= 1
        assert d["items"] and all(p.get("unsure") is True and p["status"] == "Candidate" for p in d["items"])
        assert sum(1 for p in d["items"] if p.get("unsure_reasons")) > 0

    def test_preapproved_auto(self, designer):
        r = requests.get(f"{BASE_URL}/api/pictures", params={"status": "Pre-approved", "limit": 200}, headers=designer, timeout=T)
        assert r.status_code == 200
        items = r.json()["items"]
        auto = [p for p in items if p.get("auto_approved")]
        assert auto, "no auto-approved items"
        # QA1 (stale after FM4): pictures approved in the FM4 visual review are also auto-approved, by "CTO review — visual"
        assert all(p.get("decided_by") in ("Auto-approved by studio", "CTO review — visual") for p in auto), {p.get("decided_by") for p in auto}
        assert all("_id" not in p for p in items)

    def test_consultant_list_forbidden(self, consultant):
        assert requests.get(f"{BASE_URL}/api/pictures", headers=consultant, timeout=T).status_code == 403

    def test_unauth_list(self):
        assert requests.get(f"{BASE_URL}/api/pictures", timeout=T).status_code == 401


# Report endpoint (test picture only)
class TestReport:
    def test_report_unauth(self, test_pic):
        assert requests.post(f"{BASE_URL}/api/pictures/{test_pic}/report", json={}, timeout=T).status_code == 401

    def test_report_long_reason(self, test_pic, consultant):
        r = requests.post(f"{BASE_URL}/api/pictures/{test_pic}/report", json={"reason": "x" * 121}, headers=consultant, timeout=T)
        assert r.status_code == 422

    def test_report_consultant_flow(self, test_pic, consultant, mdb, owner):
        before = requests.get(f"{BASE_URL}/api/pictures/stats", headers=owner, timeout=T).json()["auto"]
        r = requests.post(f"{BASE_URL}/api/pictures/{test_pic}/report", json={"reason": "TEST wrong room"}, headers=consultant, timeout=T)
        assert r.status_code == 200 and r.json() == {"hidden": True}
        d = mdb.pictures.find_one({"id": test_pic})
        assert d["status"] == "Candidate" and d["reported"] is True and d["unsure"] is True and d["auto_approved"] is False
        assert d["unsure_reasons"] == ["reported: TEST wrong room"]
        assert requests.post(f"{BASE_URL}/api/pictures/{test_pic}/report", json={}, headers=consultant, timeout=T).status_code == 404
        after = requests.get(f"{BASE_URL}/api/pictures/stats", headers=owner, timeout=T).json()["auto"]
        assert after["reported"] == before["reported"]  # test_only excluded

    def test_report_designer_approved(self, test_pic, designer, mdb):
        mdb.pictures.update_one({"id": test_pic}, {"$set": {"status": "Approved"}})
        r = requests.post(f"{BASE_URL}/api/pictures/{test_pic}/report", headers=designer, timeout=T)
        assert r.status_code == 200 and r.json()["hidden"] is True
        assert mdb.pictures.find_one({"id": test_pic})["unsure_reasons"] == ["reported: wrong picture"]

    def test_report_candidate_404(self, test_pic, designer, mdb):
        mdb.pictures.update_one({"id": test_pic}, {"$set": {"status": "Candidate"}})
        assert requests.post(f"{BASE_URL}/api/pictures/{test_pic}/report", json={}, headers=designer, timeout=T).status_code == 404

    def test_report_unknown_404(self, designer):
        assert requests.post(f"{BASE_URL}/api/pictures/nope_x/report", json={}, headers=designer, timeout=T).status_code == 404
