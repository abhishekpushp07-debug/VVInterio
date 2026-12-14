# ID3 picture-first InDesign + ID2.14 bedroom sizes: public design pages, gated picture route, room-first browse, Present InDesign hero/strip
import os
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
PW = __import__("dotenv").dotenv_values("/app/backend/.env")["SEED_STAFF_PASSWORD"]
FAM = "c2e14e50a00b"
T = 90


def login(email):
    r = requests.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": PW}, timeout=T)
    if r.status_code != 200:
        pytest.skip(f"login failed {email}")
    return {"Authorization": f"Bearer {r.json()['token']}"}


@pytest.fixture(scope="module")
def designer():
    return login("designer@vvinterio.test")


@pytest.fixture(scope="module")
def consultant():
    return login("consultant@vvinterio.test")


# Room-first browse
def test_room_param_kitchen(designer):
    r = requests.get(f"{BASE_URL}/api/designs", params={"level": "modern", "room": "kitchen"}, headers=designer, timeout=T)
    assert r.status_code == 200
    ds = r.json()["designs"]
    assert all("room_picture" in d for d in ds)
    nn = sum(d["room_picture"] is not None for d in ds)
    print("modern kitchen non-null", nn, "of", len(ds))
    assert nn >= 20


def test_room_param_unknown(designer):
    r = requests.get(f"{BASE_URL}/api/designs", params={"level": "modern", "room": "garage"}, headers=designer, timeout=T)
    assert r.status_code == 400


# Counts and drafts
def test_counts_and_drafts(designer):
    r = requests.get(f"{BASE_URL}/api/designs", headers=designer, timeout=T)
    assert r.status_code == 200
    c = r.json()["counts"]
    print(c)
    assert c["minimal"] == {"live": 24, "draft": 0}
    assert c["modern"] == {"live": 24, "draft": 0}
    assert c["royal"] == {"live": 24, "draft": 0}  # ID3 Luxe refill: LUX-07 / 13 / 21 / 22 passed the gates and went Live
    drafts = [d for d in r.json()["designs"] if d["status"] != "Live"]
    assert not drafts
    print("drafts", [(d["code"], d["missing"]) for d in drafts])


# Public design page
def test_public_design_minimal_06():
    r = requests.get(f"{BASE_URL}/api/public/designs/minimal-06", timeout=T)
    assert r.status_code == 200
    d = r.json()
    assert d["label"] == "Minimal 06"
    assert len(d["rooms"]) >= 6
    for rm in d["rooms"]:
        assert rm["picture"]["src"] and rm["picture"]["credit"]
    assert d["more"] and all(m["code"] != "minimal-06" for m in d["more"])


@pytest.mark.parametrize("slug", ["minimal-99", "garden-01", "minimal", "minimal-xx"])
def test_public_design_404(slug):
    assert requests.get(f"{BASE_URL}/api/public/designs/{slug}", timeout=T).status_code == 404


def test_public_draft_luxe_404(designer):
    from pymongo import MongoClient
    db = MongoClient(os.environ.get("MONGO_URL") or __import__("dotenv").dotenv_values("/app/backend/.env")["MONGO_URL"])[__import__("dotenv").dotenv_values("/app/backend/.env")["DB_NAME"]]
    db.indesign_styles.update_one({"code": "LUX-13"}, {"$set": {"status": "Draft"}})  # every design is Live since the refill: draft one for the negative check
    try:
        ds = requests.get(f"{BASE_URL}/api/designs", params={"level": "royal"}, headers=designer, timeout=T).json()["designs"]
        dr = [d for d in ds if d["status"] != "Live"]
        assert dr
        assert requests.get(f"{BASE_URL}/api/public/designs/luxe-{dr[0]['number']:02d}", timeout=T).status_code == 404
    finally:
        db.indesign_styles.update_one({"code": "LUX-13"}, {"$set": {"status": "Live"}})
    lv = [d for d in ds if d["status"] == "Live"][0]
    assert requests.get(f"{BASE_URL}/api/public/designs/luxe-{lv['number']:02d}", timeout=T).status_code == 200


def _stored_pic():
    for slug in ["minimal-06", "minimal-01", "modern-01", "luxe-01", "minimal-10", "modern-10"]:
        d = requests.get(f"{BASE_URL}/api/public/designs/{slug}", timeout=T).json()
        for rm in d.get("rooms", []):
            if rm["picture"]["src"].startswith("/api/public/designs/picture/"):
                return rm["picture"]
    return None


def test_public_picture_route():
    p = _stored_pic()
    if not p:
        pytest.skip("no stored picture found in sampled designs")
    r = requests.get(f"{BASE_URL}{p['src']}", timeout=T)
    assert r.status_code == 200 and r.headers["content-type"].startswith("image/") and len(r.content) > 1000
    assert requests.get(f"{BASE_URL}/api/public/designs/picture/{p['id']}/original", timeout=T).status_code == 404
    assert requests.get(f"{BASE_URL}/api/public/designs/picture/nonexistent123/large", timeout=T).status_code == 404


def test_public_picture_not_in_live_design(designer):
    # a picture that sits only in a Draft design must not be served
    ds = requests.get(f"{BASE_URL}/api/designs", params={"level": "royal"}, headers=designer, timeout=T).json()["designs"]
    live_ids = set()
    for d in ds:
        if d["status"] == "Live":
            pg = requests.get(f"{BASE_URL}/api/designs/{d['code']}", headers=designer, timeout=T).json()
            live_ids |= {p["id"] for rp in pg["room_pictures"] for p in rp["pictures"]}
    for d in ds:
        if d["status"] != "Live":
            pg = requests.get(f"{BASE_URL}/api/designs/{d['code']}", headers=designer, timeout=T).json()
            for rp in pg["room_pictures"]:
                for p in rp["pictures"]:
                    if p["id"] not in live_ids and p.get("source") != "unsplash":
                        r = requests.get(f"{BASE_URL}/api/public/designs/picture/{p['id']}/large", timeout=T)
                        assert r.status_code == 404, p["id"]
                        return
    pytest.skip("no draft-only stored picture found")


# Bedroom size classes
def test_bed_size_min01(designer):
    r = requests.get(f"{BASE_URL}/api/designs/MIN-01", headers=designer, timeout=T)
    assert r.status_code == 200
    beds = [p for rp in r.json()["room_pictures"] if rp["slot"] in ("master_bedroom", "bedroom", "kids") for p in rp["pictures"]]
    print([(p["id"], p.get("bed_size")) for p in beds])
    assert beds and all(p.get("bed_size") in ("compact", "standard", "large") for p in beds)


# Present InDesign hero/strip
def test_indesign_hero_strip(consultant):
    r = requests.get(f"{BASE_URL}/api/families/{FAM}/indesign", params={"theme": "minimal"}, headers=consultant, timeout=T)
    assert r.status_code == 200, r.text[:300]
    sts = r.json()["styles"]
    assert sts
    for s in sts:
        assert s.get("hero"), s["style_id"]
        assert s["strip"] and s["strip"][0]["slot"] == "living", s["style_id"]
        assert any(rm.get("picture") for rm in s["rooms"]), s["style_id"]
        assert s.get("label")
    print(len(sts), "styles; e.g.", sts[0]["label"], [x["slot"] for x in sts[0]["strip"]])


def test_public_requires_no_auth_and_staff_requires_auth():
    assert requests.get(f"{BASE_URL}/api/designs", timeout=T).status_code in (401, 403)
