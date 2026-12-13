# Cycle 10b retest (iteration_25): public prices paise→rupees, XFF spoof-proof rate limit, flats 30/min, film fallback room matching
import re
import sys
import uuid
sys.path[:0] = ["/app/backend", "/app/backend/tests"]
import pytest
import requests
from smoke_api import call, login
from p7_fixture import db

BASE = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0]
LOCAL = "http://localhost:8001/api"
SITES = ["Green Meadows", "Aranya Heights"]


@pytest.fixture(scope="module")
def tok():
    return {r: login(f"{r}@vvinterio.test") for r in ("owner", "consultant")}


@pytest.fixture(scope="module", autouse=True)
def shown(tok):
    before = {s["name"]: (s["id"], bool(s.get("show_on_website"))) for s in db.sites.find({"name": {"$in": SITES}}, {"name": 1, "id": 1, "show_on_website": 1})}
    for n, (sid, _) in before.items():
        assert call("PATCH", f"/site/projects/{sid}", {"show_on_website": True}, token=tok["owner"])[0] == 200
    yield
    for n, (sid, v) in before.items():
        call("PATCH", f"/site/projects/{sid}", {"show_on_website": v}, token=tok["owner"])
    call("PATCH", "/site/settings", {"public_prices": False}, token=tok["owner"])


def flat(ip=None):
    h = {"X-Forwarded-For": f"9.9.9.9, {ip or f'10.{uuid.uuid4().int % 250}.{uuid.uuid4().int % 250}.4'}"}
    return requests.get(f"{LOCAL}/public/flats/green-meadows/c/1102", headers=h, timeout=60)


# HIGH fix: public prices == staff price low / 100 with Indian grouping
def test_public_price_matches_staff_paise(tok):
    assert call("PATCH", "/site/settings", {"public_prices": True}, token=tok["owner"])[0] == 200
    d = flat().json()
    site = db.sites.find_one({"name": "Green Meadows"}, {"id": 1})
    u = db.units.find_one({"site_id": site["id"], "number": "1102", "tower_id": db.towers.find_one({"site_id": site["id"], "code": "C"})["id"]})
    checked = 0
    for lv in d["levels"]:
        s, sv = call("GET", f"/societies/{site['id']}/flats/{u['label']}?theme={lv['level']}", token=tok["owner"])
        assert s == 200, sv
        staff = {c["package_id"]: c["price"]["low"] for c in sv["styles"] if c.get("package_id") and c.get("price")}
        for lk in lv["looks"]:
            p = lk["price_from"]
            assert re.match(r"^from ₹\d{1,2}(,\d{2})*,\d{3} · GST extra$", p), p
            rup = int(re.sub(r"\D", "", p.split("·")[0]))
            assert rup == round(staff[lk["package_id"]] / 100), (p, staff[lk["package_id"]])
            checked += 1
    assert checked >= 10
    print("sample:", d["levels"][0]["looks"][0]["price_from"])
    assert call("PATCH", "/site/settings", {"public_prices": False}, token=tok["owner"])[0] == 200
    assert "₹" not in flat().text


def test_inr_grouping():
    from public_site import inr
    assert inr(89600000) == "₹8,96,000" and inr(12345678900) == "₹12,34,56,789" and inr(50000) == "₹500"


# Rate limit: first XFF entry is spoofable and must not reset the bucket
def test_lookup_limit_not_reset_by_spoofed_first_hop():
    real = f"10.{uuid.uuid4().int % 250}.{uuid.uuid4().int % 250}.8"
    codes = [requests.get(f"{LOCAL}/public/flat-lookup", params={"society": "green-meadows", "tower": "C", "number": "1102"},
                          headers={"X-Forwarded-For": f"{uuid.uuid4().int % 250}.{k}.1.1, {real}"}, timeout=30).status_code for k in range(11)]
    assert codes[:10] == [200] * 10 and codes[10] == 429, codes


def test_flats_route_limited_30_per_min():
    real = f"10.{uuid.uuid4().int % 250}.{uuid.uuid4().int % 250}.9"
    codes = [requests.get(f"{LOCAL}/public/flats/green-meadows/c/1102", headers={"X-Forwarded-For": f"5.6.7.{k}, {real}"}, timeout=60).status_code for k in range(31)]
    assert codes[:30] == [200] * 30 and codes[30] == 429, codes
    r = requests.get(f"{LOCAL}/public/flats/green-meadows/c/1102", headers={"X-Forwarded-For": f"10.250.{uuid.uuid4().int % 250}.1"}, timeout=60)
    assert r.status_code == 200 and r.json()["number"] == "1102" and r.json()["tower_code"] == "C"
    e = requests.get(f"{LOCAL}/public/flats/green-meadows/c/1102", headers={"X-Forwarded-For": f"5.6.7.99, {real}"}, timeout=60).json()
    assert e["error"]["code"] == "rate_limited"


# Public film: room slides never show another room's image
def test_public_film_room_images_match_or_none():
    from lookfilm import words
    d = flat().json()
    ok_caps = {}
    for b in db.boards.find({"type": "editorial"}, {"images": 1}):
        for i in b.get("images", []):
            if i.get("asset_id"):
                ok_caps.setdefault(i["asset_id"], set()).add(i.get("caption") or "")
    bad, total, with_img = [], 0, 0
    for lv in d["levels"]:
        for lk in lv["looks"]:
            m = requests.get(f"{BASE}/api/public/looks/{lk['package_id']}/film", timeout=60).json()
            for s in m["slides"]:
                if s["kind"] != "room":
                    continue
                total += 1
                if not s.get("image"):
                    continue
                with_img += 1
                aid = s["image"]["asset_id"]
                assert requests.get(f"{BASE}/api/public/img/{aid}/large", timeout=60).status_code == 200
                caps = ok_caps.get(aid)
                if caps is not None and not any(words(c) & words(s["title"]) for c in caps):
                    # could be an eligible original (concept/supplied) — only flag board images w/ different room captions
                    bad.append((lk["name"], s["title"], list(caps)))
    print(f"room slides={total} with_image={with_img} mismatches={len(bad)}")
    assert not bad, bad[:5]
