# Cycle 5 iteration-11 retest: family display name (no 'family family'), list row name, welcome flat line data, retained furniture + Later on TV state, TV privacy. Run serially: -n 0
import os
import random
import pytest
from dotenv import load_dotenv
from pymongo import MongoClient
from smoke_api import call, login

load_dotenv("/app/backend/.env")
db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
GM_C1102 = "5c8e99951de3"
CREATED = []


def mob():
    return "98" + str(random.randint(10000000, 99999999))


@pytest.fixture(scope="module")
def tok():
    return {r: login(f"{r}@vvinterio.test") for r in ("owner", "consultant")}


@pytest.fixture(scope="module", autouse=True)
def cleanup():
    yield
    for fid in CREATED:
        sids = [s["id"] for s in db.present_sessions.find({"family_id": fid}, {"id": 1})]
        db.projects.delete_one({"id": fid, "kind": "family"})
        db.present_sessions.delete_many({"family_id": fid})
        db.tv_links.delete_many({"session_id": {"$in": sids}})


def mk(tok, name, unit=None):
    body = {"name": name, "mobile": mob(), "city": "Pune", "consent": True, "budget_band": "TEST_BAND_9L", "brief": "TEST_SECRET_BRIEF",
            "members": [{"name": "TEST_MemberX", "relation": "Self", "decision_maker": True}]}
    if unit:
        body["unit_id"] = unit
    s, f = call("POST", "/families", body, tok["consultant"])
    assert s == 200, f
    CREATED.append(f["id"])
    return f


# Bug 1: no doubled 'family family'
@pytest.mark.parametrize("typed,shown", [("TEST Mehta family", "TEST Mehta family"), ("TEST Rao", "TEST Rao family"), ("TEST Iyer FAMILY", "TEST Iyer FAMILY"), ("  TEST   Das  ", "TEST Das family")])
def test_display_name(tok, typed, shown):
    f = mk(tok, typed)
    assert f["name"] == shown
    g = call("GET", f"/families/{f['id']}", token=tok["owner"])[1]
    assert g["name"] == shown


def test_list_row_name(tok):
    f = mk(tok, "TEST Rao")
    rows = call("GET", "/families?q=" + f["ref"], token=tok["consultant"])[1]["families"]
    row = next(r for r in rows if r["id"] == f["id"])
    assert row["name"] == "TEST Rao family", row["name"]


# Bug 2/3 + privacy on TV state
def test_tv_state_flat_retained_later(tok):
    f = mk(tok, "TEST Mehta family", GM_C1102)
    fl = f["flats"][0]
    assert fl["label"] == "C-1102" and fl["project"]["name"] == "Green Meadows" and fl["flat_type"]["name"] == "3 BHK Type C"
    rooms = [r for r in fl["rooms"] if r["scope"] != "out"]
    living = next(r for r in rooms if "living" in r["name"].lower())
    other = next(r for r in rooms if r["room_id"] != living["room_id"])
    assert call("PATCH", f"/families/{f['id']}/rooms", {"unit_id": GM_C1102, "room_id": living["room_id"], "retained": "Sofa"}, tok["consultant"])[0] == 200
    assert call("PATCH", f"/families/{f['id']}/rooms", {"unit_id": GM_C1102, "room_id": other["room_id"], "scope": "deferred"}, tok["consultant"])[0] == 200
    sid = call("POST", f"/families/{f['id']}/present", token=tok["consultant"])[1]["id"]
    code = call("POST", f"/present/{sid}/tv", token=tok["consultant"])[1]["code"]
    t = call("POST", "/public/tv/claim", {"code": code})[1]["token"]
    s, st = call("GET", f"/public/tv/state?token={t}")
    assert s == 200, st
    assert st["family"] == "TEST Mehta family"
    assert st["flat"]["label"] == "C-1102" and st["flat"]["project"] == "Green Meadows" and st["flat"]["flat_type"]["name"] == "3 BHK Type C"
    byname = {r["name"]: r for r in st["rooms"]}
    assert byname[living["name"]]["retained"] == "Sofa"
    assert byname[other["name"]]["scope"] == "deferred"
    raw = str(st)
    for secret in ("TEST_BAND_9L", "TEST_SECRET_BRIEF", "TEST_MemberX", f["family"]["mobile"], "budget", "mobile", "member"):
        assert secret not in raw, secret
    call("POST", f"/present/{sid}/end", token=tok["consultant"])
