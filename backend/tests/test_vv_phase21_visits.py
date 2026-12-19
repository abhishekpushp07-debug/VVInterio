"""Cycle 10.2 · phase 21 Visits & front desk (JRN-364–375, Q-406, Q-409, Q-410). TEST data cleaned up; TEST branch + settings restored."""
import random
import sys
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone

sys.path[:0] = ["/app/backend", "/app/backend/tests"]
import pytest
import requests
from smoke_api import call, login
from p7_fixture import db

LOCAL = "http://localhost:8001/api"
IST = timezone(timedelta(hours=5, minutes=30))
B = "branch-test"


def phone():
    return "96" + "".join(random.SystemRandom().choice("0123456789") for _ in range(8))


def ip():
    return f"10.21.{random.randint(1, 250)}.{random.randint(1, 250)}"


def workday(ahead):
    d = datetime.now(IST).date() + timedelta(days=ahead)
    while d.weekday() == 6:
        d += timedelta(days=1)
    return d


def at(d, hhmm):
    h, m = map(int, hhmm.split(":"))
    return datetime(d.year, d.month, d.day, h, m, tzinfo=IST).astimezone(timezone.utc).isoformat()


def hdr(t):
    return {"Authorization": "Bearer " + t}


@pytest.fixture(scope="module")
def tok():
    snap = {"branch": db.branches.find_one({"id": B}, {"_id": 0}), "settings": db.visit_settings.find_one({"id": "default"}, {"_id": 0})}
    t = {r: login(f"{r}@vvinterio.test") for r in ("owner", "consultant", "frontdesk", "designer")}
    t["rohan"] = db.users.find_one({"email": "consultant@vvinterio.test"})["id"]
    snap["avail"] = db.availability.find_one({"user_id": t["rohan"]}, {"_id": 0})
    yield t
    vids = [v["id"] for v in db.visits.find({"name": {"$regex": "^TEST P21"}}, {"id": 1})]
    lids = [x["id"] for x in db.enquiries.find({"name": {"$regex": "^TEST P21"}}, {"id": 1})]
    db.slot_claims.delete_many({"visit_id": {"$in": vids}})
    db.visits.delete_many({"id": {"$in": vids}})
    db.visits.delete_many({"status": {"$in": ["Held", "Expired"]}, "name": ""})
    db.slot_claims.delete_many({"visit_id": {"$nin": [v["id"] for v in db.visits.find({}, {"id": 1})]}})
    db.outbox.delete_many({"$or": [{"lead_id": {"$in": lids}}, {"visit_id": {"$in": vids}}, {"subject": {"$regex": "TEST P21"}}]})
    db.visit_waitlist.delete_many({"name": {"$regex": "^TEST P21"}})
    db.projects.delete_many({"kind": "family", "lead_id": {"$in": lids}})
    db.lead_audit.delete_many({"lead_id": {"$in": lids}})
    db.enquiries.delete_many({"id": {"$in": lids}})
    db.branches.replace_one({"id": B}, snap["branch"])
    db.visit_settings.replace_one({"id": "default"}, snap["settings"])
    db.availability.replace_one({"user_id": t["rohan"]}, snap["avail"])


def hold(start, typ="showroom"):
    return requests.post(f"{LOCAL}/public/visits/hold", json={"type": typ, "start": start, "branch_id": B}, headers={"X-Forwarded-For": ip()}, timeout=30)


def book(tok, start, typ="showroom", who="owner", **kw):
    body = {"type": typ, "start": start, "branch_id": B, "consultant_id": tok["rohan"], "name": "TEST P21 " + uuid.uuid4().hex[:5], "phone": phone(), **kw}
    return requests.post(f"{LOCAL}/visits", json=body, headers=hdr(tok[who]), timeout=30)


def free_starts(typ="showroom", tok=None, start=None):
    if tok:
        d = requests.get(f"{LOCAL}/visits/slots", params={"type": typ, "branch_id": B, "start": start, "days": 1}, headers=hdr(tok["owner"]), timeout=30).json()
    else:
        d = requests.get(f"{LOCAL}/public/visits/slots", params={"type": typ, "branch_id": B}, headers={"X-Forwarded-For": ip()}, timeout=30).json()
    return {s["start"] for day in d["days"] for s in day["slots"]}


