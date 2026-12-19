# CUS3b — India-time figures + first-come-first-served allocation of untagged payments (display only)
import os
import random
import sys
import time
from datetime import date, datetime, timedelta, timezone

import pytest
import requests
from dotenv import load_dotenv

sys.path.insert(0, "/app/backend")
load_dotenv("/app/backend/.env")
from cus2 import allocate, today_ist  # noqa: E402

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
API = f"{BASE_URL}/api"
NS = f"tscheck-cus3b-{int(time.time()) % 100000}"


def M(i, amount, due):
    return {"id": f"m{i}", "name": f"M{i}", "amount": amount, "due": due}


class TestIndiaTime:
    def test_0030_ist_is_next_day(self):
        assert today_ist(datetime(2026, 12, 15, 19, 0, tzinfo=timezone.utc)) == date(2026, 12, 16)  # 00:30 IST
        assert today_ist(datetime(2026, 12, 15, 18, 29, tzinfo=timezone.utc)) == date(2026, 12, 15)  # 23:59 IST
        assert today_ist(datetime(2026, 12, 31, 19, 0, tzinfo=timezone.utc)).isoformat()[:7] == "2027-01"  # month boundary

    def test_overdue_flips_at_ist_midnight(self):
        ms = [M(1, 100000, "2026-12-15")]
        utc_19 = today_ist(datetime(2026, 12, 15, 19, 0, tzinfo=timezone.utc)).isoformat()
        utc_18 = today_ist(datetime(2026, 12, 15, 18, 0, tzinfo=timezone.utc)).isoformat()
        assert allocate(ms, [], utc_19)[0]["overdue"] is True  # 00:30 IST on the 16th: due 15th is overdue
        assert allocate(ms, [], utc_18)[0]["overdue"] is False  # 23:30 IST on the 15th: due today, not overdue
        assert date(2026, 12, 15).isoformat() < utc_19 and utc_19 != datetime(2026, 12, 15, 19, tzinfo=timezone.utc).date().isoformat()


class TestAllocation:
    def test_brief_example(self):
        out = allocate([M(1, 11800000, "2026-12-01")], [{"amount": 9440000, "milestone_id": None}], "2026-12-16")
        assert (out[0]["paid"], out[0]["due_left"], out[0]["overdue"]) == (9440000, 2360000, True)  # overdue ₹23,600

    def test_fcfs_by_due_and_explicit_stays(self):
        ms = [M(1, 50000, "2026-12-20"), M(2, 30000, "2026-12-01"), M(3, 40000, None)]
        live = [{"amount": 10000, "milestone_id": "m1"}, {"amount": 45000, "milestone_id": None}]
        a = {m["id"]: m for m in allocate(ms, live, "2026-12-16")}
        assert a["m2"]["paid"] == 30000 and a["m2"]["due_left"] == 0  # earliest due filled first
        assert a["m1"]["paid"] == 10000 + 15000 and a["m1"]["due_left"] == 25000  # explicit stays + rest of the pool
        assert a["m3"]["paid"] == 0  # no due date = last
        assert [m["id"] for m in allocate(ms, live, "2026-12-16")] == ["m1", "m2", "m3"]  # plan order kept for display

    def test_unknown_milestone_id_counts_as_untagged_and_excess_kept(self):
        out = allocate([M(1, 1000, "2026-12-01")], [{"amount": 5000, "milestone_id": "gone"}], "2026-12-16")
        assert out[0]["due_left"] == 0 and out[0]["paid"] == 1000


@pytest.fixture(scope="module")
def owner():
    s = requests.Session()
    r = s.post(f"{API}/auth/login", json={"email": "owner@vvinterio.test", "password": "VVstudio#2026"})
    s.headers["Authorization"] = f"Bearer {r.json()['token']}"
    return s


class TestApi:
    def test_family_payments_and_collections_agree(self, owner):
        for _ in range(5):  # QA1 (isolation): a random mobile can collide with an existing test family (409) — draw again
            mob = str(random.SystemRandom().choice([6, 7, 8, 9])) + "".join(random.SystemRandom().choice("0123456789") for _ in range(9))
            fid = owner.post(f"{API}/families", json={"name": f"{NS} untagged", "mobile": mob, "consent": True}).json()
            if "error" not in fid:
                break
        fid = fid.get("id") or fid["family"]["id"]
        y = (today_ist() - timedelta(days=1)).isoformat()
        r = owner.put(f"{API}/cus2/families/{fid}/deal", json={"value": 118000, "milestones": [{"name": "Booking", "amount": 118000, "due": y}]})
        assert r.status_code == 200, r.text
        p = owner.post(f"{API}/cus2/families/{fid}/payments", json={"date": today_ist().isoformat(), "amount": 94400, "mode": "UPI", "received_by": "Test", "gst_pct": 18})
        assert p.status_code == 200, p.text
        m = owner.get(f"{API}/cus2/families/{fid}/money").json()
        ms = m["deal"]["milestones"][0]
        assert (ms["paid"], ms["due_left"], ms["overdue"]) == (9440000, 2360000, True)
        pay = next(x for x in m["payments"] if x["id"] == p.json()["id"])
        assert pay.get("milestone_id") in (None, "") and pay["amount"] == 9440000  # record not rewritten
        row = next(x for x in owner.get(f"{API}/cus3/collections").json()["rows"] if x["family_id"] == fid)
        assert row["overdue"] == 2360000 and row["next"]["amount"] == 2360000 and row["label"]["overdue"] == "₹23,600"

    def test_default_month_is_india_time(self, owner):
        assert owner.get(f"{API}/cus3/gst").json()["month"] == today_ist().isoformat()[:7]
        assert owner.get(f"{API}/cus3/collections").json()["today"] == today_ist().isoformat()
