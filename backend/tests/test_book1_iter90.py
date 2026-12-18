# BOOK1 (Your beautiful home as imagined) + POOL1 small fixes — T1 iter90, against the PUBLIC URL
import hashlib
import json
import os
import re

import fitz
import pytest
import requests
from dotenv import dotenv_values
from pymongo import MongoClient

BASE = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"
PW = dotenv_values("/app/backend/.env")["SEED_STAFF_PASSWORD"]
FID = None  # set by the autouse fixture: a fresh tscheck family (a07bb4094215 was archived)
PRICE = re.compile(r"₹|\bprices?\b|\bGST\b|\bMRP\b|\brate\b|\bamount\b|\bRs\.?\s*\d|\blakh|\bcost\b|\bINR\b", re.I)
EMPTY = "We'll design this room together next"


def sess(email="owner@vvinterio.test"):
    s = requests.Session()
    r = s.post(f"{BASE}/auth/login", json={"email": email, "password": PW}, timeout=30)
    assert r.status_code == 200, r.text
    s.headers["Authorization"] = f"Bearer {r.json()['token']}"
    return s


@pytest.fixture(scope="module", autouse=True)
def _fresh_family():
    """iter91: a fresh tscheck family on C-1102 (Balcony deferred, minimal-1 chosen)."""
    global FID
    import httpx
    from test_book1_hearts_iter91 import p7_family
    r = httpx.post(f"{BASE}/auth/login", json={"email": "owner@vvinterio.test", "password": PW}, timeout=30)
    c = httpx.Client(base_url=BASE, headers={"Authorization": f"Bearer {r.json()['token']}"}, timeout=180)
    FID = p7_family(c, "tscheck-iter90 regression")["id"]


@pytest.fixture(scope="module")
def O():
    return sess()


@pytest.fixture(scope="module")
def BK(O):
    r = O.get(f"{BASE}/book/families/{FID}", timeout=60)
    assert r.status_code == 200, r.text
    return r.json()


# --- book JSON structure
def test_book_structure(O, BK):
    kinds = [p["kind"] for p in BK["pages"]]
    assert kinds[:2] == ["cover", "home"] and kinds[-3:] == ["palette", "loved", "closing"]
    assert BK["total"] == len(BK["pages"]) == 17
    fam = O.get(f"{BASE}/families/{FID}", timeout=30).json()
    rooms = [p["title"] for p in BK["pages"] if p["kind"] == "room"]
    assert rooms == [r["name"] for r in BK["pages"][1]["rooms"]]
    bal = next(p for p in BK["pages"] if p["title"] == "Balcony")
    assert bal["empty"] is True and bal["note"] == EMPTY
    assert all(p["note"] == EMPTY for p in BK["pages"] if p["kind"] == "room" and p["empty"])
    assert [p["n"] for p in BK["pages"]] == list(range(1, 18))
    assert fam


def test_book_unit_param(O, BK):
    r = O.get(f"{BASE}/book/families/{FID}", params={"unit_id": BK["unit_id"]}, timeout=60)
    assert r.status_code == 200 and r.json()["total"] == BK["total"]


def test_book_no_prices(BK):
    assert not PRICE.findall(json.dumps(BK, ensure_ascii=False))


def test_book_unknown_family_404(O):
    r = O.get(f"{BASE}/book/families/nosuchfamily0", timeout=30)
    assert r.status_code == 404, f"{r.status_code} {r.text}"


# --- PDF
def test_book_pdf(O, BK):
    r = O.get(f"{BASE}/book/families/{FID}/pdf", timeout=120)
    assert r.status_code == 200 and r.headers["content-type"].startswith("application/pdf")
    assert "attachment" in r.headers.get("content-disposition", "")
    doc = fitz.open(stream=r.content, filetype="pdf")
    assert doc.page_count == BK["total"]
    for pg in doc:
        assert (round(pg.rect.width), round(pg.rect.height)) == (842, 595)
        assert not PRICE.findall(pg.get_text()), pg.get_text()[:300]
    assert EMPTY in " ".join(doc[12].get_text().split()).replace("’", "'")


# --- frozen selection PDF unchanged
def test_frozen_selection_pdf_identical(O):
    c = O.post(f"{BASE}/families/{FID}/confirm", json={}, timeout=120)
    assert c.status_code == 200, c.text
    ref, h = c.json()["ref"], c.json()["pdf_hash"]
    before = O.get(f"{BASE}/families/{FID}/selections/{ref}/pdf", timeout=60).content
    O.get(f"{BASE}/book/families/{FID}/pdf", timeout=120)
    O.get(f"{BASE}/book/families/{FID}", timeout=60)
    after = O.get(f"{BASE}/families/{FID}/selections/{ref}/pdf", timeout=60).content
    assert before == after and hashlib.sha256(after).hexdigest() == h


