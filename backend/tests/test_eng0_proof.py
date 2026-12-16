# ENG0 Fit & Render proof — Owner-only sheet, sketches, greybox, drop rejection, run 423, isolation (NO paid calls)
import os
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
PW = "VVstudio#2026"


def login(email):
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": PW}, timeout=30)
    if r.status_code != 200:
        pytest.skip(f"login failed {email}: {r.status_code}")
    s.headers["Authorization"] = f"Bearer {r.json()['token']}"
    return s


@pytest.fixture(scope="module")
def owner():
    return login("owner@vvinterio.test")


@pytest.fixture(scope="module")
def sheet(owner):
    r = owner.get(f"{BASE_URL}/api/eng0/sheet", timeout=120)
    assert r.status_code == 200, r.text[:300]
    return r.json()


# Sheet + totals
def test_totals(sheet):
    t = sheet["totals"]
    print(t["slots"], t["cells"], t["cells_with_10"], t["db_fill_pct"], t["ai_made"], t["ai_passed"], t["inr_spent"], t["walkway_violations"], t["switch_on"])
    # QA1 (stale after the Owner's Dec 15 minimums 15·15·10·10 and the FM4 categories): more cells / slots than the first ENG0 sheet
    assert t["slots"] == sum(len(c["slots"]) for c in sheet["cells"]) and t["cells"] == len(sheet["cells"]) >= 13 and t["cells_with_10"] + sum(1 for c in sheet["cells"] if len(c["slots"]) > 10) == t["cells"]
    assert 15 <= t["db_fill_pct"] <= 33  # QA1: more cells (Dec 15 minimums) lower the share filled from the library
    # QA1 (stale after later owner-approved ENG0 waves, Dec 14–15): more AI pictures were made; spend stays under the cap
    assert t["ai_made"] >= 88 and t["ai_passed"] >= 22
    assert 700 <= t["inr_spent"] <= t["inr_cap"]
    assert t["walkway_violations"] == 0
    assert t["switch_on"] is False
    assert sheet["flat_type"]["code"] == "OWNER-3BHK"


def test_each_cell_10_unique(sheet):
    ids = []
    for c in sheet["cells"]:
        assert len(c["slots"]) >= 10, c["room"]  # QA1: Owner minimums (Dec 15) raised some cells to 15
        ids += [s["id"] for s in c["slots"]]
    assert len(ids) == len(set(ids)) == sheet["totals"]["slots"]  # QA1: was 130 before the Dec 15 minimums


def test_try_in_chatgpt_10(sheet):
    assert len(sheet["try_in_chatgpt"]) == 10
    assert all(k["prompt"] and len(k["prompt"]) > 50 for k in sheet["try_in_chatgpt"])
    assert len({k["slot_id"] for k in sheet["try_in_chatgpt"]}) == 10


def test_fill_has_reason_and_empty_has_kit(sheet):
    for c in sheet["cells"]:
        for s in c["slots"]:
            if s["fill"]:
                assert s["fill"]["reason"] and s["kit"] is None
                assert s["fill"]["src"] or s["fill"]["asset_id"]
            else:
                assert s["kit"]["prompt"]


def test_judge_results_have_reasons(sheet):
    ai = [p for c in sheet["cells"] for s in c["slots"] for p in s["made"] if p["source"] == "ai"]
    judged = [p for p in ai if (p.get("judge") or {}).get("scores")]
    print("ai", len(ai), "judged", len(judged))
    assert judged
    for p in judged:
        assert isinstance(p["judge"]["pass"], bool)


# Images: all 130 sketches + greybox, sample pics
def test_all_sketches_and_greyboxes(owner, sheet):
    bad = []
    for c in sheet["cells"]:
        for s in c["slots"]:
            for kind in ("sketch", "greybox"):
                r = owner.get(f"{BASE_URL}/api/eng0/{kind}/{s['id']}.png", timeout=60)
                if r.status_code != 200 or r.headers.get("content-type") != "image/png" or r.content[:4] != b"\x89PNG":
                    bad.append((kind, s["id"], r.status_code))
    assert not bad, bad[:10]


def test_depth_greybox_and_unknown_slot(owner, sheet):
    sid = sheet["cells"][0]["slots"][0]["id"]
    r = owner.get(f"{BASE_URL}/api/eng0/greybox/{sid}.png?depth=1", timeout=60)
    assert r.status_code == 200 and r.content[:4] == b"\x89PNG"
    assert owner.get(f"{BASE_URL}/api/eng0/sketch/nope-xyz.png").status_code == 404


def test_made_pictures_served(owner, sheet):
    made = [p for c in sheet["cells"] for s in c["slots"] for p in s["made"]][:5]
    for p in made:
        r = owner.get(f"{BASE_URL}/api/eng0/pic/{p['id']}.jpg", timeout=60)
        assert r.status_code == 200 and r.content[:2] == b"\xff\xd8", p["id"]


def test_db_fill_images_load(owner, sheet):
    fills = [s["fill"] for c in sheet["cells"] for s in c["slots"] if s["fill"]][:5]
    for f in fills:
        url = f["src"] if f["src"] else f"/api/media/{f['asset_id']}/card"
        r = owner.get(url if url.startswith("http") else BASE_URL + url, timeout=60)
        print(url, r.status_code)
        assert r.status_code == 200


# Guards
def test_drop_docx_rejected_415(owner, sheet):
    sid = next(s["id"] for c in sheet["cells"] for s in c["slots"] if not s["fill"])
    r = owner.post(f"{BASE_URL}/api/eng0/slots/{sid}/drop", files={"files": ("TEST_doc.docx", b"PK\x03\x04fake", "application/vnd.openxmlformats-officedocument.wordprocessingml.document")}, timeout=30)
    assert r.status_code == 415, r.text


def test_run_locked_423(owner):
    r = owner.post(f"{BASE_URL}/api/eng0/run", json={"slots": 1}, timeout=30)
    assert r.status_code == 423, r.text


@pytest.mark.parametrize("email", ["consultant@vvinterio.test", "designer@vvinterio.test", "publisher@vvinterio.test", "estimator@vvinterio.test", "frontdesk@vvinterio.test"])
def test_non_owner_403(email, sheet):
    s = login(email)
    sid = sheet["cells"][0]["slots"][0]["id"]
    assert s.get(f"{BASE_URL}/api/eng0/sheet").status_code == 403
    assert s.get(f"{BASE_URL}/api/eng0/sketch/{sid}.png").status_code == 403
    assert s.post(f"{BASE_URL}/api/eng0/run", json={"slots": 1}).status_code == 403


def test_anon_401():
    assert requests.get(f"{BASE_URL}/api/eng0/sheet").status_code == 401


# Isolation: public design page does not reference eng0
def test_public_design_unaffected():
    r = requests.get(f"{BASE_URL}/api/public/designs/minimal-06", timeout=30)
    print(r.status_code)
    assert r.status_code == 200
    assert "eng0" not in r.text.lower()
