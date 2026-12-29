"""HOME H6 over real HTTP: production link refusal (Host header), 404 test pages, rate limit 429, frame-check, rollout roles, garbage capture."""
import json
import os
import sys
import time

import httpx
import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import BASE, client_for  # noqa: E402

FX = json.load(open("/app/memory/product/home1/fixture.json"))
A, B, C = FX["a"], FX["b"], FX["c"]
PROD = {"host": "vvinterio.com"}


@pytest.fixture(scope="module")
def o():
    return client_for("owner@vvinterio.test")


def test_production_link_refusals(o):
    mid = C["model"]
    try:
        for url in ("https://vvinterio.com/vv", "https://localhost/x", "https://10.0.0.5/", "https://abc.preview.emergentagent.com/x", FX["tsite"]):
            r = o.put(f"/vv/models/{mid}/home-link", json={"url": url}, headers=PROD)
            assert r.status_code == 400, (url, r.status_code, r.text[:200])
            assert r.json()["error"]["message"], url
    finally:
        o.delete(f"/vv/models/{mid}/home-link")


def test_production_tsite_404_preview_200():
    for p in ("/home1/tsite", "/home1/tsite/deny", "/home1/tsite/hang"):
        assert httpx.get(BASE + p, headers=PROD, timeout=20).status_code == 404, p
    assert httpx.get(BASE + "/home1/tsite", timeout=20).status_code == 200
    assert httpx.get(BASE + "/home1/tsite/deny", timeout=20).status_code == 200


def test_frame_check_nothing_saved(o):
    before = o.get(f"/vv/models/{A['model']}/home-link").json()
    r = o.get("/home6/frame-check", params={"url": FX["tsite"]})
    assert r.status_code == 200, r.text[:300]
    assert o.get(f"/vv/models/{A['model']}/home-link").json() == before


def test_rollout_roles(o):
    r = o.get("/home6/rollout")
    assert r.status_code == 200
    txt = json.dumps(r.json()).upper()
    for t in ("AQUA", "ARIES", "MARINE", "OLIVE", "ORION", "PEARL"):
        assert t in txt, t
    assert client_for("consultant@vvinterio.test").get("/home6/rollout").status_code == 403


def test_garbage_capture_not_saved_then_rate_limit(o):
    sid = A["session"]
    n0 = len(o.get(f"/home2/{sid}/designs").json().get("designs", []))
    codes = []
    for i in range(31):
        r = o.post(f"/home2/{sid}/designs", data={"meta": "not json {{"}, files={"picture": ("p.jpg", b"x", "image/jpeg")})
        codes.append(r.status_code)
        if r.status_code == 429:
            last = r
            break
    assert codes[0] == 400, codes
    assert codes[-1] == 429, codes
    msg = last.json()["error"]["message"]
    assert "Too many saves" in msg, msg
    assert "Ref" in json.dumps(last.json()), last.text
    assert len(o.get(f"/home2/{sid}/designs").json().get("designs", [])) == n0
