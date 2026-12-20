# VVC2 — Present from inside Veena Vatika: API regression against the public URL (fixture 'uitest VVC1' ffc6b02ece33)
import csv
import io
import os
import random
from datetime import datetime, timedelta, timezone

import pytest
import requests
from dotenv import load_dotenv
from pymongo import MongoClient

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/") + "/api"
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
PW = os.environ["SEED_STAFF_PASSWORD"]
db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
PID = db.sites.find_one({"name": "uitest VVC1", "vv1": True}, {"id": 1})["id"]
fam = lambda n: db.projects.find_one({"name": n, "kind": "family", "project_scope": PID}, {"id": 1, "flats": 1})
TWO, MARINE, KAPOOR = fam("uitest VVC1 Two-flat family"), fam("uitest VVC1 Marine family"), fam("uitest VVC1 Kapoor family")
OLIVE121, PEARL205 = [x["unit_id"] for x in TWO["flats"]]
MARINE101 = MARINE["flats"][0]["unit_id"]
OWNER, FD, SM, EST, CONS = "owner@vvinterio.test", "frontdesk@vvinterio.test", "sales.manager@vvinterio.test", "estimator@vvinterio.test", "consultant@vvinterio.test"
IST = timezone(timedelta(hours=5, minutes=30))
_tok = {}
created = {"fam": [], "visits": [], "shares": []}


def cli(email):
    if email not in _tok:
        r = requests.post(f"{BASE_URL}/auth/login", json={"email": email, "password": PW}, timeout=30)
        if r.status_code != 200:
            pytest.skip(f"login failed {email}")
        _tok[email] = r.json()["token"]
    s = requests.Session()
    s.headers["Authorization"] = f"Bearer {_tok[email]}"
    return s


@pytest.fixture(scope="module", autouse=True)
def cleanup():
    yield
    o = cli(OWNER)
    for v in created["visits"]:
        o.post(f"{BASE_URL}/visits/{v}/cancel", json={"reason": "TEST cleanup"})
    for fid, sh in created["shares"]:
        o.post(f"{BASE_URL}/families/{fid}/shares/{sh}/revoke")
    for fid in created["fam"]:
        db.visits.delete_many({"family_id": fid})
        db.projects.delete_one({"id": fid, "name": {"$regex": "^TEST_"}})


def rooms_of(sid):
    """the flat the meeting resolves to (session unit) → room names from the family's meeting payload."""
    o = cli(OWNER)
    s = o.get(f"{BASE_URL}/present/{sid}").json()
    h = o.get(f"{BASE_URL}/present2/{sid}/home").json()
    w = o.get(f"{BASE_URL}/present2/{sid}/welcome").json()
    ins = o.get(f"{BASE_URL}/card1/{sid}/inspo").json()
    print("HOME", h.get("code"), h.get("tower"), h.get("model"), [x["name"] for x in h["spaces"]], "WALK", (w.get("walkthrough") or {}).get("url") or w.get("walkthrough"), "INSPO", str(ins)[:300])
    return s["unit_id"], [x["name"] for x in h["spaces"]]


