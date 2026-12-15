# PRES1 — Start meeting (guest / known flat), link flat later, film links ×levels, Your flat (films, plans, meeting edits), TV payload privacy
import io
import os
import time

import pytest
import requests
from dotenv import dotenv_values

BASE = [l.split("=", 1)[1].strip() for l in open("/app/frontend/.env") if l.startswith("REACT_APP_BACKEND_URL")][0].rstrip("/") + "/api"
PW = dotenv_values("/app/backend/.env")["SEED_STAFF_PASSWORD"]
OWNER_FAM, OWNER_LAYOUT, P101 = "64591245f038", "34cc6ad467dd", "fa5413d7c1a2"
P102, RAO_FAM = "5e1b33b4d903", "5e1f9f58459d"
C1102, C1102_FAM = "5c8e99951de3", "1741ed7d2279"
A102 = "8c9b45b32bb3"  # Green Meadows 3C flat without a family
def _png():
    from PIL import Image
    b = io.BytesIO()
    Image.new("RGB", (64, 48), (200, 190, 170)).save(b, "PNG")
    return b.getvalue()


PNG = _png()


def login(email):
    r = requests.post(f"{BASE}/auth/login", json={"email": email, "password": PW})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


@pytest.fixture(scope="module")
def H():
    return login("consultant@vvinterio.test")


@pytest.fixture(scope="module")
def OH():
    return login("owner@vvinterio.test")


@pytest.fixture(scope="module")
def made():
    d = {"families": [], "plans": [], "links": []}
    yield d
    h = login("owner@vvinterio.test")
    for p in d["plans"]:
        requests.delete(f"{BASE}/plans/{p}", headers=h)
    for l in d["links"]:
        requests.delete(f"{BASE}/films/links/{l}", headers=h)
    for f in d["families"]:  # end the meeting + archive the TEST guest family
        s = requests.post(f"{BASE}/families/{f}/present", headers=h).json()
        requests.post(f"{BASE}/present/{s['id']}/end", headers=h)
        requests.patch(f"{BASE}/families/{f}", headers=h, json={"archived": True})


def levels(d):
    return {x["level"]: x for x in d["films"]}


# --- Start meeting ---
P102_REAL = "5e1b33b4d903"  # mirrored demo flat P-102 (a real, non-test unit)