def free_at(tok, ahead):
    """TST1: free starts on that workday (live), so earlier runs' bookings never collide"""
    return sorted(free_starts(tok=tok, start=workday(ahead).isoformat()))


def test_q409_slot_speed_21_days():
    from smoke_api import A
    times, ses = [], requests.Session()
    ses.get(f"{A}/public/health", timeout=30)
    for _ in range(5):
        t0 = time.perf_counter()
        r = ses.get(f"{A}/public/visits/slots?type=showroom", timeout=30)
        times.append(time.perf_counter() - t0)
        assert r.status_code == 200 and len(r.json()["days"]) == 21
    print("slot timing s", [round(x, 3) for x in times])
    assert max(times) <= 1.5
    d = r.json()
    assert all(x["closed"] == "Closed" for x in d["days"] if date.fromisoformat(x["date"]).weekday() == 6)
    s = next(x for x in d["days"] if x["slots"])["slots"][0]
    assert s["label"].endswith(("AM", "PM")) and s["start"].endswith("+00:00") and "consultant_id" not in s


def test_jrn364_public_booking_creates_lead_and_outbox(tok):
    d = workday(3)
    st = at(d, "11:00")
    h = hold(st)
    assert h.status_code == 200, h.text
    p = phone()
    r = requests.post(f"{LOCAL}/public/visits/confirm", json={"hold_id": h.json()["hold_id"], "name": "TEST P21 Family", "phone": p, "society": "Green Meadows", "flat": "c-1102"},
                      headers={"X-Forwarded-For": ip()}, timeout=30)
    assert r.status_code == 200, r.text
    c = r.json()
    assert c["message"] == "Visit booked" and c["start_label"].endswith("11:00 AM IST") and c["ref"].startswith("VIS-")
    lead = db.enquiries.find_one({"phone": p})
    assert lead["lead_source"] == "website" and lead["stage"] == "Visit booked" and lead["flat"] == "C-1102" and lead["visit_type"] == "showroom"
    o = db.outbox.find_one({"lead_id": lead["id"], "subject": {"$regex": "^Visit confirmation"}})
    assert o and "11:00 AM IST" in o["body"] and o["status"] == "Not sent (outbox only)"
    assert st not in free_starts()
    v = db.visits.find_one({"ref": c["ref"]})
    assert v["start"] == st and v["status"] == "Booked" and v["room_id"] in ("room-test-1", "room-test-2")
    bad = requests.post(f"{LOCAL}/public/visits/confirm", json={"hold_id": hold(at(d, "15:00")).json()["hold_id"], "name": "TEST P21 X", "phone": "123"}, headers={"X-Forwarded-For": ip()}, timeout=30)
    assert bad.status_code == 400 and bad.json()["error"]["message"] == "Enter a 10-digit mobile number"


def test_jrn365_second_hold_same_slot_taken(tok):
    st = at(workday(4), "12:00")
    a, b = hold(st), hold(st)
    assert a.status_code == 200 and b.status_code == 409 and b.json()["error"]["message"] == "That time was just taken — pick another"


def test_jrn366_hold_expires_after_10_minutes(tok):
    for t in ("10:00", "10:30", "11:00", "11:30", "15:00", "15:30"):  # QA1 (isolation): the other worker may hold 10:00 on that day
        st = at(workday(5), t)
        h = hold(st).json()
        if "hold_until" in h:
            break
    assert datetime.fromisoformat(h["hold_until"]) - datetime.now(timezone.utc) <= timedelta(minutes=10, seconds=5)
    assert st not in free_starts()
    past = (datetime.now(timezone.utc) - timedelta(seconds=1)).isoformat()
    db.visits.update_one({"id": h["hold_id"]}, {"$set": {"hold_until": past}})
    db.slot_claims.update_many({"visit_id": h["hold_id"]}, {"$set": {"hold_until": past}})
    assert st in free_starts()
    r = requests.post(f"{LOCAL}/public/visits/confirm", json={"hold_id": h["hold_id"], "name": "TEST P21 Late", "phone": phone()}, headers={"X-Forwarded-For": ip()}, timeout=30)
    assert r.status_code == 409
    assert db.visits.find_one({"id": h["hold_id"]})["status"] == "Expired" and not db.slot_claims.count_documents({"visit_id": h["hold_id"]})


