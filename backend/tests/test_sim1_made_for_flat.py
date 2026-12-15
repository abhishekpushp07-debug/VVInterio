# SIM1 iteration_28 HIGH: a NEW SIM flat's "Made for your flat" ranking is (re)built after its designs are committed
import json
import os
import random
import time
import uuid

import pytest
import requests
from dotenv import dotenv_values
from pymongo import MongoClient

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/")
API = f"{BASE_URL}/api"
PW = "VVstudio#2026"
RUN = uuid.uuid4().hex[:5]
ENV = dotenv_values("/app/backend/.env")
db = MongoClient(ENV["MONGO_URL"])[ENV["DB_NAME"]]
S = {}
STATE = "/tmp/sim1_mff_state.json"
r1 = random.randint(10, 99) / 10
ROOMS = [{"tab": "living_dining", "name": "Living and Dining", "L": 17 + r1, "W": 12.25},
         {"tab": "kitchen", "name": "Kitchen", "L": 9.5, "W": 8},
         {"tab": "master", "name": "Master bedroom", "L": 13.5, "W": 11 + r1 / 10},
         {"tab": "bedroom", "name": "Bedroom 2", "L": 11.5, "W": 10.75}]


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


def ranked(lid):
    d = db.fit_layouts.find_one({"layout_id": lid}, {"_id": 0, "ranking": 1, "built_at": 1})
    if not d:
        return None, 0, None
    rk = d.get("ranking") or {}
    return rk, sum(len(v) for v in rk.values()), d.get("built_at")


def active(lid):
    return db.packages.count_documents({"layout_id": lid, "active_rev": {"$ne": None}})


class TestMadeForFlat:
    def test_01_create_society_tower_flat(self, owner):
        r = owner.post(f"{API}/sim/societies", json={"name": f"tscheck-MFF {RUN}", "city": "Pune"})
        assert r.status_code == 200, r.text
        S["sid"] = r.json()["id"]
        r = owner.post(f"{API}/sim/societies/{S['sid']}/towers", json={"names": "A"})
        assert r.status_code == 200 and r.json()["added"] == ["A"], r.text
        S["tid"] = owner.get(f"{API}/sim/societies/{S['sid']}").json()["towers"][0]["id"]
        t0 = time.time()
        r = owner.post(f"{API}/sim/towers/{S['tid']}/flats", json={"code": "702", "rooms": ROOMS})
        assert r.status_code == 200, r.text
        S["fid"] = r.json()["id"]
        S["create_s"] = round(time.time() - t0, 2)
        u = db.units.find_one({"id": S["fid"]}, {"_id": 0, "layout_id": 1})
        S["lid"] = u["layout_id"]
        # snapshot right after create
        rk, n, _ = ranked(S["lid"])
        S["initial"] = {"ranked": n, "active": active(S["lid"])}
        json.dump(S, open(STATE, "w"))

    def test_02_ranking_matches_active_packages(self, owner):
        lid = S["lid"]
        ok = False
        for i in range(40):
            rk, n, _ = ranked(lid)
            a = active(lid)
            if rk is not None and a > 0 and n == a and all(rk.get(t) for t in ("minimal", "modern", "royal")):
                # make sure no more packages are still being committed
                time.sleep(5)
                if active(lid) == a and ranked(lid)[1] == a:
                    ok = True
                    S["ready_s"] = (i + 1) * 3
                    break
            time.sleep(3)
        rk, n, built = ranked(lid)
        S["final"] = {"ranked": n, "active": active(lid), "themes": {k: len(v) for k, v in (rk or {}).items()}, "built_at": built}
        json.dump(S, open(STATE, "w"))
        print(S)
        assert ok, f"ranking not complete: {S['final']} initial={S['initial']}"

    def test_03_family_and_meeting_fit(self, owner):
        r = owner.post(f"{API}/families", json={"name": f"tscheck-mff-{RUN} family", "mobile": f"9{random.randint(100000000, 999999999)}", "unit_id": S["fid"]})
        assert r.status_code in (200, 201), r.text
        S["fam"] = r.json()["id"]
        json.dump(S, open(STATE, "w"))
        for th in ("minimal", "modern", "royal"):
            f = owner.get(f"{API}/families/{S['fam']}/fit", params={"theme": th})
            assert f.status_code == 200, f.text
            d = f.json()
            assert d["has_sizes"] and d["mode"] == "fit", d
            assert len(d["made_for_flat"]) >= 1, f"{th}: empty made_for_flat"
            ind = owner.get(f"{API}/families/{S['fam']}/indesign", params={"theme": th}).json()
            ids = {s["style_id"] for s in ind["styles"]}
            assert all(m["style_id"] in ids for m in d["made_for_flat"]), f"{th}: made_for not in indesign styles"

    def test_04_no_rebuild_when_current(self, owner):
        _, _, b1 = ranked(S["lid"])
        owner.get(f"{API}/families/{S['fam']}/fit", params={"theme": "minimal"})
        time.sleep(2)
        _, _, b2 = ranked(S["lid"])
        assert b1 == b2, "fit_of rebuilt although ranking is current"

    def test_05_stale_partial_ranking_rebuilds(self, owner):
        # simulate the old bug on OUR layout: ranking built before the designs → empty
        db.fit_layouts.update_one({"layout_id": S["lid"]}, {"$set": {"ranking": {}}})
        owner.get(f"{API}/families/{S['fam']}/fit", params={"theme": "modern"})  # serves the stored doc now and re-ranks in the background (never blocks a meeting)
        import time
        for _ in range(30):
            time.sleep(1)
            f = owner.get(f"{API}/families/{S['fam']}/fit", params={"theme": "modern"}).json()
            if f["made_for_flat"]:
                break
        assert len(f["made_for_flat"]) >= 1, "fit_of did not re-rank an empty ranking"
        rk, n, _ = ranked(S["lid"])
        assert n == active(S["lid"])

    def test_06_studio_fit_layout_ok(self, owner):
        r = owner.get(f"{API}/fit/layouts/{S['lid']}")
        assert r.status_code == 200, r.text[:300]


def test_99_cleanup():
    if os.environ.get("KEEP"):
        pytest.skip("KEEP set: cleanup later")
    cleanup(login("owner@vvinterio.test"))


def cleanup(owner, st=None):
    st = st or S
    for sess in db.present_sessions.find({"family_id": st.get("fam")}, {"_id": 0, "id": 1}) if st.get("fam") else []:
        owner.post(f"{API}/present/{sess['id']}/end")
    if st.get("fam"):
        # there is no "family" kind in /api/trash/delete (404 Unknown record kind) → archive via PATCH
        r = owner.patch(f"{API}/families/{st['fam']}", json={"archived": True})
        assert r.status_code == 200, r.text
        # archived families still block "delete flat" (mas1.families_on ignores archived) → unlink OUR family only
        db.projects.update_one({"id": st["fam"], "name": {"$regex": "^tscheck-mff-"}}, {"$set": {"flats": []}})
    if st.get("fid"):
        assert owner.post(f"{API}/trash/delete/flat/{st['fid']}").status_code == 200
    if st.get("tid"):
        assert owner.post(f"{API}/trash/delete/tower/{st['tid']}").status_code == 200
    if st.get("sid"):
        r = owner.post(f"{API}/trash/delete/project/{st['sid']}")
        assert r.status_code == 200, r.text
