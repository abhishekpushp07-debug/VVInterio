# POL1 (P1.1 compare, P1.2 private quotation links, P1.3 review queue) + COST1 regression, via the PUBLIC preview URL.
import os
import random
import uuid
from urllib.parse import unquote

import pytest
import requests
from dotenv import dotenv_values
from pymongo import MongoClient

FE = dotenv_values("/app/frontend/.env")
BE = dotenv_values("/app/backend/.env")
BASE = FE["REACT_APP_BACKEND_URL"].rstrip("/")
API = BASE + "/api"
PW = BE["SEED_STAFF_PASSWORD"]
DB = MongoClient(BE["MONGO_URL"])[BE["DB_NAME"]]
UNIT, STYLE = "5c8e99951de3", "minimal-1"


def client(email):
    s = requests.Session()
    r = s.post(f"{API}/auth/login", json={"email": email, "password": PW}, timeout=30)
    if r.status_code != 200:
        pytest.skip(f"login failed {email}")
    s.headers["Authorization"] = f"Bearer {r.json()['token']}"
    return s


def ok(r):
    assert r.status_code == 200, r.text
    return r.json()


@pytest.fixture(scope="module")
def owner():
    return client("owner@vvinterio.test")


@pytest.fixture(scope="module")
def consultant():
    return client("consultant@vvinterio.test")


@pytest.fixture(scope="module")
def estimator():
    return client("estimator@vvinterio.test")


@pytest.fixture(scope="module")
def fam(owner):
    mob = str(random.SystemRandom().choice([7, 8, 9])) + "".join(random.SystemRandom().choice("0123456789") for _ in range(9))
    r = ok(owner.post(f"{API}/families", json={"name": f"tscheck-cost1-pol1t-{uuid.uuid4().hex[:6]}", "mobile": mob, "consent": True}))
    fid = r.get("id") or r["family"]["id"]
    ok(owner.post(f"{API}/families/{fid}/flats", json={"unit_id": UNIT}))
    v = ok(owner.get(f"{API}/families/{fid}/customise"))["version"]
    ok(owner.patch(f"{API}/families/{fid}/selection", json={"op": "choose", "version": v, "unit_id": UNIT, "style_id": STYLE}))
    return fid


@pytest.fixture(scope="module")
def v1v2(owner, consultant, fam):
    v1 = ok(consultant.post(f"{API}/families/{fam}/quotations", json={}))
    line = next(x for x in v1["lines"] if x["basis"] == "nos" and x["rate"] > 0)
    ok(consultant.post(f"{API}/quotations/{v1['id']}/send"))
    v2 = ok(consultant.patch(f"{API}/quotations/{v1['id']}/lines/{line['id']}", json={"qty": line["qty"] + 1}))
    return v1, v2, line


# --- COST1 regression ---
def test_cost1_send_freezes_pdf_deal(owner, consultant, v1v2):
    v1, v2, line = v1v2
    assert v2["version"] == 2 and v2["status"] == "draft" and v2["id"] != v1["id"]
    assert ok(consultant.get(f"{API}/quotations/{v1['id']}"))["total"] == v1["total"]
    assert consultant.patch(f"{API}/quotations/{v2['id']}/lines/{line['id']}", json={"rate": 1, "reason": "x"}).status_code == 403
    r = ok(owner.patch(f"{API}/quotations/{v2['id']}/lines/{line['id']}", json={"rate": line["rate"] / 100, "reason": "same"}))
    assert r["id"] == v2["id"]
    p = consultant.get(f"{API}/quotations/{v1['id']}/pdf")
    assert p.status_code == 200 and p.content[:4] == b"%PDF"
    d = consultant.post(f"{API}/quotations/{v1['id']}/use-as-deal", json={})
    assert d.status_code == 200, d.text
    assert d.json()["quotation"]["id"] == v1["id"]


# --- P1.1 add/remove + compare ---
def test_add_remove_roles(consultant, estimator, v1v2):
    v1, v2, line = v1v2
    body = {"room": line["room"], "item": "TEST_brass handles", "basis": "nos", "qty": 4, "rate": 450, "reason": "Client asked"}
    assert consultant.post(f"{API}/quotations/{v2['id']}/lines", json=body).status_code == 403
    assert estimator.post(f"{API}/quotations/{v2['id']}/lines", json={**body, "reason": "  "}).status_code == 400
    v2b = ok(estimator.post(f"{API}/quotations/{v2['id']}/lines", json=body))
    assert v2b["id"] == v2["id"] and any(x["item"] == "TEST_brass handles" for x in v2b["lines"])
    tmp = ok(estimator.post(f"{API}/quotations/{v2['id']}/lines", json={**body, "item": "TEST_tmp"}))
    lid = next(x["id"] for x in tmp["lines"] if x["item"] == "TEST_tmp")
    assert consultant.delete(f"{API}/quotations/{v2['id']}/lines/{lid}", params={"reason": "x"}).status_code == 403
    after = ok(estimator.delete(f"{API}/quotations/{v2['id']}/lines/{lid}", params={"reason": "not needed"}))
    assert lid not in [x["id"] for x in after["lines"]]


def test_compare(consultant, v1v2):
    v1, v2, line = v1v2
    d = ok(consultant.get(f"{API}/quotations/{v1['id']}/compare/{v2['id']}"))
    ch = next(r for r in d["lines"] if r["id"] == line["id"])
    assert ch["qty_old"] == line["qty"] and ch["qty_new"] == line["qty"] + 1
    add = [r for r in d["lines"] if r["change"] == "added"]
    assert len(add) == 1 and add[0]["item"] == "TEST_brass handles" and add[0]["diff"] == 180000
    assert d["summary"]["added"] == 1 and d["summary"]["qty_changed"] == 1 and d["summary"]["removed"] == 0
    v2now = ok(consultant.get(f"{API}/quotations/{v2['id']}"))
    assert d["totals"]["total"]["diff"] == v2now["total"] - v1["total"]


