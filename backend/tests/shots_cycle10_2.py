"""Cycle 10.2 screenshots (local Chromium): creates TEST Demo data, captures 6 shots into /app/test_reports, cleans up."""
import asyncio
import json
import os
import urllib.request

from dotenv import load_dotenv
from playwright.async_api import async_playwright
from pymongo import MongoClient

load_dotenv("/app/backend/.env")
db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
BASE = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0]
L = "http://localhost:8001/api"
OUT = "/app/test_reports/cycle10_2_"


def c(m, p, b=None, t=None, hdr=None):
    h = {"Content-Type": "application/json", **({"Authorization": "Bearer " + t} if t else {}), **(hdr or {})}
    r = urllib.request.Request(L + p, method=m, data=json.dumps(b).encode() if b is not None else None, headers=h)
    try:
        return json.loads(urllib.request.urlopen(r).read())
    except urllib.error.HTTPError as e:
        return json.loads(e.read())


def tok(who):
    return c("POST", "/auth/login", {"email": f"{who}@vvinterio.test", "password": __import__("dotenv").dotenv_values("/app/backend/.env")["SEED_STAFF_PASSWORD"]})["token"]


def seed():
    T, FD = tok("owner"), tok("frontdesk")
    rohan = db.users.find_one({"email": "consultant@vvinterio.test"})["id"]
    a = c("POST", "/leads", {"name": "TEST Demo Iyer", "phone": "9812340002", "source": "phone", "society": "Green Meadows", "flat": "A-1102", "visit_type": "site"}, T)
    b = c("POST", "/leads", {"name": "TEST Demo Kulkarni", "phone": "9812340003", "source": "walk-in", "visit_type": "showroom"}, T)
    c("PATCH", f"/leads/{a['id']}", {"assigned_to": rohan}, T)
    c("POST", f"/leads/{a['id']}/calls", {"outcome": "No answer", "duration_min": 0, "next_step": "Call after 6 pm", "follow_up": "2026-12-12"}, T)
    c("POST", f"/leads/{a['id']}/notes", {"text": "Prefers a site visit on a weekday afternoon"}, T)
    c("POST", f"/leads/{a['id']}/message", {"template": "callback"}, T)
    c("POST", "/visits", {"type": "site", "start": "2026-12-15T09:30:00+00:00", "branch_id": "branch-test", "consultant_id": rohan, "lead_id": a["id"]}, T)
    c("POST", "/visits", {"type": "showroom", "start": "2026-12-16T05:30:00+00:00", "branch_id": "branch-test", "lead_id": b["id"], "room_id": "room-test-2"}, T)
    c("POST", "/visits", {"type": "video", "start": "2026-12-17T08:30:00+00:00", "branch_id": "branch-test", "name": "TEST Demo Rao", "phone": "9812340004", "video_link": "https://meet.example.com/vv-demo"}, T)
    c("POST", "/visits/walk-in", {"name": "TEST Demo Walk-in Mehra", "phone": "9812340005", "branch_id": "branch-test", "society": "Green Meadows", "flat": "C-1102"}, FD)
    return a["id"]


def cleanup():
    lids = [x["id"] for x in db.enquiries.find({"name": {"$regex": "^TEST Demo"}}, {"id": 1})]
    vids = [x["id"] for x in db.visits.find({"$or": [{"name": {"$regex": "^TEST Demo"}}, {"lead_id": {"$in": lids}}]}, {"id": 1})]
    db.slot_claims.delete_many({"visit_id": {"$in": vids}})
    db.visits.delete_many({"id": {"$in": vids}})
    db.visits.delete_many({"status": {"$in": ["Held", "Expired"]}, "name": ""})
    db.slot_claims.delete_many({"visit_id": {"$nin": [v["id"] for v in db.visits.find({}, {"id": 1})]}})
    db.outbox.delete_many({"$or": [{"lead_id": {"$in": lids}}, {"visit_id": {"$in": vids}}, {"subject": {"$regex": "TEST Demo"}}]})
    db.lead_audit.delete_many({"lead_id": {"$in": lids}})
    db.enquiries.delete_many({"id": {"$in": lids}})
    db.projects.delete_many({"kind": "family", "lead_id": {"$in": lids}})


async def login(ctx, who):
    await ctx.request.post(f"{BASE}/api/auth/login", data={"email": f"{who}@vvinterio.test", "password": __import__("dotenv").dotenv_values("/app/backend/.env")["SEED_STAFF_PASSWORD"]})


async def main():
    lead = seed()
    async with async_playwright() as p:
        br = await p.chromium.launch()
        ctx = await br.new_context(viewport={"width": 1440, "height": 900})
        pg = await ctx.new_page()
        await pg.goto(f"{BASE}/book-visit?society=Green%20Meadows&flat=C-1102", wait_until="domcontentloaded")
        await pg.click("[data-testid=book-type-showroom]")
        await pg.wait_for_selector("[data-testid=slot-grid]")
        await pg.click("[data-testid=slot-0600]")
        await pg.wait_for_selector("[data-testid=hold-banner]")
        await pg.fill("[data-testid=book-name]", "TEST Demo Sharma")
        await pg.fill("[data-testid=book-phone]", "9812340001")
        await pg.evaluate("window.scrollTo(0, 380)")
        await pg.screenshot(path=OUT + "public_slot_picker.jpeg", quality=70, type="jpeg")
        await pg.click("[data-testid=book-confirm-btn]")
        await pg.wait_for_selector("[data-testid=booking-confirmation]")
        await pg.screenshot(path=OUT + "booking_confirmation.jpeg", quality=70, type="jpeg")
        await login(ctx, "owner")
        await pg.goto(f"{BASE}/leads", wait_until="domcontentloaded")
        await pg.wait_for_selector("[data-testid=leads-table]")
        await pg.fill("[data-testid=lead-search]", "TEST Demo")
        await pg.wait_for_timeout(1500)
        await pg.screenshot(path=OUT + "leads_inbox.jpeg", quality=70, type="jpeg")
        await pg.goto(f"{BASE}/leads/{lead}", wait_until="domcontentloaded")
        await pg.wait_for_selector("[data-testid=lead-timeline] li")
        await pg.screenshot(path=OUT + "lead_detail.jpeg", quality=70, type="jpeg")
        await pg.goto(f"{BASE}/visits/calendar?start=2026-12-14", wait_until="domcontentloaded")
        await pg.wait_for_selector("[data-testid^=cal-visit-]")
        await pg.evaluate("window.scrollTo(0, 230)")
        await pg.screenshot(path=OUT + "week_calendar.jpeg", quality=70, type="jpeg")
        await login(ctx, "frontdesk")
        await pg.goto(f"{BASE}/visits/today", wait_until="domcontentloaded")
        await pg.wait_for_selector("[data-testid=today-agenda] [data-testid^=visit-panel-]")
        await pg.screenshot(path=OUT + "front_desk_today.jpeg", quality=70, type="jpeg")
        await br.close()


try:
    asyncio.run(main())
finally:
    cleanup()
    print("left:", db.enquiries.count_documents({}), db.visits.count_documents({}), db.slot_claims.count_documents({}))
