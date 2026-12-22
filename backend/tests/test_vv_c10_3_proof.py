"""Cycle 10.3 slice 2 · society proof (JRN-381), testimonials + referrals (JRN-390–391). Test docs tagged p103_test and removed."""
import random
import sys
import uuid
from datetime import datetime, timezone

sys.path[:0] = ["/app/backend", "/app/backend/tests"]
import pytest
import requests
from smoke_api import call, login
from p7_fixture import db
SERIAL = "c10_3"  # REL3: shares the C10.3 family / pitch settings with other modules (conftest.serial_shared_state)

LOCAL = "http://localhost:8001/api"
GM = "dcd379aacebe"


def phone():
    return "94" + "".join(random.SystemRandom().choice("0123456789") for _ in range(8))


def fam(name, unit_id, status="Confirmed"):
    fid = "p103" + uuid.uuid4().hex[:8]
    db.projects.insert_one({"id": fid, "kind": "family", "name": name, "status": status, "p103_test": True, "flats": [{"unit_id": unit_id}],
                            "family": {"name": name, "mobile": phone()}, "timeline": [], "created_at": datetime.now(timezone.utc).isoformat()})
    return fid


@pytest.fixture(scope="module")
def tok():
    site = db.sites.find_one({"id": GM})
    t = {r: login(f"{r}@vvinterio.test") for r in ("owner", "consultant")}
    t["tower"] = db.towers.find_one({"site_id": GM}, sort=[("code", 1)])
    t["units"] = [u["id"] for u in db.units.find({"tower_id": t["tower"]["id"]}).limit(4)]
    yield t
    lids = [x["id"] for x in db.enquiries.find({"$or": [{"p103_test": True}, {"name": {"$regex": "^P103 "}}]}, {"id": 1})]
    db.projects.delete_many({"p103_test": True})
    db.enquiries.delete_many({"id": {"$in": lids}})
    db.lead_audit.delete_many({"lead_id": {"$in": lids}})
    db.outbox.delete_many({"subject": {"$regex": "P103 "}})
    db.referrals.delete_many({"lead_id": {"$in": lids}})
    db.testimonials.delete_many({"name": {"$regex": "^P103 "}})
    db.sites.update_one({"id": GM}, {"$set": {"show_on_website": site.get("show_on_website", False)}})


def test_jrn381_proof_hidden_below_three_then_shown(tok):
    base = call("GET", f"/societies/{GM}/proof", token=tok["consultant"])[1]
    assert base["count"] is None or base["count"] >= 3
    for i in range(2):
        fam(f"P103 Proof {i}", tok["units"][i])
    fam("P103 Draft", tok["units"][2], status="Draft")
    fam("TEST P103 ignored", tok["units"][2])
    p = call("GET", f"/societies/{GM}/proof", token=tok["consultant"])[1]
    assert p["count"] is None and p["towers"] == []
    db.enquiries.insert_one({"id": uuid.uuid4().hex, "p103_test": True, "lead_v": 1, "stage": "Won", "merged_into": None, "name": "P103 Won", "phone": phone(),
                             "society": "green meadows", "flat": f"{tok['tower']['code']}-0101", "created_at": datetime.now(timezone.utc).isoformat()})
    p = call("GET", f"/societies/{GM}/proof", token=tok["consultant"])[1]
    assert p["count"] == 3 and p["towers"] == [{"code": tok["tower"]["code"], "name": tok["tower"]["name"], "count": 3}]
    assert call("GET", "/societies/nope/proof", token=tok["consultant"])[0] == 404
    db.sites.update_one({"id": GM}, {"$set": {"show_on_website": True}})
    pub = requests.get(f"{LOCAL}/public/societies/green-meadows", timeout=30).json()
    assert pub["proof"]["count"] == 3 and "P103" not in str(pub["proof"])


