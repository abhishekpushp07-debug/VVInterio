# CUS3 — Collections view + GST summary (REQ-1065..1073) on isolated tscheck-cus3 data; read-only figures
import csv
import hashlib
import io
import json
import os
import random
import time
from datetime import date, timedelta

import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
API = f"{BASE_URL}/api"
NS = f"tscheck-cus3-{int(time.time()) % 100000}"
TODAY = date.today()
D = lambda n: (TODAY + timedelta(days=n)).isoformat()  # noqa: E731
S = {}
START = __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat()


def login(email):
    s = requests.Session()
    r = s.post(f"{API}/auth/login", json={"email": email, "password": "VVstudio#2026"})
    assert r.status_code == 200, email
    s.headers["Authorization"] = f"Bearer {r.json()['token']}"
    return s


@pytest.fixture(scope="module")
def owner():
    return login("owner@vvinterio.test")


def fam(s, k):
    mob = str(random.SystemRandom().choice([6, 7, 8, 9])) + "".join(random.SystemRandom().choice("0123456789") for _ in range(9))
    r = s.post(f"{API}/families", json={"name": f"{NS} {k}", "mobile": mob, "consent": True})
    assert r.status_code in (200, 201), r.text
    return r.json().get("id") or r.json()["family"]["id"]


def deal(s, fid, value, miles, **kw):
    r = s.put(f"{API}/cus2/families/{fid}/deal", json={"value": value, "milestones": miles, **kw})
    assert r.status_code == 200, r.text
    return r.json()["deal"]


def pay(s, fid, amount, **kw):
    r = s.post(f"{API}/cus2/families/{fid}/payments", json={"date": TODAY.isoformat(), "amount": amount, "mode": "UPI", "received_by": "Test", **kw})
    assert r.status_code == 200, r.text
    return r.json()["id"]


def payments_fingerprint(ids=None):
    # parallel-safe: fingerprints the records that existed when the test started (other workers only ADD records)
    from dotenv import dotenv_values
    from pymongo import MongoClient
    e = dotenv_values("/app/backend/.env")
    dbx = MongoClient(e["MONGO_URL"])[e["DB_NAME"]]
    if ids is None:  # records older than this test module (other workers only touch records they create)
        old = list(dbx.payments.find({"created_at": {"$lt": START}}, {"id": 1, "family_id": 1}))
        return [p["id"] for p in old], [d["family_id"] for d in dbx.deals.find({"family_id": {"$in": list({p["family_id"] for p in old})}}, {"family_id": 1})]
    docs = sorted((json.dumps(d, sort_keys=True, default=str) for d in dbx.payments.find({"id": {"$in": ids[0]}}, {"_id": 0})))
    deals = sorted((json.dumps(d, sort_keys=True, default=str) for d in dbx.deals.find({"family_id": {"$in": ids[1]}}, {"_id": 0})))
    return hashlib.sha256("".join(docs + deals).encode()).hexdigest()


