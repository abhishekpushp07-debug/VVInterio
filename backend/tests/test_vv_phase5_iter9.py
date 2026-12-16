# Cycle 5 (phases 10-12) extended regression: families, present mode, TV pairing, films. Run serially: -n 0
import os
import random
import pytest
from dotenv import load_dotenv
from pymongo import MongoClient
from smoke_api import call, login

load_dotenv("/app/backend/.env")
db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
MOB = "98" + str(random.randint(10000000, 99999999))
AR_A502 = "3250fb62adaa"   # Aranya Heights A-502
AR_B502 = "7f39a60bb18b"   # Aranya Heights B-502
CREATED = {"families": [], "films": []}


@pytest.fixture(scope="module")
def tok():
    return {r: login(f"{r}@vvinterio.test") for r in ("owner", "consultant", "designer", "publisher", "frontdesk", "estimator")}


@pytest.fixture(scope="module", autouse=True)
def cleanup():
    yield
    for fid in CREATED["families"]:
        db.projects.delete_one({"id": fid, "kind": "family"})
        sids = [s["id"] for s in db.present_sessions.find({"family_id": fid}, {"id": 1})]
        db.present_sessions.delete_many({"family_id": fid})
        db.tv_links.delete_many({"session_id": {"$in": sids}})
    for fid in CREATED["films"]:
        db.films.delete_one({"id": fid})


@pytest.fixture(scope="module")
def fam(tok):
    s, f = call("POST", "/families", {"name": "TEST Verma", "mobile": MOB, "city": "Noida", "unit_id": AR_A502, "consent": True, "source": "Walk-in",
                                      "language": "HI", "members": [{"name": "Sunil", "relation": "Self", "decision_maker": True}]}, tok["frontdesk"])
    assert s == 200, f
    CREATED["families"].append(f["id"])
    return f


# --- families: create / validation / roles
def test_create_fields(fam):
    assert fam["ref"].startswith("FS-2026-") and len(fam["ref"]) == 13
    assert fam["family"]["consent_at"] and fam["family"]["language"] == "HI" and fam["status"] == "New"
    assert fam["flats"][0]["label"] == "A-502" and fam["flats"][0]["project"]["name"] == "Aranya Heights"
    assert len(fam["flats"][0]["rooms"]) > 0
    assert fam["timeline"][0]["actor"] == "Neha Joshi" and "IST" in fam["timeline"][0]["ist"]


@pytest.mark.parametrize("mob", ["12345", "1234567890", "98765432", "abcdefghij"])
def test_invalid_mobile(tok, mob):
    s, e = call("POST", "/families", {"name": "TEST X", "mobile": mob}, tok["consultant"])
    assert s == 400 and e["error"]["message"] == "Enter a valid 10-digit mobile number"


def test_duplicate_with_prefix(tok, fam):
    s, e = call("POST", "/families", {"name": "TEST Dup", "mobile": "+91 " + MOB}, tok["owner"])
    assert s == 409 and f"existing:{fam['id']}" in e["error"]["fields"]


def test_roles_forbidden(tok):
    for r in ("publisher", "estimator"):
        s, _ = call("POST", "/families", {"name": "TEST R", "mobile": "9" + MOB[1:]}, tok[r])
        assert s == 403, r


# --- list search / chips / masked
def test_list_search_status(tok, fam):
    d = call("GET", "/families?q=verma", token=tok["consultant"])[1]
    row = next(x for x in d["families"] if x["id"] == fam["id"])
    assert MOB not in row["phone"] and row["phone"].endswith(MOB[-4:])
    assert any(x["id"] == fam["id"] for x in call("GET", f"/families?q={fam['ref']}", token=tok["consultant"])[1]["families"])
    assert any(x["id"] == fam["id"] for x in call("GET", f"/families?q={MOB[-4:]}", token=tok["consultant"])[1]["families"])
    assert all(x["status"] == "Selected" for x in call("GET", "/families?status=Selected", token=tok["consultant"])[1]["families"])
    assert set(d["counts"]) == {"New", "In meeting", "Selected", "Confirmed"}


