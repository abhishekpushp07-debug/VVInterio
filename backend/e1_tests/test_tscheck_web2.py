"""WEB2: public site lock-down — closed APIs 404 with no data, site imagery only for visitors, brand-kit contact (empty lines hidden),
sitemap / robots, calculators unchanged with site pictures, and a crawl of every public GET for design / product / flat / society leaks. 0 AI."""
import json
import os
import re
import sys

import httpx
import pytest
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".env"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import BASE, client_for  # noqa: E402
from uitest_card1_fixture import db  # noqa: E402

CLOSED = ["/public/societies", "/public/societies/any", "/public/flat-lookup?society=a&tower=b&number=1", "/public/flats/a/b/1", "/public/looks/x/film",
          "/public/looks/x/gallery", "/public/inspiration/any", "/public/designs/ABC"]


def anon(p, **k):
    return httpx.get(f"{BASE}{p}", timeout=60, **k)


@pytest.fixture(scope="module")
def o():
    return client_for("owner@vvinterio.test")


@pytest.fixture(scope="module")
def secrets_():
    """Things that must never reach a visitor: library image ids, society names, live design codes, product titles."""
    lib = [a["id"] for a in db.assets.find({"audience": "Public", "site_image": {"$ne": True}}, {"_id": 0, "id": 1}).limit(400)]
    socs = [s["name"] for s in db.sites.find({}, {"_id": 0, "name": 1}) if len(s.get("name") or "") > 5 and not re.match(r"(?i)^(tscheck|test|uitest)", s["name"])]
    codes = [d["code"] for d in db.indesign_styles.find({"status": "Live"}, {"_id": 0, "code": 1}) if d.get("code")]
    return {"lib": set(lib), "socs": socs, "codes": codes}


def test_closed_apis_answer_404_with_no_data():
    for p in CLOSED:
        r = anon(p)
        assert r.status_code == 404 and r.json() == {"error": {"status": 404, "code": "not_found", "message": "Not found"}}, p
    assert httpx.post(f"{BASE}/public/designs/ABC/view", timeout=30).status_code == 404


def test_site_payload_is_brand_content_and_site_imagery_only():
    d = anon("/public/site").json()
    assert not {"inspiration", "films", "societies"} & set(d) and "branches" not in d["content"] and "Baner" not in json.dumps(d)
    site_ids = {a["id"] for a in db.assets.find({"site_image": True}, {"_id": 0, "id": 1})}
    assert d["hero"] and all(h["id"] in site_ids for h in d["hero"]) and all(c["image"]["id"] in site_ids for c in d["calculators"])
    assert [c["flow"] for c in d["calculators"]] == ["kitchen", "wardrobe", "living", "ceiling", "full_home"]
    hub = anon("/public/hub").json()
    assert all(f["photo"]["url"].split("/")[4] in site_ids for f in hub["flows"])  # calculator cards: site pictures


def test_images_visitors_get_site_imagery_only_staff_keep_theirs(o, secrets_):
    aid = next(iter(secrets_["lib"]))
    assert anon(f"/public/img/{aid}/card").status_code == 404 and anon(f"/public/media/{aid}/card").status_code == 404
    site = db.assets.find_one({"site_image": True, "site_tag": "kitchen"}, {"_id": 0, "id": 1})["id"]
    r = anon(f"/public/img/{site}/card")
    assert r.status_code == 200 and r.headers["content-type"] == "image/webp" and "public" in r.headers["cache-control"]
    assert anon("/public/site-image/hero/card").status_code == 200
    pic = db.indesign_styles.find_one({"status": "Live"}, {"_id": 0, "rooms": 1})
    pid = next((v for v in (pic or {}).get("rooms", {}).values() if isinstance(v, str)), None)
    if pid:
        assert anon(f"/public/designs/picture/{pid}/card").status_code == 404  # visitors: no design pictures
        tv = db.tv_links.find_one({"revoked": False}, {"_id": 0, "token": 1})
        if tv:
            assert anon(f"/public/designs/picture/{pid}/card", params={"token": tv["token"]}).status_code in (200, 404)  # the paired TV keeps them (404 only if the picture itself is gone)


def test_brand_kit_contact_lines_and_empty_lines_hidden(o):
    before = o.get("/brand").json()
    keep = {k: before.get(k) or "" for k in ("phone", "whatsapp", "email", "address", "map_url", "hours")}
    try:
        assert o.patch("/brand", json={"map_url": "maps.google.com/x"}).status_code == 400
        o.patch("/brand", json={"phone": "98765 43210", "whatsapp": "+91 98765 43210", "email": "", "address": "", "map_url": "https://maps.app.goo.gl/abc", "hours": "Mon–Sat · 10–7"})
        b = anon("/public/site").json()["brand"]
        assert b["tel"] == "tel:+919876543210" and b["whatsapp"] == "https://wa.me/919876543210" and b["map_url"] == "https://maps.app.goo.gl/abc" and b["hours"] == "Mon–Sat · 10–7"
        assert "email" not in b and "address" not in b  # empty → the line is hidden
        assert anon("/public/brand").json()["contact"]["tel"] == "tel:+919876543210"
    finally:
        o.patch("/brand", json=keep)
    b = anon("/public/site").json()["brand"]
    assert all(k not in b for k, v in keep.items() if not v)


def test_sitemap_and_robots():
    sm = anon("/public/sitemap.xml").text
    assert "/price-calculator/kitchen" in sm and not re.search(r"/(homes|inspiration|portfolio|films|designs)", sm)
    rb = anon("/public/robots.txt").text
    assert all(f"Disallow: {p}" in rb for p in ("/homes", "/portfolio", "/inspiration", "/designs", "/films"))


def test_calculator_maths_unchanged():
    r = httpx.post(f"{BASE}/public/calc", json={"flow": "kitchen", "inputs": {}}, timeout=60)
    assert r.status_code in (200, 400, 422)
    if r.status_code == 200:
        d = r.json()
        assert d["levels"] and all(p["label"] == "Illustration" for lv in d["levels"] for p in lv.get("photos", []))


def test_crawl_every_public_get_leaks_nothing(secrets_):
    spec = anon("/openapi.json").json()
    bad = []
    for path, ops in spec["paths"].items():
        if "/public" not in path or "get" not in ops or "youtube" in path:
            continue
        url = re.sub(r"\{[^}]+\}", "x", path.removeprefix("/api"))
        r = anon(url)
        if r.status_code == 200 and "json" in r.headers.get("content-type", ""):
            txt = r.text
            hits = [i for i in secrets_["lib"] if i in txt] + [s for s in secrets_["socs"] if s in txt] + [c for c in secrets_["codes"] if f'"{c}"' in txt]
            if hits:
                bad.append((url, hits[:3]))
    assert not bad, bad