@pytest.mark.parametrize("who", ["designer@vvinterio.test", "frontdesk@vvinterio.test", None])
def test_compare_privacy(v1v2, who):
    v1, v2, _ = v1v2
    c = client(who) if who else requests.Session()
    assert c.get(f"{API}/quotations/{v1['id']}/compare/{v2['id']}").status_code == (403 if who else 401)


# --- P1.2 links ---
def test_links_full(consultant, fam, v1v2):
    v1, v2, _ = v1v2
    r = consultant.post(f"{API}/quotations/{v2['id']}/links")
    assert r.status_code == 400 and r.json()["error"]["message"] == "Send the quotation first"
    d = ok(consultant.post(f"{API}/quotations/{v1['id']}/links"))
    assert d["url"].startswith("https://wa.me/") and d["link"] in unquote(d["url"]) and d["link"].startswith(BASE + "/q/")
    assert "7 days" in d["message"]
    doc = DB.quote_links.find_one({"id": d["id"]}, {"_id": 0})
    assert "token" not in doc and d["token"] not in str(doc)
    import hashlib
    assert doc["token_hash"] == hashlib.sha256(d["token"].encode()).hexdigest()
    pub = requests.get(f"{API}/public/q/{d['token']}")
    assert pub.status_code == 200 and "noindex" in pub.headers.get("x-robots-tag", "")
    p = pub.json()
    for k in ("id", "quotation_id", "family_id", "created_by", "sent_by"):
        assert k not in p
    for ln in p["lines"]:
        assert set(ln) <= {"room", "item", "category", "spec", "basis", "qty", "rate", "amount", "note", "kept"}
    for s in ("Rohan", "Meera", "Sneha", "edits", "rate_reason", v1["id"], fam):
        assert s not in pub.text, s
    pdf = requests.get(f"{API}/public/q/{d['token']}/pdf")
    assert pdf.status_code == 200 and pdf.headers["content-type"] == "application/pdf"
    links = ok(consultant.get(f"{API}/quotations/{v1['id']}/links"))["links"]
    assert links[0]["id"] == d["id"] and links[0]["status"] == "Active"
    ok(consultant.post(f"{API}/quotations/{v1['id']}/links/{d['id']}/revoke"))
    g = requests.get(f"{API}/public/q/{d['token']}")
    assert g.status_code == 410 and g.json()["error"]["message"] == "This link is no longer active"
    assert requests.get(f"{API}/public/q/unknown-token-xyz").status_code == 410
    tl = [t["text"] for t in DB.projects.find_one({"id": fam})["timeline"]]
    assert any("link opened in WhatsApp" in t for t in tl) and any("link revoked" in t for t in tl)


@pytest.mark.parametrize("who", ["designer@vvinterio.test", "frontdesk@vvinterio.test", None])
def test_links_privacy(consultant, v1v2, who):
    v1, _, _ = v1v2
    lid = ok(consultant.post(f"{API}/quotations/{v1['id']}/links"))["id"]
    c = client(who) if who else requests.Session()
    code = 403 if who else 401
    assert c.post(f"{API}/quotations/{v1['id']}/links").status_code == code
    assert c.get(f"{API}/quotations/{v1['id']}/links").status_code == code
    assert c.post(f"{API}/quotations/{v1['id']}/links/{lid}/revoke").status_code == code


def test_robots_sitemap():
    assert "Disallow: /q/" in requests.get(f"{BASE}/robots.txt").text
    assert "/q/" not in requests.get(f"{BASE}/sitemap.xml").text


# --- P1.3 review queue ---
@pytest.fixture()
def card():
    cid = f"tscheck-pol1t-{uuid.uuid4().hex[:8]}"
    DB.fit_cards.insert_one({"id": cid, "kind": "db", "room": "living", "level": "modern", "style": "modern-1", "camera_angle": "wide", "quality": 0.8,
                             "india_fit": 0.6, "materials": [], "colours": ["Greige"], "needs_review": ["materials", "colours"]})
    return cid


def test_review_flow(owner, card):
    q = ok(owner.get(f"{API}/asset1/review"))
    assert 140 <= q["count"] <= 170, q["count"]
    r = ok(owner.post(f"{API}/asset1/review/{card}", json={"field": "materials", "value": ["brass"]}))
    assert r["by"] == "Meera Kapoor" and r["left"] == ["colours"]
    r = ok(owner.post(f"{API}/asset1/review/{card}", json={"field": "colours", "confirm": True}))
    assert r["done"]
    c = DB.fit_cards.find_one({"id": card})
    assert c["field_reviews"]["colours"]["by"] == "Meera Kapoor" and c["needs_review"] == []
    assert not any(x["id"] == card for x in ok(owner.get(f"{API}/asset1/review"))["items"])
    ok(owner.post(f"{API}/asset1/review/{card}/undo"))
    ok(owner.post(f"{API}/asset1/review/{card}/undo"))
    c = DB.fit_cards.find_one({"id": card})
    assert c["materials"] == [] and sorted(c["needs_review"]) == ["colours", "materials"]


@pytest.mark.parametrize("who", ["consultant@vvinterio.test", "designer@vvinterio.test", "frontdesk@vvinterio.test", None])
def test_review_privacy(card, who):
    c = client(who) if who else requests.Session()
    code = 403 if who else 401
    assert c.get(f"{API}/asset1/review").status_code == code
    assert c.post(f"{API}/asset1/review/{card}", json={"field": "materials", "value": ["brass"]}).status_code == code
    assert c.post(f"{API}/asset1/review/{card}/undo").status_code == code
