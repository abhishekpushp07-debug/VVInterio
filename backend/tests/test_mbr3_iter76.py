# MBR3 (iter76): AI-made photos for held boards — spend card data, switches, credits, approved counts, rejections, role guards. Read-only (no paid call).
import os

import pytest
import requests
from dotenv import dotenv_values
SERIAL = "c10_3"  # REL3: shares the C10.3 family / pitch settings with other modules (conftest.serial_shared_state)

BASE = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"
PW = dotenv_values("/app/backend/.env")["SEED_STAFF_PASSWORD"]
SPOT = ["MB-017", "MB-063", "MB-336", "MB-509"]  # MB-014 rejected in the MBR3 content re-check
AI_ROW = {"source": "AI (Gemini)", "name": "AI-made picture · VV Interio", "licence": "VV-owned (AI-generated)"}


def sess(email):
    s = requests.Session()
    r = s.post(f"{BASE}/auth/login", json={"email": email, "password": PW}, timeout=30)
    if r.status_code != 200:
        pytest.skip(f"login failed {email}")
    s.headers["Authorization"] = f"Bearer {r.json()['token']}"
    return s


@pytest.fixture(scope="module")
def owner():
    return sess("owner@vvinterio.test")


@pytest.fixture(scope="module")
def held(owner):
    r = owner.get(f"{BASE}/mb23/held", timeout=60)
    assert r.status_code == 200
    return r.json()


def test_held_spend_exact(held):
    assert held["mbr3"]["phases"]["mbr3"] == {"spent_inr": 856.24, "calls": 139, "images": 139} and held["mbr3"]["per_image_inr"] == 6.16  # shared cap since MBR4


def test_held_count(held):
    assert held["held"] >= 0  # TST1: live — MBR6 held more boards; the rule is that the list matches the count
    assert len(held["rows"]) == held["held"]


def test_switches_all_paid_off_except_price_narrative(owner):
    r = owner.get(f"{BASE}/paid-ai", timeout=30)
    assert r.status_code == 200
    sw = r.json()["switches"]
    for k in ("mbr3", "growth", "image_generation", "pitch_coach", "room_visualisation", "vv_original", "eng0_proof"):
        assert sw[k] is False, k
    assert "mbr3" in r.json()["labels"]


def test_library_boards_status(owner):
    r = owner.get(f"{BASE}/mb23/boards", timeout=60)
    assert r.status_code == 200
    rows = {b["code"]: b for b in r.json()["boards"]}
    approved = [b for b in rows.values() if b.get("mb23_status") == "approved"]
    assert len(approved) > 0 and all(b.get("render_asset") for b in approved), len(approved)  # TST1: live rule — every approved board has its render
    for c in ("MB-027", "MB-083", "MB-014", "MB-405", "MB-052", "MB-127", "MB-184", "MB-268", "MB-314"):  # last 7: MBR3 content re-check
        assert rows[c]["mb23_status"] == "rejected", rows[c]
    for c in SPOT:  # TST1: MBR6 may hold a spot-check board; when approved it still has its render
        assert rows[c]["mb23_status"] in ("approved", "draft"), c
        assert rows[c]["mb23_status"] != "approved" or rows[c].get("render_asset"), c


def test_coverage_approved(owner):
    r = owner.get(f"{BASE}/mb23/coverage", timeout=60)
    n = len([b for b in owner.get(f"{BASE}/mb23/boards", timeout=60).json()["boards"] if b.get("mb23_status") == "approved"])
    assert r.status_code == 200 and r.json()["approved"] == n, (r.json()["approved"], n)  # TST1: coverage counts the live approved boards


def test_designer_forbidden_patch():
    d = sess("designer@vvinterio.test")
    assert d.patch(f"{BASE}/paid-ai", json={"mbr3": True}, timeout=30).status_code == 403
    assert d.get(f"{BASE}/paid-ai", timeout=30).status_code == 403


def test_signed_out_401():
    assert requests.patch(f"{BASE}/paid-ai", json={"mbr3": True}, timeout=30).status_code == 401
    assert requests.get(f"{BASE}/mb23/held", timeout=30).status_code == 401


def test_owner_patch_unknown_feature_400(owner):
    r = owner.patch(f"{BASE}/paid-ai", json={"mbr3_x": False}, timeout=30)
    assert r.status_code == 400


def test_mbr3_still_off_after_role_tests(owner):
    assert owner.get(f"{BASE}/paid-ai", timeout=30).json()["switches"]["mbr3"] is False
