# GAL1 — Studio gallery (map/refresh/apply/undo/order/photos), meeting gallery + plans, TV gallery, roles. Public URL only.
import io
import os
import pytest
import requests

BASE = os.environ.get("REACT_APP_BACKEND_URL") or open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0]
BASE = BASE.rstrip("/") + "/api"
PW = "VVstudio#2026"
OLIVE_M, OLIVE_F = "8d9df80a4f88", "9db140579285"
PEARL_F = "0a1f4a03e1e3"
FAIL = "Couldn't read photos from this link — add photos manually"


def login(email):
    s = requests.Session()
    r = s.post(f"{BASE}/auth/login", json={"email": email, "password": PW})
    if r.status_code != 200:
        pytest.skip(f"login failed {email}")
    s.headers["Authorization"] = f"Bearer {r.json()['token']}"
    return s


@pytest.fixture(scope="module")
def owner():
    return login("owner@vvinterio.test")


@pytest.fixture(scope="module")
def fd():
    return login("frontdesk@vvinterio.test")


def gal(s):
    r = s.get(f"{BASE}/vv/models/{OLIVE_M}/gallery")
    assert r.status_code == 200, r.text
    return r.json()


# --- Studio: listing + automatic mapping
def test_studio_gallery_9_and_unmapped(owner):
    g = gal(owner)
    assert len(g["items"]) == 9
    um = sorted(r["room"] for r in g["unmapped"])
    assert um == ["Common bath", "Ensuite"], um
    sp = {i["src_room"]: i["space"] for i in g["items"]}
    assert sp["Dining room"] == "Dining" and sp["Kids’ bedroom"] == "Bedroom 2" and sp["Guest bedroom"] == "Guest/Child room", sp
    assert sp["Balcony"] == "Balconies" and sp["Master bedroom"] == "Master bedroom" and sp["Kitchen"] == "Kitchen", sp
    assert g["can_edit"] is True


# --- Roles
def test_frontdesk_consultant_cannot_map(fd):
    for s in (fd, login("consultant@vvinterio.test")):
        r = s.put(f"{BASE}/vv/models/{OLIVE_M}/gallery/map", json={"room": "Ensuite", "skip": True})
        assert r.status_code == 403, r.text
        g = s.get(f"{BASE}/vv/models/{OLIVE_M}/gallery").json()
        assert g["can_edit"] is False


def test_estimator_no_present():
    r = login("estimator@vvinterio.test").post(f"{BASE}/families/{OLIVE_F}/present")
    assert r.status_code == 403, r.text


# --- Honest failure
def test_broken_link_nothing_changes(owner):
    before = [i["id"] for i in gal(owner)["items"]]
    r = owner.post(f"{BASE}/vv/models/{OLIVE_M}/gallery/refresh", json={"url": "http://127.0.0.1:8765/broken/"})
    assert r.status_code == 422
    assert FAIL in r.text, r.text
    assert [i["id"] for i in gal(owner)["items"]] == before


# --- Refresh preview → apply → undo
def test_refresh_apply_undo(owner):
    r = owner.post(f"{BASE}/vv/models/{OLIVE_M}/gallery/refresh", json={"url": "http://127.0.0.1:8765/olive-b/"})
    assert r.status_code == 200, r.text
    pv = r.json()
    assert [a["room"] for a in pv["added"]] == ["Study"] and [c["room"] for c in pv["changed"]] == ["Dining room"] and pv["removed"] == [], pv
    a = owner.post(f"{BASE}/vv/models/{OLIVE_M}/gallery/refresh/{pv['id']}/apply")
    assert a.status_code == 200 and len(a.json()["items"]) == 10
    # apply twice → 404
    assert owner.post(f"{BASE}/vv/models/{OLIVE_M}/gallery/refresh/{pv['id']}/apply").status_code == 404
    u = owner.post(f"{BASE}/vv/models/{OLIVE_M}/gallery/undo", json={"undo_id": a.json()["undo_id"]})
    assert u.status_code == 200 and len(u.json()["items"]) == 9
    assert owner.post(f"{BASE}/vv/models/{OLIVE_M}/gallery/undo", json={"undo_id": a.json()["undo_id"]}).status_code == 404
    r2 = owner.post(f"{BASE}/vv/models/{OLIVE_M}/gallery/refresh", json={"url": "http://127.0.0.1:8765/olive/"}).json()
    assert r2["added"] == [] and r2["changed"] == [] and r2["removed"] == [] and r2["same"] == 9, r2
    assert gal(owner)["import"]["url"] == "http://127.0.0.1:8765/olive/"


# --- Map rooms + Skip, then back to automatic
def test_map_and_skip_then_clear(owner):
    g = gal(owner)
    master = next(s["id"] for s in g["spaces"] if s["name"] == "Master bedroom")
    assert owner.put(f"{BASE}/vv/models/{OLIVE_M}/gallery/map", json={"room": "Ensuite", "space_id": master}).status_code == 200
    g = owner.put(f"{BASE}/vv/models/{OLIVE_M}/gallery/map", json={"room": "Common bath", "skip": True}).json()
    e = next(i for i in g["items"] if i["src_room"] == "Ensuite")
    c = next(i for i in g["items"] if i["src_room"] == "Common bath")
    assert e["space"] == "Master bedroom" and c["skipped"] is True and g["unmapped"] == []
    bad = owner.put(f"{BASE}/vv/models/{OLIVE_M}/gallery/map", json={"room": "Ensuite", "space_id": "nope"})
    assert bad.status_code == 400
    for room in ("Ensuite", "Common bath"):
        owner.put(f"{BASE}/vv/models/{OLIVE_M}/gallery/map", json={"room": room})
    assert len(gal(owner)["unmapped"]) == 2


