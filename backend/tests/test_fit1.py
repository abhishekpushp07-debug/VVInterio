# FIT1 'Fits my rooms' backend regression: designer fit pages, sketches, VV pictures, rebuild, drop, room-size rebuild, meeting fit/inspiration
import os
import re
import time

import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
PW = "VVstudio#2026"
OWNER3 = "34cc6ad467dd"
FAM = "64591245f038"
FAM_NOFLAT = None  # REL3: made per module by the noflat fixture (the hard-coded family was deleted)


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


@pytest.fixture(scope="module")
def designer():
    return login("designer@vvinterio.test")


@pytest.fixture(scope="module")
def consultant():
    return login("consultant@vvinterio.test")


@pytest.fixture(scope="module")
def owner3(owner):
    r = owner.get(f"{BASE_URL}/api/fit/layouts/{OWNER3}")
    assert r.status_code == 200, r.text
    return r.json()


# --- Designer / Owner list + role gating
class TestLayouts:
    def test_list_owner(self, owner):
        d = owner.get(f"{BASE_URL}/api/fit/layouts").json()
        assert len(d["layouts"]) >= 42, len(d["layouts"])  # 41 sample types + OWNER-3BHK; tester tscheck types were archived in LG-C
        notcur = [x["code"] for x in d["layouts"] if not x["current"]]
        assert not notcur, notcur

    def test_list_designer(self, designer):
        assert designer.get(f"{BASE_URL}/api/fit/layouts").status_code == 200

    @pytest.mark.parametrize("email", ["consultant@vvinterio.test", "estimator@vvinterio.test", "frontdesk@vvinterio.test"])
    def test_list_others_403(self, email):
        s = login(email)
        assert s.get(f"{BASE_URL}/api/fit/layouts").status_code == 403
        assert s.get(f"{BASE_URL}/api/fit/layouts/{OWNER3}").status_code == 403
        assert s.post(f"{BASE_URL}/api/fit/layouts/{OWNER3}/rebuild").status_code == 403

    def test_owner3_rooms(self, owner3):
        names = [r["name"] for r in owner3["rooms"]]
        print(names, [r["size"] for r in owner3["rooms"]])
        assert len(names) == 5
        assert any(r["size"] == "8′3″ × 8′11″" for r in owner3["rooms"])

    def test_owner3_options_shape(self, owner3):
        for r in owner3["rooms"]:
            assert r["categories"], r["name"]
            for c in r["categories"]:
                assert len(c["options"]) == 10, (r["name"], c["category"], len(c["options"]))
                for o in c["options"]:
                    assert o.get("caption"), o["id"]
                    assert o.get("sketch") or o.get("sketch_url"), o.keys()
                    if not o["picture"]:
                        assert o["kit"]["prompt"], o["id"]

    def test_small_bedroom_beds_no_queen_king(self, owner3):
        r = next(r for r in owner3["rooms"] if r["size"] == "8′3″ × 8′11″")
        beds = next(c for c in r["categories"] if "bed" in c["category"].lower())
        txt = [(o["caption"], str(o.get("spec"))) for o in beds["options"]]
        for cap, spec in txt:
            assert not re.search(r"queen|king", cap + spec, re.I), cap
        print(txt[:3])


# --- public sketch + VV picture
class TestPublic:
    def test_sketch_png(self, owner3):
        oid = owner3["rooms"][0]["categories"][0]["options"][0]["id"]
        r = requests.get(f"{BASE_URL}/api/fit/sketch/{oid}.png")
        assert r.status_code == 200 and r.headers["content-type"] == "image/png" and r.content[:4] == b"\x89PNG"

    def test_sketch_bad(self):
        assert requests.get(f"{BASE_URL}/api/fit/sketch/nope.png").status_code == 404

    def test_vv_404(self):
        assert requests.get(f"{BASE_URL}/api/fit/vv/doesnotexist.jpg").status_code == 404

    def test_vv_served(self, owner3):
        pids = [p["id"] for r in owner3["rooms"] for c in r["categories"] for o in c["options"] for p in o.get("made", []) if (p.get("judge") or {}).get("pass")]
        if not pids:
            pytest.skip("no judge-passed VV pictures on OWNER-3BHK")
        r = requests.get(f"{BASE_URL}/api/fit/vv/{pids[0]}.jpg")
        assert r.status_code == 200 and r.headers["content-type"] == "image/jpeg"
        bad = [p["id"] for r in owner3["rooms"] for c in r["categories"] for o in c["options"] for p in o.get("made", []) if not (p.get("judge") or {}).get("pass")]
        if bad:
            assert requests.get(f"{BASE_URL}/api/fit/vv/{bad[0]}.jpg").status_code == 404


