# T1 independent regression for Cycle 10.3 slice 2: growth pause, offers, testimonials, referrals, society proof, microsite, style quiz.
import os
from datetime import datetime, timedelta, timezone

import pytest
import requests
from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv("/app/frontend/.env")
load_dotenv("/app/backend/.env")
BASE = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
DB = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
FID = "c2e14e50a00b"
SITE = "5c38b20e89f9"
CONF_FID = "a0780b1361d8"  # QA1 (isolation): seeded TEST P7 Demo family (Confirmed); the old tscheck family was archived as test residue
PW = __import__("dotenv").dotenv_values("/app/backend/.env")["SEED_STAFF_PASSWORD"]


def hdr(email):
    r = requests.post(f"{BASE}/api/auth/login", json={"email": email, "password": PW}, timeout=60)
    assert r.status_code == 200
    return {"Authorization": "Bearer " + r.json()["token"]}


@pytest.fixture(scope="module")
def O():
    return hdr("owner@vvinterio.test")


@pytest.fixture(scope="module")
def C():
    return hdr("consultant@vvinterio.test")


@pytest.fixture(scope="module")
def E():
    return hdr("estimator@vvinterio.test")


def iso(d):
    return (datetime.now(timezone.utc) + timedelta(days=d)).isoformat()


# ---------- growth pause ----------
class TestGrowthPause:
    def test_wave1_owner_paused(self, O):
        ws = requests.get(f"{BASE}/api/growth/waves", headers=O, timeout=60).json()["waves"]
        w1 = next(w for w in ws if w["name"] == "Wave 1")
        assert w1["status"] == "paused" and w1["pause_kind"] == "owner"
        assert w1["message"] == "Paused by Owner — resume anytime"
        assert not w1.get("auto_resume_at")

    def test_non_owner_pause_403(self, C):
        requests.get(f"{BASE}/api/growth/waves", headers=C, timeout=60)
        wid = DB.growth_waves.find_one({"name": "Wave 1"})["id"]
        r = requests.post(f"{BASE}/api/growth/waves/{wid}/owner-pause", headers=C, timeout=60)
        assert r.status_code == 403

    def test_designer_cannot_resume_owner_pause(self):
        D = hdr("designer@vvinterio.test")
        wid = DB.growth_waves.find_one({"name": "Wave 1"})["id"]
        r = requests.post(f"{BASE}/api/growth/waves/{wid}/resume", headers=D, timeout=60)
        assert r.status_code == 403
        assert DB.growth_waves.find_one({"id": wid})["status"] == "paused"


# ---------- offers ----------
class TestOffers:
    def test_offer_lifecycle(self, O, C):
        ids = []
        try:
            def add(**kw):
                body = {"title": "TEST_offer", "terms": "", "start": iso(-1), "end": iso(2), "societies": [], "levels": [], "active": True, **kw}
                r = requests.post(f"{BASE}/api/offers", json=body, headers=O, timeout=60)
                assert r.status_code == 200, r.text
                o = next(x for x in r.json()["offers"] if x["title"] == body["title"] and x["id"] not in ids)
                ids.append(o["id"])
                return o
            live = add(title="TEST_live", societies=[SITE])
            assert live["state"] == "Live"
            exp = add(title="TEST_expired", start=iso(-5), end=iso(-1))
            assert exp["state"] == "Expired"
            sch = add(title="TEST_sched", start=iso(3), end=iso(6))
            assert sch["state"] == "Scheduled"
            add(title="TEST_royal_only", levels=["royal"], end=iso(1))
            add(title="TEST_other_soc", societies=["dcd379aacebe"], end=iso(1))
            fo = requests.get(f"{BASE}/api/families/{FID}/offer", headers=C, timeout=60).json()["offer"]
            assert fo and fo["id"] == live["id"], fo
            assert set(fo) <= {"id", "title", "terms", "end", "end_label"}
            # edit: move live offer to expired → vanishes
            r = requests.put(f"{BASE}/api/offers/{live['id']}", json={"title": "TEST_live_edit", "terms": "x", "start": iso(-3), "end": iso(-2), "societies": [SITE], "levels": [], "active": True}, headers=O, timeout=60)
            assert r.status_code == 200
            assert next(x for x in r.json()["offers"] if x["id"] == live["id"])["state"] == "Expired"
            assert requests.get(f"{BASE}/api/families/{FID}/offer", headers=C, timeout=60).json()["offer"] is None
            # validation + perms
            assert requests.post(f"{BASE}/api/offers", json={"title": "TEST_bad", "start": iso(2), "end": iso(1)}, headers=O, timeout=60).status_code == 400
            assert requests.post(f"{BASE}/api/offers", json={"title": "TEST_bad", "start": "2026-12-01T00:00", "end": "2026-12-30T00:00"}, headers=O, timeout=60).status_code == 400
            assert requests.post(f"{BASE}/api/offers", json={"title": "TEST_bad", "start": iso(-1), "end": iso(1), "levels": ["gold"]}, headers=O, timeout=60).status_code == 400
            assert requests.post(f"{BASE}/api/offers", json={"title": "TEST_c", "start": iso(-1), "end": iso(1)}, headers=C, timeout=60).status_code == 403
            assert requests.put(f"{BASE}/api/offers/{sch['id']}", json={"title": "TEST_c", "start": iso(-1), "end": iso(1)}, headers=C, timeout=60).status_code == 403
            assert requests.delete(f"{BASE}/api/offers/{sch['id']}", headers=C, timeout=60).status_code == 403
            assert requests.put(f"{BASE}/api/offers/nope", json={"title": "TEST_c", "start": iso(-1), "end": iso(1)}, headers=O, timeout=60).status_code == 404
        finally:
            for i in ids:
                requests.delete(f"{BASE}/api/offers/{i}", headers=O, timeout=60)
        left = requests.get(f"{BASE}/api/offers", headers=O, timeout=60).json()["offers"]
        assert not [x for x in left if x["id"] in ids]


