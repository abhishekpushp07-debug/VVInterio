import httpx
from conftest import BASE
from test_tscheck_p5_families import GM_C1102, mob


def test_name_as_typed_flat_type_retained_in_tv_state(consultant, suffix):
    a = consultant.post("/families", json={"name": f"TEST tscheck{suffix} Mehta family", "mobile": mob()}).json()
    assert a["name"] == f"TEST tscheck{suffix} Mehta family"
    f = consultant.post("/families", json={"name": f"TEST tscheck{suffix} Rao", "mobile": mob(), "unit_id": GM_C1102,
                                          "budget_band": "SECRETB", "brief": "SECRETBR", "members": [{"name": "Qwertyzz", "relation": "Father"}]}).json()
    assert f["name"] == f"TEST tscheck{suffix} Rao family"
    rooms = f["flats"][0]["rooms"]
    liv = next(x for x in rooms if "living" in x["name"].lower()); bal = next(x for x in rooms if "balcony" in x["name"].lower())
    consultant.patch(f"/families/{f['id']}/rooms", json={"unit_id": GM_C1102, "room_id": liv["room_id"], "retained": "Sofa"})
    consultant.patch(f"/families/{f['id']}/rooms", json={"unit_id": GM_C1102, "room_id": bal["room_id"], "scope": "deferred"})
    sid = consultant.post(f"/families/{f['id']}/present").json()["id"]
    code = consultant.post(f"/present/{sid}/tv").json()["code"]
    tok = httpx.post(f"{BASE}/public/tv/claim", json={"code": code}).json()["token"]
    r = httpx.get(f"{BASE}/public/tv/state", params={"token": tok})
    consultant.post(f"/present/{sid}/end")
    assert r.status_code == 200
    s = r.json(); txt = r.text
    assert s["family"] == f"TEST tscheck{suffix} Rao family"
    assert s["flat"]["flat_type"]["name"] == "3 BHK Type C"
    tr = {x["name"]: x for x in s["rooms"]}
    assert tr[liv["name"]]["retained"] == "Sofa" and tr[bal["name"]]["scope"] == "deferred"
    for leak in ["SECRETB", "Qwertyzz", f["mobile"] if "mobile" in f else "zzzz"]:
        assert leak not in txt
