import os
import random
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import pytest
from conftest import client_for
from p102_helpers import phone, name, anon, free_slots, outbox

CREATED = []


@pytest.fixture(scope="module")
def desk():
    return client_for("frontdesk@vvinterio.test")


@pytest.fixture(scope="module", autouse=True)
def _cancel_after(owner):
    yield
    for vid in CREATED:
        owner.post(f"/visits/{vid}/cancel", json={"reason": "tscheck cleanup"})


def book_public(start, vtype="showroom", nm=None, ph=None):
    c = anon()
    h = c.post("/public/visits/hold", json={"type": vtype, "start": start})
    if h.status_code != 200:
        return h, None
    r = c.post("/public/visits/confirm", json={"hold_id": h.json()["hold_id"], "name": nm or name("pub"), "phone": ph or phone(), "society": "Green Meadows", "flat": "C-1102"})
    return r, h.json()["hold_id"]


def test_public_booking_and_double_booking(owner):
    day, slots = free_slots()
    s = random.choice(slots)
    nm = name("pub")
    r, vid = book_public(s["start"], nm=nm)
    assert r.status_code == 200 and r.json()["message"] == "Visit booked" and "IST" in r.json()["start_label"], r.text
    CREATED.append(vid)
    lead = owner.get("/leads", params={"q": nm}).json()["leads"]
    assert lead and lead[0]["stage"] == "Visit booked"
    assert outbox(owner, nm)
    h = anon().post("/public/visits/hold", json={"type": "showroom", "start": s["start"]})
    assert h.status_code == 409 and "That time was just taken — pick another" in h.text


def test_50_concurrent_one_slot(owner):
    day, slots = free_slots()
    s = random.choice(slots)["start"]
    with ThreadPoolExecutor(50) as ex:
        res = list(ex.map(lambda i: book_public(s, nm=f"tscheck-race-{i}"), range(50)))
    ok = [r for r, _ in res if r.status_code == 200 and r.json().get("message") == "Visit booked"]
    CREATED.extend(v for r, v in res if v and r.status_code == 200)
    assert len(ok) == 1, [r.status_code for r, _ in res]


