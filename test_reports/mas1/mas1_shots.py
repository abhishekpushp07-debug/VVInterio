"""MAS1 evidence screens: flat-type library (1440 / 1024 / 390), edit warning, add flats from master, Recently deleted, meeting for B-503 (2nd project). Usage: python mas1_shots.py"""
import asyncio
import sys

sys.path.insert(0, "/app/test_reports/fit1")
sys.path.insert(0, "/app/test_reports/lg")
from fit1_shots import BASE, login, settle  # noqa: E402
from lg_shots import PW, api  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402

OUT = "/app/test_reports/mas1"
FAM = open(f"{OUT}/reuse_family.txt").read().strip()


async def shot(page, name):
    await settle(page)
    await page.wait_for_timeout(800)
    await page.screenshot(path=f"{OUT}/{name}.jpg", type="jpeg", quality=55)


async def main():
    tok = api("POST", "/auth/login", {"email": "owner@vvinterio.test", "password": PW})["token"]
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for w, h in ((1440, 900), (1024, 768), (390, 844)):
            ctx = await b.new_context(viewport={"width": w, "height": h})
            page = await ctx.new_page()
            await login(page)
            await page.goto(f"{BASE}/masters/flat-types")
            await page.wait_for_selector("[data-testid^=ftl-row-]", timeout=30000)
            await page.fill("[data-testid=ftl-search]", "owner")
            await page.wait_for_timeout(900)
            await shot(page, f"library_{w}")
            await page.locator("[data-testid=ftl-row-34cc6ad467dd]").click()
            await page.wait_for_selector("[data-testid=flat-type-usage]", timeout=20000)
            await shot(page, f"library_detail_{w}")
            if w == 1440:
                await page.locator("[data-testid^=room-L-]").first.fill("15")
                await page.click("[data-testid=flat-type-save-sizes]")
                await page.wait_for_selector("[data-testid=flat-type-warning]", timeout=15000)
                await shot(page, "edit_warning_1440")
                await page.keyboard.press("Escape")
                await page.goto(f"{BASE}/masters/d119cef38f72")
                await page.wait_for_selector("text=Towers", timeout=30000)
                await page.get_by_text("Towers", exact=True).first.click()
                await page.wait_for_selector("[data-testid=add-flats-from-master]", timeout=20000)
                await page.locator("[data-testid=add-flats-from-master]").scroll_into_view_if_needed()
                await page.select_option("[data-testid=afm-tower]", index=1)
                await page.fill("[data-testid=afm-floor]", "6")
                await page.fill("[data-testid=afm-numbers]", "601-604")
                await page.fill("[data-testid=afm-type-search]", "OWNER")
                await page.wait_for_selector("[data-testid=afm-type-34cc6ad467dd]", timeout=15000)
                await page.click("[data-testid=afm-type-34cc6ad467dd]")
                await page.click("[data-testid=afm-mirror-603]")
                await shot(page, "add_flats_from_master_1440")
                await page.goto(f"{BASE}/recently-deleted")
                await page.wait_for_selector("[data-testid=recently-deleted]", timeout=20000)
                await shot(page, "recently_deleted_1440")
                sid = api("POST", f"/families/{FAM}/present", {}, tok)["id"]
                api("PATCH", f"/present/{sid}", {"chapter": "flat"}, tok)
                await page.goto(f"{BASE}/present/{sid}")
                await page.wait_for_selector("[data-testid=chapter-flat-live]", timeout=30000)
                await shot(page, "b503_your_flat_1440")
                await page.locator("[data-testid=present-chapters]").get_by_text("InDesign", exact=True).evaluate("e => e.click()")
                await page.wait_for_timeout(2500)
                await shot(page, "b503_indesign_1440")
            await ctx.close()
        await b.close()
    print("ok")


if __name__ == "__main__":
    asyncio.run(main())
