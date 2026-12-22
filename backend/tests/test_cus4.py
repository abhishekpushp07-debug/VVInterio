# CUS4 — accountant month pack + staff-tapped WhatsApp (REQ-1079..1087) on isolated tscheck-cus4 data
import hashlib
import io
import os
import random
import time
import zipfile
from datetime import timedelta
from urllib.parse import unquote

import pytest
import requests
from dotenv import dotenv_values
from pymongo import MongoClient

import sys
from dotenv import load_dotenv
load_dotenv("/app/backend/.env")
sys.path.insert(0, "/app/backend")
from cus2 import today_ist  # noqa: E402

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
API = f"{BASE_URL}/api"
NS = f"tscheck-cus4-{int(time.time()) % 100000}"
E = dotenv_values("/app/backend/.env")
DB = MongoClient(E["MONGO_URL"])[E["DB_NAME"]]
MONTH = today_ist().isoformat()[:7]
S = {}


def login(email):
    s = requests.Session()
    r = s.post(f"{API}/auth/login", json={"email": email, "password": "VVstudio#2026"})
    assert r.status_code == 200
    s.headers["Authorization"] = f"Bearer {r.json()['token']}"
    return s


@pytest.fixture(scope="module")
def owner():
    return login("owner@vvinterio.test")


def fam(s, k, mob=None):
    mob = mob or str(random.SystemRandom().choice([6, 7, 8, 9])) + "".join(random.SystemRandom().choice("0123456789") for _ in range(9))
    j = s.post(f"{API}/families", json={"name": f"{NS} {k}", "mobile": mob, "consent": True}).json()
    return j.get("id") or j["family"]["id"], mob


def fingerprint(ids):
    rows = DB.payments.find({"id": {"$in": ids}}, {"_id": 0, "id": 1, "pdf_hash": 1, "amount": 1, "status": 1, "milestone_id": 1})
    return hashlib.sha256("".join(sorted(f"{p['id']}{p.get('pdf_hash')}{p['amount']}{p['status']}{p.get('milestone_id')}" for p in rows)).encode()).hexdigest()


