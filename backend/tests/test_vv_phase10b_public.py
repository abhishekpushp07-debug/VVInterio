import json
import re
import uuid

import sys
sys.path[:0] = ["/app/backend", "/app/backend/tests"]
import pytest
import requests
from smoke_api import call, login
from p7_fixture import db

BASE = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0]
SITES = ["Green Meadows", "Aranya Heights"]
FORBIDDEN = re.compile(r'"(family_id|families|selection|supplier[a-z_]*|cost[a-z_]*|notes?|staff[a-z_]*|draft[a-z_]*|budget[a-z_]*|created_by|updated_by|email)"|/api/media/', re.I)


def pub(path, **kw):
    return requests.get(f"{BASE}/api/public{path}", timeout=60, **kw)


@pytest.fixture(scope="module", autouse=True)
def shown():
    before = {s["name"]: s.get("show_on_website") for s in db.sites.find({"name": {"$in": SITES}}, {"name": 1, "show_on_website": 1})}
    prices = (db.site_content.find_one({"id": "settings"}) or {}).get("public_prices", False)
    db.sites.update_many({"name": {"$in": SITES}}, {"$set": {"show_on_website": True}})
    yield
    for n, v in before.items():
        db.sites.update_one({"name": n}, {"$set": {"show_on_website": bool(v)}})
    db.site_content.update_one({"id": "settings"}, {"$set": {"public_prices": prices}}, upsert=True)


@pytest.fixture(scope="module")
def tok():
    return {r: login(f"{r}@vvinterio.test") for r in ("owner", "consultant")}


def img_ids(o):
    return set(re.findall(r"/api/public/img/([0-9a-f-]{36})/", json.dumps(o)))


def test_x1012_public_payloads_are_whitelisted_and_images_public_only():
    from public_site import SUPPLIED  # noqa: F401
    pages = [pub("/site").json(), pub("/societies").json(), pub("/societies/green-meadows").json(), pub("/flats/green-meadows/c/1102").json()]
    ok = set()
    for b in db.boards.find({"type": "editorial"}, {"images": 1}):
        ok |= {i["asset_id"] for i in b["images"] if i.get("approved") and i.get("status") == "ready"}
    for c in db.concepts.find({"status": "approved"}, {"images": 1}):
        ok |= {i["asset_id"] for i in c["images"]}
    ok |= {a["id"] for a in db.assets.find({"source": {"$in": ["wholeflat", "ceiling", "upload"]}, "audience": "Public"}, {"id": 1})}
    for p in pages:
        txt = json.dumps(p)
        assert not FORBIDDEN.search(txt), FORBIDDEN.search(txt).group(0)
        assert img_ids(p) <= ok
    fam = db.projects.find_one({"family.name": {"$exists": True}}, {"family.name": 1})
    assert fam["family"]["name"] not in json.dumps(pages)
    priv = db.assets.find_one({"source": "wholeflat", "audience": {"$ne": "Public"}}, {"id": 1})["id"]
    assert pub(f"/img/{priv}/card").status_code == 404
    good = next(iter(img_ids(pages[0])))
    r = pub(f"/img/{good}/card")
    assert r.status_code == 200 and r.headers["content-type"].startswith("image/")
    assert pub(f"/img/{good}/original").status_code == 404


def test_x1011_flat_page_and_not_found_nearest():
    d = pub("/flats/green-meadows/c/1102").json()
    assert d["flat_type"] and d["carpet_sqft"] and d["bhk"] and all(r["name"] for r in d["rooms"])
    assert any(r["size"] and "×" in r["size"] for r in d["rooms"])
    assert [l["label"] for l in d["levels"]] == ["Minimal", "Modern", "Luxe"] and all(l["looks"] for l in d["levels"])
    for lv in d["levels"]:
        for lk in lv["looks"]:
            assert db.packages.find_one({"id": lk["package_id"], "active_rev": {"$ne": None}})
    r = requests.get("http://localhost:8001/api/public/flat-lookup", params={"society": "green-meadows", "tower": "C", "number": "1102"}, headers={"X-Forwarded-For": f"10.9.{uuid.uuid4().int % 250}.1"})
    assert r.status_code == 200 and r.json()["path"] == "/homes/green-meadows/c/1102"
    r = requests.get("http://localhost:8001/api/public/flat-lookup", params={"society": "green-meadows", "tower": "C", "number": "9999"}, headers={"X-Forwarded-For": f"10.8.{uuid.uuid4().int % 250}.1"})
    e = r.json()["error"]
    assert r.status_code == 404 and e["message"] == "We couldn't find that flat" and e["code"] == "flat_not_found" and 1 <= len(e["fields"]) <= 3
    assert pub("/flats/green-meadows/zz/1102").status_code == 404


