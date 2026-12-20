# SEL1 room plan (iteration 139): resolver labels, tick/skip, older family plan + Confirm, book2 plan pages, VV no-model Confirm, regression.
import hashlib
import json
import os
import re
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


@pytest.fixture(scope="module")
def s():
    r = requests.post(f"{BASE_URL}/auth/login", json={"email": "owner@vvinterio.test", "password": PW}, timeout=30)
    if r.status_code != 200:
        pytest.skip("login failed")
    ss = requests.Session()
    ss.headers["Authorization"] = f"Bearer {r.json()['token']}"
    return ss


def living(plan, name="Living room"):
    return {p["category"]: p for p in next(r for r in plan["rooms"] if r["name"] == name)["products"]}


def _e1():
    """Load the e1_tests helpers (their own conftest shadows backend/conftest)."""
    import importlib.util
    saved = sys.modules.get("conftest")
    spec = importlib.util.spec_from_file_location("conftest", "/app/backend/e1_tests/conftest.py")
    m = importlib.util.module_from_spec(spec)
    sys.modules["conftest"] = m
    spec.loader.exec_module(m)
    import gal2_borrow
    if saved:
        sys.modules["conftest"] = saved
    return m.client_for, gal2_borrow


def sels_hash():
    _e1()
    from uitest_card1_fixture import db
    return hashlib.sha256(json.dumps(db.projects.find_one({"id": OLD_FAM}, {"_id": 0, "sels": 1}), sort_keys=True, default=str).encode()).hexdigest()


# Regression basics
def test_health_and_openapi(s):
    assert s.get(f"{BASE_URL}/health").status_code == 200
    r = s.get(f"{BASE_URL}/openapi.json")
    assert r.status_code == 200 and "/api/roomplan/{sid}" in r.json()["paths"]


# Roomplan VV resolver
def test_vv_plan(s):
    r = s.get(f"{BASE_URL}/roomplan/{VV_SID}")
    assert r.status_code == 200, r.text
    d = r.json()
    p = living(d)
    print({k: (v["label"], v["title"], v.get("replaces")) for k, v in p.items()}, "ms", d["ms"])
    assert p["sofa"]["label"] == "You chose ♥" and p["sofa"]["title"] == "uitest Specific sofa" and p["sofa"]["replaces"] == "Rounded linen sofa"
    assert p["coffee table"]["label"] == "From your vibe" and p["coffee table"]["title"] == "Glass coffee table"
    assert p["rug"]["label"] == "Not included" and p["rug"]["unticked"] is True
    assert "price" not in r.text.lower()
    assert d["ms"] < 150
    assert all(x["source"] and x["label"] for rm in d["rooms"] for x in rm["products"])


# Tick/skip
def test_tick_then_skip_rug(s):
    p = living(s.post(f"{BASE_URL}/roomplan/{VV_SID}/tick", json={"room_id": LIVING, "category": "rug"}).json())
    assert p["rug"]["label"] == "From your vibe" and p["rug"]["unticked"] is False
    p = living(s.post(f"{BASE_URL}/roomplan/{VV_SID}/skip", json={"room_id": LIVING, "category": "rug", "item_ref": "board:USEL1:2"}).json())
    assert p["rug"]["label"] == "Not included"
    assert living(s.get(f"{BASE_URL}/roomplan/{VV_SID}").json())["rug"]["label"] == "Not included"


def test_skip_validation(s):
    r = s.post(f"{BASE_URL}/roomplan/{VV_SID}/skip", json={"room_id": "x" * 41, "category": "rug"})
    assert r.status_code in (400, 422)
    assert s.get(f"{BASE_URL}/roomplan/doesnotexist").status_code in (403, 404)


def test_roomplan_requires_auth():
    assert requests.get(f"{BASE_URL}/roomplan/{VV_SID}", timeout=30).status_code in (401, 403)