# --- Present for one flat + meeting bar
class TestPresent:
    def test_two_flat_requires_choice(self):
        r = cli(OWNER).post(f"{BASE_URL}/vv/customers/{TWO['id']}/present", json={})
        assert r.status_code == 400 and r.json()["error"]["code"] == "choose_flat"

    def test_unknown_flat_404(self):
        r = cli(OWNER).post(f"{BASE_URL}/vv/customers/{TWO['id']}/present", json={"unit_id": MARINE101})
        assert r.status_code == 404

    def test_olive_then_pearl_content(self):
        o = cli(OWNER)
        r = o.post(f"{BASE_URL}/vv/customers/{TWO['id']}/present", json={"unit_id": OLIVE121})
        assert r.status_code == 200, r.text
        d = r.json()
        assert d["flat"] == "Olive 121" and d["family"] == "uitest VVC1 Two-flat family" and d["profile"] == f"/vv/customers/{TWO['id']}"
        m = o.get(f"{BASE_URL}/vv/meet/{d['id']}").json()
        assert m["flat"] == "Olive 121" and m["family_id"] == TWO["id"] and m["site"] == "uitest VVC1" and m["ended"] is False
        unit, rooms = rooms_of(d["id"])
        print("Olive rooms", rooms)
        assert unit == OLIVE121 and "Study" in rooms and "Puja room" not in rooms
        r2 = o.post(f"{BASE_URL}/vv/customers/{TWO['id']}/present", json={"unit_id": PEARL205}).json()
        assert r2["flat"] == "Pearl 205"  # VVC2 follow-up: a meeting already under way for Olive ends; Pearl gets its own meeting
        unit, rooms = rooms_of(r2["id"])  # REL2: read Pearl's own meeting (an untouched Olive meeting is moved, a used one ends) — either way r2 is Pearl's
        print("Pearl rooms", rooms)
        assert unit == PEARL205 and "Balcony" in rooms and "Puja room" not in rooms and "Study" not in rooms

    def test_marine_content_and_pack(self):
        o = cli(OWNER)
        d = o.post(f"{BASE_URL}/vv/customers/{MARINE['id']}/present", json={}).json()
        assert d["flat"] == "Marine 101"
        unit, rooms = rooms_of(d["id"])
        print("Marine rooms", rooms)
        assert unit == MARINE101 and "Puja room" in rooms

    def test_meet_refuses_non_vv(self):
        s = db.present_sessions.find_one({"family_id": {"$nin": [f["id"] for f in db.projects.find({"project_scope": {"$exists": True}}, {"id": 1})]}}, {"id": 1})
        r = cli(OWNER).get(f"{BASE_URL}/vv/meet/{s['id']}")
        assert r.status_code == 404

    def test_pair_tv_code(self):
        o = cli(FD)
        d = o.post(f"{BASE_URL}/vv/customers/{TWO['id']}/present", json={"unit_id": OLIVE121}).json()
        tv = o.post(f"{BASE_URL}/present/{d['id']}/tv")
        assert tv.status_code == 200 and len(str(tv.json()["code"])) == 6

    def test_estimator_cannot_present(self):
        r = cli(EST).post(f"{BASE_URL}/vv/customers/{TWO['id']}/present", json={"unit_id": OLIVE121})
        assert r.status_code in (401, 403, 404)


# --- profile sections
class TestProfile:
    def test_meetings(self):
        d = cli(OWNER).get(f"{BASE_URL}/vv/customers/{TWO['id']}/meetings").json()["meetings"]
        assert d and {"at", "by", "flat", "minutes", "open", "furthest"} <= set(d[0])
        assert d[0]["flat"] in ("Olive 121", "Pearl 205")

    def test_hearts(self):
        d = cli(OWNER).get(f"{BASE_URL}/vv/customers/{TWO['id']}/hearts").json()["flats"]
        assert {x["flat"] for x in d} == {"Olive 121", "Pearl 205"}

    def test_versions_kapoor(self):
        d = cli(CONS).get(f"{BASE_URL}/vv/customers/{KAPOOR['id']}/versions").json()["versions"]
        assert any(v["n"] == 1 and v["flat"] == "Olive 102" for v in d)

    def test_tower_stats(self):
        d = cli(OWNER).get(f"{BASE_URL}/vv/projects/{PID}/tower-stats").json()["towers"]
        assert d and all(set(v) == {"customers", "presented", "confirmed"} for v in d.values())
        for v in d.values():
            assert v["customers"] >= v["presented"] and v["customers"] >= v["confirmed"]


# --- CSV export roles
class TestExport:
    def test_owner_and_sm_csv(self):
        for who in (OWNER, SM):
            r = cli(who).get(f"{BASE_URL}/vv/customers.csv", params={"project": PID})
            assert r.status_code == 200 and "text/csv" in r.headers["content-type"]
            rows = list(csv.reader(io.StringIO(r.content.decode("utf-8-sig"))))
            assert rows[0][:7] == ["Family", "Ref", "Stage", "Flats", "Members", "Primary phone", "Next step"]
            assert "price" not in r.text.lower() and "₹" not in r.text
            assert any(x[0] == "uitest VVC1 Two-flat family" and "Olive 121" in x[3] and "Pearl 205" in x[3] for x in rows)

    def test_others_refused(self):
        for who in (FD, CONS):
            assert cli(who).get(f"{BASE_URL}/vv/customers.csv", params={"project": PID}).status_code == 403


