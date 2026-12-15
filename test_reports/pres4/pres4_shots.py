"""PRES4 evidence: DOM price scan of every meeting chapter on the tablet + TV (P-101, P-102, C-1102), Owner setting ON → Show prices for Owner only,
Pricing page (Consultant) and the denied view (Designer). Screens at 1440 / 1024 / 390. Usage: python pres4_shots.py"""
import asyncio
import json
import re
import sys

sys.path.insert(0, "/app/test_reports/fit1")
sys.path.insert(0, "/app/test_reports/lg")
from fit1_shots import BASE, settle  # noqa: E402
from lg_shots import PW, api  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402

OUT = "/app/test_reports/pres4"
FAMS = {"P-101": "64591245f038", "P-102": "5e1f9f58459d", "C-1102": "1741ed7d2279"}
CH = [("welcome", "Welcome"), ("flat", "Your flat"), ("indesign", "InDesign"), ("customise", "Customise"), ("moodboards", "Mood boards"), ("review", "Review")]
BAD = re.compile(r"₹|\bprices?\b|\bprice range\b|\branges?\b|\bbudget\b|\bGST\b|\blakh", re.I)


async def login(page, email):
    await page.goto(BASE + "/signin", timeout=60000)
    await page.wait_for_selector("input", timeout=60000)
    await page.locator("input").nth(0).fill(email)
    await page.locator("input").nth(1).fill(PW)
    await page.keyboard.press("Enter")
    await page.wait_for_url("**/studio/**", timeout=60000)


async def text_hits(page):
    t = await page.evaluate("document.body.innerText")
    return sorted({m.group(0) for m in BAD.finditer(t)})


async def main():
    otok = api("POST", "/auth/login", {"email": "owner@vvinterio.test", "password": PW})["token"]
    api("PATCH", "/settings/meeting-prices", {"allowed": False}, otok)
    res = {"dom_hits": {}, "shots": []}
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width": 1440, "height": 900})
        page = await ctx.new_page()
        await login(page, "consultant@vvinterio.test")
        ctok = api("POST", "/auth/login", {"email": "consultant@vvinterio.test", "password": PW})["token"]
        tv = await ctx.new_page()
        await tv.set_viewport_size({"width": 1920, "height": 1080})
        for name, fid in FAMS.items():
            sid = api("POST", f"/families/{fid}/present", {}, ctok)["id"]
            api("PATCH", f"/present/{sid}", {"chapter": "welcome"}, ctok)
            code = api("POST", f"/present/{sid}/tv", {}, ctok)["code"]
            await tv.goto(BASE + "/tv")
            await settle(tv)
            await tv.locator("input").first.click()
            await tv.keyboard.type(code)
            await tv.keyboard.press("Enter")
            await page.goto(f"{BASE}/present/{sid}")
            await page.wait_for_selector("[data-testid=present-chapters]", timeout=30000)
            for key, label in CH:
                await page.locator("[data-testid=present-chapters]").get_by_text(label, exact=True).first.evaluate("e => e.click()")
                await page.wait_for_timeout(2500)
                await settle(page)
                await settle(tv)
                await tv.wait_for_timeout(1500)
                res["dom_hits"][f"{name} · tablet · {key}"] = await text_hits(page)
                res["dom_hits"][f"{name} · tv · {key}"] = await text_hits(tv)
                if name == "P-101" and key in ("indesign", "review"):
                    await page.screenshot(path=f"{OUT}/meeting_{key}_1440.jpg", type="jpeg", quality=55)
                    await tv.screenshot(path=f"{OUT}/tv_{key}.jpg", type="jpeg", quality=55)
            api("POST", f"/present/{sid}/tv/end", {}, ctok)
        for w, h in ((1024, 768), (390, 844)):
            await page.set_viewport_size({"width": w, "height": h})
            await page.goto(f"{BASE}/families/{FAMS['P-101']}/pricing")
            await page.wait_for_selector("[data-testid=pricing-message]", timeout=30000)
            await settle(page)
            await page.screenshot(path=f"{OUT}/pricing_consultant_{w}.jpg", type="jpeg", quality=55)
        await page.set_viewport_size({"width": 1440, "height": 900})
        await page.goto(f"{BASE}/families/{FAMS['P-101']}/pricing")
        await page.wait_for_selector("[data-testid=pricing-message]", timeout=30000)
        await settle(page)
        await page.screenshot(path=f"{OUT}/pricing_consultant_1440.jpg", type="jpeg", quality=55)
        await page.locator("[data-testid=pricing-rooms]").scroll_into_view_if_needed()
        await page.screenshot(path=f"{OUT}/pricing_rooms_1440.jpg", type="jpeg", quality=55)
        await ctx.close()
        # Designer → denied
        ctx = await b.new_context(viewport={"width": 1440, "height": 900})
        page = await ctx.new_page()
        await login(page, "designer@vvinterio.test")
        await page.goto(f"{BASE}/families/{FAMS['P-101']}/pricing")
        await page.wait_for_selector("[data-testid=pricing-denied]", timeout=30000)
        await page.screenshot(path=f"{OUT}/pricing_designer_denied.jpg", type="jpeg", quality=55)
        res["designer_denied_text"] = await page.locator("[data-testid=pricing-denied]").inner_text()
        await ctx.close()
        # Owner: setting ON → Show prices in the header (OFF at start); Consultant still none
        ctx = await b.new_context(viewport={"width": 1440, "height": 900})
        page = await ctx.new_page()
        await login(page, "owner@vvinterio.test")
        api("PATCH", "/settings/meeting-prices", {"allowed": True}, otok)
        sid = api("POST", "/meetings/start", {"family_id": FAMS["P-101"]}, otok)["id"]
        await page.goto(f"{BASE}/present/{sid}")
        await page.wait_for_selector("[data-testid=present-show-prices]", timeout=30000)
        res["owner_show_prices_start"] = await page.locator("[data-testid=present-show-prices]").get_attribute("aria-checked")
        await page.screenshot(path=f"{OUT}/setting_on_owner_header.jpg", type="jpeg", quality=55)
        await ctx.close()
        ctx = await b.new_context(viewport={"width": 1440, "height": 900})
        page = await ctx.new_page()
        await login(page, "consultant@vvinterio.test")
        await page.goto(f"{BASE}/present/{sid}")
        await page.wait_for_selector("[data-testid=present-chapters]", timeout=30000)
        await settle(page)
        res["consultant_sees_toggle_when_on"] = await page.locator("[data-testid=present-show-prices]").count()
        await ctx.close()
        api("PATCH", "/settings/meeting-prices", {"allowed": False}, otok)
        await b.close()
    res["dom_hit_total"] = sum(len(v) for v in res["dom_hits"].values())
    json.dump(res, open(f"{OUT}/dom_scan.json", "w"), indent=1)
    print(json.dumps({k: v for k, v in res.items() if k != "dom_hits"} | {"hits": {k: v for k, v in res["dom_hits"].items() if v}}, indent=1))


if __name__ == "__main__":
    asyncio.run(main())
