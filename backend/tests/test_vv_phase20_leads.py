"""Cycle 10.2 · phase 20 Leads inbox (JRN-352–363, Q-407, Q-408). TEST data cleaned up by id."""
import random
import sys
import uuid
from datetime import date, datetime, timedelta, timezone

sys.path[:0] = ["/app/backend", "/app/backend/tests"]
import bcrypt
import pytest
import requests
from smoke_api import A, call, login
from p7_fixture import db

LOCAL = "http://localhost:8001/api"
IST = timezone(timedelta(hours=5, minutes=30))
made = {"leads": [], "families": [], "users": []}


def phone():
    return "97" + "".join(random.SystemRandom().choice("0123456789") for _ in range(8))


def today():
    return datetime.now(IST).date()


@pytest.fixture(scope="module")
def tok():
    uid = "test-c2-" + uuid.uuid4().hex[:8]
    db.users.insert_one({"id": uid, "name": "TEST Consultant Two", "first_name": "TEST", "email": f"{uid}@vvinterio.test", "role": "Consultant", "branch": "Main showroom",
                         "active": True, "password_hash": bcrypt.hashpw(__import__("dotenv").dotenv_values("/app/backend/.env")["SEED_STAFF_PASSWORD"].encode(), bcrypt.gensalt()).decode(), "created_at": datetime.now(timezone.utc).isoformat()})
    made["users"].append(uid)
    t = {r: login(f"{r}@vvinterio.test") for r in ("owner", "consultant", "frontdesk", "designer")}
    t["c2"] = login(f"{uid}@vvinterio.test")
    t["rohan"] = db.users.find_one({"email": "consultant@vvinterio.test"})["id"]
    t["c2_id"] = uid
    assert all(t[k] for k in ("owner", "consultant", "frontdesk", "c2"))
    yield t
    ids = made["leads"]
    db.enquiries.delete_many({"id": {"$in": ids}})
    db.lead_audit.delete_many({"lead_id": {"$in": ids}})
    db.outbox.delete_many({"$or": [{"lead_id": {"$in": ids}}, {"subject": {"$regex": "^New website enquiry — TEST P20"}}]})
    db.projects.delete_many({"id": {"$in": made["families"]}})
    db.users.delete_many({"id": {"$in": made["users"]}})
    db.sessions.delete_many({"user_id": {"$in": made["users"]}})


def new_lead(tok, who="owner", **kw):
    body = {"name": "TEST P20 " + uuid.uuid4().hex[:5], "phone": phone(), "source": "walk-in", **kw}
    s, d = call("POST", "/leads", body, tok[who])
    assert s == 200, d
    made["leads"].append(d["id"])
    return d


def test_migration_no_loss_and_estimate_link(tok):
    s, d = call("GET", "/leads/migration", token=tok["owner"])
    assert s == 200 and d["runs"] and all(r["before"] == r["after"] for r in d["runs"])
    assert db.enquiries.count_documents({}) == db.enquiries.count_documents({"lead_v": 1}) == d["count"]
    calc = db.enquiries.find_one({"estimate_id": {"$ne": None}, "lead_source": "calculator"})
    assert calc and calc["estimate_ref"] and calc["history"][0]["kind"] == "created"
    row = next(x for x in call("GET", "/leads", token=tok["owner"])[1]["leads"] if x["id"] == calc["id"])
    assert row["estimate_ref"] == calc["estimate_ref"] and row["source"] == "calculator"
    assert call("GET", "/leads/migration", token=tok["consultant"])[0] == 403


def test_jrn352_website_enquiry_row(tok):
    r = requests.post(f"{LOCAL}/public/enquiry", json={"name": "TEST P20 Resident", "phone": phone(), "society": "Green Meadows", "flat": "C-1102", "visit_type": "site"},
                      headers={"X-Forwarded-For": f"10.20.{random.randint(1, 250)}.9"}, timeout=30)
    assert r.status_code == 200
    made["leads"].append(r.json()["id"])
    row = next(x for x in call("GET", "/leads", token=tok["owner"])[1]["leads"] if x["id"] == r.json()["id"])
    assert (row["source"], row["society"], row["flat"], row["visit_type"], row["stage"]) == ("website", "Green Meadows", "C-1102", "site", "New")
    assert row["timer"] and "IST" in row["timer"]["due_label"] and row["created_label"].endswith("IST")