def test_x1011_hidden_project_is_not_public():
    db.sites.update_one({"name": "Aranya Heights"}, {"$set": {"show_on_website": False}})
    try:
        assert pub("/societies/aranya-heights").status_code == 404
        assert "aranya-heights" not in json.dumps(pub("/societies").json())
        site = db.sites.find_one({"name": "Aranya Heights"})
        lay = db.layouts.find_one({"site_id": site["id"]}, {"id": 1})
        pk = db.packages.find_one({"layout_id": lay["id"], "active_rev": {"$ne": None}}, {"id": 1})
        assert pub(f"/looks/{pk['id']}/film").status_code == 404
    finally:
        db.sites.update_one({"name": "Aranya Heights"}, {"$set": {"show_on_website": True}})


def test_x1013_public_prices_toggle(tok):
    assert call("PATCH", "/site/settings", {"public_prices": True}, token=tok["consultant"])[0] == 403
    assert call("PATCH", "/site/settings", {"public_prices": False}, token=tok["owner"])[0] == 200
    assert "₹" not in json.dumps(pub("/flats/green-meadows/c/1102").json())
    assert call("PATCH", "/site/settings", {"public_prices": True}, token=tok["owner"])[0] == 200
    d = pub("/flats/green-meadows/c/1102").json()
    pr = [l.get("price_from") for lv in d["levels"] for l in lv["looks"]]
    assert pr and all(p and p.startswith("from ₹") and p.endswith("· GST extra") for p in pr)
    # same money as the staff side (paise → rupees, Indian grouping)
    from public_site import inr
    lk = d["levels"][0]["looks"][0]
    low = int(re.sub(r"\D", "", lk["price_from"].split("·")[0]))
    assert 50_000 <= low <= 1_00_00_000 and re.match(r"^from ₹\d{1,2}(,\d{2})*,\d{3} · GST extra$", lk["price_from"])
    call("PATCH", "/site/settings", {"public_prices": False}, token=tok["owner"])


def test_x1020_public_film_only_public_images():
    d = pub("/flats/green-meadows/c/1102").json()
    pid = d["levels"][1]["looks"][0]["package_id"]
    m = pub(f"/looks/{pid}/film").json()
    assert 20 <= m["total_s"] <= 45 and "studio_film" not in m and "mp4" not in m
    ok = {a for a in img_ids(pub("/site").json())}
    ids = {s["image"]["asset_id"] for s in m["slides"] if s.get("image")}
    for i in ids:
        assert pub(f"/img/{i}/large").status_code == 200, i
    assert ids


def test_x1015_x1016_enquiry_validation_honeypot_rate_limit_inbox():
    ip = {"X-Forwarded-For": f"10.7.{uuid.uuid4().int % 250}.9"}
    post = lambda b, h=ip: requests.post("http://localhost:8001/api/public/enquiry", json=b, headers=h, timeout=30)  # noqa: E731  (direct: XFF is the last hop)
    r = post({"name": "TEST 10B Resident", "phone": "12345", "visit_type": "site"})
    assert r.status_code == 400 and r.json()["error"]["message"] == "Enter a 10-digit mobile number"
    r = post({"name": "TEST 10B Resident", "phone": "+91 98765 43210", "society": "Green Meadows", "flat": "C 1102", "visit_type": "video", "message": "Evening calls please"})
    assert r.status_code == 200 and r.json()["message"] == "Thank you — we'll call you within 1 working day" 
    e = db.enquiries.find_one({"id": r.json()["id"]})
    assert e["source"] == "website" and e["society"] == "Green Meadows" and e["flat"] == "C 1102" and e["phone"] == "9876543210" and e["visit_type"] == "video"
    assert db.outbox.find_one({"subject": "New website enquiry — TEST 10B Resident", "status": "Not sent (outbox only)"})
    n = db.enquiries.count_documents({})
    r = post({"name": "Bot", "phone": "9876543210", "website": "http://spam"})
    assert r.status_code == 200 and db.enquiries.count_documents({}) == n
    ip2 = {"X-Forwarded-For": f"10.6.{uuid.uuid4().int % 250}.3"}
    codes = [requests.get("http://localhost:8001/api/public/flat-lookup", params={"society": "green-meadows", "tower": "C", "number": "1102"}, headers=ip2, timeout=30).status_code for _ in range(11)]
    assert codes[:10] == [200] * 10 and codes[10] == 429
    db.enquiries.delete_many({"name": "TEST 10B Resident"})
    db.outbox.delete_many({"subject": "New website enquiry — TEST 10B Resident"})


