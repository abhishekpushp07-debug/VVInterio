# SIM1 retest of Owner round iteration_27: SIM inheritance ADDS (films/tours/plans), shared-edit PUT, Pearl tour embed, FM2b off (423, no claims, no ai_calls)
import json
import os
import subprocess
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
CUTOFF = "2026-12-15T13:27:23.5"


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


def png(c):
    import io
    from PIL import Image
    b = io.BytesIO()
    Image.new("RGB", (40, 30), c).save(b, "PNG")
    return b.getvalue()


def probe(*ids):
    code = ("import asyncio,json,sys;sys.path.insert(0,'/app/backend');from dotenv import load_dotenv;load_dotenv('/app/backend/.env');import meetings,fm1\n"
            "async def m(ids):\n o={}\n for u in ids:\n  o[u]={'plans':await meetings.plans_for('none',u),'films':await meetings.films_for_unit(u),'tours':await fm1.tours_for_unit(u)}\n print(json.dumps(o,default=str))\n"
            "asyncio.run(m(sys.argv[1:]))")
    out = subprocess.run(["python", "-c", code, *ids], capture_output=True, text=True, cwd="/app/backend")
    return json.loads(out.stdout.strip().splitlines()[-1])


ROOMS = [{"tab": "kitchen", "name": "Kitchen", "L": 10, "W": 8}, {"tab": "master", "name": "Master bedroom", "L": 14, "W": 12}]


@pytest.fixture(scope="module")
def owner():
    return login("owner@vvinterio.test")


