# SIM2 — Simple Present: Present on a SIM flat (new / choose family), indesign fit badges + best-fit sort, SIM cover pictures, regressions
import json
import os
import random
import subprocess
import time
import uuid

import pytest
import requests
from dotenv import dotenv_values
from pymongo import MongoClient

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/")
API = f"{BASE_URL}/api"
PW = "VVstudio#2026"
RUN = os.environ.get("SIM2_RUN") or uuid.uuid4().hex[:5]
NS = f"tscheck-sim2-{RUN}"
ENV = dotenv_values("/app/backend/.env")
db = MongoClient(ENV["MONGO_URL"])[ENV["DB_NAME"]]
S = {"fams": []}
STATE = "/tmp/sim2_state.json"
r1 = random.randint(10, 99) / 10
ROOMS = [{"tab": "living_dining", "name": "Living and Dining", "L": 15 + r1, "W": 11.25},
         {"tab": "kitchen", "name": "Kitchen", "L": 8.5, "W": 7.5},
         {"tab": "master", "name": "Master bedroom", "L": 10.5, "W": 9 + r1 / 10},
         {"tab": "bedroom", "name": "Bedroom 2", "L": 9.5, "W": 9.0}]


def login(email):
    r = requests.post(f"{API}/auth/login", json={"email": email, "password": PW})
    if r.status_code != 200:
        pytest.skip(f"login failed {email}")
    s = requests.Session()
    s.headers["Authorization"] = f"Bearer {r.json()['token']}"
    return s


@pytest.fixture(scope="module")
def owner():
    return login("owner@vvinterio.test")


@pytest.fixture(scope="module")
def consultant():
    return login("consultant@vvinterio.test")


