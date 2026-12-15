# SIM1 — Simple Add: Society → Tower → Flat (/api/sim/*) + inherited uploads hide + delete/undo
import io
import os
import time
import uuid

import pytest
import requests
from PIL import Image

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/")
if not BASE_URL:
    for line in open("/app/frontend/.env"):
        if line.startswith("REACT_APP_BACKEND_URL="):
            BASE_URL = line.split("=", 1)[1].strip().rstrip("/")
API = f"{BASE_URL}/api"
PW = "VVstudio#2026"
RUN = uuid.uuid4().hex[:5]
S = {}  # shared state across the ordered class


def login(email):
    r = requests.post(f"{API}/auth/login", json={"email": email, "password": PW})
    if r.status_code != 200:
        pytest.skip(f"login failed {email}")
    s = requests.Session()
    s.headers["Authorization"] = f"Bearer {r.json()['token']}"
    return s


def png():
    b = io.BytesIO()
    Image.new("RGB", (40, 30), (200, 120, 50)).save(b, "PNG")
    return b.getvalue()


ROOMS = [{"tab": "living_dining", "name": "Living and Dining", "L": 18, "W": 12.5},
         {"tab": "kitchen", "name": "Kitchen", "L": 10, "W": 8},
         {"tab": "master", "name": "Master bedroom", "L": 14, "W": 12},
         {"tab": "bedroom", "name": "Bedroom 2", "L": 12, "W": 11}]


@pytest.fixture(scope="module")
def owner():
    return login("owner@vvinterio.test")


