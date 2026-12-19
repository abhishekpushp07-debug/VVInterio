import random
import httpx
from conftest import BASE

GM_C1102 = "5c8e99951de3"
AR_B502 = "7f39a60bb18b"


def mob():
    return "9" + "".join(random.SystemRandom().choice("0123456789") for _ in range(9))


def test_family_create_validate_dup_rooms_search_archive(consultant, suffix):
    bad = consultant.post("/families", json={"name": f"tscheck-p5-{suffix}", "mobile": "12345"})
    assert bad.status_code == 400 and "valid 10-digit" in bad.text
    m = mob()
    r = consultant.post("/families", json={"name": f"tscheck-p5-{suffix}", "mobile": m, "city": "Pune", "unit_id": GM_C1102,
                                           "members": [{"name": "Rohan", "relation": "Father", "decision_maker": True}]})
    assert r.status_code == 200, r.text
    f = r.json(); fid = f["id"]
    assert f["ref"].startswith("FS-2026-")
    fl = f["flats"][0]
    assert fl["label"] == "C-1102" and "3" in str(fl["flat_type"]["bhk"]) and fl["flat_type"]["carpet_sqft"] == 1450, fl
    assert len(fl["rooms"]) > 3
    dup = consultant.post("/families", json={"name": f"tscheck-p5-dup-{suffix}", "mobile": m})
    assert dup.status_code == 409 and "Open existing family" in dup.text
    bal = next(x for x in fl["rooms"] if "balcony" in x["name"].lower())
    liv = next(x for x in fl["rooms"] if "living" in x["name"].lower())
    assert consultant.patch(f"/families/{fid}/rooms", json={"unit_id": GM_C1102, "room_id": bal["room_id"], "scope": "deferred"}).status_code == 200
    r = consultant.patch(f"/families/{fid}/rooms", json={"unit_id": GM_C1102, "room_id": liv["room_id"], "retained": "Sofa"})
    rooms = {x["room_id"]: x for x in r.json()["flats"][0]["rooms"]}
    assert rooms[bal["room_id"]]["scope"] == "deferred" and rooms[liv["room_id"]]["retained"] == "Sofa"
    r = consultant.patch(f"/families/{fid}", json={"budget_band": "15-20L", "language": "HI", "source": "Walk-in", "move_in": "2026-09"})
    assert r.status_code == 200 and r.json()["family"]["budget_band"] == "15-20L"
    lst = consultant.get("/families", params={"q": m[-4:]}).json()["families"]
    hit = next(x for x in lst if x["id"] == fid)
    assert m not in hit["phone"] and hit["status"] == "New"
    assert any(x["id"] == fid for x in consultant.get("/families", params={"q": f"tscheck-p5-{suffix}"}).json()["families"])
    r = consultant.post(f"/families/{fid}/flats", json={"unit_id": AR_B502})
    assert r.status_code == 200 and len(r.json()["flats"]) == 2
    tl = consultant.get(f"/families/{fid}").json()["timeline"]
    assert len(tl) >= 4
    assert consultant.patch(f"/families/{fid}", json={"archived": True}).status_code == 200
    assert not any(x["id"] == fid for x in consultant.get("/families").json()["families"])
    assert any(x["id"] == fid for x in consultant.get("/families", params={"archived": True}).json()["families"])


def test_present_tv_flow_and_privacy(consultant, suffix):
    m = mob()
    f = consultant.post("/families", json={"name": f"tscheck-p5tv-{suffix}", "mobile": m, "unit_id": GM_C1102, "brief": "SECRETBRIEF",
                                           "budget_band": "SECRETBAND"}).json()
    s = consultant.post(f"/families/{f['id']}/present").json()
    sid = s["id"]
    code = consultant.post(f"/present/{sid}/tv").json()["code"]
    assert len(code) == 6
    wrong = httpx.post(f"{BASE}/public/tv/claim", json={"code": "000000" if code != "000000" else "111111"})
    assert wrong.status_code == 404 and "This code has expired — ask your designer for a new one" in wrong.text
    tok = httpx.post(f"{BASE}/public/tv/claim", json={"code": code}).json()["token"]
    reuse = httpx.post(f"{BASE}/public/tv/claim", json={"code": code})
    assert reuse.status_code == 404
    consultant.patch(f"/present/{sid}", json={"chapter": "flat"})
    st = httpx.get(f"{BASE}/public/tv/state", params={"token": tok})
    assert st.status_code == 200
    body = st.text
    for secret in ("SECRETBRIEF", "SECRETBAND", m, m[-4:] + '"', "budget"):
        assert secret not in body, secret
    js = st.json()
    assert js["chapter"] == "flat"
    assert js["family"] == f"tscheck-p5tv-{suffix} family" or js["family"].endswith("family")
    # resume last chapter
    consultant.post(f"/present/{sid}/end")
    assert httpx.get(f"{BASE}/public/tv/state", params={"token": tok}).status_code == 410
    s2 = consultant.post(f"/families/{f['id']}/present").json()
    assert s2["chapter"] == "flat"
    tl = consultant.get(f"/families/{f['id']}").json()["timeline"]
    assert any("Meeting ended" in (t.get("text") or t.get("what") or str(t)) for t in tl)
    consultant.post(f"/present/{s2['id']}/end")


def test_tv_family_name_not_doubled(consultant, suffix):
    """JRN-185 enters 'Mehta family' as the name; TV must not show 'family family'."""
    f = consultant.post("/families", json={"name": f"Tscheck{suffix} family", "mobile": mob(), "unit_id": GM_C1102}).json()
    sid = consultant.post(f"/families/{f['id']}/present").json()["id"]
    code = consultant.post(f"/present/{sid}/tv").json()["code"]
    tok = httpx.post(f"{BASE}/public/tv/claim", json={"code": code}).json()["token"]
    fam = httpx.get(f"{BASE}/public/tv/state", params={"token": tok}).json()["family"]
    consultant.post(f"/present/{sid}/end")
    consultant.patch(f"/families/{f['id']}", json={"archived": True})
    assert "family family" not in fam.lower() and suffix in fam.lower(), fam
