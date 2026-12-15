"""PRES1 evidence: Start meeting, Welcome, Your flat at 1440 / 1024 / 390 + TV; chapter timing (Q-733). Usage: python pres1_shots.py"""
import asyncio
import json
import sys
import time

sys.path.insert(0, "/app/test_reports/fit1")
sys.path.insert(0, "/app/test_reports/lg")
from fit1_shots import BASE, login, settle  # noqa: E402
from lg_shots import PW, api, db  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402

OUT = "/app/test_reports/pres1"
FAM = "64591245f038"


async def main():
    import os
    os.makedirs(OUT, exist_ok=True)
    tok = api("POST", "/auth/login", {"email": "owner@vvinterio.test", "password": PW})["token"]
    times = []
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for w, h in ((1440, 900), (1024, 1366), (390, 844)):
            ctx = await b.new_context(viewport={"width": w, "height": h})
            page = await ctx.new_page()
            await login(page)
            await page.goto(BASE + "/studio/home")
            await page.wait_for_selector("[data-testid=start-meeting-btn]", timeout=30000)
            await settle(page)
            await page.screenshot(path=f"{OUT}/home_{w}.jpg", type="jpeg", quality=70)
            await page.click("[data-testid=start-meeting-btn]")
            await page.wait_for_selector("[data-testid=start-meeting-dialog]")
            await settle(page)
            await page.screenshot(path=f"{OUT}/start_guest_{w}.jpg", type="jpeg", quality=70)
            if w == 1440:
                await page.click("[data-testid=start-known-toggle]")
                await page.fill("[data-testid=finder-search]", "P-10")
                await page.wait_for_selector("[data-testid^=finder-flat-]", timeout=15000)
                await settle(page)
                await page.screenshot(path=f"{OUT}/start_known_{w}.jpg", type="jpeg", quality=70)
                await page.click("[data-testid=start-known-toggle]")
            await page.click("[data-testid=start-meeting-go]")
            await page.wait_for_url("**/present/**", timeout=30000)
            await page.wait_for_selector("[data-testid=chapter-welcome]", timeout=30000)
            await settle(page)
            await page.screenshot(path=f"{OUT}/guest_welcome_{w}.jpg", type="jpeg", quality=70)
            await page.click("[data-testid=present-chapters] >> text=Your flat")
            await page.wait_for_selector("[data-testid=chapter-flat-live]", timeout=20000)
            await settle(page)
            await page.screenshot(path=f"{OUT}/guest_your_flat_{w}.jpg", type="jpeg", quality=70)
            sid = api("POST", f"/families/{FAM}/present", {}, tok)["id"]
            api("PATCH", f"/present/{sid}", {"chapter": "welcome"}, tok)
            await page.goto(f"{BASE}/present/{sid}")
            await page.wait_for_selector("[data-testid=welcome-film]", timeout=30000)
            await settle(page)
            await page.screenshot(path=f"{OUT}/welcome_{w}.jpg", type="jpeg", quality=70)
            if w == 1440:
                code = api("POST", f"/present/{sid}/tv", {}, tok)["code"]
                tv = await ctx.new_page()
                await tv.set_viewport_size({"width": 1920, "height": 1080})
                await tv.goto(BASE + "/tv")
                await settle(tv)
                await tv.locator("input").first.click()
                await tv.keyboard.type(code)
                await tv.keyboard.press("Enter")
                await tv.wait_for_selector("[data-testid=welcome-film]", timeout=30000)
                await settle(tv)
                await tv.screenshot(path=f"{OUT}/tv_welcome.jpg", type="jpeg", quality=70)
            for k in range(5 if w == 1440 else 1):
                await page.click("[data-testid=present-chapters] >> text=Welcome")
                await page.wait_for_selector("[data-testid=chapter-welcome]")
                t0 = time.perf_counter()
                await page.click("[data-testid=present-chapters] >> text=Your flat")
                await page.wait_for_selector("[data-testid=home-films] [data-testid=home-film-title]", timeout=20000)
                await page.wait_for_function("(() => { const i = document.querySelector('[data-testid=plan-2d-img]'); return i && i.complete && i.naturalWidth > 0; })()", timeout=20000)
                times.append(round(time.perf_counter() - t0, 2))
            await settle(page)
            await page.screenshot(path=f"{OUT}/your_flat_{w}.jpg", type="jpeg", quality=70)
            await page.locator("[data-testid=home-plans]").scroll_into_view_if_needed()
            await settle(page)
            await page.screenshot(path=f"{OUT}/your_flat_plans_{w}.jpg", type="jpeg", quality=70)
            await page.locator("[data-testid=flat-rooms]").scroll_into_view_if_needed()
            await settle(page)
            await page.screenshot(path=f"{OUT}/your_flat_rooms_{w}.jpg", type="jpeg", quality=70)
            if w == 1440:
                await tv.wait_for_selector("[data-testid=chapter-flat] [data-testid=home-films]", timeout=30000)
                await settle(tv)
                await tv.screenshot(path=f"{OUT}/tv_your_flat.jpg", type="jpeg", quality=70)
                await tv.evaluate("window.scrollTo(0, 1100)")
                await settle(tv)
                await tv.screenshot(path=f"{OUT}/tv_your_flat_plans.jpg", type="jpeg", quality=70)
                body = await tv.inner_text("body")
                print("TV leaks:", [x for x in ("0755", "9876500755", "₹", "budget", "Budget", "note") if x in body])
                await tv.close()
                db.tv_links.delete_many({"session_id": sid})
            await ctx.close()
        await b.close()
    print(json.dumps({"your_flat_seconds": times, "max": max(times)}))


if __name__ == "__main__":
    asyncio.run(main())
