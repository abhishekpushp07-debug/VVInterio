# FM1b — tour files (detect / download / use as 2D plan) + plan history / restore / remove for flat types and single flats
import io
import time

import fitz
import pytest
import requests
from PIL import Image
from dotenv import dotenv_values

BASE = [l.split("=", 1)[1].strip() for l in open("/app/frontend/.env") if l.startswith("REACT_APP_BACKEND_URL")][0].rstrip("/") + "/api"
PW = dotenv_values("/app/backend/.env")["SEED_STAFF_PASSWORD"]
OWNER_TOUR, OWNER_LAYOUT, OWNER_PLAN = "ffe76585146a", "34cc6ad467dd", "d9f3d4ec1a1c"
RAO_FAM, P102 = "5e1f9f58459d", "5e1b33b4d903"
TEST_TOWER = "320a8d822b19"  # Aranya Heights (test-only project) tower A
STAMP = str(int(time.time()))[-5:]


def login(email):
    r = requests.post(f"{BASE}/auth/login", json={"email": email, "password": PW})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


def img(color, fmt="PNG"):
    b = io.BytesIO()
    Image.new("RGB", (300, 200), color).save(b, fmt)
    return b.getvalue()


def pdf():
    d = fitz.open()
    p = d.new_page()
    p.insert_text((72, 72), "TEST plan")
    return d.tobytes()


@pytest.fixture(scope="module")
def OH():
    return login("owner@vvinterio.test")


@pytest.fixture(scope="module")
def DH():
    return login("designer@vvinterio.test")


@pytest.fixture(scope="module")
def CH():
    return login("consultant@vvinterio.test")


@pytest.fixture(scope="module")
def files(OH):
    r = requests.post(f"{BASE}/fm1/tours/{OWNER_TOUR}/check", headers=OH, timeout=120)
    assert r.status_code == 200, r.text
    return r.json()["files"]


@pytest.fixture(scope="module")
def testtype(OH):
    """A TEST_ library flat type + 2 TEST flats on Aranya tower A; archived afterwards."""
    r = requests.post(f"{BASE}/flat-type-library", headers=OH, json={"code": f"TEST_FM1B{STAMP}", "name": f"TEST_FM1b type {STAMP}", "bhk": "2 BHK", "carpet_sqft": 700,
                                                                      "rooms": [{"name": "Bed", "area_type": "bedroom", "L": 11, "W": 10}]})
    assert r.status_code == 200, r.text
    lid = r.json()["id"]
    f = requests.post(f"{BASE}/towers/{TEST_TOWER}/flats", headers=OH, json={"layout_id": lid, "floor": "99", "numbers": f"99{STAMP[-2:]}1, 99{STAMP[-2:]}2"})
    assert f.status_code == 200, f.text
    flats = f.json()["flats"]
    yield {"layout_id": lid, "flats": flats}
    for x in flats:
        requests.post(f"{BASE}/trash/delete/flat/{x['id']}", headers=OH)
    requests.post(f"{BASE}/trash/delete/flat_type/{lid}", headers=OH)


def up(H, kind, data, name, **scope):
    return requests.post(f"{BASE}/plans", headers=H, data={"kind": kind, **scope}, files={"file": (name, data)})


def hist(H, **q):
    r = requests.get(f"{BASE}/plans/history", headers=H, params=q)
    assert r.status_code == 200, r.text
    return r.json()["history"]