class TestStart:
    def test_guest_office_zero_fields(self, H, made):
        r = requests.post(f"{BASE}/meetings/start", headers=H, json={"place": "Office"})
        assert r.status_code == 200, r.text
        s = r.json()
        made["families"].append(s["family_id"])
        assert s["chapter"] == "welcome"
        f = requests.get(f"{BASE}/families/{s['family_id']}", headers=H).json()
        assert f["name"] == "Guest meeting" and f["guest"] is True and f["flats"] == []
        assert f["family"]["place"] == "Office"
        yf = requests.get(f"{BASE}/families/{s['family_id']}/your-flat", headers=H).json()
        assert yf["films"] == [] and yf["plans"] is None

    def test_bad_place(self, H):
        r = requests.post(f"{BASE}/meetings/start", headers=H, json={"place": "Cafe"})
        assert r.status_code == 400

    def test_find_flat_and_family(self, H):
        d = requests.get(f"{BASE}/meetings/find", headers=H, params={"q": "P-10"}).json()
        labels = {x["label"] for x in d["flats"]}
        assert {"P-101", "P-102"} <= labels, labels
        d2 = requests.get(f"{BASE}/meetings/find", headers=H, params={"q": "Rao PRES1"}).json()
        assert any(x["id"] == RAO_FAM for x in d2["families"])
        assert all("phone" in x and (not x["phone"] or "•" in x["phone"] or "x" in x["phone"].lower() or "*" in x["phone"]) for x in d2["families"]), d2

    def test_project_tower_flat(self, H):
        ps = requests.get(f"{BASE}/meetings/projects", headers=H).json()["projects"]
        vv = next(p for p in ps if p["id"] == "1ce1c00ed372")
        ts = requests.get(f"{BASE}/meetings/projects/{vv['id']}/towers", headers=H).json()["towers"]
        assert ts
        fl = requests.get(f"{BASE}/meetings/towers/5f7aa06154fb/flats", headers=H).json()["flats"]
        p102 = next(x for x in fl if x["unit_id"] == P102)
        assert p102["family"]["id"] == RAO_FAM

    def test_known_family_by_unit(self, H):
        s = requests.post(f"{BASE}/meetings/start", headers=H, json={"unit_id": P102, "place": "Home"}).json()
        assert s["family_id"] == RAO_FAM and s["unit_id"] == P102

    def test_flat_without_family_makes_guest(self, H, made):
        s = requests.post(f"{BASE}/meetings/start", headers=H, json={"unit_id": A102, "place": "Home"}).json()
        made["families"].append(s["family_id"])
        f = requests.get(f"{BASE}/families/{s['family_id']}", headers=H).json()
        assert f["name"] == "Guest meeting" and [x["unit_id"] for x in f["flats"]] == [A102]
        assert s["unit_id"] == A102
        lv = levels(requests.get(f"{BASE}/families/{s['family_id']}/your-flat", headers=H).json())
        assert set(lv) == {"minimal", "modern"}, lv
        assert lv["modern"]["film"]["id"] == "c86b67b77343" and lv["modern"]["via"] == "flat type"

    def test_role_blocked(self):
        h = login("finance.maker@vvinterio.test")
        assert requests.post(f"{BASE}/meetings/start", headers=h, json={"place": "Home"}).status_code == 403


# --- Link flat later keeps every edit (REQ-743) ---
class TestLinkFlat:
    def test_link_keeps_edits(self, H, made):
        s = requests.post(f"{BASE}/meetings/start", headers=H, json={"place": "Home"}).json()
        fid = s["family_id"]
        made["families"].append(fid)
        r = requests.patch(f"{BASE}/families/{fid}", headers=H, json={"place": "Office", "budget_band": "TEST band"})
        assert r.status_code == 200, r.text
        requests.patch(f"{BASE}/present/{s['id']}", headers=H, json={"chapter": "flat"})
        r = requests.post(f"{BASE}/present/{s['id']}/link-flat", headers=H, json={"unit_id": C1102})
        assert r.status_code == 200, r.text
        assert r.json()["unit_id"] == C1102 and r.json()["chapter"] == "flat"
        f = requests.get(f"{BASE}/families/{fid}", headers=H).json()
        assert f["id"] == fid and f["family"]["place"] == "Office" and f["family"]["budget_band"] == "TEST band"
        assert [x["unit_id"] for x in f["flats"]] == [C1102]
        # second link of same flat does not duplicate
        requests.post(f"{BASE}/present/{s['id']}/link-flat", headers=H, json={"unit_id": C1102})
        f = requests.get(f"{BASE}/families/{fid}", headers=H).json()
        assert len(f["flats"]) == 1
        made["link_fam"], made["link_sid"] = fid, s["id"]

    def test_link_bad_unit(self, H, made):
        r = requests.post(f"{BASE}/present/{made['link_sid']}/link-flat", headers=H, json={"unit_id": "nope"})
        assert r.status_code == 404, (r.status_code, r.text[:200])


