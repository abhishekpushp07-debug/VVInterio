"""Cycle 10.5a screenshots → /app/test_reports/cycle10_5a_*.jpeg (read-only flows; closes the tour at the end)."""
import asyncio
from playwright.async_api import async_playwright

BASE = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0]
OUT = "/app/test_reports/cycle10_5a_"


async def ctx_for(br, email, w=1440, h=900):
    c = await br.new_context(viewport={"width": w, "height": h})
    await c.request.post(f"{BASE}/api/auth/login", data={"email": email, "password": __import__("dotenv").dotenv_values("/app/backend/.env")["SEED_STAFF_PASSWORD"]})
    return c


async def shot(pg, name):
    await pg.wait_for_timeout(1200)
    await pg.screenshot(path=f"{OUT}{name}.jpeg", type="jpeg", quality=70)
    print("saved", name)


async def main():
    async with async_playwright() as p:
        br = await p.chromium.launch()
        c = await ctx_for(br, "owner@vvinterio.test")
        pg = await c.new_page()
        await pg.goto(f"{BASE}/studio/home", wait_until="domcontentloaded")
        await pg.wait_for_selector("[data-testid=sidebar-nav]")
        await shot(pg, "sidebar_owner")
        await pg.click("[data-testid=new-menu-btn]")
        await pg.wait_for_selector("[data-testid=new-menu]")
        await shot(pg, "new_menu")
        await pg.keyboard.press("Escape")
        await pg.keyboard.press("Control+k")
        await pg.fill("[data-testid=finder-input]", "C-1102")
        await pg.wait_for_selector("[data-testid^=finder-result-flat]")
        await shot(pg, "finder_c1102")
        await pg.keyboard.press("Escape")
        await pg.locator("[data-testid=start-here]").scroll_into_view_if_needed()
        await shot(pg, "start_here")
        await pg.click("[data-testid=start-tour-btn]")
        await pg.wait_for_selector("[data-testid=tour-panel]")
        for _ in range(2):
            await pg.click("[data-testid=tour-next]")
            await pg.wait_for_timeout(1500)
        await shot(pg, "tour_step")
        await pg.click("[data-testid=tour-close]")
        await pg.goto(f"{BASE}/masters", wait_until="domcontentloaded")
        await pg.wait_for_selector("[data-testid^=society-demo-]")
        await shot(pg, "societies_list")
        fid = (await (await c.request.get(f"{BASE}/api/demo/tour")).json())["family_id"]
        await pg.goto(f"{BASE}/families/{fid}", wait_until="domcontentloaded")
        await pg.wait_for_selector("[data-testid=family-demo-chip]")
        await shot(pg, "demo_family_confirmed")
        await pg.goto(f"{BASE}/studio/demo", wait_until="domcontentloaded")
        await pg.wait_for_selector("[data-testid=demo-counts]")
        await shot(pg, "demo_data_page")
        c2 = await ctx_for(br, "consultant@vvinterio.test")
        pg2 = await c2.new_page()
        await pg2.goto(f"{BASE}/studio/home", wait_until="domcontentloaded")
        await pg2.wait_for_selector("[data-testid=sidebar-nav]")
        await shot(pg2, "sidebar_consultant")
        await br.close()

asyncio.run(main())