# ---- Tour files ----
class TestTourFiles:
    def test_check_fills_files(self, files):
        names = sorted(f["name"] for f in files)
        assert "VV_Interio_Pearl_Plan.pdf" in names and "VV_Interio_Pearl_360_Plan.pdf" in names
        assert all("path" not in f and "src_url" not in f for f in files)
        assert all(f["mime"] == "application/pdf" and f["bytes"] > 1000 for f in files)

    def test_recheck_no_duplicates(self, OH, files):
        r = requests.post(f"{BASE}/fm1/tours/{OWNER_TOUR}/check", headers=OH, timeout=120)
        assert r.status_code == 200
        n = [f["name"] for f in r.json()["files"]]
        assert len(n) == len(set(n)) == len(files)

    def test_download_attachment(self, OH, files):
        f = next(x for x in files if x["name"] == "VV_Interio_Pearl_Plan.pdf")
        r = requests.get(f"{BASE}/fm1/tours/{OWNER_TOUR}/files/{f['id']}", headers=OH)
        assert r.status_code == 200
        assert r.content[:4] == b"%PDF" and len(r.content) == f["bytes"]
        assert r.headers["content-disposition"].startswith("attachment") and "VV_Interio_Pearl_Plan.pdf" in r.headers["content-disposition"]

    def test_download_unknown_and_unauth(self, OH, files):
        assert requests.get(f"{BASE}/fm1/tours/{OWNER_TOUR}/files/nope123", headers=OH).status_code == 404
        assert requests.get(f"{BASE}/fm1/tours/{OWNER_TOUR}/files/{files[0]['id']}").status_code == 401

    def test_your_flat_tour_files(self, OH):
        r = requests.get(f"{BASE}/families/{RAO_FAM}/your-flat", headers=OH)
        assert r.status_code == 200, r.text
        tours = [t for t in r.json()["tours"] if (t.get("tour") or {}).get("id") == OWNER_TOUR]
        assert tours, r.json()["tours"]
        fs = tours[0]["tour"]["files"]
        assert {f["name"] for f in fs} >= {"VV_Interio_Pearl_Plan.pdf", "VV_Interio_Pearl_360_Plan.pdf"}
        assert all(set(f) == {"id", "name", "mime", "bytes"} for f in fs)

    def test_use_as_plan_then_restore_owner(self, OH, files):
        f = next(x for x in files if x["name"] == "VV_Interio_Pearl_Plan.pdf")
        try:
            r = requests.post(f"{BASE}/fm1/tours/{OWNER_TOUR}/files/{f['id']}/use-as-plan", headers=OH, json={"layout_id": OWNER_LAYOUT})
            assert r.status_code == 200, r.text
            new = r.json()
            assert new["source"] == f"walkthrough:{OWNER_TOUR}" and new["kind"] == "2d" and new["pdf"] is True
            cur = requests.get(f"{BASE}/plans", headers=OH, params={"layout_id": OWNER_LAYOUT}).json()["plans"]
            assert [p["id"] for p in cur if p["kind"] == "2d"] == [new["id"]]
            h = {x["id"]: x for x in hist(OH, layout_id=OWNER_LAYOUT)}
            assert h[OWNER_PLAN]["current"] is False and h[OWNER_PLAN]["replaced_by"] == "Meera Kapoor"
            yf = requests.get(f"{BASE}/families/{RAO_FAM}/your-flat", headers=OH).json()
            assert yf["plans"]["plan2d"]["id"] == new["id"]
        finally:
            rr = requests.post(f"{BASE}/plans/{OWNER_PLAN}/restore", headers=OH)
            assert rr.status_code == 200
        cur = requests.get(f"{BASE}/plans", headers=OH, params={"layout_id": OWNER_LAYOUT}).json()["plans"]
        assert [p["id"] for p in cur if p["kind"] == "2d"] == [OWNER_PLAN]

    def test_use_as_plan_roles_and_404(self, OH, CH, files):
        assert requests.post(f"{BASE}/fm1/tours/{OWNER_TOUR}/files/{files[0]['id']}/use-as-plan", headers=CH, json={"layout_id": OWNER_LAYOUT}).status_code == 403
        assert requests.post(f"{BASE}/fm1/tours/{OWNER_TOUR}/files/{files[0]['id']}/use-as-plan", headers=OH, json={"layout_id": "nope"}).status_code == 404
        assert requests.post(f"{BASE}/fm1/tours/{OWNER_TOUR}/files/nope/use-as-plan", headers=OH, json={"layout_id": OWNER_LAYOUT}).status_code == 404


# ---- Plan history / restore / remove ----
def allow_unit(unit):
    """FM2 closes FM1b: your-flat serves only the family's own flats or a flat shown in one of its meetings — record a finished TEST meeting."""
    import os
    from dotenv import dotenv_values
    from pymongo import MongoClient
    e = dotenv_values(os.path.join(os.path.dirname(__file__), "..", ".env"))
    MongoClient(e["MONGO_URL"])[e["DB_NAME"]].present_sessions.update_one({"id": f"TEST_fm1b_{unit}"}, {"$set": {
        "id": f"TEST_fm1b_{unit}", "family_id": RAO_FAM, "unit_id": unit, "ended_at": "2026-12-15T00:00:00+00:00", "test_only": True}}, upsert=True)


def test_your_flat_refuses_a_foreign_flat(OH):
    r = requests.get(f"{BASE}/families/{RAO_FAM}/your-flat", headers=OH, params={"unit_id": "TEST_not_this_family"})
    assert r.status_code == 404