# Older family plan (read only)
def test_older_plan_and_sels_unchanged(s):
    before = sels_hash()
    d = s.get(f"{BASE_URL}/roomplan/{OLD_SID}").json()
    assert d["kind"] == "older"
    p = living(d, "Living")
    print({k: (v["label"], v["title"], v.get("replaces")) for k, v in p.items()})
    assert p["coffee table"]["label"] == "You chose ♥" and p["coffee table"]["replaces"]
    assert p["sofa"]["label"] == "Your swap" and p["tv unit"]["label"] == "Not included"
    assert "price" not in json.dumps(d).lower()
    assert sels_hash() == before


# Book2 draft from the plan
def test_book2_draft(s):
    r = s.get(f"{BASE_URL}/book2/{VV_SID}/book")
    assert r.status_code == 200, r.text[:300]
    b = r.json()
    sel = [p for p in b["pages"] if p["kind"] == "selections" and p["title"].startswith("Living room")]
    labels = [i.get("label") for p in sel for i in p["items"]]
    print("living labels", labels)
    assert "Sofa · You chose ♥" in labels and "Coffee table · From your vibe" in labels
    assert not any(l and l.lower().startswith("rug") for l in labels)
    plans = [p["title"] for p in b["pages"] if p["kind"] == "planpage"]
    print("planpages", plans)
    assert 1 <= sum("2D plan" in t for t in plans) <= 4 and any("3D plan" in t for t in plans)
    pdf = s.get(f"{BASE_URL}/book2/{VV_SID}/draft.pdf", timeout=180)
    assert pdf.status_code == 200 and pdf.content[:4] == b"%PDF"


# Older family Confirm
def test_older_confirm(s):
    before = sels_hash()
    h = s.get(f"{BASE_URL}/card1/{OLD_SID}/hub").json()
    print("hub", h.get("vv"), h.get("older"), h.get("version"))
    assert h["vv"] is False and h["older"] is True
    r = s.post(f"{BASE_URL}/card1/{OLD_SID}/confirm", json={"anyway": False}, timeout=180)
    assert r.status_code == 200, r.text[:300]
    j = r.json()
    assert j["older"] is True and j["version"]
    n = j["version"]["n"]
    v = s.get(f"{BASE_URL}/card1/{OLD_SID}/versions/{n}").json()
    labels = [i.get("label") for p in v["pages"] if p["kind"] == "selections" for i in p["items"]]
    print("older labels", labels)
    assert "Coffee table · You chose ♥" in labels and "Sofa · Your swap" in labels
    pdf = s.get(f"{BASE_URL}/card1/{OLD_SID}/versions/{n}/pdf", timeout=120)
    assert pdf.status_code == 200 and pdf.content[:4] == b"%PDF"
    assert hashlib.sha256(pdf.content).hexdigest() == pdf.headers.get("X-Content-SHA256")
    assert sels_hash() == before


# VV Confirm regression
def test_vv_confirm(s):
    r = s.post(f"{BASE_URL}/card1/{VV_SID}/confirm", json={"anyway": True}, timeout=180)
    assert r.status_code == 200, r.text[:300]
    n = r.json()["version"]["n"]
    pdf = s.get(f"{BASE_URL}/card1/{VV_SID}/versions/{n}/pdf", timeout=120)
    assert pdf.content[:4] == b"%PDF"


# VV flat without model: 400 + hub vv:false
def test_vv_no_model_confirm(s):
    client_for, gb = _e1()
    borrow, give_back = gb.borrow, gb.give_back
    o = client_for("owner@vvinterio.test")
    b = borrow(o, "iter139 nomodel", model=False)
    try:
        sid = o.post(f"/vv/customers/{b['Olive']['customer']}/present", json={"unit_id": b["Olive"]["unit"]}).json()["id"]
        assert s.get(f"{BASE_URL}/card1/{sid}/hub").json() == {"vv": False}
        r = s.post(f"{BASE_URL}/card1/{sid}/confirm", json={"anyway": True})
        msg = r.json()["error"]["message"]
        print(r.status_code, msg)
        assert r.status_code == 400 and msg.startswith("Couldn't confirm — This flat has no model yet")
    finally:
        give_back(b)
