# FOL1: quotation follow-ups (F1.1 list in India time, F1.2 resend through the POL1 link flow).
import os
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import httpx
import pytest
from dotenv import load_dotenv
from pymongo import MongoClient

from conftest import BASE, client_for
from cost1_helpers import new_family

load_dotenv("/app/backend/.env")
DB = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
IST = ZoneInfo("Asia/Kolkata")


@pytest.fixture(scope="module")
def cons():
    return client_for("consultant@vvinterio.test")


def ok(r):
    assert r.status_code == 200, r.text
    return r.json()


def sent(c, tag):
    fid = new_family(c, tag, measure=False)
    q = ok(c.post(f"/families/{fid}/quotations", json={}))
    ok(c.post(f"/quotations/{q['id']}/send"))
    return fid, q


def group(c, gid):
    return {x["number"]: x for x in next(g for g in ok(c.get("/quotations/follow-ups"))["groups"] if g["id"] == gid)["items"]}


def iso(dt):
    return dt.astimezone(timezone.utc).isoformat()


def test_opened_today_ist_and_yesterday_2350(cons):
    _, q = sent(cons, "fol1-open")
    a = ok(cons.post(f"/quotations/{q['id']}/links"))
    assert httpx.get(f"{BASE}/public/q/{a['token']}", timeout=30).status_code == 200
    x = group(cons, "opened_today")[q["number"]]
    assert x["version"] == 1 and x["family"].startswith("tscheck-cost1-fol1-open") and x["flat"] == "C-1102" and x["opened_at"] and x["tel"].startswith("+91") and len(x["tel"]) == 13
    assert q["number"] not in group(cons, "expiring") and q["number"] not in group(cons, "silent")
    _, q2 = sent(cons, "fol1-late")
    b = ok(cons.post(f"/quotations/{q2['id']}/links"))
    d = datetime.now(IST).date() - timedelta(days=1)
    DB.quote_links.update_one({"id": b["id"]}, {"$set": {"opened_at": iso(datetime(d.year, d.month, d.day, 23, 50, tzinfo=IST))}})  # JRN-853
    assert q2["number"] not in group(cons, "opened_today")
    d = datetime.now(IST).date()
    DB.quote_links.update_one({"id": b["id"]}, {"$set": {"opened_at": iso(datetime(d.year, d.month, d.day, 0, 5, tzinfo=IST))}})  # 00:05 IST today counts
    assert q2["number"] in group(cons, "opened_today")


def test_expiring_not_opened(cons):
    _, q = sent(cons, "fol1-exp")
    a = ok(cons.post(f"/quotations/{q['id']}/links"))
    assert q["number"] not in group(cons, "expiring")  # 7 days left
    DB.quote_links.update_one({"id": a["id"]}, {"$set": {"expires_at": iso(datetime.now(timezone.utc) + timedelta(hours=20))}})
    x = group(cons, "expiring")[q["number"]]
    assert x["link_id"] == a["id"] and x["quotation_id"] == q["id"] and x["expires_at"]
    DB.quote_links.update_one({"id": a["id"]}, {"$set": {"expires_at": iso(datetime.now(timezone.utc) - timedelta(hours=1))}})
    assert q["number"] not in group(cons, "expiring")  # already expired: not "expiring"


def test_silent_7_days(cons):
    _, q = sent(cons, "fol1-silent")
    assert q["number"] not in group(cons, "silent")
    DB.quotations.update_one({"id": q["id"]}, {"$set": {"sent_at": iso(datetime.now(timezone.utc) - timedelta(days=8))}})
    x = group(cons, "silent")[q["number"]]
    assert x["sent_at"] and x["last_link_at"] is None and x["tel"]
    _, q2 = sent(cons, "fol1-silent-opened")
    DB.quotations.update_one({"id": q2["id"]}, {"$set": {"sent_at": iso(datetime.now(timezone.utc) - timedelta(days=9))}})
    a = ok(cons.post(f"/quotations/{q2['id']}/links"))
    DB.quote_links.update_one({"id": a["id"]}, {"$set": {"created_at": iso(datetime.now(timezone.utc) - timedelta(days=9)), "opened_at": iso(datetime.now(timezone.utc) - timedelta(days=8))}})
    assert q2["number"] not in group(cons, "silent")  # a link was opened


@pytest.mark.parametrize("who,code", [("owner@vvinterio.test", 200), ("estimator@vvinterio.test", 403), ("designer@vvinterio.test", 403), ("frontdesk@vvinterio.test", 403), (None, 401)])
def test_follow_ups_roles(who, code):
    c = client_for(who) if who else httpx.Client(base_url=BASE, timeout=30)
    assert c.get("/quotations/follow-ups").status_code == code