# --- Your flat films: most specific wins per level ---
class TestFilms:
    def test_p101_three_levels(self, H):
        d = requests.get(f"{BASE}/families/{OWNER_FAM}/your-flat", headers=H).json()
        lv = levels(d)
        assert [x["level"] for x in d["films"]] == ["minimal", "modern", "royal"]
        assert lv["minimal"]["film"]["id"] == "06ee8eeb9193" and lv["modern"]["film"]["id"] == "c86b67b77343" and lv["royal"]["film"]["id"] == "e93182fb99b6"
        assert lv["royal"]["label"] == "Luxe"

    def test_c1102_flat_wins(self, H):
        lv = levels(requests.get(f"{BASE}/families/{C1102_FAM}/your-flat", headers=H, params={"unit_id": C1102}).json())
        assert set(lv) == {"minimal", "modern"} and lv["modern"]["film"]["id"] == "6904be7b3dcf" and lv["modern"]["via"] == "flat"

    def test_link_crud_plays_for(self, OH, made):
        film = "test10a-film"
        base = requests.get(f"{BASE}/films/{film}/links", headers=OH).json()["plays_for"]
        r = requests.post(f"{BASE}/films/{film}/links", headers=OH, json={"kind": "flat", "target_id": P102_REAL, "level": "general"})
        assert r.status_code == 200, r.text
        d = r.json()
        lid = next(x["id"] for x in d["links"] if x["target_id"] == P102_REAL)
        made["links"].append(lid)
        assert d["plays_for"] == base + 1
        assert requests.post(f"{BASE}/films/{film}/links", headers=OH, json={"kind": "flat", "target_id": P102_REAL, "level": "general"}).status_code == 409
        assert requests.post(f"{BASE}/films/{film}/links", headers=OH, json={"kind": "galaxy", "target_id": P102_REAL, "level": "general"}).status_code == 400
        assert requests.post(f"{BASE}/films/{film}/links", headers=OH, json={"kind": "flat", "target_id": P102_REAL, "level": "gold"}).status_code == 400
        r = requests.patch(f"{BASE}/films/links/{lid}", headers=OH, json={"level": "royal"})
        assert r.status_code == 200 and next(x for x in r.json()["links"] if x["id"] == lid)["level_label"] == "Luxe"
        r = requests.post(f"{BASE}/films/{film}/links", headers=OH, json={"kind": "tower", "target_id": "5f7aa06154fb", "level": "general"})
        lid2 = next(x["id"] for x in r.json()["links"] if x["target_id"] == "5f7aa06154fb")
        made["links"].append(lid2)
        assert r.json()["plays_for"] > base + 1
        r = requests.delete(f"{BASE}/films/links/{lid2}", headers=OH)
        assert r.status_code == 200 and r.json()["plays_for"] == base + 1
        r = requests.delete(f"{BASE}/films/links/{lid}", headers=OH)
        assert r.json()["plays_for"] == base

    def test_demo_plays_for(self, OH):
        assert requests.get(f"{BASE}/films/c86b67b77343/links", headers=OH).json()["plays_for"] >= 2  # real flats only (test_only fixtures are left out since iteration_46)

    def test_consultant_cannot_link(self, H):
        assert requests.get(f"{BASE}/films/c86b67b77343/links", headers=H).status_code == 403