class TestCUS3:
    def test_setup_fixtures(self, owner):
        # A: overdue — Booking ₹20,000 due yesterday, paid ₹5,000 → overdue ₹15,000; next due Booking
        a = fam(owner, "A overdue")
        d = deal(owner, a, 200000, [{"name": "Booking", "amount": 20000, "due": D(-1)}, {"name": "Design", "amount": 80000, "due": D(30)}, {"name": "Handover", "amount": 100000, "due": D(60)}])
        pay(owner, a, 5000, milestone_id=d["milestones"][0]["id"], gst_pct=18)
        # B: fully paid ₹1,00,000 (GST ₹18,000 included in the second payment)
        b = fam(owner, "B paid")
        d = deal(owner, b, 100000, [{"name": "All", "pct": 100, "due": D(-5)}])
        pay(owner, b, 40000, milestone_id=d["milestones"][0]["id"])
        pay(owner, b, 60000, milestone_id=d["milestones"][0]["id"], gst=9152.54)
        # C: due in 3 days, plus one cancelled receipt
        c = fam(owner, "C soon")
        d = deal(owner, c, 50000, [{"name": "Advance", "amount": 50000, "due": D(3)}], discount=0, gst_pct=18)
        x = pay(owner, c, 11800, gst_pct=18)
        assert owner.post(f"{API}/cus2/payments/{x}/cancel", json={"reason": "tscheck cancel"}).status_code == 200
        S.update(a=a, b=b, c=c)

    def test_collections_matches_family_payments_exactly(self, owner):
        r = owner.get(f"{API}/cus3/collections")
        assert r.status_code == 200
        rows = {x["family_id"]: x for x in r.json()["rows"]}
        mism = []
        for fid, x in rows.items():
            m = owner.get(f"{API}/cus2/families/{fid}/money").json()
            ms = m["deal"]["milestones"]
            nxt = next(({"name": x["name"], "due": x.get("due"), "amount": x["due_left"], "overdue": x["overdue"]} for x in ms if x["due_left"]), None)
            want = {"total": m["total"], "paid": m["paid"], "balance": m["balance"], "overdue": sum(x["due_left"] for x in ms if x["overdue"]), "next": nxt}
            got = {k: x[k] for k in want}
            if got != want:
                mism.append((x["ref"], got, want))
        assert not mism, mism[:3]
        S["rows"] = rows
        print("families compared:", len(rows), "mismatches: 0")

    def test_fixture_rows(self):
        a, b, c = (S["rows"][S[k]] for k in "abc")
        assert (a["total"], a["paid"], a["balance"], a["overdue"]) == (20000000, 500000, 19500000, 1500000)
        assert a["next"]["name"] == "Booking" and a["next"]["amount"] == 1500000 and a["next"]["overdue"] and not a["due_7"]
        assert b["fully_paid"] and b["balance"] == 0 and b["overdue"] == 0 and b["next"] is None
        assert c["due_7"] and c["paid"] == 0 and c["total"] == 5900000 and c["label"]["balance"] == "₹59,000"

    def test_totals_add_up(self, owner):
        j = owner.get(f"{API}/cus3/collections").json()
        rows, t = j["rows"], j["totals"]
        assert t["deals"] == sum(r["total"] for r in rows) and t["collected"] == sum(r["paid"] for r in rows)
        assert t["balance"] == sum(max(0, r["balance"]) for r in rows) and t["overdue"] == sum(r["overdue"] for r in rows)
        assert t["month"] >= 500000 + 10000000
        assert j["counts"]["overdue"] >= 1 and j["counts"]["due_7"] >= 1 and j["counts"]["fully_paid"] >= 1

    def test_gst_summary_and_csv(self, owner):
        m = TODAY.isoformat()[:7]
        for _ in range(5):  # other workers add receipts meanwhile: keep a window where the summary did not move
            g = owner.get(f"{API}/cus3/gst", params={"month": m}).json()
            r = owner.get(f"{API}/cus3/gst.csv", params={"month": m})
            if owner.get(f"{API}/cus3/gst", params={"month": m}).json() == g:
                break
        mine = [x for x in g["receipts"] if x["family"].startswith(NS)]
        assert len(mine) == 3
        five = next(x for x in mine if x["amount"] == 500000)
        assert (five["taxable"], five["gst"], five["rule"]) == (423729, 76271, "inclusive")  # ₹5,000 incl. 18%
        assert [x for x in g["cancelled"] if x["family"].startswith(NS)][0]["status"] == "Cancelled"
        ok = [x for x in g["receipts"]]
        withg = [x for x in ok if x["gst"] is not None]
        s = g["summary"]
        assert s["receipts"] == len(ok) and s["received"] == sum(x["amount"] for x in ok)
        assert s["taxable"] == sum(x["taxable"] for x in withg) and s["gst"] == sum(x["gst"] for x in withg)
        assert r.status_code == 200 and r.headers["content-type"].startswith("text/csv") and f"VV-GST-{m}.csv" in r.headers["content-disposition"]
        rows = list(csv.DictReader(io.StringIO(r.content.decode("utf-8-sig"))))
        rec = [x for x in rows if x["Status"] == "Received"]
        paise = lambda v: round(float(v) * 100) if v else 0  # noqa: E731
        assert len(rec) == s["receipts"] and sum(paise(x["Amount (INR)"]) for x in rec) == s["received"]
        assert sum(paise(x["Taxable (INR)"]) for x in rec if x["GST (INR)"]) == s["taxable"] and sum(paise(x["GST (INR)"]) for x in rec) == s["gst"]
        assert len(rows) == len(ok) + len(g["cancelled"])

    def test_old_rule_receipts_as_stored(self, owner):
        from dotenv import dotenv_values
        from pymongo import MongoClient
        e = dotenv_values("/app/backend/.env")
        dbx = MongoClient(e["MONGO_URL"])[e["DB_NAME"]]
        old = dbx.payments.find_one({"gst": {"$ne": None}, "taxable": {"$exists": False}, "status": "Received"})
        if not old:
            pytest.skip("no old-rule receipt")
        g = owner.get(f"{API}/cus3/gst", params={"month": old["date"][:7]}).json()
        x = next(x for x in g["receipts"] if x["id"] == old["id"])
        assert (x["amount"], x["taxable"], x["gst"]) == (old["amount"], old["amount"], old["gst"]) and x["rule"].startswith("on top")

    def test_read_only(self, owner):
        ids = payments_fingerprint()
        before = payments_fingerprint(ids)
        for _ in range(2):
            owner.get(f"{API}/cus3/collections")
            owner.get(f"{API}/cus3/gst")
            owner.get(f"{API}/cus3/gst.csv", params={"month": TODAY.isoformat()[:7]})
        assert payments_fingerprint(ids) == before

    @pytest.mark.parametrize("email", ["frontdesk@vvinterio.test", "designer@vvinterio.test", "estimator@vvinterio.test", "publisher@vvinterio.test"])
    def test_other_roles_403(self, email):
        s = login(email)
        for p in ("/cus3/collections", "/cus3/gst", f"/cus3/gst.csv?month={TODAY.isoformat()[:7]}"):
            assert s.get(f"{API}{p}").status_code == 403, (email, p)

    def test_consultant_allowed_and_anon_401(self):
        s = login("consultant@vvinterio.test")
        assert s.get(f"{API}/cus3/collections").status_code == 200
        assert requests.get(f"{API}/cus3/collections").status_code == 401

    def test_bad_month_rejected(self, owner):
        assert owner.get(f"{API}/cus3/gst", params={"month": "2026-13"}).status_code == 422
        assert owner.get(f"{API}/cus3/gst.csv").status_code == 422

    def test_speed(self, owner):
        t = time.time()
        owner.get(f"{API}/cus3/collections")
        assert time.time() - t < 1.5