def test_jrn367_holiday_and_outside_hours(tok):
    d = workday(6)
    br = call("GET", "/branches", token=tok["owner"])[1]["branches"]
    b = next(x for x in br if x["id"] == B)
    body = {k: b[k] for k in ("name", "address", "city", "hours", "rooms", "active")}
    body["holidays"] = [{"date": d.isoformat(), "label": "TEST Diwali"}]
    assert call("PUT", f"/branches/{B}", body, tok["consultant"])[0] == 403
    s, _ = call("PUT", f"/branches/{B}", body, tok["owner"])
    assert s == 200
    day = next(x for x in requests.get(f"{LOCAL}/public/visits/slots?type=site", headers={"X-Forwarded-For": ip()}, timeout=30).json()["days"] if x["date"] == d.isoformat())
    assert day["closed"] == "TEST Diwali" and not day["slots"] and not day["full"]
    assert hold(at(d, "11:00")).status_code == 409
    assert hold(at(workday(7), "08:00")).status_code == 409 and hold(at(workday(7), "18:30")).status_code == 409
    body["holidays"] = []
    call("PUT", f"/branches/{B}", body, tok["owner"])


def test_jrn368_staff_site_visit_prefills_address(tok):
    lead = call("POST", "/leads", {"name": "TEST P21 Site", "phone": phone(), "source": "phone", "society": "Green Meadows", "flat": "C-1102"}, tok["consultant"])[1]
    pre = call("GET", f"/visits/prefill?lead_id={lead['id']}", token=tok["consultant"])[1]
    assert "Flat C-1102" in pre["address"] and "Green Meadows" in pre["address"]
    r = requests.post(f"{LOCAL}/visits", json={"type": "site", "start": at(workday(8), "15:00"), "branch_id": B, "consultant_id": tok["rohan"], "lead_id": lead["id"]}, headers=hdr(tok["consultant"]), timeout=30)
    assert r.status_code == 200, r.text
    v = r.json()
    assert v["address"] == pre["address"] and v["consultant_name"] == "Rohan Mehta" and v["room_id"] is None and v["duration"] == 60
    assert call("GET", f"/leads/{lead['id']}", token=tok["consultant"])[1]["stage"] == "Visit booked"
    r2 = book(tok, at(workday(8), "10:00"), room_id="room-test-2")
    assert r2.status_code == 200 and r2.json()["room_name"] == "Meeting room 2 (TEST)"
    assert book(tok, at(workday(8), "10:30"), who="designer").status_code == 403


def test_jrn369_video_link(tok):
    assert book(tok, at(workday(9), "11:00"), "video", video_link="zoom me").status_code == 400
    for hm in ("11:00", "14:00", "16:00"):  # QA1 (c): another worker's test can hold Rohan's 11:00 on that day for a moment (409)
        r = book(tok, at(workday(9), hm), "video", video_link="https://meet.example.com/vv-test")
        if r.status_code != 409:
            break
    assert r.status_code == 200 and r.json()["video_link"] == "https://meet.example.com/vv-test" and r.json()["duration"] == 45
    o = db.outbox.find_one({"lead_id": r.json()["lead_id"], "subject": {"$regex": "^Visit confirmation"}})
    assert "https://meet.example.com/vv-test" in o["body"]
    s, d = call("PATCH", f"/visits/{r.json()['id']}/video-link", {"video_link": "https://meet.example.com/vv-2"}, tok["owner"])
    assert s == 200 and d["video_link"] == "https://meet.example.com/vv-2"


