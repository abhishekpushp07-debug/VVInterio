# M5.7 independent check (T1): gallery counts, rejects absent, MBR5 approved present, MB-474 rename, paid-AI switches off
import json, os, pytest, requests
from fm2_helpers import DB, approved  # noqa: E402

BASE = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/")
if not BASE:
    for l in open("/app/frontend/.env"):
        if l.startswith("REACT_APP_BACKEND_URL="):
            BASE = l.split("=", 1)[1].strip().rstrip("/")
FAM = "1741ed7d2279"
REJ = ["MB-512", "MB-190", "MB-506", "MB-383", "MB-407", "MB-427", "MB-448", "MB-449", "MB-459", "MB-483", "MB-428", "MB-404", "MB-474", "MB-123"]
APP = ["MB-200", "MB-348", "MB-359", "MB-363", "MB-364", "MB-365", "MB-384", "MB-392", "MB-432"]  # M5.7g: MB-123, MB-474 rejected after iteration_77


@pytest.fixture(scope="module")
def s():
    ss = requests.Session()
    r = ss.post(f"{BASE}/api/auth/login", json={"email": "owner@vvinterio.test", "password": "VVstudio#2026"})
    assert r.status_code == 200, r.text
    ss.headers["Authorization"] = f"Bearer {r.json()['token']}"
    return ss


@pytest.fixture(scope="module")
def gallery(s):
    r = s.get(f"{BASE}/api/inspiration/boards", params={"per": 120})
    assert r.status_code == 200, r.text
    return r.json()


@pytest.fixture(scope="module")
def library(s):
    r = s.get(f"{BASE}/api/families/{FAM}/posters")
    assert r.status_code == 200, r.text
    return r.json()


def test_signed_out_401():
    assert requests.get(f"{BASE}/api/inspiration/boards").status_code == 401


def test_gallery_total(gallery):
    assert gallery["total"] == gallery["all"] == len(gallery["order"]) == len(set(gallery["order"])) == approved()  # TST1: live approved library, not the 423 snapshot


def test_gallery_rejects_absent(gallery, s):
    for c in REJ:
        assert c not in gallery["order"], c
        assert s.get(f"{BASE}/api/inspiration/boards/{c}").status_code == 404, c


def live_app():
    """TST1: rule — every board of the list that is approved now is shown (MBR6 held some later)"""
    return [c for c in APP if (DB.boards.find_one({"code": c}, {"mb23_status": 1}) or {}).get("mb23_status") == "approved"]


def test_gallery_approved_present(gallery, s):
    for c in live_app():
        assert c in gallery["order"], c
        assert s.get(f"{BASE}/api/inspiration/boards/{c}").status_code == 200, c


def test_library(library):
    blob = json.dumps(library)
    for c in REJ:
        assert c not in blob, c
    for c in live_app():
        assert c in blob, c


def test_mb474_title(s):
    assert s.get(f"{BASE}/api/inspiration/boards/MB-474").status_code == 404  # M5.7g: rejected after iteration_77 (rename kept in the DB)
    b = DB.boards.find_one({"code": "MB-474"}, {"name": 1, "name_was": 1})
    assert b["name"] == "Goan Coastal Dining" and b["name_was"] == "Goan Coastal Porch"


def test_paid_ai(s):
    r = s.get(f"{BASE}/api/paid-ai")
    assert r.status_code == 200, r.text
    sw = r.json()["switches"]
    assert sw["mbr3"] is False and sw["mbr4"] is False and sw["mbr5"] is False