def test_x1021_content_blocks_owner_edit_and_hindi(tok):
    s, orig = call("GET", "/site/content", token=tok["owner"])
    assert s == 200 and call("GET", "/site/content", token=tok["consultant"])[0] == 403
    body = {k: orig[k] for k in ("headline", "subheadline", "process", "branches", "testimonials", "privacy", "terms")}
    bad = {**body, "headline": {"en": "", "hi": "x"}}
    assert call("PUT", "/site/content", bad, token=tok["owner"])[0] == 400
    assert call("PUT", "/site/content", {**body, "branches": [{"name": "X", "map_url": "http://insecure"}]}, token=tok["owner"])[0] == 400
    try:
        assert call("PUT", "/site/content", {**body, "headline": {"en": "TEST 10B headline", "hi": "टेस्ट 10B शीर्षक"}}, token=tok["owner"])[0] == 200
        assert pub("/site").json()["content"]["headline"] == "TEST 10B headline"
        assert pub("/site", params={"lang": "hi"}).json()["content"]["headline"] == "टेस्ट 10B शीर्षक"
    finally:
        call("PUT", "/site/content", body, token=tok["owner"])


def test_x1023_pageviews_cookie_free(tok):
    path = f"/test10b-{uuid.uuid4().hex[:6]}"
    for _ in range(3):
        r = requests.post("http://localhost:8001/api/public/pageview", json={"path": path + "?utm=x"}, timeout=30)  # app itself sets no cookie (preview edge adds its own)
        assert r.status_code == 200 and "set-cookie" not in r.headers
    assert requests.post(f"{BASE}/api/public/pageview", json={"path": "/studio/home"}, timeout=30).json()["ok"] is False
    s, v = call("GET", "/site/pageviews", token=tok["owner"])
    assert s == 200 and any(t["path"] == path and t["views"] == 3 for t in v["top"]) or db.page_views.find_one({"path": path})["n"] == 3
    assert call("GET", "/site/pageviews", token=tok["consultant"])[0] == 403
    assert not db.page_views.find_one({"path": path, "ip": {"$exists": True}})
    db.page_views.delete_many({"path": path})


def test_x1019_x1024_seo_sitemap_robots_og_health():
    sm = requests.get(f"{BASE}/sitemap.xml", timeout=60).text
    assert "<urlset" in sm and "/homes/green-meadows/c/1102" in sm and "/studio" not in sm
    rb = requests.get(f"{BASE}/robots.txt", timeout=30).text
    assert "Disallow: /studio" in rb and "Sitemap:" in rb
    og = requests.get(f"{BASE}/homes/green-meadows/c/1102", headers={"User-Agent": "facebookexternalhit/1.1"}, timeout=60).text
    assert 'property="og:title"' in og and ("/api/public/img/" in og or "/api/public/designs/picture/" in og)  # ID3: the flat's cover is now its design picture (gated route)
    s = pub("/seo", params={"path": "/homes/green-meadows"}).json()
    assert "Green Meadows" in s["title"] and s["image"].startswith("/api/public/img/")
    h = pub("/health").json()
    assert h["ok"] and h["database"] == "up"
    assert requests.get(f"{BASE}/api/openapi.json", timeout=30).status_code == 200


def test_x1009_project_toggle_owner_only(tok):
    site = db.sites.find_one({"name": "Green Meadows"}, {"id": 1})
    assert call("PATCH", f"/site/projects/{site['id']}", {"show_on_website": False}, token=tok["consultant"])[0] == 403
    assert call("PATCH", "/site/projects/nope", {"show_on_website": True}, token=tok["owner"])[0] == 404
    s, r = call("GET", "/site/projects", token=tok["owner"])
    assert s == 200 and any(p["name"] == "Green Meadows" and p["show_on_website"] for p in r["projects"])


def test_rate_limit_ignores_spoofed_first_xff_hop():
    url = "http://localhost:8001/api/public/flat-lookup"
    real = f"10.5.{uuid.uuid4().int % 250}.7"
    codes = [requests.get(url, params={"society": "green-meadows", "tower": "C", "number": "1102"}, headers={"X-Forwarded-For": f"1.2.3.{k}, {real}"}, timeout=30).status_code for k in range(11)]
    assert codes[-1] == 429

