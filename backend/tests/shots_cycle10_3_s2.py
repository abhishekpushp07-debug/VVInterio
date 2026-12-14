"""Cycle 10.3 slice 2 screenshots with temporary data (all removed / restored afterwards)."""
import asyncio
import json
import os
import random
import urllib.request
import uuid
from datetime import datetime, timedelta, timezone

from dotenv import load_dotenv
from playwright.async_api import async_playwright
from pymongo import MongoClient

load_dotenv("/app/backend/.env")
db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
BASE = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0]
L, GM, FID, OUT = "http://localhost:8001/api", "dcd379aacebe", "c2e14e50a00b", "/app/test_reports/cycle10_3_"


def c(m, p, b=None, t=None):
    r = urllib.request.Request(L + p, method=m, data=json.dumps(b).encode() if b is not None else None, headers={"Content-Type": "application/json", **({"Authorization": "Bearer " + t} if t else {})})
    return json.loads(urllib.request.urlopen(r).read())


async def main():
    T = c("POST", "/auth/login", {"email": "owner@vvinterio.test", "password": __import__("dotenv").dotenv_values("/app/backend/.env")["SEED_STAFF_PASSWORD"]})["token"]
    snap = {"site": db.sites.find_one({"id": GM})["show_on_website"], "fam": db.projects.find_one({"id": FID}, {"_id": 0, "timeline": 1, "style_quiz": 1})}
    tower = db.towers.find_one({"site_id": GM}, sort=[("code", 1)])
    for i, u in enumerate(db.units.find({"tower_id": tower["id"]}).limit(4)):
        db.projects.insert_one({"id": "shot" + uuid.uuid4().hex[:8], "kind": "family", "name": f"Shot family {i}", "status": "Confirmed", "shot_test": True, "flats": [{"unit_id": u["id"]}], "family": {"mobile": "9000000000"}})
    db.sites.update_one({"id": GM}, {"$set": {"show_on_website": True}})
    c("POST", "/testimonials", {"name": "SHOT Mehta family", "society": "Green Meadows", "text": "Sample testimonial for the screenshot — replace with a real, consented quote.", "consent": True, "published": True}, T)
    now = datetime.now(timezone.utc)
    c("POST", "/offers", {"title": "SHOT Festive offer", "terms": "Sample offer for the screenshot", "start": (now - timedelta(hours=1)).isoformat(), "end": (now + timedelta(days=4, hours=6)).isoformat(), "societies": [], "levels": []}, T)
    tok = c("POST", f"/families/{FID}/microsite", None, T)["microsite"]["token"]
    try:
        async with async_playwright() as p:
            br = await p.chromium.launch()
            ctx = await br.new_context(viewport={"width": 1440, "height": 900})
            pg = await ctx.new_page()
            await pg.goto(f"{BASE}/homes/green-meadows", wait_until="domcontentloaded")
            await pg.wait_for_selector("[data-testid=society-proof]")
            await pg.locator("[data-testid=society-proof]").scroll_into_view_if_needed()
            await pg.screenshot(path=OUT + "society_proof.jpeg", type="jpeg", quality=70)
            await pg.locator("[data-testid=society-testimonials]").scroll_into_view_if_needed()
            await pg.screenshot(path=OUT + "testimonials_block.jpeg", type="jpeg", quality=70)
            await pg.goto(f"{BASE}/f/{tok}", wait_until="domcontentloaded")
            await pg.wait_for_selector("[data-testid=family-page-offer]")
            await pg.screenshot(path=OUT + "family_microsite.jpeg", type="jpeg", quality=70)
            await ctx.request.post(f"{BASE}/api/auth/login", data={"email": "consultant@vvinterio.test", "password": __import__("dotenv").dotenv_values("/app/backend/.env")["SEED_STAFF_PASSWORD"]})
            await pg.goto(f"{BASE}/families/{FID}", wait_until="domcontentloaded")
            await pg.wait_for_selector("[data-testid=offer-countdown]")
            await pg.locator("[data-testid=pitch-tools]").scroll_into_view_if_needed()
            await pg.locator("[data-testid=pitch-tools]").screenshot(path=OUT + "offer_countdown.jpeg", type="jpeg", quality=70)
            await pg.goto(f"{BASE}/families/{FID}/quiz", wait_until="domcontentloaded")
            for i in range(6):
                await pg.click(f"[data-testid=quiz-pick-{i}-{random.randint(0, 1)}]")
            await pg.wait_for_selector("[data-testid=quiz-reason]")
            await pg.wait_for_timeout(1500)
            await pg.screenshot(path=OUT + "quiz_result.jpeg", type="jpeg", quality=70)
            print(await pg.inner_text("[data-testid=quiz-reason]"))
            await br.close()
    finally:
        db.projects.delete_many({"shot_test": True})
        db.sites.update_one({"id": GM}, {"$set": {"show_on_website": snap["site"]}})
        db.testimonials.delete_many({"name": {"$regex": "^SHOT "}})
        db.offers.delete_many({"title": {"$regex": "^SHOT "}})
        ids = [m["id"] for m in db.microsites.find({"family_id": FID}, {"id": 1})]
        db.outbox.delete_many({"microsite_id": {"$in": ids}})
        db.microsites.delete_many({"family_id": FID})
        db.projects.update_one({"id": FID}, {"$set": {"timeline": snap["fam"].get("timeline", [])}, **({"$unset": {"style_quiz": 1}} if "style_quiz" not in snap["fam"] else {})})


asyncio.run(main())