# --- Plans ---
class TestPlans:
    def test_owner_flat_plan(self, H):
        p = requests.get(f"{BASE}/families/{OWNER_FAM}/your-flat", headers=H).json()["plans"]
        assert p["plan2d"]["from"] == "flat type" and p["plan2d"]["mirrored"] is False

    def test_mirror(self, H):
        p = requests.get(f"{BASE}/families/{RAO_FAM}/your-flat", headers=H).json()["plans"]
        assert p["plan2d"]["mirrored"] is True and p["plan2d"]["label"] == "Mirror of Owner 3BHK (plan Dec 14)"

    def test_none_for_unplanned_flat(self, H):
        assert requests.get(f"{BASE}/families/{C1102_FAM}/your-flat", headers=H, params={"unit_id": C1102}).json()["plans"] is None

    def test_reject_docx_and_big(self, H):
        r = requests.post(f"{BASE}/plans", headers=H, data={"kind": "2d", "layout_id": OWNER_LAYOUT}, files={"file": ("x.docx", b"PK\x03\x04" + b"0" * 100, "application/vnd.openxmlformats")})
        assert r.status_code == 400 and "Upload a JPG, PNG, WebP or PDF up to 25 MB" in r.text
        big = PNG + b"0" * (25 * 1024 * 1024 + 10)
        r = requests.post(f"{BASE}/plans", headers=H, data={"kind": "2d", "layout_id": OWNER_LAYOUT}, files={"file": ("big.png", big, "image/png")})
        assert r.status_code in (400, 413) and ("Upload a JPG" in r.text or r.status_code == 413), (r.status_code, r.text[:200])
        r = requests.post(f"{BASE}/plans", headers=H, data={"kind": "3d", "layout_id": OWNER_LAYOUT}, files={"file": ("p.pdf", b"%PDF-1.4 x", "application/pdf")})
        assert r.status_code == 400

    def test_3d_on_type_and_family_override(self, H, OH, made):
        assert requests.post(f"{BASE}/plans", headers=H, data={"kind": "3d", "layout_id": OWNER_LAYOUT}, files={"file": ("TEST_view.png", PNG, "image/png")}).status_code == 403  # flat-type plans: Owner / Designer
        r = requests.post(f"{BASE}/plans", headers=OH, data={"kind": "3d", "layout_id": OWNER_LAYOUT}, files={"file": ("TEST_view.png", PNG, "image/png")})
        assert r.status_code == 200, r.text
        made["plans"].append(r.json()["id"])
        p = requests.get(f"{BASE}/families/{OWNER_FAM}/your-flat", headers=H).json()["plans"]
        assert any(v["id"] == r.json()["id"] for v in p["views3d"])
        # family override on the mirrored Rao flat → not mirrored, from family
        r2 = requests.post(f"{BASE}/plans", headers=H, data={"kind": "2d", "family_id": RAO_FAM, "unit_id": P102}, files={"file": ("TEST_fam.png", PNG, "image/png")})
        assert r2.status_code == 200, r2.text
        made["plans"].append(r2.json()["id"])
        p = requests.get(f"{BASE}/families/{RAO_FAM}/your-flat", headers=H).json()["plans"]
        assert p["plan2d"]["from"] == "family" and p["plan2d"]["mirrored"] is False
        # OWNER family still sees the flat-type plan (private per family)
        p = requests.get(f"{BASE}/families/{OWNER_FAM}/your-flat", headers=H).json()["plans"]
        assert p["plan2d"]["from"] == "flat type"
        made["fam_plan_asset"] = r2.json()["asset_id"]
        requests.delete(f"{BASE}/plans/{r2.json()['id']}", headers=H)

    def test_family_plan_rejects_flat_not_on_family(self, H, made):
        # Rao family is on P-102 only; a family-scope plan for P-101 should be refused (currently accepted → bug)
        r = requests.post(f"{BASE}/plans", headers=H, data={"kind": "2d", "family_id": RAO_FAM, "unit_id": P101}, files={"file": ("TEST_x.png", PNG, "image/png")})
        if r.status_code == 200:
            made["plans"].append(r.json()["id"])
        assert r.status_code in (400, 404), r.status_code

    def test_signed_out_401(self, H, made):
        pdf = __import__("fitz").open()
        pdf.new_page()
        r = requests.post(f"{BASE}/plans", headers=H, data={"kind": "2d", "family_id": RAO_FAM, "unit_id": P102}, files={"file": ("TEST_plan.pdf", pdf.tobytes(), "application/pdf")})
        assert r.status_code == 200, r.text
        pid = r.json()["id"]
        made["plans"].append(pid)
        assert r.json()["pdf"] is True
        assert requests.get(f"{BASE}/plans/{pid}/pdf").status_code == 401
        assert requests.get(f"{BASE}/plans/{pid}/pdf", headers=H).status_code == 200
        assert requests.get(f"{BASE}/media/{r.json()['asset_id']}/large").status_code == 401
        assert requests.get(f"{BASE}/media/{r.json()['asset_id']}/large", headers=H).status_code == 200
        requests.delete(f"{BASE}/plans/{pid}", headers=H)


