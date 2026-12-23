"""CONT1 HTTP checks (read-only GETs; no writes, no AI)."""
import json
import httpx
import pytest

API = "http://localhost:8001"
FIX = "5de46e07c8b8"
OLIVE = "6082519799f4"
IDS = set(json.load(open("/app/memory/product/cont1/published_ids.json")))


@pytest.fixture(scope="module")
def c():
    t = httpx.post(f"{API}/api/auth/login", json={"email": "owner@vvinterio.test", "password": "VVstudio#2026"}).json()["token"]
    return httpx.Client(base_url=API, headers={"Authorization": f"Bearer {t}"}, timeout=180)


def grp(c, sid, tab, gid, name):
    r = c.get(f"/api/card1/{sid}/{tab}", params={"group": gid})
    assert r.status_code == 200
    return [g for g in r.json()["groups"] if g["name"] == name][0]["cards"]


def ai_pos(cards):
    return [i for i, x in enumerate(cards) if x["key"].split(":")[-1] in IDS]


def test_hearted_hidden_family_only(c):
    a = [x["key"] for x in grp(c, FIX, "inspirational", "c:false ceiling", "False ceiling")]
    b = [x["key"] for x in grp(c, OLIVE, "inspirational", "c:false ceiling", "False ceiling")]
    assert "picture:pic:3387491e9d35" in a
    assert "picture:pic:3387491e9d35" not in b


def test_woa_bedside_ai_first(c):
    p = ai_pos(grp(c, FIX, "woa", "c:bedside", "Bedside Tables"))
    assert len(p) == 28
    assert p[0] == 0, f"AI concepts start at index {p[0]}"


def test_woa_beds_ai_first(c):
    p = ai_pos(grp(c, FIX, "woa", "c:bed", "Bed Frames"))
    assert len(p) == 7
    assert p[0] < 12, f"Bed AI concepts start at index {p[0]}"


def test_insp_false_ceiling_ai_first(c):
    p = ai_pos(grp(c, FIX, "inspirational", "c:false ceiling", "False ceiling"))
    assert len(p) == 27
    assert p == list(range(27)), f"AI positions {p[:3]}..{p[-1]}"


def test_woa_false_ceiling_ai_first(c):
    p = ai_pos(grp(c, FIX, "woa", "c:false ceiling", "False ceiling"))
    assert len(p) == 27
    assert p == list(range(27)), f"AI positions {p}"


def test_insp_bedside_ai_first_and_hidden_absent(c):
    cards = grp(c, FIX, "inspirational", "c:bedside table", "Bedside table")
    assert ai_pos(cards) == list(range(28))
    assert "item:bedside:9" not in [x["key"] for x in cards]
    ai = [x for x in cards if x["key"].split(":")[-1] in IDS]
    assert all(x["title"].startswith("AI concept — VV Interio") for x in ai)


def test_home_jewels_hides_and_pinterest(c):
    r = c.get(f"/api/hj3/{FIX}/store", params={"room": "whole"})
    assert r.status_code == 200
    items = r.json()["items"]
    pin = sum("Pinterest" in (i.get("credit") or "") for i in items)
    assert 440 <= pin <= 480
