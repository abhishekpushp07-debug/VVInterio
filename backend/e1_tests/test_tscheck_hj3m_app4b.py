# APP4b (phone Home Jewels) API backing: store = approved jewels only, ♥ several per room + Undo of the second keeps the first.
import httpx

API = "http://localhost:8001/api"
SID_B = "c0c82e89c865"  # uitest BOOK2 VV B session (fixture-owned)


def _client():
    c = httpx.Client(base_url=API, timeout=30)
    r = c.post("/auth/login", json={"email": "owner@vvinterio.test", "password": "VVstudio#2026"})
    assert r.status_code == 200, r.text
    c.headers["Authorization"] = f"Bearer {r.json()['token']}"
    return c


def test_store_approved_only_no_prices():
    c = _client()
    r = c.get(f"/hj3/{SID_B}/store", params={"room": "whole"})
    assert r.status_code == 200, r.text
    ids = {i["id"] for i in r.json()["items"]}
    assert "uhj3-14" not in ids and "uhj3-15" not in ids
    assert all(not any("price" in k for k in i) for i in r.json()["items"])


def test_two_hearts_undo_second_keeps_first():
    c = _client()
    room = c.get(f"/hj3/{SID_B}/store").json()["rooms"][0]["id"]
    keys = ["jewel:uhj3-02", "jewel:uhj3-09"]
    for k in keys:
        c.post(f"/card1/{SID_B}/unheart", json={"key": k})
    try:
        r1 = c.post(f"/card1/{SID_B}/heart", json={"key": keys[0], "kind": "jewel", "title": "Brass table lamp", "source": "Home Jewels", "rooms": [room], "whole": False})
        assert r1.status_code == 200, r1.text
        r2 = c.post(f"/card1/{SID_B}/heart", json={"key": keys[1], "kind": "jewel", "title": "Brass urli", "source": "Home Jewels", "rooms": [room], "whole": False})
        assert r2.status_code == 200, r2.text
        assert room in r2.json()["hearts"][keys[0]]["rooms"] and room in r2.json()["hearts"][keys[1]]["rooms"]
        u = c.post(f"/card1/{SID_B}/undo", json={"undo_id": r2.json()["undo_id"]})
        assert u.status_code == 200, u.text
        assert keys[0] in u.json()["hearts"] and keys[1] not in u.json()["hearts"]
    finally:
        for k in keys:
            c.post(f"/card1/{SID_B}/unheart", json={"key": k})