class TestSim2:
    def test_01_health_openapi(self):
        assert requests.get(f"{API}/health").status_code == 200
        assert requests.get(f"{API}/openapi.json").status_code == 200

    def test_02_create_sim_flats(self, owner):
        r = owner.post(f"{API}/sim/societies", json={"name": f"{NS} Soc", "city": "Pune"})
        assert r.status_code == 200, r.text
        S["soc"] = r.json()["id"]
        r = owner.post(f"{API}/sim/societies/{S['soc']}/towers", json={"names": "A"})
        assert r.status_code == 200, r.text
        S["tid"] = owner.get(f"{API}/sim/societies/{S['soc']}").json()["towers"][0]["id"]
        r = owner.post(f"{API}/sim/towers/{S['tid']}/flats", json={"code": "801", "rooms": ROOMS})
        assert r.status_code == 200, r.text
        S["u1"] = r.json()["id"]
        r = owner.post(f"{API}/sim/towers/{S['tid']}/flats", json={"code": "802", "rooms": ROOMS})
        assert r.status_code == 200, r.text
        S["u2"] = r.json()["id"]
        S["lid"] = db.units.find_one({"id": S["u1"]}, {"layout_id": 1})["layout_id"]
        json.dump(S, open(STATE, "w"))

    def test_03_present_new_family_named(self, consultant):
        t0 = time.time()
        r = consultant.post(f"{API}/meetings/start", json={"unit_id": S["u1"], "new_family": True, "name": f"{NS} Family", "place": "Home"})
        S["start_secs"] = round(time.time() - t0, 2)
        print("start secs (brand-new flat)", S["start_secs"])
        assert r.status_code == 200, r.text
        assert S["start_secs"] < 4, f"meetings/start for new flat took {S['start_secs']}s (design prep should be background)"
        d = r.json()
        S["sid1"] = d["id"]
        S["fam1"] = d["family_id"]
        S["fams"].append(d["family_id"])
        assert d["unit_id"] == S["u1"]
        assert d["chapter"] == "welcome"
        f = db.projects.find_one({"id": S["fam1"]}, {"_id": 0})
        assert f["name"] == f"{NS} Family" and f["guest"] is False
        assert [x["unit_id"] for x in f["flats"]] == [S["u1"]]
        json.dump(S, open(STATE, "w"))

    def test_04_present_new_family_no_name_is_guest(self, consultant):
        r = consultant.post(f"{API}/meetings/start", json={"unit_id": S["u1"], "new_family": True, "name": "", "place": "Home"})
        assert r.status_code == 200, r.text
        d = r.json()
        S["fams"].append(d["family_id"])
        assert d["family_id"] != S["fam1"], "new_family must create a new family even if flat already belongs to one"
        assert d["unit_id"] == S["u1"]
        f = db.projects.find_one({"id": d["family_id"]}, {"_id": 0})
        assert f["guest"] is True
        db.projects.update_one({"id": d["family_id"]}, {"$set": {"family.name": f"{NS} guest"}})
        json.dump(S, open(STATE, "w"))

    def test_05_choose_family_adds_flat_keeps_others(self, consultant):
        r = consultant.post(f"{API}/meetings/start", json={"family_id": S["fam1"], "unit_id": S["u2"], "place": "Home"})
        assert r.status_code == 200, r.text
        d = r.json()
        assert d["family_id"] == S["fam1"]
        assert d["unit_id"] == S["u2"]
        f = db.projects.find_one({"id": S["fam1"]}, {"_id": 0})
        assert {x["unit_id"] for x in f["flats"]} == {S["u1"], S["u2"]}
        # idempotent: picking again doesn't duplicate
        r = consultant.post(f"{API}/meetings/start", json={"family_id": S["fam1"], "unit_id": S["u2"], "place": "Home"})
        assert r.status_code == 200
        f = db.projects.find_one({"id": S["fam1"]}, {"_id": 0})
        assert len(f["flats"]) == 2

    def test_06_choose_unknown_family_404(self, consultant):
        r = consultant.post(f"{API}/meetings/start", json={"family_id": "nope-" + RUN, "unit_id": S["u2"]})
        assert r.status_code == 404, r.text

    def test_07_name_too_long_422(self, consultant):
        r = consultant.post(f"{API}/meetings/start", json={"unit_id": S["u1"], "new_family": True, "name": "x" * 81})
        assert r.status_code in (400, 422), r.text

    def test_08_indesign_fit_badges_sorted(self, consultant):
        ok = None
        for _ in range(30):
            r = consultant.get(f"{API}/families/{S['fam1']}/indesign", params={"theme": "minimal", "unit_id": S["u1"]})
            assert r.status_code == 200, r.text
            d = r.json()
            if d["styles"] and all(s.get("fit") for s in d["styles"]):
                ok = d
                break
            time.sleep(3)
        assert ok, f"styles never got fit badges: n={len(d['styles'])} preparing={d.get('preparing')}"
        ranks = [s["fit_rank"] for s in ok["styles"]]
        assert ranks == sorted(ranks)
        for s in ok["styles"]:
            f = s["fit"]
            assert isinstance(f["fits"], bool) and isinstance(f["lines"], list)
            if f["fits"]:
                assert f["badge"] == "Fits your home" and not f["lines"]
            else:
                assert f["badge"].startswith("Changes needed in ")
                for ln in f["lines"]:
                    assert "doesn't fit your" in ln.lower() and "—" in ln, ln
        S["n_styles"] = len(ok["styles"])
        S["n_fit"] = sum(1 for s in ok["styles"] if s["fit"]["fits"])
        print("styles", S["n_styles"], "fits", S["n_fit"], "sample", [s["fit"] for s in ok["styles"]][-1])
        json.dump(S, open(STATE, "w"))

    def test_09_sim_cover_is_picture(self, consultant):
        d = consultant.get(f"{API}/families/{S['fam1']}/indesign", params={"theme": "minimal", "unit_id": S["u1"]}).json()
        kinds = [r["cover"].get("kind") for s in d["styles"] for r in s.get("rooms") or [] if r.get("cover")]
        with_pic_board = [1 for s in d["styles"] for r in s.get("rooms") or [] if r.get("picture") and (r.get("cover") or {}).get("kind") == "board"]
        print("cover kinds", {k: kinds.count(k) for k in set(kinds)})
        assert not with_pic_board, "board cover remains where an approved picture exists"

    def test_10_no_rupee_in_indesign(self, consultant):
        r = consultant.get(f"{API}/families/{S['fam1']}/indesign", params={"theme": "minimal", "unit_id": S["u1"]})
        assert "₹" not in r.text

    def test_11_guest_and_plain_start_still_work(self, consultant):
        r = consultant.post(f"{API}/meetings/start", json={"place": "Office"})
        assert r.status_code == 200, r.text
        fid = r.json()["family_id"]
        S["fams"].append(fid)
        db.projects.update_one({"id": fid}, {"$set": {"family.name": f"{NS} guest2"}})
        r = consultant.post(f"{API}/meetings/start", json={"place": "Lobby"})
        assert r.status_code == 400
        json.dump(S, open(STATE, "w"))

    def test_11b_tv_indesign_best_fit_order(self, consultant):
        sid = S["sid1"]
        r = consultant.patch(f"{API}/present/{sid}", json={"chapter": "indesign", "focus": {"theme": "minimal"}})
        assert r.status_code == 200, r.text
        code = consultant.post(f"{API}/present/{sid}/tv").json()["code"]
        tok = requests.post(f"{API}/public/tv/claim", json={"code": code}).json()["token"]
        st = requests.get(f"{API}/public/tv/state", params={"token": tok})
        assert st.status_code == 200, st.text
        assert "₹" not in st.text
        tv = st.json()["indesign"]["styles"]
        pres = consultant.get(f"{API}/families/{S['fam1']}/indesign", params={"theme": "minimal", "unit_id": S["u1"]}).json()["styles"]
        print("TV order", [x.get("name") for x in tv][:5], "presenter", [x.get("name") for x in pres][:5])
        assert [x["style_id"] for x in tv] == [x["style_id"] for x in pres]
        assert all(x.get("fit") and x["fit"].get("badge") for x in tv)
        flat = st.json().get("flat") or {}
        print("TV flat", flat)
        consultant.post(f"{API}/present/{sid}/tv/end")

    def test_11c_consultant_no_sim_access(self, consultant):
        r = consultant.get(f"{API}/sim/towers/{S['tid']}")
        assert r.status_code == 403, r.status_code

    def test_12_archive_script_usage_and_dry(self):
        p = subprocess.run(["python", "scripts/archive_tscheck.py"], cwd="/app/backend", capture_output=True, text=True)
        assert p.returncode != 0 and "usage" in (p.stderr + p.stdout).lower()
        p = subprocess.run(["python", "scripts/archive_tscheck.py", "--ns", NS, "--dry"], cwd="/app/backend", capture_output=True, text=True, timeout=120)
        assert p.returncode == 0, p.stderr
        out = p.stdout
        print(out)
        assert out.startswith("DRY ")
        assert "'flat': 2" in out and "'project': 1" in out, out
        assert "'family_deleted': 3" in out, out
        p = subprocess.run(["python", "scripts/archive_tscheck.py", "--ns", "notscheck", "--dry"], cwd="/app/backend", capture_output=True, text=True)
        assert p.returncode != 0