class TestRetest:
    def test_01_setup(self, owner):
        r = owner.post(f"{API}/sim/societies", json={"name": f"tscheck-r27 {RUN}", "city": "Pune"})
        assert r.status_code == 200, r.text
        S["sid"] = r.json()["id"]
        owner.post(f"{API}/sim/societies/{S['sid']}/towers", json={"names": "T1"})
        S["t1"] = owner.get(f"{API}/sim/societies/{S['sid']}").json()["towers"][0]["id"]
        r = owner.post(f"{API}/sim/towers/{S['t1']}/flats", json={"code": "303", "rooms": ROOMS})
        assert r.status_code == 200, r.text
        S["f303"] = r.json()["id"]
        r = owner.post(f"{API}/sim/flats/{S['f303']}/copy", json={"codes": "403"})
        assert r.json()["created"] == ["403"], r.text
        S["f403"] = {f["code"]: f["id"] for f in owner.get(f"{API}/sim/towers/{S['t1']}").json()["flats"]}["403"]

    # HIGH 1 backend: shared edit asks, only/all
    def test_02_shared_edit(self, owner):
        rooms = [dict(x) for x in ROOMS]
        rooms[0]["L"] = 13
        r = owner.put(f"{API}/sim/flats/{S['f303']}", json={"code": "303", "rooms": rooms})
        assert r.json().get("confirm") and r.json()["count"] == 2, r.text
        assert "Change only 303, or all 2 flats" in r.json()["message"]
        r = owner.put(f"{API}/sim/flats/{S['f303']}", json={"code": "303", "rooms": rooms, "scope": "only"})
        assert r.json().get("ok"), r.text
        assert owner.get(f"{API}/sim/flats/{S['f303']}").json()["rooms"][0]["L"] == 13
        assert owner.get(f"{API}/sim/flats/{S['f403']}").json()["rooms"][0]["L"] == 10

    # MEDIUM 2: films / tours / plans stack flat -> tower -> society for SIM flats
    def test_03_uploads(self, owner):
        vids = {"project": ("project", S["sid"], "https://youtu.be/kJQP7kiw5Fk"), "tower": ("tower", S["t1"], "https://youtu.be/dQw4w9WgXcQ"),
                "flat": ("flat", S["f303"], "https://youtu.be/9bZkp7q19f0")}
        for k, (kind, tid, url) in vids.items():
            r = owner.post(f"{API}/fm1/panel/{kind}/{tid}/paste", json={"url": url, "level": "general"})
            assert r.status_code == 200, r.text
            S.setdefault("links", []).append(("film", kind, tid, r.json()["added"]["id"]))
        for kind, tid in (("project", S["sid"]), ("tower", S["t1"]), ("flat", S["f303"])):
            r = owner.post(f"{API}/fm1/panel/{kind}/{tid}/paste", json={"url": f"https://example.com/?tscheck-r27-{RUN}-{kind}", "level": "general"})
            assert r.status_code == 200, r.text
            S.setdefault("tours", []).append(r.json()["added"]["id"])
        for kind, key, c in (("2d", "unit_id", (1, 2, 3)), ("2d", "tower_id", (4, 5, 6)), ("3d", "site_id", (7, 8, 9)), ("2d", "site_id", (10, 11, 12))):
            tid = {"unit_id": S["f303"], "tower_id": S["t1"], "site_id": S["sid"]}[key]
            r = owner.post(f"{API}/plans", data={"kind": kind, key: tid}, files={"file": (f"tscheck-{kind}-{key}.png", png(c), "image/png")})
            assert r.status_code == 200, r.text

    def test_04_films_stack(self):
        d = probe(S["f303"], S["f403"])
        f = d[S["f303"]]["films"]
        print(json.dumps(f, indent=1)[:1500])
        assert [x["film"]["video_id"] for x in f] == ["9bZkp7q19f0", "dQw4w9WgXcQ", "kJQP7kiw5Fk"]
        assert [x["level"] for x in f] == ["general", "general-2", "general-3"]
        assert f[1]["label"] == "General · Tower T1"
        assert f[0]["label"] == "General · this flat"
        assert f[2]["label"] == f"General · tscheck-r27 {RUN}"
        f4 = d[S["f403"]]["films"]
        assert [x["film"]["video_id"] for x in f4] == ["dQw4w9WgXcQ", "kJQP7kiw5Fk"]

    def test_05_tours_stack(self):
        d = probe(S["f303"])
        t = d[S["f303"]]["tours"]
        print([(x["level"], x["label"], x["via"]) for x in t])
        assert len(t) == 3 and [x["via"] for x in t] == ["flat", "tower", "project"]
        assert len({x["level"] for x in t}) == 3

    def test_06_plans_stack(self):
        p = probe(S["f303"])[S["f303"]]["plans"]
        print(json.dumps(p, indent=1))
        assert p["plan2d"]["from"] == "flat"
        caps = [v["caption"] for v in p["views3d"]]
        assert "2D plan · the tower" in caps and "3D view · the society" in caps and "2D plan · the society" in caps

    def test_07_hide_tower_video_on_303(self, owner):
        inh = owner.get(f"{API}/sim/flats/{S['f303']}").json()["inherited"]
        k = [x["key"] for x in inh if x["type"] == "Video" and x["from"] == "Tower T1"]
        assert k, inh
        assert owner.post(f"{API}/sim/flats/{S['f303']}/hide", json={"key": k[0], "hidden": True}).status_code == 200
        f = probe(S["f303"])[S["f303"]]["films"]
        assert [x["film"]["video_id"] for x in f] == ["9bZkp7q19f0", "kJQP7kiw5Fk"]
        assert [x["level"] for x in f] == ["general", "general-2"]

    # Regression: non-SIM flats keep single most-specific-wins
    def test_08_legacy_single_per_level(self):
        units = [u["id"] for u in DB.units.find({"sim": {"$ne": True}, "archived": {"$ne": True}}, {"_id": 0, "id": 1}).limit(40)]
        d = probe(*units)
        for u, v in d.items():
            lv = [x["level"] for x in v["films"]]
            assert len(lv) == len(set(lv)) and all("-" not in x for x in lv), (u, lv)
            lt = [x["level"] for x in v["tours"]]
            assert len(lt) == len(set(lt)), (u, lt)
            for x in v["films"] + v["tours"]:
                assert "from" not in x

    # HIGH 3: Pearl tour embed ok
    def test_09_pearl_tour(self, owner):
        t = DB.tours.find_one({"src": {"$regex": "chatgpt.site"}, "archived": False}, {"_id": 0}) or DB.tours.find_one({"url": {"$regex": "chatgpt.site"}}, {"_id": 0})
        assert t, "Pearl tour not found"
        print(t.get("title"), t.get("embed"), t.get("health"))
        assert (t.get("embed") or {}).get("ok") is True
        assert t["embed"]["message"] == "Plays inside VV"

    # 4: FM2b fully off
    def test_10_fm2b_off(self, owner):
        st = owner.get(f"{API}/fm2b/settings").json()
        assert st["auto_fill"] is False
        j = DB.fm2b_jobs.find_one({}, {"_id": 0, "oid": 1, "layout_id": 1})
        r = owner.post(f"{API}/fm2b/options/{j['oid']}/regenerate", params={"layout_id": j["layout_id"]})
        assert r.status_code == 423 and "Auto-fill pictures is off" in r.text, r.text
        r = owner.post(f"{API}/fm2b/layouts/{j['layout_id']}/generate-missing")
        assert r.status_code == 423 and "Auto-fill pictures is off" in r.text, r.text
        late = list(DB.ai_calls.find({"kind": {"$regex": "^fm2b"}, "at": {"$gt": CUTOFF}}, {"_id": 0, "kind": 1, "at": 1}))
        assert late == [], late
        claimed = list(DB.fm2b_jobs.find({"$or": [{"started_at": {"$gt": CUTOFF}}, {"status": "running"}]}, {"_id": 0, "id": 1, "status": 1, "started_at": 1}))
        assert claimed == [], claimed

    def test_99_cleanup(self, owner):
        # QA1 (isolation): archive the library films this run pasted, so e1 p5_films can add the same YouTube links again
        DB.films.update_many({"video_id": {"$in": ["kJQP7kiw5Fk", "dQw4w9WgXcQ", "9bZkp7q19f0"]}, "created_at": {"$gte": CUTOFF}, "archived": {"$ne": True}}, {"$set": {"archived": True}})
        for tid in S.get("tours", []):  # archive the tscheck walkthroughs this run created
            owner.patch(f"{API}/fm1/tours/{tid}", json={"archived": True})
        for fid in (S.get("f403"), S.get("f303")):
            if fid:
                owner.post(f"{API}/trash/delete/flat/{fid}")
        soc = owner.get(f"{API}/sim/societies/{S['sid']}").json()
        for u in soc["uploads"]:
            if u["media"] == "plan":
                owner.delete(f"{API}/plans/{u['plan_id']}")
        for t in soc["towers"]:
            r = owner.post(f"{API}/trash/delete/tower/{t['id']}")
            assert r.status_code == 200, r.text
        r = owner.post(f"{API}/trash/delete/project/{S['sid']}")
        assert r.status_code == 200, r.text