class TestPlanHistory:
    def test_layout_roles(self, DH, CH, testtype):
        lid = testtype["layout_id"]
        r = up(CH, "2d", img("blue"), "TEST_c.png", layout_id=lid)
        assert r.status_code == 403
        r = up(DH, "2d", img("blue"), "TEST_d.png", layout_id=lid)
        assert r.status_code == 200, r.text
        pid = r.json()["id"]
        assert requests.delete(f"{BASE}/plans/{pid}", headers=CH).status_code == 403
        assert requests.delete(f"{BASE}/plans/{pid}", headers=DH).status_code == 200
        assert requests.post(f"{BASE}/plans/{pid}/restore", headers=CH).status_code == 403
        assert requests.post(f"{BASE}/plans/{pid}/restore", headers=DH).status_code == 200
        assert requests.delete(f"{BASE}/plans/{pid}", headers=DH).status_code == 200

    def test_file_rules(self, OH, testtype):
        lid = testtype["layout_id"]
        b = io.BytesIO(); Image.new("RGB", (10, 10)).save(b, "GIF")
        assert up(OH, "2d", b.getvalue(), "TEST_x.gif", layout_id=lid).status_code == 400
        assert up(OH, "3d", pdf(), "TEST_x.pdf", layout_id=lid).status_code == 400
        assert up(OH, "2d", b"%PDF" + b"0" * (25 * 1024 * 1024 + 10), "TEST_big.pdf", layout_id=lid).status_code == 400
        r = up(OH, "3d", img("white", "WEBP"), "TEST_v.webp", layout_id=lid)
        assert r.status_code == 200, r.text
        requests.delete(f"{BASE}/plans/{r.json()['id']}", headers=OH)

    def test_unit_three_replacements_all_restorable(self, OH, testtype):
        unit = testtype["flats"][0]["id"]
        ids = []
        for i, c in enumerate(["red", "yellow", "blue", "white"]):
            r = up(OH, "2d", pdf() if i == 0 else img(c), f"TEST_unit_{i}.{'pdf' if i == 0 else 'png'}", unit_id=unit)
            assert r.status_code == 200, r.text
            ids.append(r.json()["id"])
        h = hist(OH, unit_id=unit)
        assert [x["id"] for x in h if x["kind"] == "2d"][:4] == ids[::-1]
        assert [x["id"] for x in h if x["current"]] == [ids[-1]]
        assert all(x["by"] == "Meera Kapoor" and x["created_at"] for x in h)
        for old in ids[:3]:
            assert requests.post(f"{BASE}/plans/{old}/restore", headers=OH).status_code == 200
            cur = requests.get(f"{BASE}/plans", headers=OH, params={"unit_id": unit}).json()["plans"]
            assert [p["id"] for p in cur if p["kind"] == "2d"] == [old]
            allow_unit(unit)
            yf = requests.get(f"{BASE}/families/{RAO_FAM}/your-flat", headers=OH, params={"unit_id": unit}).json()
            assert yf["plans"]["plan2d"]["id"] == old and yf["plans"]["plan2d"]["from"] == "flat"
        # unit plan does not leak to the sibling flat
        other = testtype["flats"][1]["id"]
        assert requests.get(f"{BASE}/plans", headers=OH, params={"unit_id": other}).json()["plans"] == []

    def test_delete_then_restore(self, OH, testtype):
        unit = testtype["flats"][0]["id"]
        cur = requests.get(f"{BASE}/plans", headers=OH, params={"unit_id": unit}).json()["plans"]
        pid = cur[0]["id"]
        assert requests.delete(f"{BASE}/plans/{pid}", headers=OH).status_code == 200
        assert requests.delete(f"{BASE}/plans/{pid}", headers=OH).status_code == 404
        row = next(x for x in hist(OH, unit_id=unit) if x["id"] == pid)
        assert row["current"] is False and row["deleted_by"] == "Meera Kapoor" and row["deleted_at"]
        assert requests.get(f"{BASE}/plans", headers=OH, params={"unit_id": unit}).json()["plans"] == []
        assert requests.post(f"{BASE}/plans/{pid}/restore", headers=OH).status_code == 200
        assert [p["id"] for p in requests.get(f"{BASE}/plans", headers=OH, params={"unit_id": unit}).json()["plans"]] == [pid]

    def test_remove_type_plan_hides_plans(self, OH, testtype):
        lid, unit = testtype["layout_id"], testtype["flats"][1]["id"]
        r = up(OH, "2d", img("blue"), "TEST_type.png", layout_id=lid)
        assert r.status_code == 200
        allow_unit(unit)
        yf = requests.get(f"{BASE}/families/{RAO_FAM}/your-flat", headers=OH, params={"unit_id": unit}).json()
        assert yf["plans"]["plan2d"]["from"] == "flat type"
        assert requests.delete(f"{BASE}/plans/{r.json()['id']}", headers=OH).status_code == 200
        yf = requests.get(f"{BASE}/families/{RAO_FAM}/your-flat", headers=OH, params={"unit_id": unit}).json()
        assert yf["plans"] is None

    def test_same_filename_different_content(self, OH, testtype):
        """Two different plans both named plan.png (common in real life) must both upload — today the 2nd one 500s (assets.source_key unique)."""
        lid, unit = testtype["layout_id"], testtype["flats"][1]["id"]
        made = []
        for c, scope in (("red", {"layout_id": lid}), ("blue", {"unit_id": unit})):
            r = up(OH, "2d", img(c), f"TEST_same_{STAMP}.png", **scope)
            assert r.status_code == 200, r.text
            made.append(r.json()["id"])
        for pid in made:
            requests.delete(f"{BASE}/plans/{pid}", headers=OH)

    def test_history_requires_scope(self, OH):
        assert requests.get(f"{BASE}/plans/history", headers=OH).status_code == 400
        assert requests.post(f"{BASE}/plans/nope/restore", headers=OH).status_code == 404