# --- TEST_ customer: next step + due, share links, visit booking moves Lead → Visit booked
class TestTestCustomer:
    @pytest.fixture(scope="class")
    def cust(self):
        o = cli(OWNER)
        r = o.post(f"{BASE_URL}/vv/projects/{PID}/customers", json={"name": f"TEST_VVC2 {random.randint(1000, 9999)}", "mobile": f"9{random.randint(100000000, 999999999)}"})
        assert r.status_code in (200, 201), r.text
        fid = r.json()["id"]
        created["fam"].append(fid)
        return fid

    def test_next_due_today_overdue_clear(self, cust):
        o = cli(OWNER)
        today = datetime.now(IST).date()
        r = o.post(f"{BASE_URL}/vv/customers/{cust}/next", json={"date": today.isoformat(), "note": "TEST call"})
        assert r.status_code == 200 and r.json()["next"]["due"] == "Due today"
        row = next(c for c in o.get(f"{BASE_URL}/vv/customers", params={"project": PID}).json()["customers"] if c["id"] == cust)
        assert row["due"] == "Due today"
        assert o.get(f"{BASE_URL}/vv/customers/{cust}").json()["next"]["note"] == "TEST call"
        r = o.post(f"{BASE_URL}/vv/customers/{cust}/next", json={"date": (today - timedelta(days=2)).isoformat(), "note": ""})
        assert r.json()["next"]["due"] == "Overdue"
        assert o.post(f"{BASE_URL}/vv/customers/{cust}/next", json={"date": "31-12-2026"}).status_code == 400
        assert o.post(f"{BASE_URL}/vv/customers/{cust}/next", json={"date": None}).json()["next"] is None

    def test_next_roles(self, cust):
        # VVC1: front desk may edit customers → allowed; consultant too; estimator refused
        assert cli(FD).post(f"{BASE_URL}/vv/customers/{cust}/next", json={"date": "2027-01-01"}).status_code == 200
        assert cli(EST).post(f"{BASE_URL}/vv/customers/{cust}/next", json={"date": "2027-01-01"}).status_code == 403
        cli(OWNER).post(f"{BASE_URL}/vv/customers/{cust}/next", json={"date": None})

    def test_visit_moves_lead(self, cust):
        o = cli(OWNER)
        days = o.get(f"{BASE_URL}/visits/slots", params={"type": "showroom", "days": 7}).json()["days"]
        sl = next(s for d in days for s in d["slots"])
        r = o.post(f"{BASE_URL}/visits", json={"type": "showroom", "start": sl["start"], "family_id": cust, "consultant_id": sl["consultant_id"], "room_id": sl.get("room_id")})
        assert r.status_code in (200, 201), r.text
        vid = r.json().get("id") or r.json().get("visit", {}).get("id")
        created["visits"].append(vid)
        assert o.get(f"{BASE_URL}/vv/customers/{cust}").json()["stage"] == "Visit booked"
        vs = o.get(f"{BASE_URL}/vv/customers/{cust}/visits").json()["visits"]
        assert any(v["id"] == vid and v["status"] == "Booked" for v in vs)
        assert o.post(f"{BASE_URL}/visits/{vid}/cancel", json={"reason": "TEST"}).status_code == 200
        assert any(v["id"] == vid and v["status"] != "Booked" for v in o.get(f"{BASE_URL}/vv/customers/{cust}/visits").json()["visits"])


# --- malformed links refused
class TestLinks:
    MID = "5886ce03614c"

    @pytest.mark.parametrize("url", ["olive walkthrough", "htps://x", "https://nodot", "https://a.com/x y"])
    def test_walkthrough_malformed(self, url):
        r = cli(OWNER).put(f"{BASE_URL}/vv/models/{self.MID}/walkthrough", json={"url": url})
        assert r.status_code == 400 and "check it starts with https://" in r.json()["error"]["message"]

    def test_gallery_malformed(self):
        r = cli(OWNER).put(f"{BASE_URL}/vv/models/{self.MID}/gallery", json={"url": "htps://x"})
        assert r.status_code == 400


def test_health_and_openapi():
    assert requests.get(f"{BASE_URL}/health").status_code == 200
    paths = requests.get(f"{BASE_URL}/openapi.json").json()["paths"]
    assert "/api/vv/customers/{fid}/present" in paths and "/api/vv/meet/{sid}" in paths