class TestSim1:
    def test_01_add_society_and_search(self, owner):
        name = f"tscheck-T1 {RUN}"
        r = owner.post(f"{API}/sim/societies", json={"name": name, "city": "Baner, Pune"})
        assert r.status_code == 200, r.text
        S["sid"] = r.json()["id"]
        assert r.json()["name"] == name
        r = owner.post(f"{API}/sim/societies", json={"name": name.upper(), "city": ""})
        assert r.status_code == 409
        r = owner.get(f"{API}/sim/societies", params={"q": RUN})
        assert [x["id"] for x in r.json()["societies"]] == [S["sid"]]

    def test_02_add_tower_range_and_skip_duplicates(self, owner):
        r = owner.post(f"{API}/sim/societies/{S['sid']}/towers", json={"names": "T1–T6"})
        assert r.status_code == 200, r.text
        assert r.json()["added"] == [f"T{i}" for i in range(1, 7)]
        r = owner.post(f"{API}/sim/societies/{S['sid']}/towers", json={"names": "T5-T7"})
        assert r.json()["added"] == ["T7"] and r.json()["skipped"] == ["T5", "T6"]
        page = owner.get(f"{API}/sim/societies/{S['sid']}").json()
        S["towers"] = {t["code"]: t["id"] for t in page["towers"]}
        assert len(S["towers"]) == 7

    def test_03_rename_tower(self, owner):
        r = owner.patch(f"{API}/sim/towers/{S['towers']['T7']}", json={"names": "T7A"})
        assert r.status_code == 200 and r.json()["code"] == "T7A"

    def test_04_rename_tower_to_existing_code(self, owner):
        # duplicate rename should be refused (two towers named T1 would collide flat labels)
        r = owner.patch(f"{API}/sim/towers/{S['towers']['T7']}", json={"names": "T1"})
        S["dup_rename_status"] = r.status_code
        owner.patch(f"{API}/sim/towers/{S['towers']['T7']}", json={"names": "T7A"})
        assert r.status_code in (400, 409), f"rename to existing T1 allowed: {r.status_code}"

    def test_05_add_flat_floor_and_ready(self, owner):
        t1 = S["towers"]["T1"]
        r = owner.post(f"{API}/sim/towers/{t1}/flats", json={"code": "303", "rooms": ROOMS})
        assert r.status_code == 200, r.text
        S["f303"] = r.json()["id"]
        f = owner.get(f"{API}/sim/flats/{S['f303']}").json()
        assert f["code"] == "303" and f["floor"] == 3 and len(f["rooms"]) == 4
        for _ in range(15):
            if f["ready"]:
                break
            time.sleep(3)
            f = owner.get(f"{API}/sim/flats/{S['f303']}").json()
        assert f["ready"], "not ready within ~45s"

    def test_06_floor_rules_and_duplicate(self, owner):
        t1 = S["towers"]["T1"]
        for code, fl in (("1704", 17), ("G01", 0)):
            r = owner.post(f"{API}/sim/towers/{t1}/flats", json={"code": code, "rooms": ROOMS[:2]})
            assert r.status_code == 200, r.text
            assert owner.get(f"{API}/sim/flats/{r.json()['id']}").json()["floor"] == fl
            S.setdefault("extra", []).append(r.json()["id"])
        r = owner.post(f"{API}/sim/towers/{t1}/flats", json={"code": "303", "rooms": ROOMS})
        assert r.status_code == 409
        r = owner.post(f"{API}/sim/towers/{t1}/flats", json={"code": "909", "rooms": [{"tab": "kitchen", "name": "K", "L": 0, "W": 8}]})
        assert r.status_code in (400, 422)

    def test_07_same_rooms_share_details(self, owner):
        t2 = S["towers"]["T2"]
        r = owner.post(f"{API}/sim/towers/{t2}/flats", json={"code": "101", "rooms": ROOMS})
        assert r.status_code == 200
        S["t2_101"] = r.json()["id"]
        assert owner.get(f"{API}/sim/flats/{S['t2_101']}").json()["shared_with"] == 2
        like = owner.get(f"{API}/sim/flats-like/{t2}").json()["flats"]
        assert any(x["id"] == S["f303"] and len(x["rooms"]) == 4 for x in like)

    def test_08_copy_to_flats_range_step(self, owner):
        r = owner.post(f"{API}/sim/flats/{S['f303']}/copy", json={"codes": "403, 503–1503 step 100, 303"})
        assert r.status_code == 200, r.text
        d = r.json()
        assert d["created"] == ["403"] + [str(n) for n in range(503, 1504, 100)]
        assert d["skipped"] == ["303"]
        tw = owner.get(f"{API}/sim/towers/{S['towers']['T1']}").json()
        S["t1_flats"] = {f["code"]: f["id"] for f in tw["flats"]}
        assert "1503" in S["t1_flats"] and "1103" in S["t1_flats"]
        f = owner.get(f"{API}/sim/flats/{S['t1_flats']['1103']}").json()
        assert f["floor"] == 11 and f["shared_with"] == 14  # 303 + 12 copies + T2-101

    def test_09_shared_edit_asks_then_only(self, owner):
        rooms = ROOMS + [{"tab": "balcony", "name": "Balcony", "L": 8, "W": 4}]
        fid = S["t1_flats"]["403"]
        r = owner.put(f"{API}/sim/flats/{fid}", json={"code": "403", "rooms": rooms})
        assert r.status_code == 200 and r.json().get("confirm") and r.json()["count"] == 14
        r = owner.put(f"{API}/sim/flats/{fid}", json={"code": "403", "rooms": rooms, "scope": "only"})
        assert r.json().get("ok")
        assert len(owner.get(f"{API}/sim/flats/{fid}").json()["rooms"]) == 5
        assert len(owner.get(f"{API}/sim/flats/{S['f303']}").json()["rooms"]) == 4

    def test_10_shared_edit_all(self, owner):
        rooms = [dict(x) for x in ROOMS]
        rooms[1]["L"] = 11
        r = owner.put(f"{API}/sim/flats/{S['f303']}", json={"code": "303", "rooms": rooms, "scope": "all"})
        assert r.json().get("ok"), r.text
        assert r.json()["changed"] == 13
        k = owner.get(f"{API}/sim/flats/{S['t2_101']}").json()["rooms"]
        assert [x["L"] for x in k if x["tab"] == "kitchen"] == [11]
        assert len(owner.get(f"{API}/sim/flats/{S['t1_flats']['403']}").json()["rooms"]) == 5

    def test_11_tower_upload_inherited_and_hide(self, owner):
        t1 = S["towers"]["T1"]
        r = owner.post(f"{API}/plans", data={"kind": "2d", "tower_id": t1}, files={"file": ("tscheck-plan.png", png(), "image/png")})
        assert r.status_code == 200, r.text
        tw = owner.get(f"{API}/sim/towers/{t1}").json()
        plan = [u for u in tw["uploads"] if u["media"] == "plan"]
        assert len(plan) == 1
        key = plan[0]["key"]
        S["tower_plan"] = plan[0]["plan_id"]
        f = owner.get(f"{API}/sim/flats/{S['f303']}").json()
        inh = [x for x in f["inherited"] if x["key"] == key]
        assert inh and inh[0]["from"] == "Tower T1" and inh[0]["hidden"] is False
        r = owner.post(f"{API}/sim/flats/{S['f303']}/hide", json={"key": key, "hidden": True})
        assert r.status_code == 200
        assert [x for x in owner.get(f"{API}/sim/flats/{S['f303']}").json()["inherited"] if x["key"] == key][0]["hidden"] is True
        assert [x for x in owner.get(f"{API}/sim/flats/{S['t1_flats']['403']}").json()["inherited"] if x["key"] == key][0]["hidden"] is False
        S["hide_key"] = key

    def test_12_society_upload_inherited(self, owner):
        r = owner.post(f"{API}/plans", data={"kind": "3d", "site_id": S["sid"]}, files={"file": ("tscheck-3d.png", png(), "image/png")})
        assert r.status_code == 200, r.text
        f = owner.get(f"{API}/sim/flats/{S['t2_101']}").json()
        assert any(x["from"] == f"tscheck-T1 {RUN}" and x["type"] == "3D view" for x in f["inherited"])

    def test_13_own_upload_on_flat(self, owner):
        r = owner.post(f"{API}/plans", data={"kind": "2d", "unit_id": S["t1_flats"]["403"]}, files={"file": ("tscheck-own.png", png(), "image/png")})
        assert r.status_code == 200, r.text
        f = owner.get(f"{API}/sim/flats/{S['t1_flats']['403']}").json()
        assert len(f["own"]) == 1

    def test_14_hide_unknown_key(self, owner):
        r = owner.post(f"{API}/sim/flats/{S['f303']}/hide", json={"key": "bad key", "hidden": True})
        assert r.status_code == 400

    def test_15_roles(self):
        c = login("consultant@vvinterio.test")
        assert c.get(f"{API}/sim/societies").status_code == 403
        d = login("designer@vvinterio.test")
        assert d.get(f"{API}/sim/societies").status_code == 200

    def test_16_delete_refusals_and_undo(self, owner):
        r = owner.post(f"{API}/trash/delete/tower/{S['towers']['T1']}")
        assert r.status_code == 409 and "flats" in r.json().get("detail", r.text) or "flats" in r.text
        fid = S["extra"][0]
        r = owner.post(f"{API}/trash/delete/flat/{fid}")
        assert r.status_code == 200, r.text
        assert owner.get(f"{API}/sim/flats/{fid}").status_code == 404
        r2 = owner.post(f"{API}/trash/restore/{r.json()['trash_id']}")
        assert r2.status_code == 200, r2.text
        assert owner.get(f"{API}/sim/flats/{fid}").json()["floor"] == 17

    def test_17_hidden_plan_not_in_meeting_media(self):
        import json
        import subprocess
        a, b = S["f303"], S["t1_flats"]["403"]
        c = S["t1_flats"]["503"]
        out = subprocess.run(["python", "/app/backend/tests/sim1_media_probe.py", a, b, c], capture_output=True, text=True, cwd="/app/backend")
        d = json.loads(out.stdout.strip().splitlines()[-1])
        p303 = d[a]["plans"] or {}
        p503 = d[c]["plans"] or {}
        assert (p303.get("plan2d") or {}).get("id") != S["tower_plan"], "hidden tower plan still in 303 meeting"
        assert (p503.get("plan2d") or {}).get("id") == S["tower_plan"] and p503["plan2d"]["from"] == "tower"
        assert p503.get("views3d"), "society 3D view not inherited"

    def test_99_cleanup(self, owner):
        ids = list(S.get("t1_flats", {}).values()) + S.get("extra", []) + ([S["t2_101"]] if "t2_101" in S else [])
        for fid in dict.fromkeys(ids):
            owner.post(f"{API}/trash/delete/flat/{fid}")
        for pid in [S.get("tower_plan")]:
            if pid:
                owner.delete(f"{API}/plans/{pid}")
        soc = owner.get(f"{API}/sim/societies/{S['sid']}").json()
        for u in soc["uploads"]:
            if u["media"] == "plan":
                owner.delete(f"{API}/plans/{u['plan_id']}")
        for t in soc["towers"]:
            r = owner.post(f"{API}/trash/delete/tower/{t['id']}")
            assert r.status_code == 200, r.text
        r = owner.post(f"{API}/trash/delete/project/{S['sid']}")
        assert r.status_code == 200, r.text