def test_hold_expiry_and_closed_hours(owner):
    from pymongo import MongoClient
    from dotenv import load_dotenv
    load_dotenv("/app/backend/.env")
    db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    day, slots = free_slots()
    s = random.choice(slots)["start"]
    h = anon().post("/public/visits/hold", json={"type": "showroom", "start": s}).json()
    past = (datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat()
    # time hook: age our own hold by 10+ minutes
    db.visits.update_one({"id": h["hold_id"], "status": "Held"}, {"$set": {"hold_until": past}})
    db.slot_claims.update_many({"visit_id": h["hold_id"]}, {"$set": {"hold_until": past}})
    assert owner.post("/visits-tick").json()["expired_holds"] >= 1
    assert db.visits.find_one({"id": h["hold_id"]})["status"] == "Expired"
    r = anon().post("/public/visits/hold", json={"type": "showroom", "start": s})
    assert r.status_code == 200, r.text
    db.visits.update_one({"id": r.json()["hold_id"]}, {"$set": {"hold_until": past}})
    db.slot_claims.update_many({"visit_id": r.json()["hold_id"]}, {"$set": {"hold_until": past}})
    owner.post("/visits-tick")
    days = anon().get("/public/visits/slots").json()["days"]
    sundays = [d for d in days if d["label"].startswith("Sun")]
    assert sundays and all(not d["slots"] for d in sundays)
    late = datetime.fromisoformat(s).replace(hour=15, minute=30)  # 21:00 IST
    assert anon().post("/public/visits/hold", json={"type": "showroom", "start": late.isoformat()}).status_code == 409


def test_staff_site_visit_prefill_and_video_link(owner):
    lid = anon().post("/public/enquiry", json={"name": name("site"), "phone": phone(), "society": "Green Meadows", "flat": "C-1102", "visit_type": "site"}).json()["id"]
    owner.get("/leads")
    p = owner.get("/visits/prefill", params={"lead_id": lid}).json()
    assert "1102" in (p.get("address") or ""), p
    sl = owner.get("/visits/slots", params={"type": "site", "start": (datetime.now().date() + timedelta(days=4)).isoformat()}).json()
    cons, room = sl["consultants"][0], sl["rooms"][1]
    day = next(d for d in sl["days"] if d["slots"])
    st = random.choice(day["slots"])["start"]
    v = owner.post("/visits", json={"type": "site", "start": st, "lead_id": lid, "consultant_id": cons.get("user_id") or cons.get("id"), "room_id": room["id"], "address": p["address"]})
    assert v.status_code == 200, v.text
    CREATED.append(v.json()["id"])
    assert "1102" in v.json()["address"] and v.json()["consultant_name"]
    # site visit happens at the flat (no room); room choice verified on a showroom booking
    sd = next(d for d in owner.get("/visits/slots", params={"type": "showroom", "room_id": room["id"], "start": day["date"]}).json()["days"] if d["slots"])
    sv = owner.post("/visits", json={"type": "showroom", "start": random.choice(sd["slots"])["start"], "lead_id": lid, "consultant_id": cons.get("user_id") or cons.get("id"), "room_id": room["id"]})
    assert sv.status_code == 200 and sv.json()["room_id"] == room["id"], sv.text
    CREATED.append(sv.json()["id"])
    vd, slots = free_slots("video")
    w = owner.post("/visits", json={"type": "video", "start": random.choice(slots)["start"], "name": name("vid"), "phone": phone(), "video_link": "https://meet.google.com/tsc-heck-abc"})
    assert w.status_code == 200 and w.json()["video_link"] == "https://meet.google.com/tsc-heck-abc", w.text
    CREATED.append(w.json()["id"])


def test_reschedule_waitlist_desk_noshow_calendar(owner, desk, consultant):
    day, slots = free_slots()
    a, b = slots[0], slots[-1]  # far apart (90-min visits must not overlap)
    v = owner.post("/visits", json={"type": "showroom", "start": a["start"], "name": name("resch"), "phone": phone()}).json()
    CREATED.append(v["id"])
    assert owner.post(f"/visits/{v['id']}/reschedule", json={"reason": "", "start": b["start"]}).status_code == 400
    r = owner.post(f"/visits/{v['id']}/reschedule", json={"reason": "tscheck family asked", "start": b["start"]})
    assert r.status_code == 200, r.text
    h2 = anon().post("/public/visits/hold", json={"type": "showroom", "start": a["start"]})
    assert h2.status_code == 200, "old slot not freed"
    # waitlist + cancel -> outbox
    wn = name("wait")
    w = anon().post("/public/visits/waitlist", json={"type": "showroom", "date": day["date"], "name": wn, "phone": phone()})
    assert w.status_code == 200, w.text
    owner.post(f"/visits/{v['id']}/cancel", json={"reason": "tscheck cancel"})
    assert outbox(owner, wn), "no waitlist outbox notice"
    # front desk walk-in + check-in
    wi = desk.post("/visits/walk-in", json={"name": name("walkin"), "phone": phone(), "society": "Green Meadows", "flat": "C-1102"})
    assert wi.status_code == 200, wi.text
    ci = desk.post(f"/visits/{wi.json()['id']}/check-in")
    assert ci.status_code == 200 and ci.json()["family_id"], ci.text
    # no-show only after start
    fut = owner.post("/visits", json={"type": "video", "start": random.choice(free_slots("video")[1])["start"], "name": name("ns"), "phone": phone()}).json()
    CREATED.append(fut["id"])
    assert owner.post(f"/visits/{fut['id']}/no-show").status_code == 400
    # calendar IST
    cal = owner.get("/visits-calendar", params={"view": "day", "start": day["date"]}).json()
    mine = consultant.get("/visits-calendar", params={"view": "week", "start": day["date"]}).json()
    assert mine["mine"] is True
    assert owner.get("/visits-utilisation").status_code == 200
    rv = owner.get(f"/visits/{r.json()['id']}").json()
    assert rv["time_label"] == b["label"], (rv["time_label"], b["label"])
