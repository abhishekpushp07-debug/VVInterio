# CUS1 — Families: flat plans, Beautiful personal homes, home picker, profile homes, measurement, documents
import os
import random
import time

import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
NS = os.environ.get("CUS1_NS", f"tscheck-cus1-{int(time.time()) % 100000}")
PW = "VVstudio#2026"
S = {}


def login(email):
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": PW})
    if r.status_code != 200:
        pytest.skip(f"login failed for {email}")
    s.headers["Authorization"] = f"Bearer {r.json()['token']}"
    return s


@pytest.fixture(scope="module")
def owner():
    return login("owner@vvinterio.test")


@pytest.fixture(scope="module")
def designer():
    return login("designer@vvinterio.test")


@pytest.fixture(scope="module")
def frontdesk():
    return login("frontdesk@vvinterio.test")


ROOMS = [{"tab": "living", "name": "Living", "L": 14, "W": 12}, {"tab": "master", "name": "Master bedroom", "L": 12, "W": 11}, {"tab": "kitchen", "name": "Kitchen", "L": 10, "W": 8}]


def mobile():
    return str(random.SystemRandom().choice([6, 7, 8, 9])) + "".join(random.SystemRandom().choice("0123456789") for _ in range(9))


class TestCUS1:
    # --- health / contract
    def test_health(self, owner):
        assert requests.get(f"{BASE_URL}/api/health").status_code == 200
        assert requests.get(f"{BASE_URL}/api/openapi.json").status_code == 200

    # --- flat plans
    def test_plan_create_list(self, owner):
        r = owner.post(f"{BASE_URL}/api/cus/plans", json={"name": f"{NS} Plan A", "rooms": ROOMS})
        assert r.status_code == 200, r.text
        S["plan"] = r.json()["id"]
        lst = owner.get(f"{BASE_URL}/api/cus/plans").json()["plans"]
        S["plan_listed"] = any(p["id"] == S["plan"] for p in lst)
        print("namespaced plan listed in GET /cus/plans:", S["plan_listed"])
        dup = owner.post(f"{BASE_URL}/api/cus/plans", json={"name": f"{NS} plan a", "rooms": ROOMS})
        assert dup.status_code == 409

    def test_plan_edit(self, owner):
        r = owner.put(f"{BASE_URL}/api/cus/plans/{S['plan']}", json={"name": f"{NS} Plan A", "rooms": ROOMS[:2]})
        print("edit plan:", r.status_code, r.text[:200])
        assert r.status_code == 200, r.text

    def test_plan_duplicate(self, owner):
        r = owner.post(f"{BASE_URL}/api/cus/plans/{S['plan']}/duplicate", json={"name": f"{NS} Plan A copy"})
        assert r.status_code == 200, r.text
        S["plan2"] = r.json()["id"]

    def test_plan_frontdesk_forbidden(self, frontdesk):
        r = frontdesk.post(f"{BASE_URL}/api/cus/plans", json={"name": f"{NS} fd", "rooms": ROOMS})
        assert r.status_code == 403, r.text

    # --- SIM1 add flat with plan / save plan
    def test_sim_flat_with_plan(self, owner):
        s = owner.post(f"{BASE_URL}/api/sim/societies", json={"name": f"{NS} Society", "city": "Pune"})
        assert s.status_code == 200, s.text
        S["soc"] = s.json()["id"]
        t = owner.post(f"{BASE_URL}/api/sim/societies/{S['soc']}/towers", json={"names": "A"})
        assert t.status_code == 200, t.text
        towers = owner.get(f"{BASE_URL}/api/sim/societies/{S['soc']}").json()["towers"]
        S["tower"] = [x for x in towers if x["code"] == "A"][0]["id"]
        f = owner.post(f"{BASE_URL}/api/sim/towers/{S['tower']}/flats", json={"code": "303", "rooms": ROOMS, "plan_id": S["plan2"]})
        assert f.status_code == 200, f.text
        S["flat303"] = f.json()["id"]
        f2 = owner.post(f"{BASE_URL}/api/sim/towers/{S['tower']}/flats", json={"code": "304", "rooms": ROOMS, "save_plan": f"{NS} Saved from flat"})
        assert f2.status_code == 200, f2.text
        assert f2.json()["plan"]["name"] == f"{NS} Saved from flat"
        S["plan3"] = f2.json()["plan"]["id"]
        tp = owner.get(f"{BASE_URL}/api/sim/towers/{S['tower']}").json()["flats"]
        m = {x["code"]: x.get("plan_name") for x in tp}
        assert m["303"] == f"{NS} Plan A copy" and m["304"] == f"{NS} Saved from flat"
        e = owner.put(f"{BASE_URL}/api/cus/plans/{S['plan2']}", json={"name": f"{NS} Plan A copy", "rooms": ROOMS})
        print("edit plan with made flats:", e.status_code, e.text[:200])
        assert e.status_code == 200 and "keep their sizes" in e.json()["message"]

    # --- Beautiful personal homes
    def test_personal_homes_builtin(self, owner):
        socs = owner.get(f"{BASE_URL}/api/sim/societies").json()
        rows = socs.get("societies", socs) if isinstance(socs, dict) else socs
        assert any(x.get("id") == "personal-homes" and x.get("name") == "Beautiful personal homes" for x in rows)
        assert owner.patch(f"{BASE_URL}/api/sim/societies/personal-homes", json={"name": "x", "city": ""}).status_code == 403
        d = owner.post(f"{BASE_URL}/api/trash/delete/project/personal-homes")
        assert d.status_code == 409 and "built in" in d.text, d.text
        assert owner.post(f"{BASE_URL}/api/sim/societies/personal-homes/towers", json={"names": "A"}).status_code == 400
        pick = owner.get(f"{BASE_URL}/api/cus/places/societies").json()["societies"]
        assert not any(x["id"] == "personal-homes" for x in pick)

    # --- picker endpoints
    def test_picker(self, owner):
        tw = owner.get(f"{BASE_URL}/api/cus/places/societies/{S['soc']}/towers").json()["towers"]
        assert [t["code"] for t in tw] == ["A"]
        fl = owner.get(f"{BASE_URL}/api/cus/places/flats", params={"society_id": S["soc"], "tower_id": S["tower"], "q": "303"}).json()["flats"]
        assert [x["code"] for x in fl] == ["303"]

    # --- family with personal home + homes
    def test_family_personal_home(self, owner):
        h = owner.post(f"{BASE_URL}/api/cus/homes", json={"code": f"{NS} Rose Villa", "rooms": ROOMS})
        assert h.status_code == 200, h.text
        assert h.json()["code"] == f"{NS} Rose Villa"
        S["home"] = h.json()["id"]
        f = owner.post(f"{BASE_URL}/api/families", json={"name": f"{NS} Family", "mobile": mobile(), "unit_id": S["home"], "consent": True})
        assert f.status_code in (200, 201), f.text
        S["fam"] = f.json().get("id") or f.json().get("family", {}).get("id")
        assert S["fam"]
        # add the tower flat inline linked to the family
        r = owner.post(f"{BASE_URL}/api/cus/homes", json={"code": "305", "rooms": ROOMS, "society_id": S["soc"], "tower_id": S["tower"], "family_id": S["fam"]})
        assert r.status_code == 200, r.text
        S["flat305"] = r.json()["id"]
        hs = owner.get(f"{BASE_URL}/api/cus/families/{S['fam']}/homes").json()
        assert len(hs["homes"]) == 2
        ph = [x for x in hs["homes"] if x["personal"]][0]
        assert ph["society"] == "Beautiful personal homes" and ph["tower"] is None
        mm = owner.post(f"{BASE_URL}/api/cus/families/{S['fam']}/main", json={"unit_id": S["flat305"]})
        assert mm.status_code == 200
        assert owner.get(f"{BASE_URL}/api/cus/families/{S['fam']}/homes").json()["main"] == S["flat305"]

    def test_family_no_home(self, owner):
        f = owner.post(f"{BASE_URL}/api/families", json={"name": f"{NS} Nohome", "mobile": mobile(), "consent": True})
        assert f.status_code in (200, 201), f.text

    # --- measurement
    def test_measurement_apply(self, owner):
        fam = owner.get(f"{BASE_URL}/api/families/{S['fam']}").json()
        fl = [x for x in fam["flats"] if x["unit_id"] == S["flat305"]][0]
        rid = fl["rooms"][0]["room_id"]
        before = owner.get(f"{BASE_URL}/api/sim/flats/{S['flat305']}").json()["rooms"]
        m = owner.post(f"{BASE_URL}/api/cus/families/{S['fam']}/measurements", json={"unit_id": S["flat305"], "date": "2026-12-01", "measured_by": "TEST tape",
                                                                                     "rooms": [{"room_id": rid, "name": "Living", "L": 15.5, "W": 12.25, "H": 10}], "notes": "x"})
        assert m.status_code == 200, m.text
        mid = m.json()["id"]
        hist = owner.get(f"{BASE_URL}/api/cus/families/{S['fam']}/measurements").json()["measurements"]
        assert hist[0]["rooms"][0]["dL"] == 1.5, hist[0]
        a = owner.post(f"{BASE_URL}/api/cus/measurements/{mid}/apply")
        assert a.status_code == 200
        fam2 = owner.get(f"{BASE_URL}/api/families/{S['fam']}").json()
        r0 = [r for r in [x for x in fam2["flats"] if x["unit_id"] == S["flat305"]][0]["rooms"] if r["room_id"] == rid][0]
        print("family room after apply:", r0)
        assert r0.get("L") == 15.5 and r0.get("W") == 12.25
        after = owner.get(f"{BASE_URL}/api/sim/flats/{S['flat305']}").json()["rooms"]
        assert [(r["L"], r["W"]) for r in before] == [(r["L"], r["W"]) for r in after]
        bad = owner.post(f"{BASE_URL}/api/cus/families/{S['fam']}/measurements", json={"unit_id": S["flat303"], "date": "2026-12-01", "measured_by": "x", "rooms": [{"room_id": rid, "L": 10, "W": 10}]})
        assert bad.status_code == 400

    # --- documents
    def test_docs(self, owner):
        fid = S["fam"]
        r = owner.post(f"{BASE_URL}/api/cus/families/{fid}/docs", files={"file": ("tscheck plan.pdf", b"%PDF-1.4 test", "application/pdf")}, data={"category": "Plans"})
        assert r.status_code == 200, r.text
        did = r.json()["id"]
        S["doc"] = did
        exe = owner.post(f"{BASE_URL}/api/cus/families/{fid}/docs", files={"file": ("x.exe", b"MZ", "application/octet-stream")}, data={"category": "Other"})
        assert exe.status_code == 400 and "isn't supported" in exe.text
        big = owner.post(f"{BASE_URL}/api/cus/families/{fid}/docs", files={"file": ("big.pdf", b"0" * (25 * 1024 * 1024 + 10), "application/pdf")}, data={"category": "Other"})
        print("big:", big.status_code, big.text[:120])
        assert big.status_code == 413 and "max 25 MB" in big.text
        g = owner.get(f"{BASE_URL}/api/cus/docs/{did}/file?download=true")
        assert g.status_code == 200 and g.content == b"%PDF-1.4 test" and "attachment" in g.headers["content-disposition"]
        assert requests.get(f"{BASE_URL}/api/cus/docs/{did}/file").status_code == 401
        p = owner.patch(f"{BASE_URL}/api/cus/docs/{did}", json={"name": "renamed.pdf", "category": "Agreement"})
        assert p.status_code == 200 and p.json()["category"] == "Agreement" and p.json()["name"] == "renamed.pdf"
        assert owner.post(f"{BASE_URL}/api/cus/docs/{did}/delete").status_code == 200
        lst = owner.get(f"{BASE_URL}/api/cus/families/{fid}/docs").json()
        assert not any(d["id"] == did for d in lst["docs"]) and any(d["id"] == did for d in lst["deleted"])
        assert owner.get(f"{BASE_URL}/api/cus/docs/{did}/file").status_code == 404
        assert owner.post(f"{BASE_URL}/api/cus/docs/{did}/restore").status_code == 200
        assert any(d["id"] == did for d in owner.get(f"{BASE_URL}/api/cus/families/{fid}/docs").json()["docs"])

    def test_notes(self, owner):
        assert owner.post(f"{BASE_URL}/api/cus/families/{S['fam']}/notes", json={"text": "TEST note"}).status_code == 200
        print("NS used:", NS, "family:", S.get("fam"))
