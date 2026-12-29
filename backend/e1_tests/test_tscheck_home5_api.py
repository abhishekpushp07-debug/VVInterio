"""HOME5 API read-only checks (phone app uses the same endpoints)."""
import httpx

API = "http://localhost:8001/api"
A, B, C, NF = "f1471d28b087", "f9c5e77306ec", "12f34a28c431", "3d3827392605"


def _h():
    r = httpx.post(f"{API}/auth/login", json={"email": "owner@vvinterio.test", "password": "VVstudio#2026"})
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.json()['token']}"}


def test_meeting_home_presence():
    h = _h()
    ra = httpx.get(f"{API}/home1/meetings/{A}", headers=h)
    assert ra.status_code == 200 and ra.json().get("home"), ra.text[:200]
    rc = httpx.get(f"{API}/home1/meetings/{C}", headers=h)
    assert rc.status_code == 200 and not rc.json().get("home"), rc.text[:200]


def test_indesign_switch_off():
    r = httpx.get(f"{API}/home1/settings", headers=_h())
    assert r.status_code == 200 and r.json().get("indesign_in_meeting") is False, r.text[:200]


def test_designs_list_and_auth():
    h = _h()
    r = httpx.get(f"{API}/home2/{A}/designs", headers=h)
    assert r.status_code == 200, r.text[:200]
    assert httpx.get(f"{API}/home2/{A}/designs").status_code in (401, 403)