def test_jrn354_walkin_needs_mobile(tok):
    s, d = call("POST", "/leads", {"name": "TEST P20 NoMobile", "phone": "", "source": "walk-in"}, tok["frontdesk"])
    assert s == 400 and d["error"]["message"] == "Enter a 10-digit mobile number"
    assert call("POST", "/leads", {"name": "TEST P20 Bad", "phone": "12345", "source": "phone"}, tok["frontdesk"])[0] == 400
    x = new_lead(tok, "frontdesk")
    assert x["source"] == "walk-in" and x["stage"] == "New"
    assert call("POST", "/leads", {"name": "TEST P20 X", "phone": phone()}, tok["designer"])[0] == 403


def test_jrn355_duplicate_and_merge_keeps_both_histories(tok):
    p = phone()
    a = new_lead(tok, phone=p, source="phone")
    call("POST", f"/leads/{a['id']}/notes", {"text": "first lead note"}, tok["owner"])
    b = new_lead(tok, phone=p)
    assert b["possible_duplicate"] and [d["id"] for d in b["duplicates"]] == [a["id"]]
    s, m = call("POST", f"/leads/{b['id']}/merge", {"other_id": a["id"]}, tok["owner"])
    assert s == 200
    texts = [h["text"] for h in m["history"]]
    assert any(t.startswith(f"[{a['ref']}] Lead added (Phone)") for t in texts) and any("Merged duplicate lead" in t for t in texts)
    assert any(n["text"] == "first lead note" for n in m["notes"])
    old = db.enquiries.find_one({"id": a["id"]})
    assert old["merged_into"] == b["id"] and any("Merged into" in h["text"] for h in old["history"]) and any(h["text"].startswith("Note:") for h in old["history"])
    assert a["id"] not in [x["id"] for x in call("GET", "/leads", token=tok["owner"])[1]["leads"]]
    other = new_lead(tok)
    assert call("POST", f"/leads/{b['id']}/merge", {"other_id": other["id"]}, tok["owner"])[0] == 400


def test_jrn356_assign_and_call_log_tomorrow(tok):
    x = new_lead(tok, source="phone")
    assert x["timer"]
    s, d = call("PATCH", f"/leads/{x['id']}", {"assigned_to": tok["rohan"]}, tok["owner"])
    assert s == 200 and d["assigned_name"] == "Rohan Mehta" and d["history"][0]["text"] == "Assigned to Rohan Mehta"
    tmr = (today() + timedelta(days=1)).isoformat()
    s, d = call("POST", f"/leads/{x['id']}/calls", {"outcome": "No answer", "duration_min": 0, "next_step": "Try again tomorrow", "follow_up": tmr}, tok["consultant"])
    assert s == 200 and d["calls"][-1]["outcome"] == "No answer" and d["follow_up"] == tmr and d["timer"] is None and d["stage"] == "New"
    assert any(h["kind"] == "call" for h in d["history"])
    assert call("POST", f"/leads/{x['id']}/calls", {"outcome": "Maybe"}, tok["consultant"])[0] == 400
    s, d = call("POST", f"/leads/{x['id']}/calls", {"outcome": "Connected", "duration_min": 6, "next_step": "Visit"}, tok["consultant"])
    assert d["stage"] == "Contacted"
    td = call("PATCH", f"/leads/{x['id']}", {"follow_up": today().isoformat()}, tok["consultant"])[1]
    assert td["due_today"] and x["id"] in [r["id"] for r in call("GET", "/leads?today=true", token=tok["consultant"])[1]["leads"]]