# ---------- F1.2: Resend = the POL1 link flow ----------
def test_resend_expiring_and_silent(cons):
    fid, q = sent(cons, "fol1-resend")
    a = ok(cons.post(f"/quotations/{q['id']}/links"))
    DB.quote_links.update_one({"id": a["id"]}, {"$set": {"expires_at": iso(datetime.now(timezone.utc) + timedelta(hours=10))}})
    x = group(cons, "expiring")[q["number"]]
    n = ok(cons.post(f"/quotations/{x['quotation_id']}/links"))  # the panel's Resend
    assert n["url"].startswith("https://wa.me/") and n["token"] != a["token"] and n["expires_at"] > a["expires_at"] and n["version"] == 1
    assert httpx.get(f"{BASE}/public/q/{a['token']}", timeout=30).status_code == 200  # old link works until its own expiry
    assert httpx.get(f"{BASE}/public/q/{n['token']}", timeout=30).status_code == 200
    assert q["number"] not in group(cons, "expiring")
    assert sum(1 for t in DB.projects.find_one({"id": fid})["timeline"] if "link opened in WhatsApp" in t["text"]) == 2
    _, q2 = sent(cons, "fol1-resend-silent")
    DB.quotations.update_one({"id": q2["id"]}, {"$set": {"sent_at": iso(datetime.now(timezone.utc) - timedelta(days=10))}})
    x = group(cons, "silent")[q2["number"]]
    ok(cons.post(f"/quotations/{x['quotation_id']}/links"))
    assert q2["number"] not in group(cons, "silent")  # just resent: out for 48 h


def test_resend_refused_for_roles_and_drafts(cons):
    fid = new_family(cons, "fol1-draft", measure=False)
    q = ok(cons.post(f"/families/{fid}/quotations", json={}))
    assert cons.post(f"/quotations/{q['id']}/links").json()["error"]["message"] == "Send the quotation first"
    for who in ("designer@vvinterio.test", "frontdesk@vvinterio.test"):
        assert client_for(who).post(f"/quotations/{q['id']}/links").status_code == 403


def test_one_card_per_number(cons):
    """iteration_73: v1 + v2 both sent with soon-expiring links → one Expiring card for v2; two links opened today → one card."""
    _, q = sent(cons, "fol1-dedupe")
    a = ok(cons.post(f"/quotations/{q['id']}/links"))
    v2 = ok(cons.patch(f"/quotations/{q['id']}", json={"discount": 1}))
    ok(cons.post(f"/quotations/{v2['id']}/send"))
    b = ok(cons.post(f"/quotations/{v2['id']}/links"))
    soon = iso(datetime.now(timezone.utc) + timedelta(hours=12))
    DB.quote_links.update_many({"id": {"$in": [a["id"], b["id"]]}}, {"$set": {"expires_at": soon}})
    items = [x for g in ok(cons.get("/quotations/follow-ups"))["groups"] for x in g["items"] if x["number"] == q["number"]]
    assert [(x["version"], x["quotation_id"], x["link_version"]) for x in items] == [(2, v2["id"], 2)]
    DB.quote_links.update_one({"id": b["id"]}, {"$set": {"revoked_at": iso(datetime.now(timezone.utc))}})  # newest unrevoked link is v1's
    x = group(cons, "expiring")[q["number"]]
    assert x["version"] == 2 and x["quotation_id"] == v2["id"] and x["link_version"] == 1  # Resend goes to the latest sent version
    for t in (a, b):
        DB.quote_links.update_one({"id": t["id"]}, {"$set": {"opened_at": iso(datetime.now(timezone.utc) - timedelta(minutes=5 if t is a else 1))}})
    opened = [x for x in next(g for g in ok(cons.get("/quotations/follow-ups"))["groups"] if g["id"] == "opened_today")["items"] if x["number"] == q["number"]]
    assert len(opened) == 1 and opened[0]["link_id"] == b["id"]


def test_used_as_deal_not_expiring(cons):
    _, q = sent(cons, "fol1-deal")
    a = ok(cons.post(f"/quotations/{q['id']}/links"))
    DB.quote_links.update_one({"id": a["id"]}, {"$set": {"expires_at": iso(datetime.now(timezone.utc) + timedelta(hours=12))}})
    assert q["number"] in group(cons, "expiring")
    DB.quotations.update_one({"id": q["id"]}, {"$set": {"used_as_deal_at": iso(datetime.now(timezone.utc))}})
    assert q["number"] not in group(cons, "expiring")