class TestCUS4:
    def test_seed(self, owner):
        S["ids"] = [p["id"] for p in DB.payments.find({}, {"_id": 0, "id": 1})]
        S["fp"] = fingerprint(S["ids"])
        fid, mob = fam(owner, "Asha Rao")
        y = (today_ist() - timedelta(days=2)).isoformat()
        d = owner.put(f"{API}/cus2/families/{fid}/deal", json={"value": 118000, "milestones": [{"name": "Booking", "amount": 118000, "due": y}]}).json()["deal"]
        pays = [owner.post(f"{API}/cus2/families/{fid}/payments", json={"date": today_ist().isoformat(), "amount": a, "mode": "UPI", "received_by": "T", "gst_pct": 18}).json()
                for a in (47200, 23600)]
        c = owner.post(f"{API}/cus2/payments/{pays[1]['id']}/cancel", json={"reason": "tscheck wrong amount"})
        assert c.status_code == 200
        S.update(fid=fid, mob=mob, ms=d["milestones"][0]["id"], pay=pays[0], cancelled=pays[1])

    def test_month_pack_exact(self, owner):
        for _ in range(4):  # other test workers may add receipts meanwhile: keep the run whose screen did not move
            g = owner.get(f"{API}/cus3/gst", params={"month": MONTH}).json()
            t = time.time()
            r = owner.get("http://localhost:8001/api/cus4/pack.zip", params={"month": MONTH}, timeout=180)  # TST1: the ~690 MB month pack takes ~60 s, over the preview ingress limit; the rule is about the pack
            csv_now = owner.get(f"{API}/cus3/gst.csv", params={"month": MONTH}).content.decode("utf-8")
            stable = owner.get(f"{API}/cus3/gst", params={"month": MONTH}).json() == g
            if stable:
                break
        print("pack seconds", round(time.time() - t, 1), "bytes", len(r.content))
        assert r.status_code == 200 and f"VV-Accounts-{MONTH}.zip" in r.headers["content-disposition"]
        z = zipfile.ZipFile(io.BytesIO(r.content))
        names = z.namelist()
        rec = [n for n in names if n.startswith("receipts/")]
        can = [n for n in names if n.startswith("cancelled/")]
        summ = z.read("summary.txt").decode("utf-8")  # REL3: receipts whose PDF isn't stored are listed in summary.txt, not packed
        miss = next((ln.split(": ", 1)[1].split(", ") for ln in summ.splitlines() if ln.startswith("Receipt PDFs not stored yet")), [])
        if stable:
            assert len(rec) + len(can) + len(miss) == g["summary"]["receipts"] + len(g["cancelled"])
        assert f"cancelled/{S['cancelled']['receipt_no']}.pdf" in can and f"receipts/{S['pay']['receipt_no']}.pdf" in rec
        bad = 0
        where = {n.split("/")[1][:-4]: n for n in rec + can}
        for p in DB.payments.find({"receipt_no": {"$in": list(where)}}, {"_id": 0, "receipt_no": 1, "pdf_hash": 1}):
            bad += hashlib.sha256(z.read(where[p["receipt_no"]])).hexdigest() != p["pdf_hash"]
        assert bad == 0, bad  # Pack.Exact: frozen bytes
        zcsv = z.read(f"VV-GST-{MONTH}.csv").decode("utf-8")
        assert sorted(line.split(",")[0] for line in zcsv.splitlines()[1:]) == sorted([n.split("/")[1][:-4] for n in rec + can] + miss)  # pack is one snapshot
        if stable:
            assert zcsv == csv_now
        nrec = sum(1 for line in zcsv.splitlines()[1:] if ",Cancelled" not in line)  # REL3: the counts include receipts listed as "not stored yet"
        assert f"Receipts (received): {nrec}" in summ and f"see cancelled/): {len(zcsv.splitlines()) - 1 - nrec}" in summ
        if not stable:
            return
        for k in ("received", "taxable", "gst"):
            assert g["summary_label"][k] in summ, (k, summ)
        assert f"Receipts (received): {g['summary']['receipts']}" in summ and f"Cancelled receipts (not counted, see cancelled/): {len(g['cancelled'])}" in summ

    def test_empty_month(self, owner):
        r = owner.get(f"{API}/cus4/pack.zip", params={"month": "2019-01"})
        assert r.status_code == 404 and "No receipts this month" in r.text

    def test_reminder_link_and_timeline(self, owner):
        st = owner.get(f"{API}/cus4/families/{S['fid']}/whatsapp").json()
        assert (st["ok"], st["message"]) == (True, None)
        r = owner.post(f"{API}/cus4/families/{S['fid']}/whatsapp/reminder", json={"milestone_id": S["ms"]})
        assert r.status_code == 200, r.text
        j = r.json()
        assert j["url"].startswith(f"https://wa.me/91{S['mob']}?text=")
        msg = unquote(j["url"].split("?text=", 1)[1])
        due = (today_ist() - timedelta(days=2)).strftime("%-d %b %Y")
        assert "Asha Rao" in msg and "Booking" in msg and "₹70,800" in msg and f"was due on {due}" in msg and "नमस्ते" in msg, msg
        tl = owner.get(f"{API}/families/{S['fid']}").text
        assert "Reminder opened in WhatsApp (Booking, ₹70,800)" in tl

    def test_receipt_share_private_link(self, owner):
        r = owner.post(f"{API}/cus4/payments/{S['pay']['id']}/share")
        assert r.status_code == 200, r.text
        j = r.json()
        link = j["link"]
        assert S["pay"]["receipt_no"] in unquote(j["url"]) and link in unquote(j["url"]) and "/api/cus4/r/" in link
        anon = requests.get(link)
        stored = DB.payments.find_one({"id": S["pay"]["id"]})["pdf_hash"]
        assert anon.status_code == 200 and anon.headers["content-type"] == "application/pdf" and hashlib.sha256(anon.content).hexdigest() == stored
        assert "noindex" in anon.headers.get("x-robots-tag", "") and "no-store" in anon.headers.get("cache-control", "")
        assert requests.get(link + "x").status_code == 410 and requests.get(f"{API}/cus4/r/").status_code in (404, 405)
        assert "Receipt shared on WhatsApp" in owner.get(f"{API}/families/{S['fid']}").text
        sh = owner.get(f"{API}/cus4/payments/{S['pay']['id']}/shares").json()["shares"]
        assert sh[0]["active"] and "token" not in sh[0]
        rv = owner.post(f"{API}/cus4/payments/{S['pay']['id']}/shares/{sh[0]['id']}/revoke")
        assert rv.status_code == 200 and not rv.json()["shares"][0]["active"]
        assert requests.get(link).status_code == 410
        # expiry (simulated): a fresh link pushed past 7 days is refused
        j2 = owner.post(f"{API}/cus4/payments/{S['pay']['id']}/share").json()
        assert requests.get(j2["link"]).status_code == 200
        DB.receipt_shares.update_one({"id": j2["share"]["id"]}, {"$set": {"expires_at": "2000-01-01T00:00:00+00:00"}})
        assert requests.get(j2["link"]).status_code == 410
        assert owner.post(f"{API}/cus4/payments/{S['cancelled']['id']}/share").status_code == 400

    def test_share_link_not_public(self):
        o = requests.get(f"{API}/openapi.json").json()["paths"]
        assert not [k for k in o if "/cus4/r/" in k]
        assert "/api/cus4" not in requests.get(f"{API}/public/sitemap.xml").text

    def test_no_mobile_disables(self, owner):
        fid, _ = fam(owner, "no mobile")
        DB.projects.update_one({"id": fid}, {"$set": {"family.mobile": "12345", "mobile": None}})
        owner.put(f"{API}/cus2/families/{fid}/deal", json={"value": 1000, "milestones": [{"name": "All", "pct": 100, "due": today_ist().isoformat()}]})
        p = owner.post(f"{API}/cus2/families/{fid}/payments", json={"date": today_ist().isoformat(), "amount": 100, "mode": "Cash", "received_by": "T"}).json()
        st = owner.get(f"{API}/cus4/families/{fid}/whatsapp").json()
        assert (st["ok"], st["message"]) == (False, "Add a mobile number first")
        for r in (owner.post(f"{API}/cus4/families/{fid}/whatsapp/reminder", json={}), owner.post(f"{API}/cus4/payments/{p['id']}/share")):
            assert r.status_code == 400 and "Add a mobile number first" in r.text
        row = next(x for x in owner.get(f"{API}/cus3/collections").json()["rows"] if x["family_id"] == fid)
        assert row["mobile_ok"] is False

    @pytest.mark.parametrize("email", ["designer@vvinterio.test", "frontdesk@vvinterio.test", "estimator@vvinterio.test"])
    def test_other_roles_403(self, email):
        s = login(email)
        pid = S["pay"]["id"]
        for m, p in (("get", f"/cus4/pack.zip?month={MONTH}"), ("get", f"/cus4/families/{S['fid']}/whatsapp"), ("post", f"/cus4/families/{S['fid']}/whatsapp/reminder"),
                     ("post", f"/cus4/payments/{pid}/share"), ("get", f"/cus4/payments/{pid}/shares"), ("post", f"/cus4/payments/{pid}/shares/x/revoke")):
            assert getattr(s, m)(f"{API}{p}", **({"json": {}} if m == "post" else {})).status_code == 403, (email, p)

    def test_consultant_allowed(self):
        assert login("consultant@vvinterio.test").get(f"{API}/cus4/families/{S['fid']}/whatsapp").status_code == 200

    def test_receipts_unchanged(self):
        # every receipt that existed before this run keeps its bytes hash, amount, status and milestone
        assert fingerprint(S["ids"]) == S["fp"]
