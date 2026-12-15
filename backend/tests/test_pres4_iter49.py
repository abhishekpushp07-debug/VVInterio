"""PRES4 iteration 49 (testing agent): gaps not in test_pres4.py — family meeting payload, compare, TV show flag, setting reset of open meetings, Sales Manager people API, /price roles."""
import os

import pytest
import requests
from dotenv import dotenv_values

BASE = os.environ["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"
PW = dotenv_values("/app/backend/.env")["SEED_STAFF_PASSWORD"]
P101, P102, C1102 = "64591245f038", "5e1f9f58459d", "1741ed7d2279"


def H(email):
    return {"Authorization": "Bearer " + requests.post(f"{BASE}/auth/login", json={"email": email, "password": PW}).json()["token"]}


@pytest.fixture(scope="module")
def who():
    return {k: H(f"{k}@vvinterio.test") for k in ("owner", "sales.manager", "consultant", "designer", "estimator")}


@pytest.fixture(autouse=True)
def prices_off(who):
    yield
    requests.patch(f"{BASE}/settings/meeting-prices", headers=who["owner"], json={"allowed": False})


# Meeting family payload: no budget band with ?meeting=true
def test_family_meeting_strips_budget_band(who):
    f = requests.get(f"{BASE}/families/{P101}", headers=who["owner"], params={"meeting": "true"}).json()
    assert "budget_band" not in f["family"]


# Compare: no price even when asking with prices=true (setting OFF)
def test_compare_no_price_when_off(who):
    r = requests.get(f"{BASE}/families/{P101}/indesign/compare", headers=who["owner"], params={"prices": "true"})
    assert r.status_code == 200
    assert '"price' not in r.text.lower() and "₹" not in r.text


# show_prices:false is always allowed
def test_patch_show_prices_false_allowed(who):
    s = requests.post(f"{BASE}/families/{P101}/present", headers=who["consultant"]).json()
    r = requests.patch(f"{BASE}/present/{s['id']}", headers=who["consultant"], json={"show_prices": False})
    assert r.status_code == 200 and "show_prices" not in r.json()


# Setting toggle (either way) turns Show prices off in open meetings; TV follows
def test_setting_toggle_resets_open_meetings_and_tv(who):
    o = who["owner"]
    requests.patch(f"{BASE}/settings/meeting-prices", headers=o, json={"allowed": True})
    s = requests.post(f"{BASE}/families/{P101}/present", headers=o).json()
    assert requests.patch(f"{BASE}/present/{s['id']}", headers=o, json={"show_prices": True, "chapter": "review"}).json()["show_prices"] is True
    code = requests.post(f"{BASE}/present/{s['id']}/tv", headers=o).json()["code"]
    tv = requests.post(f"{BASE}/public/tv/claim", json={"code": code}).json()["token"]
    st = requests.get(f"{BASE}/public/tv/state", params={"token": tv}).json()
    assert st.get("show_prices") is True
    # switch ON again (either way) -> off in open meeting
    requests.patch(f"{BASE}/settings/meeting-prices", headers=o, json={"allowed": True})
    assert requests.get(f"{BASE}/present/{s['id']}", headers=o).json()["show_prices"] is False
    assert "show_prices" not in requests.get(f"{BASE}/public/tv/state", params={"token": tv}).json()
    requests.patch(f"{BASE}/present/{s['id']}", headers=o, json={"show_prices": True})
    requests.patch(f"{BASE}/settings/meeting-prices", headers=o, json={"allowed": False})
    st = requests.get(f"{BASE}/public/tv/state", params={"token": tv}).json()
    assert "show_prices" not in st
    requests.post(f"{BASE}/present/{s['id']}/tv/end", headers=o)
    requests.patch(f"{BASE}/present/{s['id']}", headers=o, json={"chapter": "welcome"})


# GET settings: Sales Manager can_show only when ON
def test_settings_can_show_per_role(who):
    requests.patch(f"{BASE}/settings/meeting-prices", headers=who["owner"], json={"allowed": True})
    assert requests.get(f"{BASE}/settings/meeting-prices", headers=who["sales.manager"]).json() == {"allowed": True, "can_show": True}
    assert requests.get(f"{BASE}/settings/meeting-prices", headers=who["consultant"]).json() == {"allowed": True, "can_show": False}
    assert requests.patch(f"{BASE}/settings/meeting-prices", headers=who["sales.manager"], json={"allowed": False}).status_code == 403


# /price roles: Owner/Consultant/Estimator yes (Sales Manager is a Consultant), Designer no
def test_price_roles(who):
    for k in ("owner", "sales.manager", "consultant", "estimator"):
        assert requests.get(f"{BASE}/families/{P101}/price", headers=who[k]).status_code == 200, k
    assert requests.get(f"{BASE}/families/{P101}/price", headers=who["designer"]).status_code == 403


# Pricing on a family with no design chosen
def test_pricing_no_design(who):
    r = requests.get(f"{BASE}/families/{P102}/pricing", headers=who["consultant"])
    assert r.status_code == 200 and r.json()["chosen"] is None


# Pricing custom items say Rate to be added (state custom, no amount)
def test_pricing_custom_items(who):
    p = requests.get(f"{BASE}/families/{P101}/pricing", headers=who["sales.manager"]).json()
    cus = [x for r in p["rooms"] for x in r["items"] if x["state"] == "custom"]
    assert cus and all(x["amount"] is None for x in cus)
    titles = {x["title"] for x in cus}
    assert any("Swing" in t or "Planter" in t for t in titles), titles


# People: roles include Sales Manager; sales-manager endpoint Owner-only, Consultants only
def test_people_sales_manager(who):
    ppl = requests.get(f"{BASE}/people", headers=who["owner"]).json()
    assert "Sales Manager" in ppl["roles"]
    by = {p["email"]: p for p in ppl["people"]}
    sm = by["sales.manager@vvinterio.test"]
    assert sm["role"] == "Consultant" and sm["sales_manager"] is True and sm["role_label"] == "Sales Manager"
    des = by["designer@vvinterio.test"]
    assert requests.post(f"{BASE}/people/{des['id']}/sales-manager", headers=who["owner"], json={"on": True}).status_code == 400
    assert requests.post(f"{BASE}/people/{sm['id']}/sales-manager", headers=who["consultant"], json={"on": False}).status_code == 403
    r = requests.post(f"{BASE}/people/{sm['id']}/sales-manager", headers=who["owner"], json={"on": True})
    assert r.status_code == 200 and r.json()["person"]["role_label"] == "Sales Manager"
