"""APP6 JRN-1966: Home Jewels upload is Owner-only; Front desk is refused. Read-only calls (no rows written)."""
import httpx

API = "http://localhost:8001/api"
PW = "VVstudio#2026"


def _token(email):
    r = httpx.post(f"{API}/auth/login", json={"email": email, "password": PW}, timeout=30)
    assert r.status_code == 200, r.text[:200]
    return r.json()["token"]


def test_owner_reads_hj4_settings_and_uploads():
    h = {"Authorization": f"Bearer {_token('owner@vvinterio.test')}"}
    s = httpx.get(f"{API}/hj4/settings", headers=h, timeout=30)
    assert s.status_code == 200, s.text[:200]
    u = httpx.get(f"{API}/hj4/uploads", headers=h, timeout=30)
    assert u.status_code == 200, u.text[:200]


def test_frontdesk_refused_hj4():
    h = {"Authorization": f"Bearer {_token('frontdesk@vvinterio.test')}"}
    u = httpx.get(f"{API}/hj4/uploads", headers=h, timeout=30)
    assert u.status_code in (401, 403), u.status_code
    p = httpx.post(f"{API}/hj4/check", headers=h, json={}, timeout=30)
    assert p.status_code in (401, 403, 422) and p.status_code != 200, p.status_code
