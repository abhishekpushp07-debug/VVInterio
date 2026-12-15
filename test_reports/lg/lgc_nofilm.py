"""Production has no films at first: Welcome + Your flat with /api/films and the flat's films emptied (route stub), 1440 + 390 + TV 1920."""
import asyncio
import json

from lg_shots import BASE, PW, api, db, login, settle
from playwright.async_api import async_playwright


async def stub(route):
    r = await route.fetch()
    d = await r.json()
    if "films" in d:
        d["films"] = []
    await route.fulfill(response=r, body=json.dumps(d), headers={**r.headers, "content-type": "application/json"})


async def main():
    tok = api("POST", "/auth/login", {"email": "owner@vvinterio.test", "password": PW})["token"]
    fam = api("POST", "/families", {"name": "TEST_LG Nofilm", "mobile": "9876509944"}, tok)["id"]
    sid = api("POST", f"/families/{fam}/present", {}, tok)["id"]
    out = {}
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch()
            for w, h in ((1440, 900), (390, 844)):
                ctx = await b.new_context(viewport={"width": w, "height": h})
                page = await ctx.new_page()
                errs = []
                page.on("pageerror", lambda e: errs.append(str(e)[:150]))
                await login(page)
                await page.route("**/api/films", stub)
                await page.route("**/api/families/*/your-flat*", stub)
                await page.goto(f"{BASE}/present/{sid}")
                await settle(page)
                await page.wait_for_timeout(1500)
                out[f"welcome_{w}"] = {"tableau": await page.locator("[data-testid=welcome-tableau]").count(), "photos": await page.locator("[data-testid^=welcome-photo-]").count(),
                                       "film_player": await page.locator("[data-testid=welcome-film]").count(), "errors": errs[:]}
                await page.screenshot(path=f"/app/test_reports/lg/nofilm_welcome_{w}.jpg", type="jpeg", quality=60, full_page=True)
                await ctx.close()
            await b.close()
    finally:
        db.projects.delete_one({"id": fam, "name": {"$regex": "TEST_LG"}})
        db.present_sessions.delete_many({"family_id": fam})
    print(json.dumps(out))


if __name__ == "__main__":
    asyncio.run(main())
