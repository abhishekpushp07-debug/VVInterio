# INSP5 regression: sized media (?w=480|960), health/openapi, WoA aisle order/dedupe, no prices (read-only on session 6082519799f4)
import io
import os
import re

import pytest
import requests
from PIL import Image

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
SID = "6082519799f4"


@pytest.fixture(scope="module")
def s():
    ss = requests.Session()
    r = ss.post(f"{BASE_URL}/api/auth/login", json={"email": "owner@vvinterio.test", "password": "VVstudio#2026"})
    if r.status_code != 200:
        pytest.skip("login failed")
    return ss


@pytest.fixture(scope="module")
def tabs(s):
    out = {}
    for t in ("woa", "inspirational"):
        r = s.get(f"{BASE_URL}/api/card1/{SID}/{t}", timeout=60)
        out[t] = r
    return out


def _asset(tabs):
    for t in ("woa", "inspirational", "specific"):
        r = tabs[t]
        if r.status_code != 200:
            continue
        for g in r.json().get("groups", []):
            for c in g.get("cards", []):
                m = re.search(r"/api/media/([^/?]+)/card", c.get("img") or "")
                if m:
                    return m.group(1)
    pytest.skip("no media asset found")


def test_health_openapi():
    assert requests.get(f"{BASE_URL}/api/health").status_code == 200
    r = requests.get(f"{BASE_URL}/api/openapi.json")
    assert r.status_code == 200 and "paths" in r.json()


def test_tabs_200(tabs):
    for t, r in tabs.items():
        assert r.status_code == 200, (t, r.status_code, r.text[:200])


@pytest.mark.parametrize("w", [480, 960])
def test_sized_media(s, tabs, w):
    aid = _asset(tabs)
    r1 = s.get(f"{BASE_URL}/api/media/{aid}/card", params={"w": w}, timeout=60)
    assert r1.status_code == 200 and r1.headers["content-type"].startswith("image/webp")
    im = Image.open(io.BytesIO(r1.content))
    assert im.width <= w
    r2 = s.get(f"{BASE_URL}/api/media/{aid}/card", params={"w": w}, timeout=60)
    assert r2.content == r1.content
    assert not r1.content[:20].startswith(b"data:")


def test_unsupported_w_falls_back(s, tabs):
    aid = _asset(tabs)
    r = s.get(f"{BASE_URL}/api/media/{aid}/card", params={"w": 123})
    base = s.get(f"{BASE_URL}/api/media/{aid}/card")
    assert r.status_code == 200 and r.content == base.content


def test_media_requires_auth(tabs):
    aid = _asset(tabs)
    assert requests.get(f"{BASE_URL}/api/media/{aid}/card", params={"w": 960}).status_code in (401, 403)


def test_unknown_asset_404(s):
    assert s.get(f"{BASE_URL}/api/media/asset_nope/card", params={"w": 960}).status_code == 404


def test_woa_aisles_unique_one_sofa(tabs):
    d = tabs["woa"].json()
    ids = [g["id"] for g in d["groups"]]
    names = [g["name"] for g in d["groups"]]
    print("WOA aisles:", names)
    assert len(ids) == len(set(ids))
    assert len([n for n in names if "sofa" in n.lower() and "cushion" not in n.lower()]) <= 1  # soft furnishings keep own aisle by design
    cats = [c["id"] for c in d.get("categories", [])]
    assert len(cats) == len(set(cats))
    if any("sofa" in n.lower() for n in names):
        assert "sofa" in names[0].lower()


def test_no_prices(tabs):
    for t, r in tabs.items():
        txt = r.text
        assert "₹" not in txt and not re.search(r'"(price|mrp|rate|cost)"\s*:', txt, re.I), t
