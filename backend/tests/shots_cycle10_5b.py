"""Cycle 10.5b screenshots → /app/test_reports/cycle10_5b_*.jpeg"""
import asyncio
from playwright.async_api import async_playwright

BASE = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0]
OUT = "/app/test_reports/cycle10_5b_"


async def shot(pg, name):
    await pg.wait_for_timeout(1500)
    await pg.screenshot(path=f"{OUT}{name}.jpeg", type="jpeg", quality=70)
    print("saved", name)


async def main():
    async with async_playwright() as p:
        br = await p.chromium.launch()
        pub = await br.new_context(viewport={"width": 1440, "height": 900})
        pg = await pub.new_page()
        site = await (await pub.request.get(f"{BASE}/api/public/site")).json()
        slug = site["inspiration"][0]["slug"]
        await pg.goto(f"{BASE}/inspiration/{slug}", wait_until="domcontentloaded")
        await pg.wait_for_selector("[data-testid=inspiration-collage]")
        await shot(pg, "inspiration_page")
        await pg.click("[data-testid=inspiration-img-0]")
        await pg.wait_for_selector("[data-testid=viewer-image]")
        await pg.click("[data-testid=viewer-next]")
        await shot(pg, "public_viewer")
        await pg.keyboard.press("Escape")
        await pg.goto(f"{BASE}/homes/green-meadows/C/1102", wait_until="domcontentloaded")
        await pg.wait_for_selector("[data-testid^=look-gallery-]", timeout=30000)
        await pg.locator("[data-testid^=look-gallery-]").first.click()
        await pg.wait_for_selector("[data-testid=viewer-image]")
        await shot(pg, "look_gallery")
        phone = await br.new_context(viewport={"width": 360, "height": 780}, is_mobile=True, has_touch=True)
        pp = await phone.new_page()
        await pp.goto(f"{BASE}/inspiration/{slug}", wait_until="domcontentloaded")
        await pp.wait_for_selector("[data-testid=inspiration-img-1]")
        await pp.click("[data-testid=inspiration-img-1]")
        await pp.wait_for_selector("[data-testid=viewer-image]")
        await shot(pp, "phone_viewer_360")
        print("phone overflow:", await pp.evaluate("document.documentElement.scrollWidth > window.innerWidth"))
        st = await br.new_context(viewport={"width": 1440, "height": 900})
        await st.request.post(f"{BASE}/api/auth/login", data={"email": "consultant@vvinterio.test", "password": __import__("dotenv").dotenv_values("/app/backend/.env")["SEED_STAFF_PASSWORD"]})
        t = await (await st.request.get(f"{BASE}/api/demo/tour")).json()
        sid = (await (await st.request.post(f"{BASE}/api/families/{t['family_id']}/present")).json())["id"]
        await st.request.patch(f"{BASE}/api/present/{sid}", data={"chapter": "moodboards"})
        sp = await st.new_page()
        await sp.goto(f"{BASE}/present/{sid}", wait_until="domcontentloaded")
        await sp.locator("[data-testid^=board-open-]").first.click()
        await sp.wait_for_selector("[data-testid^=swatch-open-], [data-testid^=collage-open-]", timeout=30000)
        await sp.locator("[data-testid^=swatch-open-], [data-testid^=collage-open-]").first.click()
        await sp.wait_for_selector("[data-testid=viewer-actions]")
        await shot(sp, "present_board_viewer")
        s = await (await st.request.get(f"{BASE}/api/present/{sid}")).json()
        print("mirrored viewer:", s.get("viewer"))
        await sp.keyboard.press("Escape")
        await sp.wait_for_timeout(1500)
        s = await (await st.request.get(f"{BASE}/api/present/{sid}")).json()
        print("after close:", s.get("viewer"))
        await st.request.post(f"{BASE}/api/present/{sid}/end")
        await br.close()

asyncio.run(main())
