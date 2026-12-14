import httpx
from conftest import BASE


def test_lockout_fresh_account(owner, suffix):
    email = f"tscheck-lock-{suffix}@vvinterio.test"
    r = owner.post("/people", json={"name": f"tscheck-lock-{suffix}", "email": email, "role": "Consultant", "branch": "Main showroom"})
    assert r.status_code in (200, 201), r.text
    for _ in range(5):
        assert httpx.post(f"{BASE}/auth/login", json={"email": email, "password": "wrong-pw"}).status_code == 401
    r = httpx.post(f"{BASE}/auth/login", json={"email": email, "password": "wrong-pw"})
    assert r.status_code == 429 and "Too many attempts — try again in 15 minutes" in r.text