# --- rebuild + drop
class TestActions:
    def test_rebuild(self, designer):
        r = designer.post(f"{BASE_URL}/api/fit/layouts/{OWNER3}/rebuild")
        assert r.status_code == 200 and r.json()["ok"] is True

    def test_rebuild_404(self, owner):
        assert owner.post(f"{BASE_URL}/api/fit/layouts/nope/rebuild").status_code == 404

    def test_drop_docx_415(self, owner, owner3):
        oid = owner3["rooms"][0]["categories"][0]["options"][0]["id"]
        for _ in range(3):  # QA1 (c): the ingress sometimes answers a multipart post with its own HTML error page — try again
            r = owner.post(f"{BASE_URL}/api/fit/options/{oid}/drop", files={"files": ("TEST_x.docx", b"PK\x03\x04junk", "application/octet-stream")})
            if "text/html" not in r.headers.get("content-type", ""):
                break
        assert r.status_code == 415, r.text


# --- meeting API
class TestMeeting:
    def test_family_fit(self, owner):
        d = owner.get(f"{BASE_URL}/api/families/{FAM}/fit?theme=minimal").json()
        assert d["has_sizes"] is True and d["mode"] == "fit"
        assert len(d["made_for_flat"]) == 3
        for m in d["made_for_flat"]:
            assert {"ok", "total", "misses"} <= set(m), m.keys()
        caps = [o["caption"] for r in d["rooms"] for c in r["categories"] for o in c["options"]]
        print(caps[:3], [x for x in caps if "8′3″" in x][:2])
        assert any("Fits your 8′3″ × 8′11″ bedroom" in x and "4-foot bed" in x for x in caps)

    def test_family_noflat(self, owner):
        d = owner.get(f"{BASE_URL}/api/families/{FAM_NOFLAT}/fit").json()
        assert d["has_sizes"] is False and d["mode"] == "all" and d["hint"] == "Add room sizes to see what fits"

    def test_inspiration(self, owner):
        d = owner.get(f"{BASE_URL}/api/families/{FAM}/inspiration?theme=minimal").json()
        assert d["label"] == "Inspiration — sized for your rooms by our designer"
        assert set(d["counts"]) == {"Poster Studio", "Free starter library", "Approved pictures"}  # PRES2 REQ-820: no Interior Library cut-outs
        print(d["counts"], d["total"])
        assert len(d["cards"]) == 24
        d2 = owner.get(f"{BASE_URL}/api/families/{FAM}/inspiration?theme=minimal&page=1").json()
        assert {c["id"] for c in d2["cards"]}.isdisjoint({c["id"] for c in d["cards"]})

    def test_fit_unauth(self):
        assert requests.get(f"{BASE_URL}/api/families/{FAM}/fit").status_code == 401


# --- room size change triggers background rebuild; reverted afterwards
class TestRoomSizeRebuild:
    def test_resize_rebuild_and_revert(self, owner):
        lid = owner.get(f"{BASE_URL}/api/fit/layouts").json()
        gm = "5b6e25fa8507"  # GM-2A

        def bed():
            d = owner.get(f"{BASE_URL}/api/fit/layouts/{gm}").json()
            return next(r for r in d["rooms"] if r["room_id"] == "BED01")

        before = bed()
        url = f"{BASE_URL}/api/layouts/GM-2A/revisions/1/rooms/BED01"
        try:
            assert owner.patch(url, json={"L": 10.0, "W": 9.0}).status_code == 200
            t0, changed = time.time(), None
            while time.time() - t0 < 60:
                b = bed()
                if b["group_id"] != before["group_id"] or b["size"] != before["size"]:
                    changed = b
                    break
                time.sleep(3)
            print("before", before["size"], before["group_id"], "after", changed and changed["size"], changed and changed["group_id"], round(time.time() - t0, 1))
            assert changed, "no rebuild within 60 s"
            assert changed["size"] == "10′ × 9′" or "10′" in changed["size"]
        finally:
            assert owner.patch(url, json={"L": 13.5, "W": 12.0}).status_code == 200
        t0 = time.time()
        while time.time() - t0 < 60:
            if bed()["size"] == before["size"]:
                break
            time.sleep(3)
        assert bed()["size"] == before["size"]
