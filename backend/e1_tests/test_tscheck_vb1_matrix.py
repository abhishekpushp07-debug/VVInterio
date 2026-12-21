import json, httpx, pytest

B = "http://localhost:8001/api"
PW = "VVstudio#2026"


def tok(email):
    r = httpx.post(f"{B}/auth/login", json={"email": email, "password": PW}, timeout=30)
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.json()['token']}"}


@pytest.fixture(scope="module")
def owner():
    return tok("owner@vvinterio.test")


def test_rows_and_counts(owner):
    d = httpx.get(f"{B}/vb1/boards", headers=owner, timeout=30).json()
    bs = d["by_source"]  # VB2 supersedes VB1's 101: Home Vibe + Designs now join the 41 Inspirational vibes and the 60 palettes
    assert d["count"] == sum(bs.values()) and d["looks_total"] >= 500 and bs["palette"] == 60 and bs["inspirational"] == 41
    codes = [b["code"] for s in d["sections"] for b in s["boards"]]
    assert "UVB1M" not in codes
    assert d["sections"][0]["key"] == "whole"
    for s in d["sections"]:
        sc = [b["code"] for b in s["boards"]]
        assert len(sc) == len(set(sc)), s["key"]
    assert "price" not in json.dumps(d).lower()


def test_board_detail(owner):
    d = httpx.get(f"{B}/vb1/boards/MB-010", headers=owner, timeout=30).json()
    assert d["vibe"]["palette"]
    assert "price" not in json.dumps(d).lower()


def test_usage_roles():
    c = tok("consultant@vvinterio.test")
    assert httpx.get(f"{B}/vb1/usage", headers=c, timeout=30).status_code == 403
    f = tok("frontdesk@vvinterio.test")
    r = httpx.get(f"{B}/vb1/usage", headers=f, timeout=30)
    assert r.status_code == 200 and "usage" in r.json()


def test_moonlight_state(owner):
    sid = json.load(open("/app/memory/product/vb1/fixture.json"))["moonlight"]["session"]
    d = httpx.get(f"{B}/vb1/{sid}/state", headers=owner, timeout=30).json()
    assert d["use"]["whole"]["code"] == "UVB1M"
    assert len(d["spaces"]) == 5


def test_legacy_diff_file():
    d = json.load(open("/app/memory/product/vb1/legacy_plan_diff.json"))
    assert d["newly_changed_since_version"] == 0
    assert d["identical"] == d["checked"]
    s = json.load(open("/app/memory/product/vb1/snap_diff.json"))
    assert s["hearts"]["changed"] == 0 and s["versions"]["changed"] == 0