# --- profile edits
def test_profile_edits(tok, fam):
    fid = fam["id"]
    s, p = call("PATCH", f"/families/{fid}", {"members": [{"name": "Sunil", "relation": "Self", "decision_maker": True}, {"name": "Rita", "relation": "Spouse", "decision_maker": False}]}, tok["consultant"])
    assert s == 200 and len(p["family"]["members"]) == 2
    s, p = call("PATCH", f"/families/{fid}", {"budget_band": "₹25–30 lakh", "move_in": "2027-05", "brief": "TEST secretnote", "estimate_ref": "EST-2026-000001"}, tok["consultant"])
    assert s == 200 and p["family"]["estimate_ref"] == "EST-2026-000001" and p["family"]["move_in"] == "2027-05"
    s, e = call("PATCH", f"/families/{fid}", {"estimate_ref": "NOPE-1"}, tok["consultant"])
    assert s == 404
    s, e = call("PATCH", f"/families/{fid}", {"status": "Bogus"}, tok["consultant"])
    assert s == 400
    s, e = call("PATCH", f"/families/{fid}", {"language": "FR"}, tok["consultant"])
    assert s == 400
    rid = p["flats"][0]["rooms"][1]["room_id"]
    s, p = call("PATCH", f"/families/{fid}/rooms", {"unit_id": AR_A502, "room_id": rid, "scope": "out", "retained": "TEST wardrobe", "member": "Rita"}, tok["consultant"])
    r = next(x for x in p["flats"][0]["rooms"] if x["room_id"] == rid)
    assert (r["scope"], r["retained"], r["member"]) == ("out", "TEST wardrobe", "Rita")
    assert call("PATCH", f"/families/{fid}/rooms", {"unit_id": AR_A502, "room_id": rid, "scope": "maybe"}, tok["consultant"])[0] == 400
    s, p = call("PATCH", f"/families/{fid}/rooms", {"unit_id": AR_A502, "room_id": rid, "scope": "in"}, tok["consultant"])
    s, p = call("POST", f"/families/{fid}/flats", {"unit_id": AR_B502}, tok["consultant"])
    assert s == 200 and [x["label"] for x in p["flats"]] == ["A-502", "B-502"]
    assert call("POST", f"/families/{fid}/flats", {"unit_id": AR_B502}, tok["consultant"])[0] == 409
    assert call("POST", f"/families/{fid}/flats", {"unit_id": "nope"}, tok["consultant"])[0] == 404
    s, p = call("PATCH", f"/families/{fid}", {"archived": True}, tok["consultant"])
    assert p["archived"] is True
    assert not any(x["id"] == fid for x in call("GET", "/families", token=tok["consultant"])[1]["families"])
    assert any(x["id"] == fid for x in call("GET", "/families?archived=true", token=tok["consultant"])[1]["families"])
    s, p = call("PATCH", f"/families/{fid}", {"archived": False}, tok["consultant"])
    assert p["archived"] is False
    assert all(t["actor"] and t["ist"].endswith("IST") for t in p["timeline"])
    assert call("GET", "/families/doesnotexist", token=tok["consultant"])[0] == 404


