# FIT1 retest of iteration_44 fixes: role check on family fit/inspiration, 404s, no-flat payload, sofa/TV-storage matching, group pruning, WoA titles, drop limits
import os
import time

import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
PW = "VVstudio#2026"
FAM = "64591245f038"
FAM_NOFLAT = None  # REL3: made per module by the noflat fixture (the hard-coded family was deleted)
LIDS = ["34cc6ad467dd", "5b6e25fa8507", "1f9fa8e7eea2", "b1e51c7c82e4", "93fc0288eab9"]
NO_PIC_TYPES = {("Sofa", "2-seater + 2 armchairs"), ("Storage", "floor-to-ceiling TV wall"), ("Storage", "floating TV console + wall shelves")}


def login(email):
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": PW})
    if r.status_code != 200:
        pytest.skip(f"login failed {email}")
    s.headers["Authorization"] = f"Bearer {r.json()['token']}"
    return s


@pytest.fixture(scope="module")
def owner():
    return login("owner@vvinterio.test")


@pytest.fixture(scope="module", autouse=True)
def _noflat(owner):
    global FAM_NOFLAT
    import noflat_family
    FAM_NOFLAT = noflat_family.make(BASE_URL, owner.headers["Authorization"].split()[1])
    yield
    noflat_family.drop(FAM_NOFLAT)


# Role check same as /indesign (front)
@pytest.mark.parametrize("email,ok", [("owner@vvinterio.test", True), ("consultant@vvinterio.test", True), ("frontdesk@vvinterio.test", True),
                                      ("designer@vvinterio.test", True), ("finance.maker@vvinterio.test", False), ("estimator@vvinterio.test", False)])
def test_family_fit_roles(email, ok):
    s = login(email)
    for ep in ("fit", "inspiration", "indesign"):
        r = s.get(f"{BASE_URL}/api/families/{FAM}/{ep}?theme=minimal", timeout=120)
        assert r.status_code == (200 if ok else 403), f"{email} {ep} {r.status_code} {r.text[:200]}"


# Missing family → 404
@pytest.mark.parametrize("ep", ["fit", "inspiration"])
def test_missing_family_404(owner, ep):
    r = owner.get(f"{BASE_URL}/api/families/zzzz_nonexistent/{ep}")
    assert r.status_code == 404, r.text[:200]


# No-flat family payload
def test_noflat_payload(owner):
    r = owner.get(f"{BASE_URL}/api/families/{FAM_NOFLAT}/fit")
    assert r.status_code == 200
    d = r.json()
    assert d["has_sizes"] is False and d["mode"] == "all"
    assert d["hint"] == "Add room sizes to see what fits"
    assert d["message"] == "Add the family's flat first"


# Sofa 2+2 / TV-wall storage types never carry a model-matched database picture (FM4-A visually reviewed ones may)
@pytest.mark.parametrize("lid", LIDS)
def test_no_db_picture_for_unmatchable_types(owner, lid):
    r = owner.get(f"{BASE_URL}/api/fit/layouts/{lid}", timeout=180)
    if r.status_code == 404:
        pytest.skip("tester flat type archived to Recently deleted (LG-C tscheck cleanup)")
    assert r.status_code == 200
    seen, bad = 0, []
    for rm in r.json()["rooms"]:
        for c in rm["categories"]:
            for o in c["options"]:
                if (c["category"], o["type"]) in NO_PIC_TYPES:
                    seen += 1
                    if o["source"] == "database" and "(visual review)" not in (o.get("reason") or ""):  # FM4-A: a visually reviewed picture may carry these types
                        bad.append(o["id"])
                    if not o["picture"]:
                        assert o["sketch"] and o.get("kit", {}).get("prompt"), o["id"]
    print(lid, "checked", seen)
    assert not bad, bad


# Group pruning after a rebuild
def test_prune_after_rebuild(owner):
    r = owner.post(f"{BASE_URL}/api/fit/layouts/5b6e25fa8507/rebuild")
    assert r.status_code == 200
    time.sleep(8)
    d = owner.get(f"{BASE_URL}/api/fit/layouts").json()
    print("groups", d["groups"])
    from dotenv import dotenv_values
    from pymongo import MongoClient
    e = dotenv_values("/app/backend/.env")
    db = MongoClient(e["MONGO_URL"])[e["DB_NAME"]]
    used = set(db.fit_layouts.distinct("rooms.group_id"))
    young = db.fit_rooms.count_documents({"id": {"$nin": list(used)}, "created_at": {"$gte": time.strftime("%Y-%m-%dT%H:%M", time.gmtime(time.time() - 600))}})
    assert d["groups"] <= len(used) + young  # groups shown = in use (+ ones younger than 10 min); unused ones are flagged, never deleted (LG-C add-only boot)


# World of Aesthetics: Approved pictures have a room-based title
def test_woa_titles(owner):
    titles = []
    for p in range(4):
        d = owner.get(f"{BASE_URL}/api/families/{FAM}/inspiration?theme=minimal&page={p}").json()
        titles += [c["title"] for c in d["cards"] if c["source"] == "Approved pictures"]
    assert titles
    print(titles[:6])
    assert all(t and t != "Inspiration" for t in titles)


# Drop limits: .docx 415, >40 MB 413
def test_drop_limits(owner):
    lay = owner.get(f"{BASE_URL}/api/fit/layouts/34cc6ad467dd", timeout=180).json()
    oid = lay["rooms"][0]["categories"][0]["options"][0]["id"]
    r = owner.post(f"{BASE_URL}/api/fit/options/{oid}/drop", files={"files": ("TEST.docx", b"PK\x03\x04", "application/octet-stream")})
    assert r.status_code == 415
    big = b"\x00" * (41 * 1024 * 1024)
    r = owner.post(f"{BASE_URL}/api/fit/options/{oid}/drop", files={"files": ("TEST_big.jpg", big, "image/jpeg")}, timeout=180)
    print("big", r.status_code, r.text[:200])
    assert r.status_code == 413
