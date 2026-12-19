# CUS5 — reminder history, studio WhatsApp details, payment thank-you, empty-month picker (tscheck-cus5 data)
import os
import random
import sys
import time
from datetime import datetime, timedelta, timezone
from urllib.parse import unquote

import pytest
import requests
from dotenv import dotenv_values, load_dotenv
from pymongo import MongoClient

load_dotenv("/app/backend/.env")
sys.path.insert(0, "/app/backend")
from cus2 import today_ist  # noqa: E402

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
API = f"{BASE_URL}/api"
NS = f"tscheck-cus5-{int(time.time()) % 100000}"
E = dotenv_values("/app/backend/.env")
DB = MongoClient(E["MONGO_URL"])[E["DB_NAME"]]
S = {}


def login(email):
    s = requests.Session()
    s.headers["Authorization"] = "Bearer " + s.post(f"{API}/auth/login", json={"email": email, "password": "VVstudio#2026"}).json()["token"]
    return s


@pytest.fixture(scope="module")
def owner():
    s = login("owner@vvinterio.test")
    before = s.get(f"{API}/cus2/settings").json()
    yield s
    keep = {k: before.get(k) for k in ("legal_name", "address", "gstin", "receipt_prefix", "terms")}
    s.put(f"{API}/cus2/settings", json={**keep, "milestones": [{"name": m["name"], "pct": m["pct"]} for m in before["milestones"]],
                                         "studio_phone": before.get("studio_phone") or "", "sign_off": before.get("sign_off") or ""})


def put_settings(s, **kw):
    b = s.get(f"{API}/cus2/settings").json()
    body = {k: b.get(k) for k in ("legal_name", "address", "gstin", "receipt_prefix", "terms")}
    body["milestones"] = [{"name": m["name"], "pct": m["pct"]} for m in b["milestones"]]
    return s.put(f"{API}/cus2/settings", json={**body, **kw})


class TestCUS5:
    def test_seed(self, owner):
        mob = "9" + "".join(random.SystemRandom().choice("0123456789") for _ in range(9))
        j = owner.post(f"{API}/families", json={"name": f"{NS} Kavya", "mobile": mob, "consent": True}).json()
        fid = j.get("id") or j["family"]["id"]
        d = owner.put(f"{API}/cus2/families/{fid}/deal", json={"value": 100000, "milestones": [{"name": "Booking", "amount": 100000, "due": (today_ist() - timedelta(days=1)).isoformat()}]}).json()["deal"]
        S.update(fid=fid, ms=d["milestones"][0]["id"])

    def test_studio_phone_and_sign_off_in_messages(self, owner):
        assert put_settings(owner, studio_phone="12345", sign_off="x").status_code == 400
        assert put_settings(owner, studio_phone="98765 43210", sign_off="Warm regards, Team VV Interio").status_code == 200
        r = owner.post(f"{API}/cus4/families/{S['fid']}/whatsapp/reminder", json={"milestone_id": S["ms"]}).json()
        msg = unquote(r["url"].split("?text=", 1)[1])
        assert "98765 43210" in msg and msg.rstrip().endswith("Warm regards, Team VV Interio")
        assert owner.get(f"{API}/cus4/families/{S['fid']}/whatsapp").json()["phone_missing"] is False

    def test_reminder_history(self, owner):
        st = owner.get(f"{API}/cus4/families/{S['fid']}/whatsapp").json()
        at = st["reminders"][S["ms"]]
        assert datetime.fromisoformat(at) > datetime.now(timezone.utc) - timedelta(minutes=5) and st["last_at"] == at
        DB.wa_reminders.update_many({"family_id": S["fid"]}, {"$set": {"at": (datetime.now(timezone.utc) - timedelta(days=3)).isoformat()}})
        row = next(x for x in owner.get(f"{API}/cus3/collections").json()["rows"] if x["family_id"] == S["fid"])
        assert row["last_reminded"][:10] == (datetime.now(timezone.utc) - timedelta(days=3)).isoformat()[:10]

    def test_thank_you(self, owner):
        p = owner.post(f"{API}/cus2/families/{S['fid']}/payments", json={"date": today_ist().isoformat(), "amount": 59000, "mode": "UPI", "received_by": "T", "gst_pct": 18}).json()
        r = owner.post(f"{API}/cus4/payments/{p['id']}/thanks")
        assert r.status_code == 200, r.text
        j = r.json()
        msg = unquote(j["url"].split("?text=", 1)[1])
        assert "thank you! We have received your payment of ₹59,000" in msg and "धन्यवाद" in msg and j["link"] in msg and "Warm regards" in msg
        assert requests.get(j["link"]).status_code == 200 and j["share"]["active"]
        assert "Thank-you opened on WhatsApp" in owner.get(f"{API}/families/{S['fid']}").text
        assert owner.post(f"{API}/cus4/payments/{p['id']}/shares/{j['share']['id']}/revoke").status_code == 200
        assert requests.get(j["link"]).status_code == 410
        assert login("designer@vvinterio.test").post(f"{API}/cus4/payments/{p['id']}/thanks").status_code == 403

    def test_phone_missing_flag(self, owner):
        put_settings(owner, studio_phone="", sign_off="")
        st = owner.get(f"{API}/cus4/families/{S['fid']}/whatsapp").json()
        col = owner.get(f"{API}/cus3/collections").json()
        assert st["phone_missing"] == col["phone_missing"]

    def test_empty_month_pickable(self, owner):
        g = owner.get(f"{API}/cus3/gst").json()
        t = today_ist()
        assert len([m for m in g["months"] if m <= t.isoformat()[:7]]) >= 12
        empty = next(m for m in g["months"] if not owner.get(f"{API}/cus3/gst", params={"month": m}).json()["receipts"] + owner.get(f"{API}/cus3/gst", params={"month": m}).json()["cancelled"])
        assert owner.get(f"{API}/cus4/pack.zip", params={"month": empty}).status_code == 404
