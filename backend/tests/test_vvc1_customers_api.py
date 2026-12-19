# VVC1 Veena Vatika customers — API regression against the public URL (fixture 'uitest VVC1', project 9180276555b1)
import os
import sys
import random
import time

import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/") + "/api"
PW = "VVstudio#2026"
from dotenv import load_dotenv  # noqa: E402
from pymongo import MongoClient  # noqa: E402

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]  # ids of the current 'uitest VVC1' fixture (it is rebuilt between phases)

PID = db.sites.find_one({"name": "uitest VVC1", "vv1": True}, {"id": 1})["id"]
MEHTA = db.projects.find_one({"name": "uitest VVC1 Mehta family", "kind": "family"}, {"id": 1})["id"]
KAPOOR = db.projects.find_one({"name": "uitest VVC1 Kapoor family", "kind": "family"}, {"id": 1})["id"]
_tok = {}


def cli(email):
    if email not in _tok:
        r = requests.post(f"{BASE_URL}/auth/login", json={"email": email, "password": PW}, timeout=30)
        if r.status_code != 200:
            pytest.skip(f"login failed {email}")
        _tok[email] = r.json()["token"]
    s = requests.Session()
    s.headers["Authorization"] = f"Bearer {_tok[email]}"
    return s


OWNER, FD, SM, EST = "owner@vvinterio.test", "frontdesk@vvinterio.test", "sales.manager@vvinterio.test", "estimator@vvinterio.test"
created = []


@pytest.fixture(scope="module", autouse=True)
def cleanup():
    yield
    from pymongo import MongoClient  # only ids this module created
    from dotenv import dotenv_values
    env = dotenv_values("/app/backend/.env")
    d = MongoClient(env["MONGO_URL"])[env["DB_NAME"]]
    if created:
        d.projects.delete_many({"id": {"$in": created}})


def fresh_phone():
    return f"619{random.randint(1000000, 9999999)}"


# health / docs
def test_health_and_openapi():
    assert requests.get(f"{BASE_URL}/health", timeout=20).status_code == 200
    r = requests.get(f"{BASE_URL}/openapi.json", timeout=30)
    assert r.status_code == 200 and "/api/vv/customers" in r.json()["paths"]


# list + search / filter counts
def test_list_and_search():
    s = cli(OWNER)
    r = s.get(f"{BASE_URL}/vv/customers", params={"project": PID}).json()
    assert r["total"] >= 602 and r["shown"] == len(r["customers"])
    assert all("price" not in str(c).lower() for c in r["customers"][:50])
    p = s.get(f"{BASE_URL}/vv/customers", params={"project": PID, "q": "6100000001"}).json()
    assert [c["id"] for c in p["customers"]] == [MEHTA]
    m = s.get(f"{BASE_URL}/vv/customers", params={"project": PID, "q": "mehta"}).json()
    assert MEHTA in [c["id"] for c in m["customers"]]
    f = s.get(f"{BASE_URL}/vv/customers", params={"project": PID, "q": "Olive 101"}).json()
    assert MEHTA in [c["id"] for c in f["customers"]]
    olive = next(t["id"] for t in r["towers"] if t["name"] == "Olive")
    t = s.get(f"{BASE_URL}/vv/customers", params={"project": PID, "tower": olive, "stage": "Lead"}).json()
    assert t["shown"] == t["counts"]["Lead"] == len(t["customers"])
    assert all(c["stage"] == "Lead" and any(x["tower_id"] == olive for x in c["flats"]) for c in t["customers"])


# role gating
def test_estimator_view_only():
    s = cli(EST)
    r = s.get(f"{BASE_URL}/vv/customers", params={"project": PID})
    assert r.status_code == 200 and r.json()["can_edit"] is False
    p = s.get(f"{BASE_URL}/vv/customers/{MEHTA}")
    assert p.status_code == 200, p.text
    assert s.post(f"{BASE_URL}/vv/customers/{MEHTA}/log", json={"kind": "note", "text": "x"}).status_code == 403
    assert s.post(f"{BASE_URL}/vv/projects/{PID}/customers", json={"name": "TEST_x", "mobile": fresh_phone()}).status_code == 403


def test_dup_phone():
    r = cli(FD).post(f"{BASE_URL}/vv/projects/{PID}/customers", json={"name": "TEST_dup", "mobile": "6100000001"})
    assert r.status_code == 409
    assert "This phone belongs to uitest VVC1 Mehta family (uitest VVC1)" in r.text


def test_delete_kapoor_refused_and_frontdesk_cannot_delete():
    assert cli(FD).post(f"{BASE_URL}/vv/customers/{KAPOOR}/delete").status_code == 403
    r = cli(OWNER).post(f"{BASE_URL}/vv/customers/{KAPOOR}/delete")
    assert r.status_code == 409 and "Has a confirmed book" in r.text


