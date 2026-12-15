"""PRES2 evidence: Mood posters, World of Aesthetics filters, Mood boards = colours (1440 / 1024 / 390 + TV), timings (Q-762). Usage: python pres2_shots.py"""
import asyncio
import json
import sys
import time

sys.path.insert(0, "/app/test_reports/fit1")
sys.path.insert(0, "/app/test_reports/lg")
from fit1_shots import BASE, login, settle  # noqa: E402
from lg_shots import PW, api, db  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402

OUT = "/app/test_reports/pres2"
FAM = "64591245f038"


async def imgs(page):
    try:
        await page.wait_for_function("[...document.images].filter(i => i.getBoundingClientRect().top < innerHeight && i.getBoundingClientRect().bottom > 0).every(i => i.complete)", timeout=15000)
    except Exception:
        pass


async def mode(page, label):
    await page.locator("[data-testid=indesign-mode]").get_by_text(label, exact=True).evaluate("e => e.click()")


async def main():
    import os
    os.makedirs(OUT, exist_ok=True)
    tok = api("POST", "/auth/login", {"email": "owner@vvinterio.test", "password": PW})["token"]
    t = {"posters": [], "woa": [], "colours": []}
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for w, h in ((1440, 900), (1024, 768), (390, 844)):
            ctx = await b.new_context(viewport={"width": w, "height": h})
            page = await ctx.new_page()
            await login(page)
            sid = api("POST", f"/families/{FAM}/present", {}, tok)["id"]
            api("PATCH", f"/present/{sid}", {"chapter": "indesign"}, tok)
            await page.goto(f"{BASE}/present/{sid}")
            await page.wait_for_selector("[data-testid=fit-view]", timeout=30000)
            if w == 1440:
                code = api("POST", f"/present/{sid}/tv", {}, tok)["code"]
                tv = await ctx.new_page()
                await tv.set_viewport_size({"width": 1920, "height": 1080})
                await tv.goto(BASE + "/tv")
                await settle(tv)
                await tv.locator("input").first.click()
                await tv.keyboard.type(code)
                await tv.keyboard.press("Enter")
                await tv.wait_for_selector("[data-testid=tv-fit]", timeout=30000)
            for k in range(5 if w == 1440 else 1):
                await mode(page, "Fits my rooms")
                t0 = time.perf_counter()
                await mode(page, "Mood posters")
                await page.wait_for_function("document.querySelectorAll('[data-testid^=poster-] img').length >= 12", timeout=15000)
                t["posters"].append(round(time.perf_counter() - t0, 2))
            await settle(page)
            await imgs(page)
            await page.screenshot(path=f"{OUT}/posters_{w}.jpg", type="jpeg", quality=70)
            await page.locator("[data-testid=indesign-tabs]").get_by_text("Modern", exact=True).evaluate("e => e.click()")
            await page.locator("[data-testid^=poster-MOD-]").first.click()
            await page.wait_for_selector("[data-testid=poster-open]")
            await settle(page)
            await imgs(page)
            await page.screenshot(path=f"{OUT}/poster_open_{w}.jpg", type="jpeg", quality=70)
            if w == 1440:
                await tv.wait_for_selector("[data-testid=tv-poster]", timeout=20000)
                await settle(tv)
                await tv.screenshot(path=f"{OUT}/tv_poster.jpg", type="jpeg", quality=70)
            await page.locator("[data-testid=poster-see-look]").evaluate("e => e.click()")
            await page.wait_for_selector("[data-testid=style-tour]", timeout=20000)
            await settle(page)
            await imgs(page)
            await page.screenshot(path=f"{OUT}/poster_see_look_{w}.jpg", type="jpeg", quality=70)
            await page.goto(f"{BASE}/present/{sid}")
            await page.wait_for_selector("[data-testid=indesign-mode]", timeout=30000)
            for k in range(5 if w == 1440 else 1):
                await mode(page, "Show all")
                t0 = time.perf_counter()
                await mode(page, "World of Aesthetics")
                await page.wait_for_function("document.querySelectorAll('[data-testid^=woa-card-]').length >= 12", timeout=15000)
                t["woa"].append(round(time.perf_counter() - t0, 2))
            await page.locator("[data-testid=woa-room-Bedroom]").evaluate("e => e.click()")
            await page.wait_for_timeout(800)
            await page.locator("[data-testid=woa-level-royal]").evaluate("e => e.click()")
            await page.wait_for_timeout(800)
            await settle(page)
            await imgs(page)
            await page.screenshot(path=f"{OUT}/woa_bedroom_luxe_{w}.jpg", type="jpeg", quality=70)
            for k in range(5 if w == 1440 else 1):
                await page.wait_for_timeout(1500)
                await page.locator("[data-testid=present-chapters] >> text=Your flat").first.evaluate("e => e.click()")
                try:
                    await page.wait_for_selector("[data-testid=chapter-flat-live]", timeout=8000)
                except Exception:
                    await page.screenshot(path=f"{OUT}/debug_{w}.jpg", type="jpeg", quality=50)
                    raise
                t0 = time.perf_counter()
                await page.locator("[data-testid=present-chapters] >> text=Mood boards").first.evaluate("e => e.click()")
                await page.wait_for_function("document.querySelectorAll('[data-testid^=colours-board-] img').length >= 12", timeout=15000)
                t["colours"].append(round(time.perf_counter() - t0, 2))
            await settle(page)
            await imgs(page)
            await page.screenshot(path=f"{OUT}/colours_{w}.jpg", type="jpeg", quality=70)
            await page.locator("[data-testid^=colours-board-BED]").nth(1).evaluate("e => e.click()")
            await page.wait_for_timeout(1200)
            await page.locator("[data-testid^=colours-palette-BED]").first.scroll_into_view_if_needed()
            await settle(page)
            await imgs(page)
            await page.screenshot(path=f"{OUT}/colours_picked_{w}.jpg", type="jpeg", quality=70)
            if w == 1440:
                await tv.wait_for_selector("[data-testid=tv-colours-board]", timeout=20000)
                await settle(tv)
                await tv.screenshot(path=f"{OUT}/tv_colours.jpg", type="jpeg", quality=70)
                body = await tv.inner_text("body")
                print("TV leaks:", [x for x in ("₹", "9876500755", "Staff only") if x in body])
                await tv.close()
                db.tv_links.delete_many({"session_id": sid})
            await ctx.close()
        await b.close()
    print(json.dumps({k: {"runs": v, "max": max(v)} for k, v in t.items()}))


if __name__ == "__main__":
    asyncio.run(main())