# --- TV mirror
def test_tv_mirror(O, BK):
    sid = O.post(f"{BASE}/families/{FID}/present", json={}, timeout=30).json()["id"]
    code = O.post(f"{BASE}/present/{sid}/tv", timeout=30).json()["code"]
    tok = requests.post(f"{BASE}/public/tv/claim", json={"code": code}, timeout=30).json()["token"]
    room = next(p for p in BK["pages"] if p["kind"] == "room" and p["design"])
    r = O.patch(f"{BASE}/present/{sid}", json={"chapter": "review", "focus": {"book_page": room["n"]}}, timeout=30)
    assert r.status_code == 200
    st = requests.get(f"{BASE}/public/tv/state", params={"token": tok}, timeout=60).json()
    assert st["book"]["n"] == room["n"] and st["book"]["title"] == room["title"] and st["book"]["total"] == BK["total"]
    assert not PRICE.findall(json.dumps(st, ensure_ascii=False))
    assert requests.get(f"{BASE}/public/tv/media/{room['design']}/large", params={"token": tok}, timeout=30).status_code == 200
    # out-of-range clamps
    O.patch(f"{BASE}/present/{sid}", json={"focus": {"book_page": 999}}, timeout=30)
    assert requests.get(f"{BASE}/public/tv/state", params={"token": tok}, timeout=60).json()["book"]["n"] == BK["total"]
    O.patch(f"{BASE}/present/{sid}", json={"focus": {"book_page": None}}, timeout=30)
    assert "book" not in requests.get(f"{BASE}/public/tv/state", params={"token": tok}, timeout=60).json()


# --- share link book
def test_share_book(O, BK):
    s = O.post(f"{BASE}/families/{FID}/shares", json={}, timeout=30).json()
    t = s["token"]
    assert s["path"] == f"/s/{t}"
    assert requests.get(f"{BASE}/public/share/{t}", timeout=30).status_code == 200
    bk = requests.get(f"{BASE}/public/share/{t}/book", timeout=60)
    assert bk.status_code == 200 and bk.json()["total"] == BK["total"]
    assert not PRICE.findall(bk.text)
    aid = next(p["design"] for p in bk.json()["pages"] if p.get("design"))
    assert requests.get(f"{BASE}/public/share/{t}/media/{aid}", params={"variant": "large"}, timeout=30).status_code == 200
    assert requests.get(f"{BASE}/public/share/{t}/media/zzzz00000000", params={"variant": "large"}, timeout=30).status_code == 404
    assert requests.get(f"{BASE}/public/share/{t}/media/{aid}", params={"variant": "original"}, timeout=30).status_code == 422
    O.post(f"{BASE}/families/{FID}/shares/{s['id']}/revoke", timeout=30)
    assert requests.get(f"{BASE}/public/share/{t}/book", timeout=30).status_code == 410
    assert requests.get(f"{BASE}/public/share/{t}/media/{aid}", params={"variant": "large"}, timeout=30).status_code == 410


# --- auth
def test_signed_out_401():
    assert requests.get(f"{BASE}/book/families/{FID}", timeout=30).status_code == 401
    assert requests.get(f"{BASE}/book/families/{FID}/pdf", timeout=30).status_code == 401


def test_other_roles():
    for e in ("consultant@vvinterio.test", "designer@vvinterio.test", "frontdesk@vvinterio.test"):
        r = sess(e).get(f"{BASE}/book/families/{FID}", timeout=60)
        assert r.status_code in (200, 403), (e, r.status_code)
        print(e, r.status_code)


# --- POOL1 fixes
def test_pool_interleave(O, BK):
    d = O.get(f"{BASE}/pool/flats/{BK['unit_id']}", params={"per": 96}, timeout=120).json()
    p0 = [x["key"] for x in O.get(f"{BASE}/pool/flats/{BK['unit_id']}", timeout=120).json()["items"]]
    p1 = [x["key"] for x in O.get(f"{BASE}/pool/flats/{BK['unit_id']}", params={"page": 1}, timeout=120).json()["items"]]
    assert p0 + p1 == [x["key"] for x in d["items"][:48]] and len(set(p0 + p1)) == 48  # paging stable, no dupes
    kinds = [x["kind"] for x in d["items"][:60]]
    nb = kinds.count("board")
    assert 6 <= nb <= 14, kinds
    first = kinds.index("board")
    assert first <= 7, kinds


def test_picture_title_fix(O):
    r = O.get(f"{BASE}/pictures/819f4b71c619", timeout=30)
    assert r.status_code == 200 and r.json()["title"] == "Sofa in the living room"
    env = dotenv_values("/app/backend/.env")
    p = MongoClient(env["MONGO_URL"])[env["DB_NAME"]].pictures.find_one({"id": "819f4b71c619"}, {"_id": 0, "name_was": 1, "title": 1})
    assert p["name_was"] and p["name_was"] != p["title"]