# --- Meeting edits: this family only; Master untouched ---
class TestEdits:
    def test_family_edits(self, H, made):
        s = requests.post(f"{BASE}/meetings/start", headers=H, json={"unit_id": None, "place": "Home"}).json()
        fid = s["family_id"]
        made["families"].append(fid)
        requests.post(f"{BASE}/present/{s['id']}/link-flat", headers=H, json={"unit_id": P101})
        mob = "9" + str(int(time.time()))[-9:]
        r = requests.patch(f"{BASE}/families/{fid}", headers=H, json={"name": "TEST_Pres1 Kumar", "mobile": mob, "place": "Office"})
        assert r.status_code == 200, r.text
        assert requests.patch(f"{BASE}/families/{fid}", headers=H, json={"mobile": "123"}).status_code == 400
        r = requests.patch(f"{BASE}/families/{fid}/flats/{P101}", headers=H, json={"bhk": "3.5 bhk", "carpet_sqft": 1450})
        assert r.status_code == 200, r.text
        assert requests.patch(f"{BASE}/families/{fid}/flats/{P101}", headers=H, json={"bhk": "lots"}).status_code == 400
        f = requests.get(f"{BASE}/families/{fid}", headers=H).json()
        room = f["flats"][0]["rooms"][0]["room_id"]
        r = requests.patch(f"{BASE}/families/{fid}/rooms", headers=H, json={"unit_id": P101, "room_id": room, "L": 13.5, "W": 11, "scope": "deferred", "retained": "TEST old sofa"})
        assert r.status_code == 200, r.text
        assert requests.patch(f"{BASE}/families/{fid}/rooms", headers=H, json={"unit_id": P101, "room_id": room, "L": 500}).status_code in (400, 422)
        f = requests.get(f"{BASE}/families/{fid}", headers=H).json()
        assert f["family"]["name"] == "TEST_Pres1 Kumar" and f["guest"] is False and f["family"]["mobile"] == mob and f["family"]["place"] == "Office"
        ft = f["flats"][0]["flat_type"]
        assert ft["bhk"] == "3.5 BHK" and ft["carpet_sqft"] == 1450
        r0 = next(x for x in f["flats"][0]["rooms"] if x["room_id"] == room)
        assert (r0["L"], r0["W"], r0["scope"], r0["retained"]) == (13.5, 11, "deferred", "TEST old sofa")
        # the owner family on the same flat is not affected
        o = requests.get(f"{BASE}/families/{OWNER_FAM}", headers=H).json()
        oft = next(x for x in o["flats"] if x["unit_id"] == P101)["flat_type"]
        assert oft["bhk"] != "3.5 BHK" or oft.get("carpet_sqft") != 1450
        made["edit_sid"] = s["id"]

    def test_tv_payload_private(self, H, made):
        sid = made["edit_sid"]
        requests.patch(f"{BASE}/present/{sid}", headers=H, json={"chapter": "flat", "show_prices": False})
        code = requests.post(f"{BASE}/present/{sid}/tv", headers=H).json()["code"]
        tok = requests.post(f"{BASE}/public/tv/claim", json={"code": code}).json()["token"]
        d = requests.get(f"{BASE}/public/tv/state", params={"token": tok}).json()
        assert d["your_flat"]["films"] and d["your_flat"]["plans"]["plan2d"]["asset_id"]
        txt = str(d)
        for bad in ("mobile", "phone", "budget", "notes", "price", "TEST band"):
            assert bad not in txt.replace("show_prices", ""), bad
        assert d["flat"]["flat_type"]["bhk"] == "3.5 BHK"
        a = d["your_flat"]["plans"]["plan2d"]["asset_id"]
        assert requests.get(f"{BASE}/public/tv/media/{a}/large", params={"token": tok}).status_code == 200
