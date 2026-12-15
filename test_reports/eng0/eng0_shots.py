"""ENG0 proof-sheet screenshots → /app/test_reports/eng0/sheet_*.jpg (1440 + 390)."""
import asyncio
import sys

sys.path.insert(0, "/app/test_reports/lg")
from lg_shots import BASE, login  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402

OUT = "/app/test_reports/eng0"
SECTIONS = [("top", None), ("ai", "[data-testid=eng0-ai-section]"), ("try", "[data-testid=eng0-try-chatgpt]"),
            ("bedroom_small_beds", "[data-testid=eng0-cell-own-bed-small-beds]"), ("bedroom_small_storage", "[data-testid=eng0-cell-own-bed-small-storage]"),
            ("bedroom1_beds", "[data-testid=eng0-cell-own-bed1-beds]"), ("living_sofa", "[data-testid=eng0-cell-own-living-sofa]"), ("kitchen", "[data-testid=eng0-cell-own-kitchen-kitchen]"),
            ("master_storage", "[data-testid=eng0-cell-own-master-storage]")]


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for w, h in ((1440, 1000), (390, 844)):
            page = await (await b.new_context(viewport={"width": w, "height": h})).new_page()
            await login(page)
            await page.goto(BASE + "/studio/eng0")
            await page.wait_for_selector("[data-testid=eng0-proof-sheet]", timeout=90000)
            await page.wait_for_timeout(2500)
            for name, sel in SECTIONS:
                if sel:
                    loc = page.locator(sel)
                    if not await loc.count():
                        continue
                    await loc.first.scroll_into_view_if_needed()
                    await page.wait_for_timeout(1800)
                await page.screenshot(path=f"{OUT}/sheet_{name}_{w}.jpg", type="jpeg", quality=70)
                print("saved", name, w, flush=True)
            if w == 1440:
                await page.click("[data-testid=eng0-sketch-btn-own-bed-small-beds-1]")
                await page.wait_for_selector("[data-testid=eng0-slot-dialog]")
                await page.wait_for_timeout(2500)
                await page.screenshot(path=f"{OUT}/sheet_slot_dialog_{w}.jpg", type="jpeg", quality=70)
        await b.close()


asyncio.run(main())
