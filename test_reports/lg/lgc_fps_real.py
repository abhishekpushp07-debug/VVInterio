"""fps at 4x CPU while a real tab / toggle / dialog animates on production screens (Chrome)."""
import asyncio
import json

from lg_shots import BASE, login, settle
from playwright.async_api import async_playwright
from lgc_quality import FPS_JS

CASES = [("families tabs", "/families", "[data-testid=families-status] button:nth-of-type(2)"),
         ("library theme tabs", "/library", "[data-testid=theme-filter] button:nth-of-type(3)"),
         ("masters tabs", "/masters/dcd379aacebe", "[role=tablist] button:nth-of-type(2)"),
         ("visits tabs", "/visits/today", "[role=tablist] button:nth-of-type(2)"),
         ("new family dialog", "/families", "[data-testid=new-family-btn]"),
         ("design-kit toggle", "/studio/design-kit", "[data-testid=lg-toggle]"),
         ("design-kit tabs", "/studio/design-kit", "[data-testid=lg-tabs] button:nth-of-type(3)"),
         ("design-kit dialog", "/studio/design-kit", "[data-testid=lg-open-dialog]")]


async def main(motion="no-preference"):
    out = {}
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width": 1440, "height": 900}, reduced_motion=motion)
        page = await ctx.new_page()
        await login(page)
        for name, path, sel in CASES:
            await page.goto(BASE + path)
            await settle(page)
            cdp = await ctx.new_cdp_session(page)
            await cdp.send("Emulation.setCPUThrottlingRate", {"rate": 4})
            try:
                r = await page.evaluate(FPS_JS, sel)
            except Exception as e:
                r = {"error": str(e)[:100]}
            if motion == "reduce":
                r["running_animations"] = await page.evaluate("() => document.getAnimations().filter((a) => a.playState === 'running').length")
            await cdp.send("Emulation.setCPUThrottlingRate", {"rate": 1})
            out[name] = r
            print(motion, name, json.dumps(r), flush=True)
        await b.close()
    return out


if __name__ == "__main__":
    res = {m: asyncio.run(main(m)) for m in ("no-preference", "reduce")}
    json.dump(res, open("/app/test_reports/lg/lgc_fps.json", "w"), indent=1)
