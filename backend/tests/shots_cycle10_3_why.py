"""Why VV screenshot with temporary TEST text (restored); overflow check 360/768/1024."""
import asyncio
import os

from dotenv import load_dotenv
from playwright.async_api import async_playwright
from pymongo import MongoClient

load_dotenv("/app/backend/.env")
db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
BASE = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0]
TXT = {"materials": "TEST sample text — moisture-resistant boards in wet areas, chosen with you.", "process": "TEST sample text — design, measure, make, install, hand over."}


async def main():
    snap = db.why_vv.find_one({"id": "default"}, {"_id": 0})
    db.why_vv.update_one({"id": "default"}, {"$set": {**{f"blocks.{i}.body": TXT[b["key"]] for i, b in enumerate(snap["blocks"]) if b["key"] in TXT},
                                                      **{f"blocks.{i}.edited": True for i, b in enumerate(snap["blocks"]) if b["key"] in TXT},
                                                      "comparison": [{"aspect": "TEST Finish", "factory": "Machine-pressed edges", "local": "Hand-applied edges"}], "comparison_edited": True}})
    try:
        async with async_playwright() as p:
            br = await p.chromium.launch()
            for w in (360, 768, 1024, 1440):
                pg = await (await br.new_context(viewport={"width": w, "height": 900})).new_page()
                await pg.goto(f"{BASE}/why-vv", wait_until="domcontentloaded")
                await pg.wait_for_selector("[data-testid=why-block-materials]")
                print(w, await pg.evaluate("document.documentElement.scrollWidth"))
                if w == 1440:
                    await pg.screenshot(path="/app/test_reports/cycle10_3_why_vv.jpeg", type="jpeg", quality=70)
            await br.close()
    finally:
        db.why_vv.replace_one({"id": "default"}, snap)


asyncio.run(main())
