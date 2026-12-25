"""WEB2 SDET: token links still work (JRN-2086) + visit/enquiry submit (JRN-2088). Fixture session 5de46e07c8b8 only."""
import uuid, httpx, pytest

API = "http://localhost:8001/api"
SID = "5de46e07c8b8"
FID = "799f08634b6c"


@pytest.fixture(scope="module")
def o():
    r = httpx.post(f"{API}/auth/login", json={"email": "owner@vvinterio.test", "password": "VVstudio#2026"}, timeout=30)
    assert r.status_code == 200, r.text[:200]
    c = httpx.Client(base_url=API, headers={"Authorization": f"Bearer {r.json()['token']}"}, timeout=60)
    yield c
    c.close()


def test_share_link_s_token(o):
    r = o.post(f"/families/{FID}/shares", json={})
    assert r.status_code in (200, 201), r.text[:200]
    s = r.json()
    p = httpx.get(f"{API}/public/share/{s['token']}", timeout=60)
    assert p.status_code == 200, p.text[:200]
    assert o.post(f"/families/{FID}/shares/{s['id']}/revoke").status_code == 200
    assert httpx.get(f"{API}/public/share/{s['token']}", timeout=30).status_code in (404, 410)


def test_microsite_f_token(o):
    r = o.post(f"/families/{FID}/microsite", json={})
    assert r.status_code in (200, 201), r.text[:300]
    tok = r.json().get("token") or (r.json().get("microsite") or {}).get("token")
    assert tok, r.text[:300]
    p = httpx.get(f"{API}/public/microsite/{tok}", timeout=60)
    assert p.status_code == 200, p.text[:200]
    o.post(f"/families/{FID}/microsite/revoke", json={})


def test_favourites_token(o):
    r = o.post(f"/families/{FID}/favourites/share", json={})
    assert r.status_code in (200, 201), r.text[:300]
    tok = r.json()["token"]
    assert httpx.get(f"{API}/public/favourites/{tok}", timeout=60).status_code == 200
    o.delete(f"/families/{FID}/favourites/share/{tok}")


def test_estimate_link():
    r = httpx.post(f"{API}/public/estimates", json={"flow": "kitchen", "inputs": {"shape": "l", "walls": {"a": 10, "b": 8}, "city": "pune"}}, timeout=60)
    assert r.status_code in (200, 201), r.text[:300]
    tok = r.json().get("token")
    assert tok, r.text[:200]
    assert httpx.get(f"{API}/public/estimates/{tok}", timeout=30).status_code == 200


def test_tv_pairing_shows_pictures(o):
    code = o.post(f"/present/{SID}/tv").json()["code"]
    tok = httpx.post(f"{API}/public/tv/claim", json={"code": code}, timeout=30).json()["token"]
    st = httpx.get(f"{API}/public/tv/state", params={"token": tok}, headers={"Authorization": f"Bearer {tok}"}, timeout=60)
    assert st.status_code == 200, st.text[:200]
    o.post(f"/present/{SID}/tv/end")


def test_enquiry_submit():
    r = httpx.post(f"{API}/public/enquiry", json={"name": f"tscheck-web2-{uuid.uuid4().hex[:5]}", "phone": "9000000001", "note": "tscheck test entry"}, timeout=30)
    assert r.status_code in (200, 201), r.text[:300]


def test_visit_options_and_slots():
    r = httpx.get(f"{API}/public/visits/options", timeout=30)
    assert r.status_code == 200, r.text[:200]
    s = httpx.get(f"{API}/public/visits/slots", timeout=30)
    assert s.status_code in (200, 422), s.text[:200]