# ---------- testimonials ----------
class TestTestimonials:
    def test_crud_and_consent(self, O, C):
        r = requests.post(f"{BASE}/api/testimonials", json={"name": "TEST_Yes", "society": "Aranya Heights", "text": "TEST great", "consent": True}, headers=O, timeout=60)
        assert r.status_code == 200
        yes = next(t for t in r.json()["testimonials"] if t["name"] == "TEST_Yes")
        r = requests.post(f"{BASE}/api/testimonials", json={"name": "TEST_No", "society": "Aranya Heights", "text": "TEST secret", "consent": False}, headers=O, timeout=60)
        no = next(t for t in r.json()["testimonials"] if t["name"] == "TEST_No")
        try:
            pub = requests.get(f"{BASE}/api/public/site", timeout=60).json()
            names = [t["name"] for t in pub.get("testimonials") or pub.get("content", {}).get("testimonials", [])]
            assert "TEST_Yes" in names and "TEST_No" not in names, names
            soc = requests.get(f"{BASE}/api/public/societies/aranya-heights", timeout=60)
            if soc.status_code == 200:
                sn = [t["name"] for t in soc.json()["testimonials"]]
                assert "TEST_No" not in sn
            # edit: withdraw consent
            r = requests.put(f"{BASE}/api/testimonials/{yes['id']}", json={"name": "TEST_Yes", "society": "Aranya Heights", "text": "TEST great", "consent": False}, headers=O, timeout=60)
            assert r.status_code == 200
            pub = requests.get(f"{BASE}/api/public/site", timeout=60).json()
            names = [t["name"] for t in pub.get("testimonials") or pub.get("content", {}).get("testimonials", [])]
            assert "TEST_Yes" not in names
            assert requests.post(f"{BASE}/api/testimonials", json={"name": "TEST_x", "text": ""}, headers=O, timeout=60).status_code == 400
            assert requests.post(f"{BASE}/api/testimonials", json={"name": "TEST_x", "youtube_url": "https://vimeo.com/1"}, headers=O, timeout=60).status_code == 400
            assert requests.post(f"{BASE}/api/testimonials", json={"name": "TEST_x", "text": "a"}, headers=C, timeout=60).status_code == 403
            assert requests.get(f"{BASE}/api/testimonials", headers=C, timeout=60).status_code == 403
        finally:
            for t in (yes, no):
                requests.delete(f"{BASE}/api/testimonials/{t['id']}", headers=O, timeout=60)
        left = requests.get(f"{BASE}/api/testimonials", headers=O, timeout=60).json()["testimonials"]
        assert not [t for t in left if t["id"] in (yes["id"], no["id"])]


