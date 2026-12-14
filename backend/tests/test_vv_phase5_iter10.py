# Cycle 5 iteration-10 retest: profile role gate, GET /present/{sid}, timeline wording, atomic TV claim, archived list, source/language. Run serially: -n 0
import os
import random
from concurrent.futures import ThreadPoolExecutor
import pytest
from dotenv import load_dotenv
from pymongo import MongoClient
from smoke_api import call, login

load_dotenv("/app/backend/.env")
db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
MOB = "97" + str(random.randint(10000000, 99999999))
AR_A502 = "3250fb62adaa"
CREATED = []


@pytest.fixture(scope="module")
def tok():
    return {r: login(f"{r}@vvinterio.test") for r in ("owner", "consultant", "designer", "publisher", "frontdesk", "estimator")}


@pytest.fixture(scope="module", autouse=True)
def cleanup():
    yield
    for fid in CREATED:
        sids = [s["id"] for s in db.present_sessions.find({"family_id": fid}, {"id": 1})]
        db.projects.delete_one({"id": fid, "kind": "family"})
        db.present_sessions.delete_many({"family_id": fid})
        db.tv_links.delete_many({"session_id": {"$in": sids}})


@pytest.fixture(scope="module")
def fam(tok):
    s, f = call("POST", "/families", {"name": "TEST_Iter10", "mobile": MOB, "city": "Pune", "unit_id": AR_A502, "consent": True}, tok["consultant"])
    assert s == 200, f
    CREATED.append(f["id"])
    return f


# profile read is gated to Owner / Consultant / Front desk / Designer
@pytest.mark.parametrize("role,code", [("publisher", 403), ("estimator", 403), ("owner", 200), ("consultant", 200), ("designer", 200), ("frontdesk", 200)])
def test_profile_role_gate(tok, fam, role, code):
    s, b = call("GET", f"/families/{fam['id']}", token=tok[role])
    assert s == code, b
    if code == 403:
        assert "mobile" not in str(b)


def test_source_language_archive_and_timeline(tok, fam):
    s, f = call("PATCH", f"/families/{fam['id']}", {"source": "Referral", "language": "HI"}, tok["consultant"])
    assert s == 200 and f["family"]["source"] == "Referral" and f["family"]["language"] == "HI"
    f = call("GET", f"/families/{fam['id']}", token=tok["owner"])[1]
    assert f["family"]["source"] == "Referral" and f["family"]["language"] == "HI"
    assert call("PATCH", f"/families/{fam['id']}", {"language": "FR"}, tok["consultant"])[0] == 400
    assert call("PATCH", f"/families/{fam['id']}", {"archived": True}, tok["consultant"])[0] == 200
    arch = call("GET", "/families?archived=true", token=tok["consultant"])[1]["families"]
    act = call("GET", "/families", token=tok["consultant"])[1]["families"]
    assert any(x["id"] == fam["id"] for x in arch) and not any(x["id"] == fam["id"] for x in act)
    assert call("PATCH", f"/families/{fam['id']}", {"archived": False}, tok["consultant"])[0] == 200
    texts = [t["text"] for t in call("GET", f"/families/{fam['id']}", token=tok["owner"])[1]["timeline"]]
    assert "Archived" in texts and "Restored" in texts, texts
    assert not any("archived" in t.lower() and "Updated" in t for t in texts)


def test_room_scope_timeline_uses_name(tok, fam):
    room = fam["flats"][0]["rooms"][1]
    s, f = call("PATCH", f"/families/{fam['id']}/rooms", {"unit_id": AR_A502, "room_id": room["room_id"], "scope": "deferred"}, tok["consultant"])
    assert s == 200
    last = f["timeline"][-1]["text"]
    assert last == f"{room['name']}: Later", last
    assert room["room_id"] not in last


def test_present_get_and_ended(tok, fam):
    s, p = call("POST", f"/families/{fam['id']}/present", token=tok["consultant"])
    assert s == 200
    g = call("GET", f"/present/{p['id']}", token=tok["designer"])
    assert g[0] == 200 and g[1]["ended_at"] is None and g[1]["family_id"] == fam["id"]
    assert call("GET", f"/present/{p['id']}", token=tok["publisher"])[0] == 403
    assert call("GET", "/present/doesnotexist", token=tok["owner"])[0] == 404
    # atomic claim: 6 concurrent claims of one code → exactly one token
    code = call("POST", f"/present/{p['id']}/tv", token=tok["consultant"])[1]["code"]
    with ThreadPoolExecutor(6) as ex:
        res = list(ex.map(lambda _: call("POST", "/public/tv/claim", {"code": code}), range(6)))
    assert sorted(r[0] for r in res) == [200, 404, 404, 404, 404, 404], [r[0] for r in res]
    t = next(r[1]["token"] for r in res if r[0] == 200)
    st = call("GET", f"/public/tv/state?token={t}")[1]
    assert st["family"].endswith("family") and "budget_band" not in str(st) and "mobile" not in str(st)
    assert call("GET", f"/tv/state?token={t}")[0] == 404  # old path gone
    assert call("POST", f"/present/{p['id']}/end", token=tok["consultant"])[0] == 200
    g = call("GET", f"/present/{p['id']}", token=tok["consultant"])[1]
    assert g["ended_at"] and g["minutes"] >= 1
    assert call("GET", f"/public/tv/state?token={t}")[0] == 410


def test_family_list_family_roles_only(tok):
    assert call("GET", "/families", token=tok["publisher"])[0] == 403
    s, b = call("GET", "/families", token=tok["consultant"])
    assert s == 200 and not any(r["phone"].isdigit() for r in b["families"])
