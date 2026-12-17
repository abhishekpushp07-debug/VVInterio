# FOL1 retest (iteration 73): GET /api/quotations/follow-ups groups in IST, resend via POL1 links, roles, edge cases, regression.
import os
import sys
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import httpx
import pytest
from dotenv import dotenv_values, load_dotenv
from pymongo import MongoClient

sys.path.insert(0, "/app/backend/e1_tests")
from cost1_helpers import new_family  # noqa: E402

load_dotenv("/app/backend/.env")
FE = dotenv_values("/app/frontend/.env")
BASE = FE["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"
PW = dotenv_values("/app/backend/.env")["SEED_STAFF_PASSWORD"]
DB = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
IST = ZoneInfo("Asia/Kolkata")
pytestmark = pytest.mark.xdist_group("fol1")


def client_for(email):
    r = httpx.post(f"{BASE}/auth/login", json={"email": email, "password": PW}, timeout=30)
    assert r.status_code == 200, r.text
    return httpx.Client(base_url=BASE, headers={"Authorization": f"Bearer {r.json()['token']}"}, timeout=60)


@pytest.fixture(scope="module")
def cons():
    return client_for("consultant@vvinterio.test")


def ok(r):
    assert r.status_code == 200, r.text
    return r.json()


def iso(dt):
    return dt.astimezone(timezone.utc).isoformat()


def now():
    return datetime.now(timezone.utc)


def sent(c, tag):
    fid = new_family(c, f"TEST_{tag}", measure=False)
    q = ok(c.post(f"/families/{fid}/quotations", json={}))
    ok(c.post(f"/quotations/{q['id']}/send"))
    return fid, q


def groups(c):
    return {g["id"]: g["items"] for g in ok(c.get("/quotations/follow-ups"))["groups"]}


def items(c, gid, number):
    return [x for x in groups(c)[gid] if x["number"] == number]


# ---------- shape / regression ----------
def test_shape_and_route_order(cons):
    d = ok(cons.get("/quotations/follow-ups"))
    assert d["timezone"] == "Asia/Kolkata" and d["today"] == datetime.now(IST).date().isoformat()
    assert [g["id"] for g in d["groups"]] == ["callback_today", "opened_today", "expiring", "silent", "waiting"]  # FOL2 added callback_today (top) + waiting (last)
    assert [g["label"] for g in d["groups"]] == ["Call back today", "Opened today", "Expiring, not opened", "No response in 7 days", "Waiting for call-back"]
    keys = {k for g in d["groups"] for x in g["items"] for k in x}
    assert "token_hash" not in str(d) and "_id" not in keys  # (substring "_id" is fine inside family_id / link_id / quotation_id)
    _, q = sent(cons, "fol1-reg")
    one = ok(cons.get(f"/quotations/{q['id']}"))
    assert one["id"] == q["id"] and one["status"] == "sent" and one["frozen"] is True
    assert ok(cons.get(f"/quotations/{q['id']}/versions"))["number"] == q["number"]
    assert any(r["number"] == q["number"] for r in ok(cons.get("/quotations"))["quotations"])
    assert cons.get("/quotations/does-not-exist").status_code == 404


@pytest.mark.parametrize("who,code", [("owner@vvinterio.test", 200), ("consultant@vvinterio.test", 200), ("sales.manager@vvinterio.test", 200),
                                      ("estimator@vvinterio.test", 403), ("designer@vvinterio.test", 403), ("frontdesk@vvinterio.test", 403),
                                      ("publisher@vvinterio.test", 403), ("finance.maker@vvinterio.test", 403)])
def test_roles(who, code):
    assert client_for(who).get("/quotations/follow-ups").status_code == code


def test_signed_out_401():
    assert httpx.get(f"{BASE}/quotations/follow-ups", timeout=30).status_code == 401


# ---------- JRN-850 / 853 opened today ----------
def test_opened_today_via_public_open(cons):
    _, q = sent(cons, "fol1-open")
    a = ok(cons.post(f"/quotations/{q['id']}/links"))
    assert httpx.get(f"{BASE}/public/q/{a['token']}", timeout=30).status_code == 200
    x = items(cons, "opened_today", q["number"])
    assert len(x) == 1 and x[0]["version"] == 1 and x[0]["flat"] == "C-1102" and x[0]["tel"].startswith("+91") and x[0]["link_id"] == a["id"]
    assert not items(cons, "expiring", q["number"]) and not items(cons, "silent", q["number"])


def test_ist_boundary(cons):
    _, q = sent(cons, "fol1-bound")
    a = ok(cons.post(f"/quotations/{q['id']}/links"))
    d = datetime.now(IST).date()
    y = d - timedelta(days=1)
    DB.quote_links.update_one({"id": a["id"]}, {"$set": {"opened_at": iso(datetime(y.year, y.month, y.day, 23, 50, tzinfo=IST))}})
    assert not items(cons, "opened_today", q["number"])
    DB.quote_links.update_one({"id": a["id"]}, {"$set": {"opened_at": iso(datetime(y.year, y.month, y.day, 23, 59, 59, tzinfo=IST))}})
    assert not items(cons, "opened_today", q["number"])
    DB.quote_links.update_one({"id": a["id"]}, {"$set": {"opened_at": iso(datetime(d.year, d.month, d.day, 0, 0, 0, tzinfo=IST))}})
    assert items(cons, "opened_today", q["number"])
    DB.quote_links.update_one({"id": a["id"]}, {"$set": {"opened_at": iso(datetime(d.year, d.month, d.day, 0, 5, tzinfo=IST))}})
    assert items(cons, "opened_today", q["number"])


def test_opened_today_two_links_same_number(cons):
    """Two links of one quotation both opened today: how many cards? (UI keys by number, testid fu-opened_today-{number})"""
    _, q = sent(cons, "fol1-dup")
    for _ in range(2):
        a = ok(cons.post(f"/quotations/{q['id']}/links"))
        assert httpx.get(f"{BASE}/public/q/{a['token']}", timeout=30).status_code == 200
    n = len(items(cons, "opened_today", q["number"]))
    print(f"opened_today cards for one number with 2 opened links: {n}")
    assert n == 1, f"duplicate cards: {n}"


# ---------- JRN-851 expiring ----------
def test_expiring_boundaries_and_resend(cons):
    fid, q = sent(cons, "fol1-exp")
    a = ok(cons.post(f"/quotations/{q['id']}/links"))
    assert not items(cons, "expiring", q["number"])
    d = datetime.now(IST).date() + timedelta(days=2)
    edge = datetime(d.year, d.month, d.day, tzinfo=IST)
    DB.quote_links.update_one({"id": a["id"]}, {"$set": {"expires_at": iso(edge + timedelta(minutes=1))}})
    assert not items(cons, "expiring", q["number"])
    DB.quote_links.update_one({"id": a["id"]}, {"$set": {"expires_at": iso(edge - timedelta(minutes=1))}})
    assert items(cons, "expiring", q["number"])
    DB.quote_links.update_one({"id": a["id"]}, {"$set": {"expires_at": iso(now() + timedelta(hours=20))}})
    x = items(cons, "expiring", q["number"])
    assert len(x) == 1 and x[0]["link_id"] == a["id"]
    n = ok(cons.post(f"/quotations/{q['id']}/links"))
    assert n["url"].startswith("https://wa.me/91") and n["token"] != a["token"]
    assert httpx.get(f"{BASE}/public/q/{a['token']}", timeout=30).status_code == 200
    assert not items(cons, "expiring", q["number"])
    assert not items(cons, "silent", q["number"])


def test_expiring_revoked_newest_falls_back(cons):
    _, q = sent(cons, "fol1-rev")
    a = ok(cons.post(f"/quotations/{q['id']}/links"))
    b = ok(cons.post(f"/quotations/{q['id']}/links"))
    DB.quote_links.update_one({"id": a["id"]}, {"$set": {"expires_at": iso(now() + timedelta(hours=5))}})
    assert not items(cons, "expiring", q["number"])  # newest (b) has 7 days
    ok(cons.post(f"/quotations/{q['id']}/links/{b['id']}/revoke"))
    x = items(cons, "expiring", q["number"])
    assert len(x) == 1 and x[0]["link_id"] == a["id"]


def test_expiring_two_versions(cons):
    """v1 sent + link, v2 sent + link, both expiring soon: report card count per number."""
    _, q = sent(cons, "fol1-v2")
    a = ok(cons.post(f"/quotations/{q['id']}/links"))
    v2 = ok(cons.patch(f"/quotations/{q['id']}", json={"discount": 1}))
    assert v2["version"] == 2
    ok(cons.post(f"/quotations/{v2['id']}/send"))
    b = ok(cons.post(f"/quotations/{v2['id']}/links"))
    for lid in (a["id"], b["id"]):
        DB.quote_links.update_one({"id": lid}, {"$set": {"expires_at": iso(now() + timedelta(hours=10))}})
    x = items(cons, "expiring", q["number"])
    print("expiring cards for v1+v2:", [(i["version"], i["link_id"]) for i in x])
    assert len(x) == 1 and x[0]["version"] == 2, f"expected only latest v2, got {[(i['version']) for i in x]}"


# ---------- JRN-852 silent ----------
def test_silent_rules_and_resend_48h(cons):
    _, q = sent(cons, "fol1-sil")
    DB.quotations.update_one({"id": q["id"]}, {"$set": {"sent_at": iso(now() - timedelta(days=6, hours=23))}})
    assert not items(cons, "silent", q["number"])
    DB.quotations.update_one({"id": q["id"]}, {"$set": {"sent_at": iso(now() - timedelta(days=8))}})
    x = items(cons, "silent", q["number"])
    assert len(x) == 1 and x[0]["last_link_at"] is None
    r = ok(cons.post(f"/quotations/{q['id']}/links"))
    assert r["url"].startswith("https://wa.me/")
    assert not items(cons, "silent", q["number"]) and not items(cons, "expiring", q["number"])
    DB.quote_links.update_one({"id": r["id"]}, {"$set": {"created_at": iso(now() - timedelta(hours=47))}})
    assert not items(cons, "silent", q["number"])
    DB.quote_links.update_one({"id": r["id"]}, {"$set": {"created_at": iso(now() - timedelta(hours=49))}})
    x = items(cons, "silent", q["number"])
    assert len(x) == 1 and x[0]["last_link_at"]


def test_silent_excludes_used_as_deal(cons):
    _, q = sent(cons, "fol1-deal")
    DB.quotations.update_one({"id": q["id"]}, {"$set": {"sent_at": iso(now() - timedelta(days=9)), "used_as_deal_at": iso(now())}})
    assert not items(cons, "silent", q["number"])


def test_silent_latest_version_only(cons):
    _, q = sent(cons, "fol1-latest")
    DB.quotations.update_one({"id": q["id"]}, {"$set": {"sent_at": iso(now() - timedelta(days=10))}})
    v2 = ok(cons.patch(f"/quotations/{q['id']}", json={"discount": 1}))
    ok(cons.post(f"/quotations/{v2['id']}/send"))
    assert not items(cons, "silent", q["number"])  # v2 sent just now
    DB.quotations.update_one({"id": v2["id"]}, {"$set": {"sent_at": iso(now() - timedelta(days=8))}})
    x = items(cons, "silent", q["number"])
    assert len(x) == 1 and x[0]["version"] == 2


def test_draft_not_listed_and_resend_refused(cons):
    fid = new_family(cons, "TEST_fol1-draft", measure=False)
    q = ok(cons.post(f"/families/{fid}/quotations", json={}))
    DB.quotations.update_one({"id": q["id"]}, {"$set": {"sent_at": iso(now() - timedelta(days=9))}})
    g = groups(cons)
    assert all(x["number"] != q["number"] for v in g.values() for x in v)
    assert cons.post(f"/quotations/{q['id']}/links").status_code == 400
