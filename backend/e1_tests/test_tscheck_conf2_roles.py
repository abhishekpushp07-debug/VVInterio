"""CONF2 JRN-2047: Owner, Consultant, Front desk, Designer can confirm; Estimator cannot. Test-only fixture session only."""
import time
import pytest
from conftest import client_for

SID = "5de46e07c8b8"  # tscheck Meas Family — test-only fixture
ROOM = "e38504f2f0"


def change(owner):
    r = owner.post(f"/card1/{SID}/heart", json={"key": "jewel:06085c20b5df47d49a4d929fcae404b4", "kind": "jewel",
                                               "title": f"tscheck conf2 role {time.time()}", "rooms": [ROOM]})
    assert r.status_code == 200, r.text
    assert owner.get(f"/card1/{SID}/hub").json()["version"]["changed"] is True


@pytest.mark.parametrize("email", ["owner@vvinterio.test", "consultant@vvinterio.test", "frontdesk@vvinterio.test", "designer@vvinterio.test"])
def test_role_can_confirm(owner, email):
    change(owner)
    n = owner.get(f"/card1/{SID}/hub").json()["version"]["n"]
    c = client_for(email)
    r = c.post(f"/card1/{SID}/confirm", json={"anyway": True})
    assert r.status_code == 200, f"{email}: {r.status_code} {r.text[:200]}"
    assert r.json()["version"]["n"] == n + 1


def test_estimator_cannot_confirm(owner):
    change(owner)
    n = owner.get(f"/card1/{SID}/hub").json()["version"]["n"]
    e = client_for("estimator@vvinterio.test")
    r = e.post(f"/card1/{SID}/confirm", json={"anyway": True})
    assert r.status_code in (401, 403), f"{r.status_code} {r.text[:200]}"
    assert owner.get(f"/card1/{SID}/hub").json()["version"]["n"] == n
    owner.post(f"/card1/{SID}/confirm", json={"anyway": True})  # leave the fixture confirmed