# add → connect → move (SM) → undo → delete/restore on a TEST_ customer
def test_create_move_undo_delete_restore():
    fd, sm, ow = cli(FD), cli(SM), cli(OWNER)
    a = fd.post(f"{BASE_URL}/vv/projects/{PID}/customers", json={"name": "TEST_vvc1 A", "mobile": fresh_phone(),
                                                                  "members": [{"name": "A1", "primary": True}, {"name": "A2"}]})
    assert a.status_code == 200, a.text
    a = a.json(); created.append(a["id"])
    assert a["stage"] == "Lead" and len(a["members"]) == 2
    b = fd.post(f"{BASE_URL}/vv/projects/{PID}/customers", json={"name": "TEST_vvc1 B", "mobile": fresh_phone()}).json(); created.append(b["id"])
    pk = ow.get(f"{BASE_URL}/vv/projects/{PID}/flat-picker").json()
    aqua = next(t["id"] for t in pk["towers"] if t["name"] == "Aqua")
    free = next(u for u in ow.get(f"{BASE_URL}/vv/projects/{PID}/flat-picker", params={"tower": aqua}).json()["flats"] if not u["owner"])
    c = fd.post(f"{BASE_URL}/vv/customers/{a['id']}/flats", json={"unit_id": free["unit_id"]})
    assert c.status_code == 200, c.text
    assert cli(EST).get(f"{BASE_URL}/vv/units/{free['unit_id']}/customer").json()["family"]["id"] == a["id"]
    r = fd.post(f"{BASE_URL}/vv/customers/{b['id']}/flats", json={"unit_id": free["unit_id"]})
    assert r.status_code == 409 and "only the Owner or a Sales Manager" in r.text
    r = fd.post(f"{BASE_URL}/vv/customers/{b['id']}/flats", json={"unit_id": free["unit_id"], "move": True})
    assert r.status_code == 403
    r = sm.post(f"{BASE_URL}/vv/customers/{b['id']}/flats", json={"unit_id": free["unit_id"]})
    assert r.status_code == 409 and "Move here?" in r.text
    r = sm.post(f"{BASE_URL}/vv/customers/{b['id']}/flats", json={"unit_id": free["unit_id"], "move": True}).json()
    assert r["undo"]["kind"] == "move" and r["undo"]["from"] == a["id"]
    u = sm.post(f"{BASE_URL}/vv/customers/{b['id']}/flats/{free['unit_id']}/undo-move", json={"back_to": a["id"]})
    assert u.status_code == 200
    assert ow.get(f"{BASE_URL}/vv/units/{free['unit_id']}/customer").json()["family"]["id"] == a["id"]
    # unlink
    ul = fd.post(f"{BASE_URL}/vv/customers/{a['id']}/flats/{free['unit_id']}/unlink").json()
    assert ul["flats"] == [] and ul["undo"]["kind"] == "unlink"
    # stage + log
    st = fd.post(f"{BASE_URL}/vv/customers/{a['id']}/stage", json={"stage": "Visit booked"}).json()
    assert st["stage_log"][-1]["from"] == "Lead" and st["stage_log"][-1]["by"] == "Neha Joshi"
    bad = fd.post(f"{BASE_URL}/vv/customers/{a['id']}/stage", json={"stage": "Nope"})
    assert bad.status_code == 400
    # file
    f = fd.post(f"{BASE_URL}/vv/customers/{a['id']}/files", files={"file": ("t.pdf", b"%PDF-1.4\n%%EOF\n", "application/pdf")})
    assert f.status_code == 200, f.text
    g = fd.get(f"{BASE_URL}/vv/customers/{a['id']}/files/{f.json()['id']}")
    assert g.status_code == 200 and g.content.startswith(b"%PDF")
    bad = fd.post(f"{BASE_URL}/vv/customers/{a['id']}/files", files={"file": ("t.txt", b"hi", "text/plain")})
    assert bad.status_code == 400
    # delete / restore
    d = ow.post(f"{BASE_URL}/vv/customers/{b['id']}/delete")
    assert d.status_code == 200, d.text
    assert ow.get(f"{BASE_URL}/vv/customers/{b['id']}").status_code == 404
    assert ow.post(f"{BASE_URL}/vv/customers/{b['id']}/restore").status_code == 200
    assert ow.get(f"{BASE_URL}/vv/customers/{b['id']}").status_code == 200


def test_families_hides_vv_and_note():
    r = cli(OWNER).get(f"{BASE_URL}/families").json()
    names = [f.get("name") for f in (r.get("families") or r.get("items") or [])]
    assert "uitest VVC1 Mehta family" not in names
    assert r.get("vv_hidden") and "managed in Veena Vatika" in r["vv_hidden"]["text"]


# Q-1909 timing (API side)
def test_timing():
    s = cli(OWNER)
    lt, pt = [], []
    for _ in range(5):
        t = time.time(); s.get(f"{BASE_URL}/vv/customers", params={"project": PID}); lt.append((time.time() - t) * 1000)
        t = time.time(); s.get(f"{BASE_URL}/vv/customers/{MEHTA}"); pt.append((time.time() - t) * 1000)
    print("list ms", [round(x) for x in lt], "profile ms", [round(x) for x in pt])
    assert max(lt) < 1000 and max(pt) < 1000
