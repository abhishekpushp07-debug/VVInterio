"""PRES4: prices out of the meeting, Owner setting, Pricing access + match, new PDFs price-free."""
import hashlib
import os

import pytest
import requests
from dotenv import dotenv_values

BASE = os.environ["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"
PW = dotenv_values("/app/backend/.env")["SEED_STAFF_PASSWORD"]
P101, C1102 = "64591245f038", "1741ed7d2279"


def H(email):
    return {"Authorization": "Bearer " + requests.post(f"{BASE}/auth/login", json={"email": email, "password": PW}).json()["token"]}


@pytest.fixture(scope="module")
def who():
    return {k: H(f"{k}@vvinterio.test") for k in ("owner", "sales.manager", "consultant", "designer", "publisher", "frontdesk", "estimator")}


@pytest.fixture(autouse=True)
def prices_off(who):
    yield
    requests.patch(f"{BASE}/settings/meeting-prices", headers=who["owner"], json={"allowed": False})


def test_setting_owner_only(who):
    assert requests.patch(f"{BASE}/settings/meeting-prices", headers=who["consultant"], json={"allowed": True}).status_code == 403
    assert requests.get(f"{BASE}/settings/meeting-prices", headers=who["consultant"]).json() == {"allowed": False, "can_show": False}


def test_off_nobody_can_show(who):
    for k in ("owner", "sales.manager", "consultant"):
        s = requests.post(f"{BASE}/families/{P101}/present", headers=who[k]).json()
        assert "show_prices" not in s and "prices_control" not in s
        assert requests.patch(f"{BASE}/present/{s['id']}", headers=who[k], json={"show_prices": True}).status_code == 403
        v = requests.get(f"{BASE}/families/{P101}/indesign", headers=who[k], params={"theme": "minimal", "prices": "true"}).json()
        assert "price_label" not in v and not any("price" in st for st in v["styles"])


def test_on_owner_and_sales_manager_only(who):
    assert requests.patch(f"{BASE}/settings/meeting-prices", headers=who["owner"], json={"allowed": True}).json()["allowed"] is True
    for k in ("owner", "sales.manager"):
        s = requests.post(f"{BASE}/families/{P101}/present", headers=who[k]).json()
        assert s["prices_control"] is True
        r = requests.patch(f"{BASE}/present/{s['id']}", headers=who[k], json={"show_prices": True})
        assert r.status_code == 200 and r.json()["show_prices"] is True
        v = requests.get(f"{BASE}/families/{P101}/indesign", headers=who[k], params={"theme": "minimal", "prices": "true"}).json()
        assert any(st.get("price") for st in v["styles"])
    s = requests.post(f"{BASE}/families/{P101}/present", headers=who["consultant"]).json()
    assert "prices_control" not in s and "show_prices" not in s
    assert requests.patch(f"{BASE}/present/{s['id']}", headers=who["consultant"], json={"show_prices": True}).status_code == 403
    st = requests.post(f"{BASE}/meetings/start", headers=who["owner"], json={"family_id": P101}).json()
    assert st.get("show_prices") is False  # OFF at the start of every meeting
    requests.patch(f"{BASE}/settings/meeting-prices", headers=who["owner"], json={"allowed": False})
    assert "show_prices" not in requests.get(f"{BASE}/present/{s['id']}", headers=who["owner"]).json()


def test_pricing_access(who):
    for k in ("owner", "sales.manager", "consultant"):
        assert requests.get(f"{BASE}/families/{P101}/pricing", headers=who[k]).status_code == 200
    for k in ("designer", "publisher", "frontdesk", "estimator"):
        r = requests.get(f"{BASE}/families/{P101}/pricing", headers=who[k])
        assert r.status_code == 403 and r.json()["error"]["message"] == "Only sales staff can see prices"
    for k in ("designer", "publisher", "frontdesk"):
        assert requests.get(f"{BASE}/families/{P101}/price", headers=who[k]).status_code == 403
    for k in ("designer", "publisher", "frontdesk", "estimator"):  # same rule as Pricing for the explanation and payment comfort
        for r in (requests.post(f"{BASE}/families/{P101}/price/narrative", headers={**who[k], "X-VV-Force-AI-Failure": "1"}),
                  requests.get(f"{BASE}/families/{P101}/payment-comfort", headers=who[k])):
            assert r.status_code == 403 and r.json()["error"]["message"] == "Only sales staff can see prices"


def test_pricing_matches_engine(who):
    for fid in (P101,):  # REL3: the C-1102 family was deleted (LIVE1 P38 hygiene); P-101 still checks pricing == engine
        p = requests.get(f"{BASE}/families/{fid}/pricing", headers=who["consultant"]).json()
        e = requests.get(f"{BASE}/families/{fid}/price", headers=who["consultant"]).json()
        assert p["total"] == e["total"]
        priced = [x for r in p["rooms"] for x in r["items"] if x["state"] == "in"]
        assert len(priced) == len(e["lines"])
        assert "GST extra" in p["message"] and "₹" in p["message"]
        assert all(x["amount"] is None for r in p["rooms"] for x in r["items"] if x["state"] in ("custom", "off"))


def test_pricing_shows_custom_and_off(who):
    p = requests.get(f"{BASE}/families/{P101}/pricing", headers=who["owner"]).json()
    states = {x["state"] for r in p["rooms"] for x in r["items"]}
    assert {"in", "off", "custom"} <= states and p["custom_count"] >= 1 and "rate to be added" in p["message"]


def test_review_payload_has_no_price(who):
    rv = requests.get(f"{BASE}/families/{P101}/review", headers=who["owner"]).json()
    assert "price" not in rv and all("amount" not in x for x in rv["lines"])


def test_frozen_pdf_still_identical(who):
    import os
    from pymongo import MongoClient
    mdb = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]  # BOOK2: the original family a0780b1361d8 no longer exists — any family with a frozen version
    fids = [x["id"] for x in mdb.projects.find({"kind": "family", "archived": {"$ne": True}, "sels": {"$exists": True}}, {"id": 1, "sels": 1}).sort("id", 1)
            if any(isinstance(v, dict) and v.get("versions") for v in (x.get("sels") or {}).values())]
    checked = 0
    for fid in fids[:15]:  # REL3: live families only; a version whose stored file was swept answers a calm 404 (file_missing) and is skipped
        v = requests.get(f"{BASE}/families/{fid}/review", headers=who["owner"]).json()["versions"][0]
        r = requests.get(f"{BASE}/families/{fid}/selections/{v['ref']}/pdf", headers=who["owner"])
        if r.status_code == 404:
            assert r.json()["error"]["code"] in ("file_missing", "not_found"), r.text
            continue
        assert hashlib.sha256(r.content).hexdigest() == v["pdf_hash"]
        checked += 1
    assert checked, "no frozen PDF left to compare"