def test_jrn370_reschedule_and_cancel_need_reason(tok):
    d = workday(10)
    old, new = at(d, "10:00"), at(d, "14:00")
    v = book(tok, old).json()
    s, e = call("POST", f"/visits/{v['id']}/reschedule", {"reason": "", "start": new}, tok["owner"])
    assert s == 400 and e["error"]["message"] == "Give a reason"
    s, r = call("POST", f"/visits/{v['id']}/reschedule", {"reason": "Family asked to come later", "start": new}, tok["owner"])
    assert s == 200 and r["start"] == new and any("rescheduled" in h["text"] for h in r["history"])
    assert old in free_starts(tok=tok, start=d.isoformat()) and new not in free_starts(tok=tok, start=d.isoformat())
    lead = call("GET", f"/leads/{v['lead_id']}", token=tok["owner"])[1]
    assert any("rescheduled" in h["text"] for h in lead["history"])
    assert call("POST", f"/visits/{v['id']}/cancel", {"reason": ""}, tok["owner"])[0] == 400
    s, c = call("POST", f"/visits/{v['id']}/cancel", {"reason": "Postponed"}, tok["owner"])
    assert s == 200 and c["status"] == "Cancelled" and new in free_starts(tok=tok, start=d.isoformat())


def test_jrn371_full_day_waitlist_notice(tok):
    d = workday(12)
    rs = [book(tok, at(d, t)) for t in ("10:00", "11:30", "13:00", "14:30", "16:00", "17:30")]
    assert all(r.status_code in (200, 409) for r in rs[3:]) and all(r.status_code == 200 for r in rs[:3])  # an evening DEMO visit may already hold a late slot
    ids = [r.json()["id"] for r in rs if r.status_code == 200]
    day = next(x for x in requests.get(f"{LOCAL}/public/visits/slots?type=showroom", headers={"X-Forwarded-For": ip()}, timeout=30).json()["days"] if x["date"] == d.isoformat())
    assert day["full"] and not day["slots"] and not day["closed"]
    w = requests.post(f"{LOCAL}/public/visits/waitlist", json={"type": "showroom", "date": d.isoformat(), "branch_id": B, "name": "TEST P21 Waiter", "phone": phone()},
                      headers={"X-Forwarded-For": ip()}, timeout=30)
    assert w.status_code == 200
    call("POST", f"/visits/{ids[2]}/cancel", {"reason": "Builder delay"}, tok["owner"])
    wl = db.visit_waitlist.find_one({"name": "TEST P21 Waiter"})
    assert wl["status"] == "Notified" and db.outbox.count_documents({"waitlist_id": wl["id"]}) == 2


def test_jrn372_walkin_checkin_opens_family(tok):
    s, v = call("POST", "/visits/walk-in", {"name": "TEST P21 Walkin", "phone": phone(), "branch_id": B, "society": "Green Meadows", "flat": "C-1102"}, tok["frontdesk"])
    assert s == 200 and v["status"] in ("Booked", "Waiting") and v["phone_masked"]
    assert call("POST", "/visits/walk-in", {"name": "TEST P21 W", "phone": "", "branch_id": B}, tok["frontdesk"])[0] == 400
    ag = call("GET", f"/visits-today?branch_id={B}", token=tok["frontdesk"])[1]
    assert v["id"] in [x["id"] for x in ag["visits"]] and all(x["phone_masked"] for x in ag["visits"])
    s, ph = call("POST", f"/visits/{v['id']}/reveal", token=tok["frontdesk"])
    assert s == 200 and len(ph["phone"]) == 10 and db.lead_audit.find_one({"lead_id": v["lead_id"], "action": "show_number"})
    s, ci = call("POST", f"/visits/{v['id']}/check-in", token=tok["frontdesk"])
    assert s == 200 and ci["family_id"] and ci["visit"]["status"] == "Checked in"
    f = db.projects.find_one({"id": ci["family_id"]})
    assert f["lead_id"] == v["lead_id"] and f["flats"][0]["label"] == "C-1102" and any("Checked in" in x["text"] for x in f["timeline"])
    assert db.enquiries.find_one({"id": v["lead_id"]})["stage"] == "Visited"
    assert call("POST", f"/visits/{v['id']}/check-in", token=tok["frontdesk"])[0] == 400


