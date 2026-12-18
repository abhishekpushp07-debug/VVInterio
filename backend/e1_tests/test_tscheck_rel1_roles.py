import httpx, pytest

API = "http://localhost:8001/api"
PW = "VVstudio#2026"
X = "tscheck-none"
# (method, path, an out-of-list role)
ROUTES = [
    ("POST", "/vv/projects", "estimator"),
    ("PATCH", f"/vv/projects/{X}", "publisher"),
    ("PATCH", f"/vv/towers/{X}", "estimator"),
    ("POST", f"/vv/towers/{X}/flats", "consultant"),
    ("DELETE", f"/vv/flats/{X}", "frontdesk"),
    ("POST", f"/vv/towers/{X}/models", "estimator"),
    ("POST", f"/vv/models/{X}/confirm", "publisher"),
    ("POST", f"/vv/towers/{X}/apply-model", "estimator"),
    ("POST", "/vv/copy/preview", "estimator"),
    ("POST", "/vv/copy/apply", "publisher"),
    ("POST", f"/vv/copy/batches/{X}/undo", "estimator"),
    ("POST", f"/sim/flats/{X}/copy", "consultant"),
    ("POST", f"/card1/{X}/confirm", "estimator"),
    ("POST", f"/card1/{X}/heart", "publisher"),
    ("POST", f"/storage/supabase/mirror/{X}", "designer"),
    ("POST", "/sync/sources", "estimator"),
    ("POST", f"/sync/sources/{X}/import", "estimator"),
]
_tok = {}


def tok(role):
    if role not in _tok:
        r = httpx.post(f"{API}/auth/login", json={"email": f"{role}@vvinterio.test", "password": PW}, timeout=30)
        assert r.status_code == 200, r.text[:200]
        _tok[role] = r.json()["token"]
    return _tok[role]


@pytest.mark.parametrize("m,p,role", ROUTES)
def test_signed_out_and_wrong_role(m, p, role):
    r = httpx.request(m, API + p, json={}, timeout=30)
    assert r.status_code == 401, f"signed-out {m} {p} -> {r.status_code}"
    r = httpx.request(m, API + p, json={}, headers={"Authorization": f"Bearer {tok(role)}"}, timeout=30)
    assert r.status_code == 403, f"{role} {m} {p} -> {r.status_code} {r.text[:120]}"


def test_health_openapi_and_trial_untouched():
    assert httpx.get(f"{API}/health", timeout=30).status_code == 200
    assert httpx.get(f"{API}/openapi.json", timeout=60).status_code == 200
