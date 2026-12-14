import httpx
from conftest import BASE, login, client_for


def test_owner_me(owner):
    r = owner.get("/auth/me")
    assert r.status_code == 200
    assert "owner" in r.text.lower()


def test_wrong_password():
    r = login("owner@vvinterio.test", "wrong-pass")
    assert r.status_code == 401
    assert r.json()["error"]["message"] == "Email or password is incorrect"


def test_people_create_duplicate_revoke(owner, suffix):
    email = f"tscheck-people-{suffix}@vvinterio.test"
    r = owner.post("/people", json={"name": f"tscheck-people-{suffix}", "email": email, "role": "Consultant", "branch": "Main showroom"})
    assert r.status_code in (200, 201), r.text
    body = r.json()
    pw = body.get("temporary_password")
    pid = body.get("id") or body.get("person", {}).get("id")
    assert pw and pid, body
    d = owner.post("/people", json={"name": "tscheck dup", "email": email, "role": "Consultant", "branch": "Main showroom"})
    assert d.status_code in (400, 409, 422)
    assert "This email is already in the studio" in d.text
    emp = client_for(email, pw)
    assert emp.get("/auth/me").status_code == 200
    rv = owner.post(f"/people/{pid}/revoke")
    assert rv.status_code == 200, rv.text
    assert emp.get("/auth/me").status_code == 401


def test_consultant_people_forbidden(consultant):
    r = consultant.get("/people")
    assert r.status_code == 403
    assert "Only the owner can manage people" in r.text


def test_unauth_api_and_private_image(owner):
    assert httpx.get(f"{BASE}/library/items").status_code == 401
    item = owner.get("/library/items/sofas:1").json()
    r = httpx.get(f"{BASE}/media/{item['hero_asset']}/card")
    assert r.status_code == 401
    assert "VV-" in r.text  # correlation reference
    assert owner.get(f"/media/{item['hero_asset']}/card").status_code == 200
