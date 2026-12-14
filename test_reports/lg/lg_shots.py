"""LG-B screenshots: python lg_shots.py <before|after> <area|all>  → /app/test_reports/lg/<phase>_<area>_<page>_<w>.jpg (1440 + 390)."""
import asyncio
import json
import sys
import urllib.request

from dotenv import dotenv_values
from playwright.async_api import async_playwright
from pymongo import MongoClient

E = dotenv_values("/app/backend/.env")
BASE = [l.split("=", 1)[1].strip() for l in open("/app/frontend/.env") if l.startswith("REACT_APP_BACKEND_URL=")][0]
PW = E["SEED_STAFF_PASSWORD"].strip('"').strip("'")
OUT = "/app/test_reports/lg"
db = MongoClient(E["MONGO_URL"])[E["DB_NAME"]]

AREAS = {
    "today": [("home", "/studio/home"), ("frontdesk", "/visits/today"), ("calendar", "/visits/calendar")],
    "sell": [("families", "/families"), ("family", "/families/c2e14e50a00b"), ("leads", "/leads"), ("estimates", "/estimates"), ("calculator", "/calculator")],
    "design": [("indesign", "/indesign"), ("library", "/library"), ("boards", "/boards"), ("catalogue", "/studio/designs"), ("design", "/studio/designs/MIN-06"),
               ("pictures", "/studio/pictures"), ("studio", "/design-studio")],
    "societies": [("societies", "/masters"), ("society", "/masters/dcd379aacebe"), ("towers", "/sites")],
    "setup": [("studio", "/studio"), ("people", "/people"), ("ratebook", "/rate-book")],
    "data": [("import", "/import"), ("ledger", "/ledger"), ("rights", "/studio/rights")],
    "present": [("present", "PRESENT"), ("tv", "TV")],
    "public": [("home", "/"), ("design", "/designs/minimal-06"), ("flat", "/homes/green-meadows/C/1102"), ("calculator", "/price-calculator"),
               ("book", "/book-visit"), ("inspiration", "/inspiration"), ("homes", "/homes")],
    "kit": [("designkit", "/studio/design-kit")],
}


def api(method, path, body=None, cookie=None):
    req = urllib.request.Request(BASE + "/api" + path, method=method, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Content-Type": "application/json", "User-Agent": "lg", **({"Authorization": "Bearer " + cookie} if cookie else {})})
    return json.loads(urllib.request.urlopen(req, timeout=60).read() or b"{}")


async def login(page):
    await page.goto(BASE + "/signin")
    await page.fill("input[type=email]", "owner@vvinterio.test")
    await page.fill("input[type=password]", PW)
    await page.keyboard.press("Enter")
    await page.wait_for_url("**/studio/**", timeout=30000)


async def settle(page):
    try:
        await page.wait_for_load_state("networkidle", timeout=12000)
    except Exception:
        pass
    await page.wait_for_timeout(1200)


async def main(phase, area):
    areas = list(AREAS) if area == "all" else area.split(",")
    tok = api("POST", "/auth/login", {"email": "owner@vvinterio.test", "password": PW}).get("token")
    fam = sid = None
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for w, h in ((1440, 900), (390, 844)):
            ctx = await b.new_context(viewport={"width": w, "height": h}, device_scale_factor=1)
            page = await ctx.new_page()
            await login(page)
            for a in areas:
                for name, path in AREAS[a]:
                    if path in ("PRESENT", "TV"):
                        if not fam:
                            fam = api("POST", "/families", {"name": "TEST_LG Shots", "mobile": "9" + "876501234"}, tok)["id"]
                            sid = api("POST", f"/families/{fam}/present", {}, tok)["id"]
                        if path == "PRESENT":
                            await page.goto(BASE + f"/present/{sid}")
                        else:
                            code = api("POST", f"/present/{sid}/tv", {}, tok)["code"]
                            tv = await ctx.new_page()
                            await tv.goto(BASE + "/tv")
                            await settle(tv)
                            await tv.screenshot(path=f"{OUT}/{phase}_{a}_tvpair_{w}.jpg", type="jpeg", quality=70)
                            await tv.fill("input", code)
                            await tv.keyboard.press("Enter")
                            await settle(tv)
                            await tv.wait_for_timeout(2500)
                            await tv.screenshot(path=f"{OUT}/{phase}_{a}_tv_{w}.jpg", type="jpeg", quality=70)
                            await tv.evaluate("localStorage.clear()")
                            await tv.close()
                            continue
                    else:
                        await page.goto(BASE + path)
                    await settle(page)
                    await page.screenshot(path=f"{OUT}/{phase}_{a}_{name}_{w}.jpg", type="jpeg", quality=70)
                    print("saved", f"{phase}_{a}_{name}_{w}.jpg", flush=True)
            await ctx.close()
        await b.close()
    if fam:
        db.projects.delete_one({"id": fam, "name": {"$regex": "TEST_LG"}})
        db.present_sessions.delete_many({"family_id": fam})
        db.tv_links.delete_many({"session_id": sid})
        print("cleaned TEST_LG family", fam)


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1], sys.argv[2]))
