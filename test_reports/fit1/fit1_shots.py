"""FIT1-C meeting evidence: InDesign 3-way toggle at 1440 / 390 + paired TV, toggle timings (Q-754). Usage: python fit1_shots.py <family_id>"""
import asyncio
import json
import sys
import time

sys.path.insert(0, "/app/test_reports/lg")
from lg_shots import BASE, api, db, settle  # noqa: E402
from lg_shots import PW  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402

OUT = "/app/test_reports/fit1"


async def login(page):
    await page.goto(BASE + "/signin", timeout=60000)
    await page.wait_for_selector("input", timeout=60000)
    ins = page.locator("input")
    await ins.nth(0).fill("owner@vvinterio.test")
    await ins.nth(1).fill(PW)
    await page.keyboard.press("Enter")
    await page.wait_for_url("**/studio/**", timeout=60000)


async def cards12(page, sel):
    t0 = time.perf_counter()
    await page.wait_for_function(f"document.querySelectorAll('{sel}').length >= 12", timeout=15000)
    return round(time.perf_counter() - t0, 2)


async def main(fid):
    tok = api("POST", "/auth/login", {"email": "owner@vvinterio.test", "password": PW})["token"]
    times = {"fit": [], "woa": [], "all": []}
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for w, h in ((1440, 900), (390, 844)):
            ctx = await b.new_context(viewport={"width": w, "height": h})
            page = await ctx.new_page()
            await login(page)
            sid = api("POST", f"/families/{fid}/present", {}, tok)["id"]
            api("PATCH", f"/present/{sid}", {"chapter": "indesign"}, tok)
            await page.goto(f"{BASE}/present/{sid}")
            await page.wait_for_selector("[data-testid=fit-view]", timeout=30000)
            await settle(page)
            await page.screenshot(path=f"{OUT}/meeting_fit_{w}.jpg", type="jpeg", quality=70)
            el = page.locator("[data-testid^=fit-room-]").nth(2)
            await el.scroll_into_view_if_needed()
            await settle(page)
            await page.screenshot(path=f"{OUT}/meeting_fit_small_bedroom_{w}.jpg", type="jpeg", quality=70)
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
                await settle(tv)
                await tv.screenshot(path=f"{OUT}/tv_fit.jpg", type="jpeg", quality=70)
                await page.locator("[data-testid^=fit-opt-own-bed-small-beds-1-open]").first.click()
                await tv.wait_for_selector("[data-testid=tv-fit-option]", timeout=20000)
                await settle(tv)
                await tv.screenshot(path=f"{OUT}/tv_fit_option.jpg", type="jpeg", quality=70)
                await page.screenshot(path=f"{OUT}/meeting_fit_option_open_{w}.jpg", type="jpeg", quality=70)
                await page.keyboard.press("Escape")
                body = await tv.inner_text("body")
                print("TV leaks:", [x for x in ("₹", "GST", "Staff note", "walkway breaks", "spec") if x in body])
            for rep in range(5 if w == 1440 else 1):
                for m, sel in (("woa", "[data-testid^=woa-card-]"), ("all", "[data-testid^=style-card-]"), ("fit", "[data-testid^=fit-opt-][data-testid$=-visual]")):
                    await page.locator("[data-testid=indesign-mode]").get_by_text({"woa": "World of Aesthetics", "all": "Show all", "fit": "Fits my rooms"}[m], exact=True).click()
                    times[m].append(await cards12(page, sel))
                    if rep == 0:
                        await page.evaluate("window.scrollTo(0,0)")
                        await settle(page)
                        await page.screenshot(path=f"{OUT}/meeting_{m}_{w}.jpg", type="jpeg", quality=70)
                        if m == "woa" and w == 1440:
                            await tv.wait_for_selector("[data-testid=tv-woa]", timeout=20000)
                            await settle(tv)
                            await tv.screenshot(path=f"{OUT}/tv_woa.jpg", type="jpeg", quality=70)
            if w == 1440:
                await tv.evaluate("localStorage.clear()")
                await tv.close()
                db.tv_links.delete_many({"session_id": sid})
            await ctx.close()
        await b.close()
    print(json.dumps({k: {"runs": v, "max": max(v)} for k, v in times.items()}))


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1]))