# ---------- referrals ----------
class TestReferrals:
    def test_not_confirmed_400(self, C):
        r = requests.post(f"{BASE}/api/families/{FID}/referral", headers=C, timeout=60)
        assert r.status_code in (400, 409)
        assert requests.post(f"{BASE}/api/families/nope/referral", headers=C, timeout=60).status_code == 404

    def test_confirmed_code_link_and_paid(self, O, C, E):
        had = DB.projects.find_one({"id": CONF_FID}, {"referral_code": 1}).get("referral_code")
        lead_id = None
        try:
            r = requests.post(f"{BASE}/api/families/{CONF_FID}/referral", headers=C, timeout=60)
            assert r.status_code == 200
            code = r.json()["code"]
            assert code.startswith("VV-") and r.json()["eligible"] is True
            assert requests.post(f"{BASE}/api/families/{CONF_FID}/referral", headers=C, timeout=60).json()["code"] == code  # idempotent
            assert requests.post(f"{BASE}/api/families/{CONF_FID}/referral", headers=E, timeout=60).status_code == 403
            e = requests.post(f"{BASE}/api/public/enquiry", json={"name": "TEST_ref lead", "phone": "9000000077", "message": "TEST", "consent": True, "referral_code": code.lower()}, timeout=60)
            assert e.status_code == 200
            lead_id = e.json()["id"]
            refs = requests.get(f"{BASE}/api/families/{CONF_FID}/referral", headers=C, timeout=60).json()["referrals"]
            ref = next(x for x in refs if x["lead_id"] == lead_id)
            assert ref["status"] == "Pending"
            assert requests.patch(f"{BASE}/api/referrals/{ref['id']}", json={"status": "Paid"}, headers=O, timeout=60).status_code == 400
            DB.referrals.update_one({"id": ref["id"]}, {"$set": {"status": "Earned"}})
            assert requests.patch(f"{BASE}/api/referrals/{ref['id']}", json={"status": "Earned"}, headers=O, timeout=60).status_code == 400
            assert requests.patch(f"{BASE}/api/referrals/{ref['id']}", json={"status": "Paid"}, headers=C, timeout=60).status_code == 403
            r = requests.patch(f"{BASE}/api/referrals/{ref['id']}", json={"status": "Paid"}, headers=O, timeout=60)
            assert r.status_code == 200
            assert next(x for x in r.json()["referrals"] if x["id"] == ref["id"])["status"] == "Paid"
            assert requests.patch(f"{BASE}/api/referrals/{ref['id']}", json={"status": "Paid"}, headers=O, timeout=60).status_code == 400
        finally:
            if lead_id:
                DB.referrals.delete_many({"lead_id": lead_id})
                DB.enquiries.delete_one({"id": lead_id})
                DB.outbox.delete_many({"subject": "New website enquiry — TEST_ref lead"})
            if not had:
                DB.projects.update_one({"id": CONF_FID}, {"$unset": {"referral_code": ""}})


# ---------- society proof ----------
class TestProof:
    def test_proof_hidden_below_3(self, C, E):
        r = requests.get(f"{BASE}/api/societies/{SITE}/proof", headers=C, timeout=60)
        assert r.status_code == 200
        d = r.json()
        assert d["count"] is None or d["count"] >= 3
        assert all(t["count"] >= 3 for t in d["towers"])
        assert requests.get(f"{BASE}/api/societies/{SITE}/proof", headers=E, timeout=60).status_code == 403
        assert requests.get(f"{BASE}/api/societies/nope/proof", headers=C, timeout=60).status_code == 404