# --- present mode + TV
def test_present_tv(tok, fam):
    fid = fam["id"]
    s, p = call("POST", f"/families/{fid}/present", token=tok["consultant"])
    assert s == 200 and p["chapter"] == "welcome"
    sid = p["id"]
    assert call("GET", f"/families/{fid}", token=tok["consultant"])[1]["status"] == "In meeting"
    assert call("PATCH", f"/present/{sid}", {"chapter": "nope"}, tok["consultant"])[0] == 400
    assert call("PATCH", f"/present/{sid}", {"chapter": "flat"}, tok["publisher"])[0] == 403
    assert call("POST", "/public/tv/claim", {"code": "000000"})[0] == 404
    c1 = call("POST", f"/present/{sid}/tv", token=tok["consultant"])[1]
    assert len(c1["code"]) == 6 and c1["minutes"] == 10
    c2 = call("POST", f"/present/{sid}/tv", token=tok["consultant"])[1]["code"]
    if c2 != c1["code"]:
        s, e = call("POST", "/public/tv/claim", {"code": c1["code"]})
        assert s == 404 and e["error"]["message"] == "This code has expired — ask your designer for a new one"
    t = call("POST", "/public/tv/claim", {"code": c2})[1]["token"]
    st = call("GET", f"/public/tv/state?token={t}")[1]
    seq0 = st["seq"]
    call("PATCH", f"/present/{sid}", {"chapter": "flat"}, tok["consultant"])  # QA1 (stale after PRES4): show_prices is no longer a meeting setting
    st = call("GET", f"/public/tv/state?token={t}")[1]
    blob = str(st)
    assert st["chapter"] == "flat" and st["seq"] > seq0 and not st.get("show_prices")
    for secret in ("₹25", MOB, MOB[-4:], "secretnote", "budget", "Rita", "mobile"):
        assert secret not in blob, secret
    s, _ = call("POST", f"/present/{sid}/tv/end", token=tok["consultant"])
    assert call("GET", f"/public/tv/state?token={t}")[0] == 410
    # re-pair then end meeting -> TV unpaired
    c3 = call("POST", f"/present/{sid}/tv", token=tok["consultant"])[1]["code"]
    t3 = call("POST", "/public/tv/claim", {"code": c3})[1]["token"]
    assert call("GET", f"/public/tv/state?token={t3}")[0] == 200
    assert call("POST", f"/families/{fid}/present", token=tok["consultant"])[1]["id"] == sid  # resume same session
    e = call("POST", f"/present/{sid}/end", token=tok["consultant"])[1]
    assert e["minutes"] >= 1 and e["visited"][:2] == ["welcome", "flat"]
    assert call("GET", f"/public/tv/state?token={t3}")[0] == 410
    assert call("PATCH", f"/present/{sid}", {"chapter": "review"}, tok["consultant"])[0] == 409
    tl = call("GET", f"/families/{fid}", token=tok["consultant"])[1]["timeline"]
    assert any(x["text"].startswith("Meeting ended") for x in tl)
    # new session resumes last chapter
    p2 = call("POST", f"/families/{fid}/present", token=tok["consultant"])[1]
    assert p2["id"] != sid and p2["chapter"] == "flat"
    call("POST", f"/present/{p2['id']}/end", token=tok["consultant"])


# --- films
def test_films(tok):
    db.films.delete_many({"video_id": "jNQXAC9IVRw", "added_by": "Kavya Iyer"})
    s, f = call("POST", "/films", {"url": "https://www.youtube.com/watch?v=jNQXAC9IVRw&t=3s", "tags": {"category": "modern"}}, tok["designer"])
    assert s == 200 and f["video_id"] == "jNQXAC9IVRw" and f["title"], f
    CREATED["films"].append(f["id"])
    assert "youtube-nocookie.com/embed/jNQXAC9IVRw" in f["embed"]
    assert call("POST", "/films", {"url": "https://youtu.be/jNQXAC9IVRw"}, tok["owner"])[0] == 409
    assert call("POST", "/films", {"url": "https://example.com/video"}, tok["owner"])[0] == 400
    assert call("POST", "/films", {"url": "https://youtu.be/xxxxxxxxxxx"}, tok["owner"])[1]["error"]["message"] == "This video can't be played here — set it to Unlisted or Public with embedding allowed"
    assert call("POST", "/films", {"url": "https://youtu.be/jNQXAC9IVRw"}, tok["consultant"])[0] == 403
    s, w = call("PATCH", f"/films/{f['id']}", {"welcome": True}, tok["owner"])
    assert w["welcome"] and "Welcome chapter" in w["where_used"]
    assert sum(1 for x in call("GET", "/films", token=tok["consultant"])[1]["films"] if x["welcome"]) == 1
    call("POST", f"/films/{f['id']}/play", token=tok["consultant"])
    assert next(x for x in call("GET", "/films", token=tok["consultant"])[1]["films"] if x["id"] == f["id"])["plays"] == 1
    s, a = call("PATCH", f"/films/{f['id']}", {"archived": True}, tok["designer"])
    assert a["archived"] and not a["welcome"]
    assert any(x["id"] == f["id"] for x in call("GET", "/films?archived=true", token=tok["consultant"])[1]["films"])
    st = call("GET", "/films/youtube/status", token=tok["consultant"])[1]
    assert st["message"] == "Connect YouTube — needs the owner's Google login setup"
    assert call("GET", "/films/youtube/connect", token=tok["owner"])[0] == 409
    assert call("GET", "/films/youtube/connect", token=tok["designer"])[0] == 403
