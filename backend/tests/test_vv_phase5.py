import os
import time
import pytest
from dotenv import load_dotenv
from pymongo import MongoClient
from smoke_api import call, login

load_dotenv("/app/backend/.env")
db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
MOB = "9700000" + str(int(time.time()) % 1000).zfill(3)


@pytest.fixture(scope="module")
def tok():
    return {r: login(f"{r}@vvinterio.test") for r in ("owner", "consultant", "designer", "publisher")}


@pytest.fixture(scope="module")
def fam(tok):
    u = db.units.find_one({"label": "C-1102", "site_id": "dcd379aacebe"})
    s, f = call("POST", "/families", {"name": "TEST Joshi", "mobile": MOB, "city": "Pune", "unit_id": u["id"], "consent": True,
                                      "members": [{"name": "Ravi", "relation": "Self", "decision_maker": True}]}, tok["consultant"])
    assert s == 200, f
    yield f
    db.projects.delete_one({"id": f["id"]})
    db.present_sessions.delete_many({"family_id": f["id"]})


def test_validation_and_duplicate(tok, fam):
    s, e = call("POST", "/families", {"name": "X", "mobile": "12345"}, tok["consultant"])
    assert s == 400 and e["error"]["message"] == "Enter a valid 10-digit mobile number"
    s, e = call("POST", "/families", {"name": "X", "mobile": MOB}, tok["consultant"])
    assert s == 409 and "Open existing family" in e["error"]["message"] and f"existing:{fam['id']}" in e["error"]["fields"]
    assert fam["ref"].startswith("FS-2026-") and len(fam["ref"]) == 13


def test_list_masked_and_profile(tok, fam):
    s, d = call("GET", "/families?q=joshi", token=tok["consultant"])
    row = next(x for x in d["families"] if x["id"] == fam["id"])
    assert MOB not in row["phone"] and row["phone"].endswith(MOB[-4:]) and row["status"] == "New"
    s, p = call("PATCH", f"/families/{fam['id']}", {"budget_band": "₹15–20 lakh", "move_in": "2027-03", "brief": "Warm, calm"}, tok["consultant"])
    assert s == 200 and p["family"]["budget_band"] == "₹15–20 lakh"
    room = p["flats"][0]["rooms"][0]
    s, p = call("PATCH", f"/families/{fam['id']}/rooms", {"unit_id": p["flats"][0]["unit_id"], "room_id": room["room_id"], "scope": "deferred", "retained": "Own sofa", "member": "Ravi"}, tok["consultant"])
    r = p["flats"][0]["rooms"][0]
    assert (r["scope"], r["retained"], r["member"]) == ("deferred", "Own sofa", "Ravi")
    assert all("ist" in t and t["actor"] for t in p["timeline"])


def test_present_tv_privacy_and_end(tok, fam):
    s, p = call("POST", f"/families/{fam['id']}/present", token=tok["consultant"])
    assert s == 200 and p["chapter"] == "welcome"
    code = call("POST", f"/present/{p['id']}/tv", token=tok["consultant"])[1]["code"]
    assert len(code) == 6
    t = call("POST", "/public/tv/claim", {"code": code})[1]["token"]
    s, e = call("POST", "/public/tv/claim", {"code": code})
    assert s == 404 and e["error"]["message"] == "This code has expired — ask your designer for a new one"
    call("PATCH", f"/present/{p['id']}", {"chapter": "flat"}, tok["consultant"])
    st = call("GET", f"/public/tv/state?token={t}")[1]
    blob = str(st)
    assert st["chapter"] == "flat" and "₹15" not in blob and MOB not in blob and "Warm" not in blob and "budget" not in blob
    assert call("POST", f"/families/{fam['id']}/present", token=tok["consultant"])[1]["chapter"] == "flat"
    e = call("POST", f"/present/{p['id']}/end", token=tok["consultant"])[1]
    assert e["minutes"] >= 1 and "flat" in e["visited"]
    assert call("GET", f"/public/tv/state?token={t}")[0] == 410


def test_films(tok):
    s, f = call("POST", "/films", {"url": "https://www.youtube.com/shorts/dQw4w9WgXcQ"}, tok["designer"])
    assert s == 200 and f["video_id"] == "dQw4w9WgXcQ" and f["thumbnail"]
    assert call("POST", "/films", {"url": "https://youtu.be/xxxxxxxxxxx"}, tok["owner"])[1]["error"]["message"].startswith("This video can't be played here")
    assert call("POST", "/films", {"url": "https://youtu.be/dQw4w9WgXcQ"}, tok["publisher"])[0] == 403
    assert call("PATCH", f"/films/{f['id']}", {"archived": True}, tok["consultant"])[0] == 403
    call("POST", f"/films/{f['id']}/play", token=tok["consultant"])
    assert next(x for x in call("GET", "/films", token=tok["consultant"])[1]["films"] if x["id"] == f["id"])["plays"] >= 1  # QA1 (c): another run's film can be listed first
    st = call("GET", "/films/youtube/status", token=tok["owner"])[1]
    assert st["configured"] or st["message"] == "Connect YouTube — needs the owner's Google login setup"
    db.films.delete_one({"id": f["id"]})


def test_openapi_has_cycle5():
    paths = call("GET", "/openapi.json")[1]["paths"]
    assert all(p in paths for p in ("/api/families", "/api/public/tv/state", "/api/films", "/api/films/upload"))


def test_profile_private_to_family_roles(tok, fam):
    assert call("GET", f"/families/{fam['id']}", token=tok["publisher"])[0] == 403
    s, p = call("PATCH", f"/families/{fam['id']}", {"archived": True}, tok["consultant"])
    assert p["timeline"][-1]["text"] == "Archived"
    call("PATCH", f"/families/{fam['id']}", {"archived": False}, tok["consultant"])


def test_name_not_doubled_and_tv_shows_retained(tok):
    u = db.units.find_one({"label": "C-1102", "site_id": "dcd379aacebe"})
    s, f = call("POST", "/families", {"name": "TEST Mehta family", "mobile": "96" + MOB[2:], "unit_id": u["id"]}, tok["consultant"])
    assert s == 200 and f["name"] == "TEST Mehta family" and f["family"]["name"] == "TEST Mehta family"
    room = next(r for r in f["flats"][0]["rooms"] if r["scope"] == "in")
    call("PATCH", f"/families/{f['id']}/rooms", {"unit_id": u["id"], "room_id": room["room_id"], "retained": "Sofa"}, tok["consultant"])
    p = call("POST", f"/families/{f['id']}/present", token=tok["consultant"])[1]
    t = call("POST", "/public/tv/claim", {"code": call("POST", f"/present/{p['id']}/tv", token=tok["consultant"])[1]["code"]})[1]["token"]
    st = call("GET", f"/public/tv/state?token={t}")[1]
    assert st["family"] == "TEST Mehta family" and st["flat"]["flat_type"]["name"] == "3 BHK Type C"
    assert next(r for r in st["rooms"] if r["name"] == room["name"])["retained"] == "Sofa"
    db.projects.delete_one({"id": f["id"]}); db.present_sessions.delete_many({"family_id": f["id"]})
