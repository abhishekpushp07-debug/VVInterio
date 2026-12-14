"""Cycle 10.3 slice 1 screenshots: move-in plan + payment comfort on Anita Kapoor family (restored after)."""
import asyncio
import os

from dotenv import load_dotenv
from playwright.async_api import async_playwright
from pymongo import MongoClient

load_dotenv("/app/backend/.env")
db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
BASE = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0]
FID = "1a57fa1f02f2"


async def main():
    snap = db.projects.find_one({"id": FID}, {"_id": 0, "family.move_in": 1, "payment_comfort": 1})
    db.projects.update_one({"id": FID}, {"$set": {"family.move_in": "2027-02", "payment_comfort": {"enabled": True, "amount_paise": None}}})
    try:
        async with async_playwright() as p:
            br = await p.chromium.launch()
            ctx = await br.new_context(viewport={"width": 1440, "height": 900})
            await ctx.request.post(f"{BASE}/api/auth/login", data={"email": "consultant@vvinterio.test", "password": __import__("dotenv").dotenv_values("/app/backend/.env")["SEED_STAFF_PASSWORD"]})
            pg = await ctx.new_page()
            await pg.goto(f"{BASE}/families/{FID}", wait_until="domcontentloaded")
            await pg.wait_for_selector("[data-testid=move-in-bars]")
            await pg.wait_for_selector("[data-testid=payment-comfort]")
            await pg.wait_for_timeout(1200)
            await pg.locator("[data-testid=pitch-tools]").scroll_into_view_if_needed()
            await pg.locator("[data-testid=move-in-plan]").screenshot(path="/app/test_reports/cycle10_3_move_in_plan.jpeg", type="jpeg", quality=75)
            await pg.locator("[data-testid=pitch-tools]").screenshot(path="/app/test_reports/cycle10_3_payment_comfort.jpeg", type="jpeg", quality=75)
            print(await pg.inner_text("[data-testid=move-in-status]"), "|", await pg.inner_text("[data-testid=payment-comfort]"))
            await br.close()
    finally:
        db.projects.update_one({"id": FID}, {"$set": {"family.move_in": snap["family"]["move_in"]}, **({"$unset": {"payment_comfort": 1}} if "payment_comfort" not in snap else {"$set": {"payment_comfort": snap["payment_comfort"]}})})


asyncio.run(main())
