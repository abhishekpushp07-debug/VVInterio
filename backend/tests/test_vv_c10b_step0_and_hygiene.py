# Cycle 10b — Step 0 fixes (film renderer v2, rights cleanup) + public-site hygiene/edge checks (testing agent)
import json
import re
import sys
import time
sys.path[:0] = ["/app/backend", "/app/backend/tests"]
import pytest
import requests
from smoke_api import call, login
from p7_fixture import db

BASE = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0].rstrip("/")


def pub(path, **kw):
    return requests.get(f"{BASE}/api/public{path}", timeout=60, **kw)


@pytest.fixture(scope="module")
def tok():
    return {r: login(f"{r}@vvinterio.test") for r in ("owner", "consultant")}


# Step 0b — rights cleanup
def test_rights_summary_supplied_public_zero(tok):
    s, r = call("GET", "/rights/summary", token=tok["owner"])
    assert s == 200, r
    print(r)
    assert r.get("supplied_public", 0) == 0


def test_rights_audit_cleanup_rows():
    assert db.rights_audit.count_documents({"batch": "c10b-cleanup"}) == 35
    assert db.rights_audit.count_documents({"batch": "c10b-cleanup", "to": "Private", "by": "System · Cycle 10b test-data cleanup"}) == 35


# Step 0a server — outdated old-renderer MP4 → re-render with renderer 2
def test_old_renderer_film_rerenders_v2(tok):
    import re as _re
    R = int(_re.search(r"^RENDERER = (\d+)", open("/app/backend/lookfilm.py").read(), _re.M).group(1))
    old = db.look_films.find_one({"status": "ready", "renderer": {"$ne": R}}, {"_id": 0})
    if not old:
        old = db.look_films.find_one({"renderer": R, "status": "ready"}, {"_id": 0})
        assert old, "no film to check"
        return
    pid = old["package_id"]
    s, r = call("POST", f"/looks/{pid}/film/render", token=tok["consultant"])
    assert s == 200, r
    assert r["status"] in ("queued", "rendering", "ready")
    for _ in range(50):
        time.sleep(5)
        s, r = call("GET", f"/looks/{pid}/film", token=tok["consultant"])
        if r["mp4"]["status"] in ("ready", "failed"):
            break
    assert r["mp4"]["status"] == "ready", r["mp4"]
    doc = db.look_films.find_one({"id": r["mp4"]["id"]}, {"_id": 0})
    assert doc["renderer"] == R


# Hygiene — public JSON
def test_public_json_no_family_or_private_media():
    soc = pub("/societies").json()["societies"]
    blobs = [pub("/site").text, pub("/site?lang=hi").text, json.dumps(soc)]
    for so in soc:
        blobs.append(pub(f"/societies/{so['slug']}").text)
    fams = [f.get("name") for f in db.families.find({}, {"name": 1}).limit(200) if f.get("name") and len(f.get("name")) > 4]
    for b in blobs:
        assert "/api/media/" not in b
        for n in fams:
            assert n not in b, f"family name {n} leaked"


def test_private_supplied_asset_img_404():
    a = db.assets.find_one({"audience": {"$ne": "Public"}, "source": {"$nin": ["ai", "generated"]}}, {"_id": 0, "id": 1})
    assert a
    for v in ("thumb", "card", "large"):
        assert pub(f"/img/{a['id']}/{v}").status_code == 404


def test_img_bad_variant_404():
    site = pub("/site").json()
    m = re.search(r"/api/public/img/([0-9a-f-]{36})/", json.dumps(site))
    if m:
        assert pub(f"/img/{m.group(1)}/card").status_code == 200
        assert pub(f"/img/{m.group(1)}/original").status_code == 404


def test_flat_page_unknown_society_404_and_no_cookie():
    r = pub("/flats/no-such/a/1")
    assert r.status_code == 404
    r2 = pub("/site")
    assert not [c for c in r2.cookies if c.name != "__cf_bm"]


def test_enquiry_validation_messages():
    r = requests.post(f"{BASE}/api/public/enquiry", json={"name": "TEST_x", "phone": "12345"}, timeout=60, headers={"X-Forwarded-For": "10.9.9.1"})
    if r.status_code == 429:
        pytest.skip("rate limited")
    assert r.status_code == 400
    assert "10-digit mobile number" in r.text


def test_staff_api_requires_auth():
    assert requests.get(f"{BASE}/api/site/content", timeout=60).status_code in (401, 403)
    assert requests.get(f"{BASE}/api/site/pageviews", timeout=60).status_code in (401, 403)


def test_consultant_cannot_edit_content(tok):
    s, _ = call("GET", "/site/content", token=tok["consultant"])
    assert s == 403
