import httpx
from e1_tests.uitest_ind2_fixture import make
API = "http://localhost:8001/api"


def _h():
    r = httpx.post(f"{API}/auth/login", json={"email": "consultant@vvinterio.test", "password": "VVstudio#2026"})
    assert r.status_code == 200
    return {"Authorization": "Bearer " + r.json()["token"]}


def test_fixture_make_twice_and_older_family_inspiration():
    a = make("sdet INSP5 r3")           # first run
    b = make("sdet INSP5 r3")           # rerun with same name: no KeyError / 409
    assert a["vv"]["customer"] and b["vv"]["customer"] and b["older"]["family"]
    h = _h()
    s = httpx.post(f"{API}/meetings/start", json={"family_id": b["older"]["family"], "unit_id": b["older"]["unit"]}, headers=h, timeout=30)
    assert s.status_code == 200, s.text[:300]
    sid = s.json().get("id") or s.json().get("session_id") or s.json().get("session", {}).get("id")
    assert sid, s.text[:300]
    r = httpx.get(f"{API}/card1/{sid}/cards/inspiration", headers=h, timeout=60)
    assert r.status_code == 200, r.text[:300]
    d = r.json()
    assert d.get("vv") in (False, None)
    cards = d.get("cards") or [c for g in d.get("groups", []) for c in g.get("cards", [])]
    assert cards, list(d)
    c = cards[0]
    room = (d.get("all_spaces") or d.get("spaces") or [{}])[0].get("id")
    body = {"key": c["key"], "kind": c["kind"], "title": c.get("title", ""), "rooms": [room] if room else [], "whole": not room}
    hr = httpx.post(f"{API}/card1/{sid}/heart", json=body, headers=h, timeout=30)
    assert hr.status_code == 200, hr.text[:300]
    r2 = httpx.get(f"{API}/card1/{sid}/cards/inspiration", headers=h, timeout=60)
    assert c["key"] in r2.json()["hearts"]
    httpx.post(f"{API}/card1/{sid}/unheart", json={"key": c["key"]}, headers=h, timeout=30)