def test_jrn357_overdue(tok):
    x = new_lead(tok)
    d = call("PATCH", f"/leads/{x['id']}", {"follow_up": (today() - timedelta(days=1)).isoformat()}, tok["owner"])[1]
    assert d["overdue"]
    r = call("GET", "/leads?overdue=true", token=tok["owner"])[1]
    assert x["id"] in [y["id"] for y in r["leads"]] and r["tiles"]["overdue"] >= 1
    assert call("PATCH", f"/leads/{x['id']}", {"follow_up": "yesterday"}, tok["owner"])[0] == 400


def test_jrn358_lost_needs_reason(tok):
    x = new_lead(tok)
    s, d = call("PATCH", f"/leads/{x['id']}", {"stage": "Lost"}, tok["owner"])
    assert s == 400 and d["error"]["message"] == "Choose a lost reason"
    assert call("PATCH", f"/leads/{x['id']}", {"stage": "Lost", "lost_reason": "Too far"}, tok["owner"])[0] == 400
    s, d = call("PATCH", f"/leads/{x['id']}", {"stage": "Lost", "lost_reason": "Budget"}, tok["owner"])
    assert s == 200 and d["stage"] == "Lost" and d["lost_reason"] == "Budget"
    assert db.enquiries.find_one({"id": x["id"]})["status"] == "Closed"
    assert call("PATCH", f"/leads/{x['id']}", {"stage": "Sold"}, tok["owner"])[0] == 400


def test_jrn359_privacy_by_role(tok):
    x = new_lead(tok)
    call("PATCH", f"/leads/{x['id']}", {"assigned_to": tok["rohan"]}, tok["owner"])
    full = db.enquiries.find_one({"id": x["id"]})["phone"]
    c2 = call("GET", "/leads", token=tok["c2"])[1]["leads"]
    assert x["id"] not in [r["id"] for r in c2]
    assert call("GET", f"/leads/{x['id']}", token=tok["c2"])[0] == 403
    assert call("PATCH", f"/leads/{x['id']}", {"stage": "Contacted"}, tok["c2"])[0] == 403
    assert all(r["assigned_to"] in (None, tok["c2_id"]) for r in c2)
    assert all(r["phone_masked"] and "••••" in r["phone"] for r in c2 if r["assigned_to"] is None)
    assert call("GET", f"/leads/{x['id']}", token=tok["consultant"])[1]["phone"] == full
    assert call("GET", f"/leads/{x['id']}", token=tok["owner"])[1]["phone"] == full
    fd = call("GET", f"/leads/{x['id']}", token=tok["frontdesk"])[1]
    assert fd["phone"] == full[:2] + "••••" + full[-4:] and fd["can_reveal"]
    s, r = call("POST", f"/leads/{x['id']}/reveal", token=tok["frontdesk"])
    assert s == 200 and r["phone"] == full
    assert db.lead_audit.find_one({"lead_id": x["id"], "action": "show_number", "actor_role": "Front desk"})
    u = new_lead(tok)
    assert call("POST", f"/leads/{u['id']}/reveal", token=tok["c2"])[0] == 403
    assert call("GET", "/leads", token=tok["designer"])[0] == 403
    assert call("PATCH", f"/leads/{u['id']}", {"assigned_to": tok["rohan"]}, tok["c2"])[0] == 403
    assert call("PATCH", f"/leads/{u['id']}", {"assigned_to": tok["c2_id"]}, tok["c2"])[0] == 200


def test_jrn360_convert_to_family(tok):
    x = new_lead(tok, society="Green Meadows", flat="C-1102", visit_type="site")
    s, d = call("POST", f"/leads/{x['id']}/convert", token=tok["consultant"])
    assert s == 200 and d["created"], d
    made["families"].append(d["family_id"])
    f = db.projects.find_one({"id": d["family_id"]})
    assert f["family"]["mobile"] == db.enquiries.find_one({"id": x["id"]})["phone"] and f["family"]["name"] == x["name"]
    assert f["flats"][0]["label"] == "C-1102" and f["flats"][0]["project"]["name"] == "Green Meadows" and f["lead_id"] == x["id"]
    call("PATCH", f"/leads/{x['id']}", {"stage": "Selected"}, tok["owner"])
    s, again = call("POST", f"/leads/{x['id']}/convert", token=tok["owner"])
    assert not again["created"] and again["family_id"] == d["family_id"]
    lead = call("GET", f"/leads/{x['id']}", token=tok["owner"])[1]
    assert lead["family_id"] == d["family_id"] and lead["stage"] == "Selected"


