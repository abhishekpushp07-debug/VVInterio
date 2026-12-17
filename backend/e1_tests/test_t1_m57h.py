# M5.7h independent read-only check (T1): count 423, MB-216 rejected/hidden, c1dd Rejected, MB-432 v6, 8 Porch retitles + -n1 renders, repeats<=3 for 25f9, paid-AI off
import json, os, pytest, requests
from fm2_helpers import DB  # noqa: E402

BASE = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/")
if not BASE:
    for l in open("/app/frontend/.env"):
        if l.startswith("REACT_APP_BACKEND_URL="):
            BASE = l.split("=", 1)[1].strip().rstrip("/")
FAM = "1741ed7d2279"
REJ = ["MB-216", "MB-512", "MB-190", "MB-506", "MB-383", "MB-407", "MB-427", "MB-448", "MB-449", "MB-459",
       "MB-483", "MB-474", "MB-123", "MB-428", "MB-404"]
RET = {"MB-240": "Goan Coastal Living", "MB-241": "Goan Coastal Bedroom", "MB-242": "Goan Coastal Dining",
       "MB-243": "Goan Coastal Kitchen", "MB-244": "Goan Coastal Study", "MB-245": "Goan Coastal Foyer",
       "MB-472": "Goan Coastal Living", "MB-473": "Goan Coastal Bedroom"}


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


def test_total_423(gallery):
    assert gallery["total"] == 423 and len(set(gallery["order"])) == 423


def test_rejects_absent(gallery, s):
    for c in REJ:
        assert c not in gallery["order"], c
        assert s.get(f"{BASE}/api/inspiration/boards/{c}").status_code == 404, c


def test_mb432_present(gallery, s):
    assert "MB-432" in gallery["order"]
    assert s.get(f"{BASE}/api/inspiration/boards/MB-432").status_code == 200
    b = DB.boards.find_one({"code": "MB-432"})
    assert b["mb23_credit_render"] == "MB-432-v6-flatlay" and b["mb23_status"] == "approved"


def test_retitles_api(s):
    for c, n in RET.items():
        r = s.get(f"{BASE}/api/inspiration/boards/{c}")
        assert r.status_code == 200, c
        assert n in json.dumps(r.json()), (c, n)
        assert "Goan Coastal Porch" not in json.dumps(r.json().get("name", "")), c
    r = s.get(f"{BASE}/api/inspiration/boards/MB-247")
    assert r.status_code == 200 and "Goan Coastal Porch" in json.dumps(r.json())


def test_retitles_library(library):
    blob = json.dumps(library)
    assert "MB-216" not in blob
    for c in list(RET) + ["MB-247", "MB-432"]:
        assert c in blob, c


def test_retitles_db():
    for c, n in RET.items():
        b = DB.boards.find_one({"code": c})
        assert b["name"] == n and b["name_was"] == "Goan Coastal Porch", c
        assert b["mb23_credit_render"].endswith("-n1"), c
        pr = DB.poster_renders.find_one({"id": b["mb23_credit_render"]})
        assert pr and pr.get("asset_id") and pr["width"] == 2160 and pr["height"] == 2700, c
    assert DB.boards.find_one({"code": "MB-247"})["name"] == "Goan Coastal Porch"


def test_mb216_and_c1dd():
    assert DB.pictures.find_one({"id": "c1dd55cefecc"})["status"] == "Rejected"
    b = DB.boards.find_one({"code": "MB-216"})
    assert b["mb23_status"] == "rejected" and b["hidden"] is True
    assert "c1dd55cefecc" not in json.dumps(b.get("poster_pool") or [])


def _used_by_board():
    out = {}
    for b in DB.boards.find({"mb23_status": "approved", "hidden": {"$ne": True}}, {"code": 1, "mb23_credit_render": 1}):
        pr = DB.poster_renders.find_one({"id": b.get("mb23_credit_render")}, {"used": 1})
        out[b["code"]] = {v.split(":", 1)[1] for v in ((pr or {}).get("used") or {}).values()
                          if isinstance(v, str) and v.startswith("picture:")}
    return out


def test_25f9_boards():
    # poster_pool is a candidate list; what is on the board is the credited render's `used` map
    ub = _used_by_board()
    on = sorted(c for c, u in ub.items() if "25f9dce1331b" in u)
    assert on == ["MB-363", "MB-392"], on


def test_repeats_report():
    from collections import Counter
    ub = _used_by_board()
    cnt = Counter(p for u in ub.values() for p in u)
    over = {p: n for p, n in cnt.items() if n > 3}
    mbr5 = ["MB-200", "MB-348", "MB-359", "MB-363", "MB-364", "MB-365", "MB-384", "MB-392", "MB-432"]
    mbr5_pics = set().union(*(ub[c] for c in mbr5))
    print(f"\nREPEATS approved={len(ub)} over3={len(over)} max={max(cnt.values())} mbr5_max={max(cnt[p] for p in mbr5_pics)}")
    assert max(cnt[p] for p in mbr5_pics) <= 2


def test_paid_ai(s):
    r = s.get(f"{BASE}/api/paid-ai")
    assert r.status_code == 200, r.text
    sw = r.json()["switches"]
    assert sw["mbr3"] is False and sw["mbr4"] is False and sw["mbr5"] is False
    assert DB.ai_calls.count_documents({}) == 1810