def test_jrn373_no_show_and_utilisation(tok):
    r = book(tok, free_at(tok, 16)[0])  # TST1: a slot that is free right now
    assert r.status_code == 200, r.text
    v = r.json()
    assert call("POST", f"/visits/{v['id']}/no-show", token=tok["frontdesk"])[0] == 400
    now = datetime.now(timezone.utc)
    st = (now - timedelta(hours=1)).isoformat()
    db.visits.update_one({"id": v["id"]}, {"$set": {"start": st, "end": (now - timedelta(minutes=-30)).isoformat()}})
    s, n = call("POST", f"/visits/{v['id']}/no-show", token=tok["frontdesk"])
    assert s == 200 and n["status"] == "No-show"
    u = call("GET", "/visits-utilisation", token=tok["owner"])[1]
    r = next(x for x in u["consultants"] if x["id"] == tok["rohan"])
    assert r["no_shows"] >= 1 and r["no_show_rate_pct"] > 0 and r["available_hours"] > 0 and r["booked_hours"] > 0
    assert {x["id"] for x in u["rooms"]} >= {"room-test-1", "room-test-2"}
    assert call("GET", "/visits-utilisation", token=tok["consultant"])[0] == 403


def test_jrn374_calendar_ist(tok):
    d = workday(14)
    v = book(tok, at(d, "14:30")).json()
    wk = call("GET", f"/visits-calendar?view=week&start={d.isoformat()}", token=tok["owner"])[1]
    x = next(y for y in wk["visits"] if y["id"] == v["id"])
    assert x["date"] == d.isoformat() and x["minute"] == 14 * 60 + 30 and x["time_label"] == "2:30 PM" and len(wk["days"]) == 7
    assert date.fromisoformat(wk["start"]).weekday() == 0
    mine = call("GET", f"/visits-calendar?view=day&start={d.isoformat()}", token=tok["consultant"])[1]
    assert mine["mine"] and all(y["consultant_id"] == tok["rohan"] for y in mine["visits"]) and v["id"] in [y["id"] for y in mine["visits"]]


def test_jrn375_q406_fifty_concurrent_one_wins(tok):
    st = at(workday(15), "16:00")
    with ThreadPoolExecutor(max_workers=50) as ex:
        rs = list(ex.map(lambda i: book(tok, st, room_id="room-test-1"), range(50)))
    codes = sorted(r.status_code for r in rs)
    print("50 concurrent staff bookings:", {c: codes.count(c) for c in set(codes)})
    assert codes.count(200) == 1 and codes.count(409) == 49
    assert all(r.json()["error"]["message"] == "That time was just taken — pick another" for r in rs if r.status_code == 409)
    s = datetime.fromisoformat(st)
    live = [v for v in db.visits.find({"consultant_id": tok["rohan"], "status": {"$in": ["Booked", "Held"]}}) if datetime.fromisoformat(v["start"]) < s + timedelta(minutes=90) and datetime.fromisoformat(v["end"]) > s]
    assert len(live) == 1
    # QA1 (isolation): an earlier run today may still hold 11:00 on that day — take the first public slot that is free right now
    free = free_starts()
    st2 = next((x for x in (at(workday(15), t) for t in ("11:00", "11:30", "12:00", "12:30", "14:00", "14:30")) if x in free), at(workday(15), "11:00"))
    with ThreadPoolExecutor(max_workers=50) as ex:
        hs = list(ex.map(lambda i: hold(st2), range(50)))
    hc = sorted(r.status_code for r in hs)
    print("50 concurrent public holds:", {c: hc.count(c) for c in set(hc)})
    assert hc.count(200) == 1 and hc.count(409) == 49


