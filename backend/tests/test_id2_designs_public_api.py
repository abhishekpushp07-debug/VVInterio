"""ID2 design catalogue — public-URL API checks (iteration 37). Run serially: pytest -n 0."""
import os
import re

import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL")
if not BASE_URL:
    for line in open("/app/frontend/.env"):
        if line.startswith("REACT_APP_BACKEND_URL="):
            BASE_URL = line.split("=", 1)[1].strip()
BASE_URL = BASE_URL.rstrip("/")
PW = __import__("dotenv").dotenv_values("/app/backend/.env")["SEED_STAFF_PASSWORD"]


def _login(email):
    r = requests.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": PW}, timeout=60)
    assert r.status_code == 200, r.text
    return r.json()["token"]


@pytest.fixture(scope="module")
def tok():
    return {r: _login(f"{r}@vvinterio.test") for r in ("owner", "designer", "consultant")}


def g(path, t=None, **kw):
    h = {"Authorization": f"Bearer {t}"} if t else {}
    return requests.get(f"{BASE_URL}/api{path}", headers=h, timeout=90, **kw)


# Designs list
def test_list_designs_all_roles(tok):
    for role, t in tok.items():
        r = g("/designs", t)
        assert r.status_code == 200, role
        d = r.json()
        assert len(d["designs"]) == 72
        for lv in ("minimal", "modern", "royal"):
            assert d["counts"][lv]["live"] + d["counts"][lv]["draft"] == 24 and d["counts"][lv]["live"] >= 20, d["counts"]  # ID3 Step 0: weak designs back to Draft
        assert {x["code"] for x in d["levels"]} == {"minimal", "modern", "royal"}


def test_list_designs_filter_and_errors(tok):
    r = g("/designs", tok["designer"], params={"level": "royal"})
    assert r.status_code == 200
    ds = r.json()["designs"]
    assert len(ds) == 24 and all(x["theme"] == "royal" and x["code"].startswith("LUX-") for x in ds)
    assert all(x["label"].startswith("Luxe ") for x in ds)
    assert all(x["hero"] and len(x["card_set"]) == 6 for x in ds if x["status"] == "Live") and all(x["missing"] for x in ds if x["status"] == "Draft")
    assert g("/designs", tok["designer"], params={"level": "garden"}).status_code == 400
    assert g("/designs").status_code == 401
    assert g("/designs/coverage").status_code == 401
    assert g("/designs/MIN-06").status_code == 401


# Coverage
def test_coverage(tok):
    r = g("/designs/coverage", tok["owner"])
    assert r.status_code == 200
    c = r.json()
    for lv in ("minimal", "modern", "royal"):
        assert c["levels"][lv]["live"] == c["levels"][lv]["live_with_6"] and c["levels"][lv]["live"] + c["levels"][lv]["draft"] == 24
    assert c["shared_heroes"] == [] and c["max_uses"] <= 3 and c["over_3"] == 0
    assert isinstance(c["kitchen_shapes"], dict) and isinstance(c["rooms_covered"], dict)
    live = sum(c["levels"][lv]["live"] for lv in c["levels"])
    assert c["rooms_covered"]["living"] >= live and c["rooms_covered"]["kitchen"] >= live  # every Live design has living + kitchen (Drafts may lack one)


# Design page
def test_design_page_min06(tok):
    r = g("/designs/MIN-06", tok["designer"])
    assert r.status_code == 200
    d = r.json()
    assert d["label"] == "Minimal 06" and d["code"] == "MIN-06"
    assert all(p.get("name") and p.get("hex") for p in d["palette"])
    assert d["materials"] and d["mood_words"] and d["signature"]
    pics = [p for rp in d["room_pictures"] for p in rp["pictures"]]
    assert pics and all(p.get("credit") for p in pics)
    assert d["poster"]["board"] == "MIN-06"
    assert len(d["prices"]) <= 12
    for p in d["prices"]:
        assert isinstance(p["low"], int) and 0 < p["low"] <= p["high"]
        assert p["society"] and not p["society"].startswith("tscheck")


def test_design_page_lowercase_and_404(tok):
    assert g("/designs/min-06", tok["designer"]).status_code == 200
    r = g("/designs/MIN-99", tok["designer"])
    assert r.status_code == 404


def test_poster_render_present_for_most(tok):
    ds = g("/designs", tok["designer"]).json()["designs"]
    rendered = 0
    sample = [x["code"] for x in ds][::6]  # 12 samples across levels
    for code in sample:
        if g(f"/designs/{code}", tok["designer"]).json()["poster"]["render"]:
            rendered += 1
    assert rendered >= len(sample) * 0.5, f"{rendered}/{len(sample)} rendered"


# Family-facing flat view
def test_flat_view_live_only_numbered(tok):
    r = g("/societies/5c38b20e89f9/flats/A-101", tok["consultant"], params={"theme": "minimal"})
    assert r.status_code == 200
    st = r.json()["styles"]
    assert st and all(re.match(r"^Minimal \d\d$", x["label"]) for x in st)


# Indicative price for a look of a new design
def test_indicative_price_new_design(tok):
    d = g("/designs/MOD-14", tok["designer"]).json()
    assert d["prices"], "MOD-14 has no priced looks"
    pid = d["prices"][0]["package_id"]
    r = g(f"/packages/{pid}/indicative-price", tok["consultant"])
    assert r.status_code == 200
    t = r.json()["total"]
    assert 0 < t["low"] <= t["high"]