# --- Reorder, remove + undo, manual add
def test_order_remove_add(owner):
    ids = [i["id"] for i in gal(owner)["items"]]
    new = [ids[1], ids[0]] + ids[2:]
    r = owner.put(f"{BASE}/vv/models/{OLIVE_M}/gallery/order", json={"ids": new})
    assert r.status_code == 200 and [i["id"] for i in r.json()["items"]] == new
    assert owner.put(f"{BASE}/vv/models/{OLIVE_M}/gallery/order", json={"ids": ids[:3]}).status_code == 409
    owner.put(f"{BASE}/vv/models/{OLIVE_M}/gallery/order", json={"ids": ids})
    d = owner.delete(f"{BASE}/vv/models/{OLIVE_M}/gallery/photos/{ids[2]}")
    assert d.status_code == 200 and len(d.json()["items"]) == 8
    u = owner.post(f"{BASE}/vv/models/{OLIVE_M}/gallery/undo", json={"undo_id": d.json()["undo_id"]})
    assert [i["id"] for i in u.json()["items"]] == ids
    from PIL import Image
    buf = io.BytesIO()
    Image.new("RGB", (40, 30), (12, 200, 90)).save(buf, "PNG")
    sp = gal(owner)["spaces"][0]["id"]
    h = {"Authorization": owner.headers["Authorization"]}
    bad = requests.post(f"{BASE}/vv/models/{OLIVE_M}/gallery/photos", headers=h, data={"space_id": sp}, files={"file": ("x.txt", b"hello", "text/plain")})
    assert bad.status_code == 400
    a = requests.post(f"{BASE}/vv/models/{OLIVE_M}/gallery/photos", headers=h, data={"space_id": sp}, files={"file": ("TEST_g.png", buf.getvalue(), "image/png")})
    assert a.status_code == 200, a.text
    items = a.json()["items"]
    assert len(items) == 10 and items[-1]["manual"] is True and items[-1]["space_id"] == sp
    assert owner.delete(f"{BASE}/vv/models/{OLIVE_M}/gallery/photos/{items[-1]['id']}").status_code == 200
    assert [i["id"] for i in gal(owner)["items"]] == ids


# --- Meeting: gallery, plans, GLB, heart, TV
@pytest.fixture(scope="module")
def sid(fd):
    r = fd.post(f"{BASE}/families/{OLIVE_F}/present")
    assert r.status_code == 200, r.text
    return r.json()["id"]


def test_meeting_gallery_and_plans(fd, sid):
    g = fd.get(f"{BASE}/present2/{sid}/gallery").json()
    assert g["total"] == 9 and g["items"][0]["label"].startswith("Living"), g["items"][0]
    assert len(g["spaces"]) > 0
    p = fd.get(f"{BASE}/present2/{sid}/plans").json()
    assert p["2d"]["kind"] == "pages" and len(p["2d"]["pages"]) == 2 and p["2d"]["name"] == "Olive_Plan.pdf", p["2d"]
    assert p["3d"]["kind"] == "glb"
    glb = fd.get(f"{BASE}/present2/{sid}/plans/3d.glb")
    assert glb.status_code == 200 and glb.content[:4] == b"glTF"
    img = fd.get(f"{BASE}/media/{g['items'][0]['asset_id']}/large")
    assert img.status_code == 200, img.status_code


def test_bad_gal_patch_no_500(fd, sid):
    r = fd.patch(f"{BASE}/present/{sid}", json={"gal": {"i": "abc", "tab": "zzz"}})
    assert r.status_code < 500, r.text


def test_tv_gallery(fd, sid):
    fd.patch(f"{BASE}/present/{sid}", json={"chapter": "flat", "gal": {"i": 4, "tab": "photos"}})
    code = fd.post(f"{BASE}/present/{sid}/tv").json()["code"]
    tok = requests.post(f"{BASE}/public/tv/claim", json={"code": code}).json()["token"]
    st = requests.get(f"{BASE}/public/tv/state", params={"token": tok}).json()
    g = st.get("gallery") or (st.get("screen") or {}).get("gallery") or next((v["gallery"] for v in st.values() if isinstance(v, dict) and "gallery" in v), None)
    assert g, list(st.keys())
    assert g["i"] == 4 and len(g["items"]) == 9 and g["plans"]["2d"]["pages"]
    m = requests.get(f"{BASE}/public/tv/media/{g['items'][4]['asset_id']}/large", params={"token": tok})
    assert m.status_code == 200
    pg = requests.get(f"{BASE}/public/tv/media/{g['plans']['2d']['pages'][1]['asset_id']}/large", params={"token": tok})
    assert pg.status_code == 200
    gl = requests.get(f"{BASE}/public/tv/plan3d", params={"token": tok})
    assert gl.status_code == 200 and gl.content[:4] == b"glTF"
    assert requests.get(f"{BASE}/public/tv/plan3d", params={"token": "bad"}).status_code == 404
    fd.patch(f"{BASE}/present/{sid}", json={"gal": {"i": 4, "tab": "2d", "page": 1}})
    st = requests.get(f"{BASE}/public/tv/state", params={"token": tok}).json()
    assert "'tab': '2d'" in str(st) and "'page': 1" in str(st)
    fd.post(f"{BASE}/present/{sid}/tv/end")


def test_pearl_no_gallery(fd):
    s = fd.post(f"{BASE}/families/{PEARL_F}/present").json()["id"]
    g = fd.get(f"{BASE}/present2/{s}/gallery").json()
    assert g["total"] == 0
    p = fd.get(f"{BASE}/present2/{s}/plans").json()
    assert p["2d"] and len(p["2d"]["pages"]) == 1