# ---------- microsite ----------
class TestMicrosite:
    def test_flow(self, O, C):
        snap_tl = DB.projects.find_one({"id": FID})["timeline"]
        [m["id"] for m in DB.microsites.find({"family_id": FID})]
        assert DB.microsites.count_documents({"family_id": FID, "revoked": False}) == 0, "pre-existing live microsite"
        mine = []
        try:
            r1 = requests.post(f"{BASE}/api/families/{FID}/microsite", headers=C, timeout=60)
            assert r1.status_code == 200
            t1 = r1.json()["microsite"]["token"]
            mine.append(t1)
            r2 = requests.post(f"{BASE}/api/families/{FID}/microsite", headers=C, timeout=60)
            t2 = r2.json()["microsite"]["token"]
            mine.append(t2)
            assert requests.get(f"{BASE}/api/public/microsite/{t1}", timeout=60).status_code == 410
            p = requests.get(f"{BASE}/api/public/microsite/{t2}", timeout=60)
            assert p.status_code == 200
            d = p.json()
            assert d["name"] == "Anita" and d["flat"] == "A-502"
            assert f"fp={t2}" in d["book_url"] and d["book_url"].startswith("/book-visit?")
            txt = p.text.lower()
            for bad in ("9812345678", "price", "budget", "note", "mobile", "₹", "amount"):
                assert bad not in txt, bad
            mid = DB.microsites.find_one({"token": t2})["id"]
            DB.microsites.update_one({"id": mid}, {"$set": {"seen": [(datetime.now(timezone.utc) - timedelta(minutes=5)).isoformat()]}})
            requests.get(f"{BASE}/api/public/microsite/{t2}", timeout=60)
            assert DB.outbox.count_documents({"microsite_id": mid, "channel": "internal"}) == 1
            g = requests.get(f"{BASE}/api/families/{FID}/microsite", headers=C, timeout=60).json()["microsite"]
            assert g["seen_count"] == 2 and g["live"] is True
            # reminders
            assert requests.post(f"{BASE}/api/microsites-tick", headers=C, timeout=60).status_code == 403
            DB.microsites.update_one({"id": mid}, {"$set": {"created_at": iso(-3)}})
            assert requests.post(f"{BASE}/api/microsites-tick", headers=O, timeout=60).status_code == 200
            m = DB.microsites.find_one({"id": mid})
            assert "2d" in m["reminders"] and "5d" not in m["reminders"]
            requests.post(f"{BASE}/api/microsites-tick", headers=O, timeout=60)
            assert DB.outbox.count_documents({"microsite_id": mid, "subject": {"$regex": "reminder \\(2d\\)"}}) == 1
            DB.microsites.update_one({"id": mid}, {"$set": {"created_at": iso(-6), "booked_at": iso(0)}})
            requests.post(f"{BASE}/api/microsites-tick", headers=O, timeout=60)
            assert "5d" not in DB.microsites.find_one({"id": mid})["reminders"]
            # revoke
            rv = requests.post(f"{BASE}/api/families/{FID}/microsite/revoke", headers=C, timeout=60)
            assert rv.status_code == 200
            assert requests.get(f"{BASE}/api/public/microsite/{t2}", timeout=60).status_code == 410
            assert requests.get(f"{BASE}/api/families/{FID}/microsite", headers=C, timeout=60).json()["microsite"] is None
        finally:
            ids = [m["id"] for m in DB.microsites.find({"token": {"$in": mine}})]
            DB.outbox.delete_many({"microsite_id": {"$in": ids}})
            DB.microsites.delete_many({"token": {"$in": mine}})
            DB.projects.update_one({"id": FID}, {"$set": {"timeline": snap_tl}})


# ---------- style quiz ----------
class TestQuiz:
    def test_quiz(self, C, E):
        snap = DB.projects.find_one({"id": FID})
        try:
            g = requests.get(f"{BASE}/api/families/{FID}/quiz", headers=C, timeout=60)
            assert g.status_code == 200
            pairs = g.json()["pairs"]
            assert len(pairs) == 6 and all(len(p) == 2 for p in pairs)
            ids = [x["board_id"] for p in pairs for x in p]
            assert len(set(ids)) == 12
            assert all(x["img"].startswith("/api/public/img/") for p in pairs for x in p)
            im = requests.get(BASE + pairs[0][0]["img"], timeout=60)
            assert im.status_code == 200 and im.headers["content-type"].startswith("image/")
            bad = [p[0]["board_id"] for p in pairs]
            bad[2] = pairs[3][0]["board_id"]
            assert requests.post(f"{BASE}/api/families/{FID}/quiz", json={"picks": bad}, headers=C, timeout=60).status_code == 400
            assert requests.post(f"{BASE}/api/families/{FID}/quiz", json={"picks": bad[:5]}, headers=C, timeout=60).status_code in (400, 422)
            assert requests.post(f"{BASE}/api/families/{FID}/quiz", json={"picks": [p[1]["board_id"] for p in pairs]}, headers=E, timeout=60).status_code == 403
            r = requests.post(f"{BASE}/api/families/{FID}/quiz", json={"picks": [p[1]["board_id"] for p in pairs]}, headers=C, timeout=60)
            assert r.status_code == 200
            res = r.json()["result"]
            assert res["level"] in ("minimal", "modern", "royal") and res["style"] and res["reason"]
            assert requests.get(f"{BASE}/api/families/{FID}/quiz", headers=C, timeout=60).json()["result"]["picks"] == res["picks"]
        finally:
            upd = {"timeline": snap["timeline"]}
            if "style_quiz" in snap:
                DB.projects.update_one({"id": FID}, {"$set": {**upd, "style_quiz": snap["style_quiz"]}})
            else:
                DB.projects.update_one({"id": FID}, {"$set": upd, "$unset": {"style_quiz": ""}})


# ---------- regression ----------
class TestRegression:
    def test_family_and_slice1(self, C):
        assert requests.get(f"{BASE}/api/families/{FID}", headers=C, timeout=60).status_code == 200
        assert requests.get(f"{BASE}/api/families/{FID}/move-in-plan", headers=C, timeout=60).status_code == 200
        assert requests.get(f"{BASE}/api/families/{FID}/payment-comfort", headers=C, timeout=60).status_code == 200
        assert requests.get(f"{BASE}/api/public/why-vv", timeout=60).status_code == 200
        assert requests.get(f"{BASE}/api/openapi.json", timeout=60).status_code == 200
