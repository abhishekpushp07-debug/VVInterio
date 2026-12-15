# SIM1 fixes retest (iteration_58): role copy, tower rename guard, hide/unlink 404s, flat sort, legacy floor, expand(), society delete archives hidden flat details
import os
import sys
import uuid

import pytest
import requests
from pymongo import MongoClient

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/")
if not BASE_URL:
    for line in open("/app/frontend/.env"):
        if line.startswith("REACT_APP_BACKEND_URL="):
            BASE_URL = line.split("=", 1)[1].strip().rstrip("/")
API = f"{BASE_URL}/api"
PW = "VVstudio#2026"
RUN = uuid.uuid4().hex[:5]
S = {}


def _env(k):
    for line in open("/app/backend/.env"):
        if line.startswith(f"{k}="):
            return line.split("=", 1)[1].strip().strip('"')


DB = MongoClient(_env("MONGO_URL"))[_env("DB_NAME")]


def login(email):
    r = requests.post(f"{API}/auth/login", json={"email": email, "password": PW})
    if r.status_code != 200:
        pytest.skip(f"login failed {email}")
    s = requests.Session()
    s.headers["Authorization"] = f"Bearer {r.json()['token']}"
    return s


ROOMS = [{"tab": "kitchen", "name": "Kitchen", "L": 10, "W": 8}, {"tab": "master", "name": "Master bedroom", "L": 14, "W": 12}]


@pytest.fixture(scope="module")
def owner():
    return login("owner@vvinterio.test")


