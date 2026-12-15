"""FIT1-B evidence: designer fitted-options pages at 1440 / 390."""
import asyncio
import sys
sys.path.insert(0, "/app/test_reports/fit1")
from fit1_shots import BASE, login, settle  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for w, h in ((1440, 900), (390, 844)):
            ctx = await b.new_context(viewport={"width": w, "height": h})
            page = await ctx.new_page()
            await login(page)
            for name, path in (("list", "/studio/fit"), ("owner3bhk", "/studio/fit/34cc6ad467dd"), ("gm2a", "/studio/fit/5b6e25fa8507")):
                await page.goto(BASE + path)
                await page.wait_for_selector("[data-testid=fit-list-page],[data-testid=fit-layout-page]", timeout=60000)
                await settle(page)
                await page.screenshot(path=f"/app/test_reports/fit1/designer_{name}_{w}.jpg", type="jpeg", quality=70)
                if name == "owner3bhk":
                    await page.locator("[data-testid^=fit-room-]").nth(2).scroll_into_view_if_needed()
                    await settle(page)
                    await page.screenshot(path=f"/app/test_reports/fit1/designer_{name}_bedroom_{w}.jpg", type="jpeg", quality=70)
            await ctx.close()
        await b.close()


asyncio.run(main())