def test_reminders_24h_and_2h_outbox_once(tok):
    now = datetime.now(timezone.utc)
    free = free_at(tok, 17)
    v1 = book(tok, free[0]).json()
    v2 = book(tok, free[-1]).json()
    db.visits.update_one({"id": v1["id"]}, {"$set": {"start": (now + timedelta(hours=20)).isoformat()}})
    db.visits.update_one({"id": v2["id"]}, {"$set": {"start": (now + timedelta(minutes=90)).isoformat()}})
    assert call("POST", "/visits-tick", token=tok["consultant"])[0] == 403
    call("POST", "/visits-tick", token=tok["owner"])
    call("POST", "/visits-tick", token=tok["owner"])
    assert db.outbox.count_documents({"visit_id": v1["id"], "subject": {"$regex": r"^Reminder \(24h\)"}}) == 1
    assert db.outbox.count_documents({"visit_id": v2["id"], "subject": {"$regex": r"^Reminder \(2h\)"}}) == 1
    assert db.outbox.count_documents({"visit_id": v2["id"], "subject": {"$regex": r"^Reminder \(24h\)"}}) == 0


def test_settings_durations_owner_only(tok):
    assert call("PUT", "/visit-settings", {"showroom": 90, "site": 60, "video": 45}, tok["consultant"])[0] == 403
    assert call("PUT", "/visit-settings", {"showroom": 80, "site": 60, "video": 45}, tok["owner"])[0] == 400
    s, d = call("PUT", "/visit-settings", {"showroom": 120, "site": 60, "video": 45}, tok["owner"])
    assert s == 200 and d["durations"]["showroom"] == 120
    assert requests.get(f"{LOCAL}/public/visits/slots?type=showroom", headers={"X-Forwarded-For": ip()}, timeout=30).json()["minutes"] == 120
    call("PUT", "/visit-settings", {"showroom": 90, "site": 60, "video": 45}, tok["owner"])
    a = call("GET", "/availability", token=tok["owner"])[1]
    me = next(p for p in a["people"] if p["user_id"] == tok["rohan"])
    assert me["branch_id"] == B and me["weekly"][6] is None
    d = workday(17)
    s, _ = call("PUT", f"/availability/{tok['rohan']}", {"branch_id": B, "weekly": me["weekly"], "leave": [{"from": d.isoformat(), "to": d.isoformat(), "note": "TEST leave"}]}, tok["consultant"])
    assert s == 200
    day = next(x for x in requests.get(f"{LOCAL}/public/visits/slots?type=site", headers={"X-Forwarded-For": ip()}, timeout=30).json()["days"] if x["date"] == d.isoformat())
    assert not day["slots"] and day["closed"] == "No availability" and not day["full"]
    assert call("PUT", f"/availability/{tok['rohan']}", {"branch_id": B, "weekly": me["weekly"], "leave": []}, tok["frontdesk"])[0] == 403


def test_walkin_respects_hours_availability_leave():
    import slots
    b = db.branches.find_one({"id": B}, {"_id": 0})
    a = {"weekly": [{"from": "10:00", "to": "19:00"}] * 6 + [None], "leave": [{"from": "2026-12-16", "to": "2026-12-16"}]}
    mon, sun, wed = date(2026, 12, 14), date(2026, 12, 13), date(2026, 12, 16)
    assert slots.works(a, b, mon, 10 * 60, 90) and slots.works(a, b, mon, 17 * 60 + 30, 90)
    assert not slots.works(a, b, mon, 18 * 60, 90) and not slots.works(a, b, mon, 9 * 60 + 45, 90)
    assert not slots.works(a, b, sun, 11 * 60, 90) and not slots.works(a, b, wed, 11 * 60, 90)
    assert not slots.works(a, {**b, "holidays": [{"date": "2026-12-14"}]}, mon, 11 * 60, 90)


def test_public_rate_limit_uses_trusted_last_hop():
    st = at(workday(18), "10:00")
    codes = [requests.get(f"{LOCAL}/public/visits/slots?type=video", headers={"X-Forwarded-For": f"{ip()}, 10.99.7.7"}, timeout=30).status_code for _ in range(61)]
    assert codes[:60] == [200] * 60 and codes[60] == 429
    assert hold(st).status_code in (200, 409)