def test_jrn390_testimonials_need_consent(tok):
    body = {"name": "P103 Iyer family", "society": "Green Meadows", "text": "They planned everything around our move.", "youtube_url": "", "consent": False, "published": True}
    assert call("POST", "/testimonials", body, tok["consultant"])[0] == 403
    assert call("POST", "/testimonials", {**body, "text": "", "youtube_url": ""}, tok["owner"])[0] == 400
    assert call("POST", "/testimonials", {**body, "youtube_url": "https://vimeo.com/123"}, tok["owner"])[0] == 400
    s, d = call("POST", "/testimonials", body, tok["owner"])
    assert s == 200
    tid = next(x["id"] for x in d["testimonials"] if x["name"] == body["name"])
    assert "P103 Iyer" not in requests.get(f"{LOCAL}/public/site", timeout=30).text
    call("PUT", f"/testimonials/{tid}", {**body, "consent": True, "youtube_url": "https://youtu.be/dQw4w9WgXcQ"}, tok["owner"])
    site = requests.get(f"{LOCAL}/public/site", timeout=30).json()["content"]["testimonials"]
    assert site[0]["name"] == "P103 Iyer family" and site[0]["youtube_url"] == "https://youtu.be/dQw4w9WgXcQ"
    db.sites.update_one({"id": GM}, {"$set": {"show_on_website": True}})
    soc = requests.get(f"{LOCAL}/public/societies/green-meadows", timeout=30).json()["testimonials"]
    assert [x["name"] for x in soc] == ["P103 Iyer family"]
    call("PUT", f"/testimonials/{tid}", {**body, "consent": True, "published": False}, tok["owner"])
    assert "P103 Iyer" not in requests.get(f"{LOCAL}/public/site", timeout=30).text


def test_jrn391_referral_pending_earned_paid(tok):
    draft = fam("P103 Not yet", tok["units"][3], status="Draft")
    assert call("POST", f"/families/{draft}/referral", token=tok["consultant"])[0] == 400
    fid = fam("P103 Referrer", tok["units"][3])
    s, r = call("POST", f"/families/{fid}/referral", token=tok["consultant"])
    code = r["code"]
    assert s == 200 and code.startswith("VV-") and call("POST", f"/families/{fid}/referral", token=tok["consultant"])[1]["code"] == code
    e = requests.post(f"{LOCAL}/public/enquiry", json={"name": "P103 Friend", "phone": phone(), "referral_code": code.lower()}, headers={"X-Forwarded-For": f"10.41.{random.randint(1, 250)}.1"}, timeout=30).json()
    bad = requests.post(f"{LOCAL}/public/enquiry", json={"name": "P103 Stranger", "phone": phone(), "referral_code": "VV-NOPE00"}, headers={"X-Forwarded-For": f"10.42.{random.randint(1, 250)}.1"}, timeout=30).json()
    mobile = db.projects.find_one({"id": fid})["family"]["mobile"]
    selfr = requests.post(f"{LOCAL}/public/enquiry", json={"name": "P103 Self", "phone": mobile, "referral_code": code}, headers={"X-Forwarded-For": f"10.43.{random.randint(1, 250)}.1"}, timeout=30).json()
    refs = call("GET", f"/families/{fid}/referral", token=tok["consultant"])[1]["referrals"]
    assert [x["lead_id"] for x in refs] == [e["id"]] and refs[0]["status"] == "Pending"
    assert not db.referrals.find_one({"lead_id": {"$in": [bad["id"], selfr["id"]]}})
    assert any(h["kind"] == "referral" for h in db.enquiries.find_one({"id": e["id"]})["history"])
    rid = refs[0]["id"]
    assert call("PATCH", f"/referrals/{rid}", {"status": "Paid"}, tok["owner"])[0] == 400
    call("PATCH", f"/leads/{e['id']}", {"stage": "Won"}, tok["owner"])
    assert db.referrals.find_one({"id": rid})["status"] == "Earned"
    assert call("PATCH", f"/referrals/{rid}", {"status": "Paid"}, tok["consultant"])[0] == 403
    s, d = call("PATCH", f"/referrals/{rid}", {"status": "Paid"}, tok["owner"])
    assert s == 200 and next(x for x in d["referrals"] if x["id"] == rid)["status"] == "Paid"
    for lid in (e["id"], bad["id"], selfr["id"]):
        db.enquiries.update_one({"id": lid}, {"$set": {"p103_test": True}})
