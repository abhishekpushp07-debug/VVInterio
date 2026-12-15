"""PRES3 evidence: Customise options (every library, fit), on/off, + Add (library / custom with photo), gap list, Review 'everything in your flat', TV (1440 / 1024 / 390).
Taps (Q-766/767) and option open times (Q-770). Usage: python pres3_shots.py  (run carry_check.py first so the proof family shows off / added / custom items)"""
import asyncio
import json
import sys
import time

sys.path.insert(0, "/app/test_reports/fit1")
sys.path.insert(0, "/app/test_reports/lg")
from fit1_shots import BASE, login, settle  # noqa: E402
from lg_shots import PW, api  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402

OUT = "/app/test_reports/pres3"
FAM = "64591245f038"


async def imgs(page):
    try:
        await page.wait_for_function("[...document.images].filter(i => i.getBoundingClientRect().top < innerHeight && i.getBoundingClientRect().bottom > 0).every(i => i.complete)", timeout=15000)
    except Exception:
        pass


async def click(page, sel):
    await page.locator(sel).first.evaluate("e => e.click()")


async def room(page, name):
    await page.locator("[data-testid=customise-rooms]").get_by_text(name, exact=False).first.evaluate("e => e.click()")
    await page.wait_for_timeout(400)


async def shot(page, name, w):
    await settle(page)
    await imgs(page)
    await page.screenshot(path=f"{OUT}/{name}_{w}.jpg", type="jpeg", quality=60)


async def main():
    from PIL import Image
    Image.new("RGB", (640, 480), (196, 160, 112)).save("/tmp/jhula.jpg")
    tok = api("POST", "/auth/login", {"email": "owner@vvinterio.test", "password": PW})["token"]
    t = {"open_options": [], "taps": {}}
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for w, h in ((1440, 900), (1024, 768), (390, 844)):
            ctx = await b.new_context(viewport={"width": w, "height": h})
            page = await ctx.new_page()
            warn = []
            page.on("console", lambda m: warn.append(m.text) if m.type in ("error", "warning") and "validateDOMNesting" in m.text else None)
            await login(page)
            sid = api("POST", f"/families/{FAM}/present", {}, tok)["id"]
            api("PATCH", f"/present/{sid}", {"chapter": "customise"}, tok)
            await page.goto(f"{BASE}/present/{sid}")
            await page.wait_for_selector("[data-testid=chapter-customise]", timeout=30000)
            if w == 1440:
                code = api("POST", f"/present/{sid}/tv", {}, tok)["code"]
                tv = await ctx.new_page()
                await tv.set_viewport_size({"width": 1920, "height": 1080})
                await tv.goto(BASE + "/tv")
                await settle(tv)
                await tv.locator("input").first.click()
                await tv.keyboard.type(code)
                await tv.keyboard.press("Enter")
            await room(page, "Master Bedroom")
            await shot(page, "customise_room", w)
            for k in range(5 if w == 1440 else 1):
                t0 = time.perf_counter()
                await click(page, "[data-testid='line-open-MBR01:bed']")
                await page.wait_for_selector("[data-testid=alt-matches] [data-testid^=alt-]", timeout=15000)
                t["open_options"].append(round(time.perf_counter() - t0, 2))
                if k == 0:
                    await shot(page, "options_bed", w)
                await page.keyboard.press("Escape")
                await page.wait_for_timeout(500)
            await room(page, "Bedroom")
            await click(page, "[data-testid='line-open-BED01:bed']")
            await page.wait_for_selector("[data-testid=alt-count]", timeout=15000)
            await shot(page, "options_small_bedroom", w)
            await page.keyboard.press("Escape")
            await page.wait_for_timeout(500)
            if w == 1440:
                await tv.wait_for_selector("[data-testid=tv-customise]", timeout=30000)
                await settle(tv)
                await imgs(tv)
                await tv.screenshot(path=f"{OUT}/tv_customise.jpg", type="jpeg", quality=60)
                # Q-766: one tap off, one tap on
                await click(page, "[data-testid='off-BED01:wardrobe']")
                await page.wait_for_selector("[data-testid='line-BED01:wardrobe'][data-off=true]", timeout=10000)
                await shot(page, "toggle_off", w)
                await click(page, "[data-testid='off-BED01:wardrobe']")
                await page.wait_for_selector("[data-testid='line-BED01:wardrobe'][data-off=false]", timeout=10000)
                t["taps"]["switch_off"] = 1
                # Q-767: library fridge — + Add, type, Add
                await room(page, "Kitchen")
                await click(page, "[data-testid=room-add-btn]")
                await page.fill("[data-testid=add-search]", "fridge")
                await page.wait_for_selector("[data-testid^=add-use-]", timeout=15000)
                await shot(page, "add_fridge", w)
                await click(page, "[data-testid^=add-use-]")
                await page.wait_for_selector("[data-testid=add-sheet]", state="detached", timeout=10000)
                t["taps"]["add_library_fridge"] = 2
                # custom item — + Add, Custom item, photo, Add
                await room(page, "Living")
                await click(page, "[data-testid=room-add-btn]")
                await click(page, "[data-testid=add-tab-custom]")
                await page.fill("[data-testid=custom-name]", "Wall-mounted jhula (e2e)")
                await page.fill("[data-testid=custom-remarks]", "Brass chain, 4 ft")
                await page.set_input_files("[data-testid=custom-photo-input]", "/tmp/jhula.jpg")
                await page.wait_for_selector("[data-testid=custom-photo-remove]", timeout=20000)
                await shot(page, "add_custom", w)
                await click(page, "[data-testid=custom-save]")
                await page.wait_for_selector("[data-testid^=custom-name-]", timeout=10000)
                t["taps"]["add_custom_with_photo"] = 4
                await page.wait_for_timeout(600)
                await page.locator("[data-testid^=customs-]").scroll_into_view_if_needed()
                await shot(page, "custom_added", w)
                cz = api("GET", f"/families/{FAM}/customise", None, tok)
                kit = max((e for r in cz["rooms"] if r["room_id"] == "KIT01" for e in r["extras"] if e.get("source") == "add"), key=lambda e: e["at"])
                api("PATCH", f"/families/{FAM}/selection", {"version": cz["version"], "op": "extra_remove", "target_id": kit["id"]}, tok)
                for r in cz["rooms"]:
                    for x in r["custom"]:
                        if "(e2e)" in x["name"]:
                            api("PATCH", f"/families/{FAM}/selection", {"version": api("GET", f"/families/{FAM}/customise", None, tok)["version"], "op": "custom_remove", "target_id": x["id"]}, tok)
                await page.reload()
                await page.wait_for_selector("[data-testid=chapter-customise]", timeout=30000)
                await click(page, "[data-testid=gaps-open-btn]")
                await page.wait_for_selector("[data-testid=gap-list]", timeout=15000)
                await shot(page, "gap_list", w)
                await page.keyboard.press("Escape")
            await page.locator("[data-testid=present-chapters]").get_by_text("Review", exact=True).evaluate("e => e.click()")
            await page.wait_for_selector("[data-testid=review-items]", timeout=30000)
            await page.locator("[data-testid=review-items]").scroll_into_view_if_needed()
            await shot(page, "review_items", w)
            t[f"dom_nesting_warnings_{w}"] = len(warn)
            await ctx.close()
        await b.close()
    json.dump(t, open(f"{OUT}/timings.json", "w"), indent=1)
    print(json.dumps(t))


if __name__ == "__main__":
    asyncio.run(main())