def test_jrn361_template_to_outbox(tok):
    x = new_lead(tok)
    s, d = call("POST", f"/leads/{x['id']}/message", {"template": "callback"}, tok["owner"])
    assert s == 200 and d["outbox"] == "test outbox only"
    o = db.outbox.find_one({"lead_id": x["id"]})
    assert o and x["name"].split()[0] in o["body"] and o["status"] == "Not sent (outbox only)"
    assert call("POST", f"/leads/{x['id']}/message", {"template": "spam"}, tok["owner"])[0] == 400


def test_jrn362_csv_owner_only(tok):
    x = new_lead(tok)
    full = db.enquiries.find_one({"id": x["id"]})["phone"]
    r = requests.get(f"{A}/leads/export.csv", headers={"Authorization": "Bearer " + tok["owner"]}, timeout=60)
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/csv") and x["ref"] in r.text and full not in r.text
    assert full in requests.get(f"{A}/leads/export.csv?masked=false", headers={"Authorization": "Bearer " + tok["owner"]}, timeout=60).text
    for who in ("consultant", "frontdesk"):
        assert requests.get(f"{A}/leads/export.csv", headers={"Authorization": "Bearer " + tok[who]}, timeout=60).status_code == 403


def test_jrn363_score_tiles_audit_bulk(tok):
    d = call("GET", "/leads", token=tok["owner"])[1]
    assert set(d["tiles"]) >= {"new", "overdue", "visits_this_week", "won_this_month"} and "Hot" in d["score_rule"]
    assert all(r["score_band"] in ("Hot", "Warm", "Cold") for r in d["leads"])
    x = new_lead(tok)
    assert x["score_band"] == "Warm" and x["score"] == 6
    call("PATCH", f"/leads/{x['id']}", {"stage": "Won"}, tok["owner"])
    assert call("GET", "/leads", token=tok["owner"])[1]["tiles"]["won_this_month"] >= 1
    a, b = new_lead(tok), new_lead(tok)
    assert call("POST", "/leads/bulk-assign", {"ids": [a["id"], b["id"]], "consultant_id": tok["rohan"]}, tok["consultant"])[0] == 403
    s, r = call("POST", "/leads/bulk-assign", {"ids": [a["id"], b["id"]], "consultant_id": tok["rohan"]}, tok["owner"])
    assert s == 200 and r["assigned"] == 2
    au = call("GET", f"/leads/audit?lead_id={a['id']}", token=tok["owner"])[1]["entries"]
    assert [e["action"] for e in au][:2] == ["assign", "created"]
    assert call("GET", "/leads/audit", token=tok["consultant"])[0] == 403
    rows = call("GET", f"/leads?consultant={tok['rohan']}&q={a['name'].replace(' ', '%20')}", token=tok["owner"])[1]["leads"]
    assert [r["id"] for r in rows] == [a["id"]]


def test_working_day_timer_rule():
    import leads
    ist = leads.IST
    sat = datetime(2026, 12, 12, 18, 0, tzinfo=ist)
    assert leads.add_working(sat, 9, set()).astimezone(ist) == datetime(2026, 12, 14, 18, 0, tzinfo=ist)
    sun = datetime(2026, 12, 13, 9, 0, tzinfo=ist)
    assert leads.add_working(sun, 9, set()).astimezone(ist) == datetime(2026, 12, 14, 19, 0, tzinfo=ist)
    assert leads.add_working(sun, 9, {"2026-12-14"}).astimezone(ist) == datetime(2026, 12, 15, 19, 0, tzinfo=ist)
    late = datetime(2026, 12, 15, 21, 30, tzinfo=ist)
    assert leads.add_working(late, 9, set()).astimezone(ist) == datetime(2026, 12, 16, 19, 0, tzinfo=ist)
    assert date(2026, 12, 13).weekday() == 6