class TestSim1Fixes:
    # Roles: 403 copy for consultant / front desk
    def test_01_role_403_message(self):
        for em in ("consultant@vvinterio.test", "frontdesk@vvinterio.test"):
            r = login(em).get(f"{API}/sim/societies")
            assert r.status_code == 403
            assert "Only the owner or a designer can add societies and flats" in r.text, r.text

    def test_02_setup(self, owner):
        r = owner.post(f"{API}/sim/societies", json={"name": f"tscheck-fix {RUN}", "city": "Pune"})
        assert r.status_code == 200, r.text
        S["sid"] = r.json()["id"]
        r = owner.post(f"{API}/sim/societies/{S['sid']}/towers", json={"names": "T1 to T3"})
        assert r.json()["added"] == ["T1", "T2", "T3"], r.text
        S["towers"] = {t["code"]: t["id"] for t in owner.get(f"{API}/sim/societies/{S['sid']}").json()["towers"]}

    # Tower rename guard
    def test_03_tower_rename_dup_and_blank(self, owner):
        t3 = S["towers"]["T3"]
        r = owner.patch(f"{API}/sim/towers/{t3}", json={"names": "t1"})
        assert r.status_code == 409, r.text
        r = owner.patch(f"{API}/sim/towers/{t3}", json={"names": "   "})
        assert r.status_code == 400, r.text
        r = owner.patch(f"{API}/sim/towers/{t3}", json={"names": "t3"})  # same code (case) is fine
        assert r.status_code == 200 and r.json()["code"] == "T3"
        assert owner.get(f"{API}/sim/towers/{t3}").json()["tower"]["code"] == "T3"

    # expand() range regex via API
    def test_04_expand_variants(self, owner):
        sid = S["sid"]
        r = owner.post(f"{API}/sim/societies/{sid}/towers", json={"names": "T4-T5"})
        assert r.json()["added"] == ["T4", "T5"]
        r = owner.post(f"{API}/sim/societies/{sid}/towers", json={"names": "T5–T6"})
        assert r.json()["added"] == ["T6"] and r.json()["skipped"] == ["T5"]
        r = owner.post(f"{API}/sim/societies/{sid}/towers", json={"names": "T1oT6"})
        assert r.json()["added"] == ["T1OT6"], r.text
        sys.path.insert(0, "/app/backend")
        from dotenv import load_dotenv
        load_dotenv("/app/backend/.env")
        from sim1 import expand
        assert expand("T1–T3") == expand("T1-T3") == expand("T1 to T3") == ["T1", "T2", "T3"]
        assert expand("T1oT6") == ["T1OT6"]

    # Tower flats sort: floor then numeric
    def test_05_flat_sort(self, owner):
        t1 = S["towers"]["T1"]
        S["flats"] = []
        for c in ("1001", "201", "101", "G01", "102"):
            r = owner.post(f"{API}/sim/towers/{t1}/flats", json={"code": c, "rooms": ROOMS})
            assert r.status_code == 200, r.text
            S["flats"].append(r.json()["id"])
        codes = [f["code"] for f in owner.get(f"{API}/sim/towers/{t1}").json()["flats"]]
        assert codes == ["G01", "101", "102", "201", "1001"], codes

    def test_06_legacy_floor_none_sort_and_plain_save(self, owner):
        t1 = S["towers"]["T1"]
        fid = S["flats"][0]  # 1001
        DB.units.update_one({"id": fid}, {"$set": {"floor": None}})
        codes = [f["code"] for f in owner.get(f"{API}/sim/towers/{t1}").json()["flats"]]
        assert codes[-1] == "1001", codes
        f = owner.get(f"{API}/sim/flats/{fid}").json()
        assert f["floor"] == 10
        before = DB.units.find_one({"id": fid}, {"_id": 0, "number": 1, "floor": 1, "floor_id": 1, "label": 1})
        r = owner.put(f"{API}/sim/flats/{fid}", json={"code": f["code"], "floor": f["floor"], "rooms": f["rooms"]})
        assert r.status_code == 200 and r.json().get("ok"), r.text
        after = DB.units.find_one({"id": fid}, {"_id": 0, "number": 1, "floor": 1, "floor_id": 1, "label": 1})
        assert after == before and after["floor"] is None, (before, after)

    # hide / unlink 404 + 400
    def test_07_hide_and_unlink_errors(self, owner):
        r = owner.post(f"{API}/sim/flats/nope-{RUN}/hide", json={"key": "plan:x", "hidden": True})
        assert r.status_code == 404, r.text
        r = owner.post(f"{API}/sim/flats/{S['flats'][1]}/hide", json={"key": "plan:not-inherited", "hidden": True})
        assert r.status_code == 400, r.text
        assert not DB.units.find_one({"id": S["flats"][1]}, {"sim_hidden": 1}).get("sim_hidden")
        for m in ("film", "tour"):
            r = owner.delete(f"{API}/sim/links/{m}/nope-{RUN}")
            assert r.status_code == 404, r.text
        assert owner.delete(f"{API}/sim/links/bogus/x").status_code == 400

    # Society delete archives its hidden sim_sig flat details
    def test_99_cleanup_and_layout_archive(self, owner):
        lids = {x["layout_id"] for x in DB.units.find({"id": {"$in": S.get("flats", [])}}, {"layout_id": 1})}
        for fid in S.get("flats", []):
            assert owner.post(f"{API}/trash/delete/flat/{fid}").status_code == 200
        soc = owner.get(f"{API}/sim/societies/{S['sid']}").json()
        for t in soc["towers"]:
            assert owner.post(f"{API}/trash/delete/tower/{t['id']}").status_code == 200
        r = owner.post(f"{API}/trash/delete/project/{S['sid']}")
        assert r.status_code == 200, r.text
        tid = r.json()["trash_id"]
        lays = list(DB.layouts.find({"site_id": S["sid"], "sim_sig": {"$exists": True}}, {"_id": 0, "id": 1, "archived": 1, "archived_with": 1}))
        assert lays and all(x.get("archived") is True and x.get("archived_with") == tid for x in lays), lays
        lib = owner.get(f"{API}/flat-type-library").json()["flat_types"]
        leaked = [x["code"] for x in lib if x["id"] in lids]
        S["leaked"] = leaked
        assert not leaked, f"archived sim layouts still in /flat-type-library: {leaked}"
