"""Where do the tab-animation frames go? fps at 4x CPU on /studio/design-kit with parts switched off (diagnostic only)."""
import asyncio
import json

from lg_shots import BASE, login, settle
from playwright.async_api import async_playwright
from lgc_quality import FPS_JS

import sys
PAGE, TABS = (sys.argv[1], sys.argv[2]) if len(sys.argv) > 2 else ("/studio/design-kit", "[data-testid=lg-tabs]")
VARIANTS = {
    "no_motion_engine": "const s=document.createElement('style');s.textContent='.seg-pill{transition:none!important}';document.head.appendChild(s); window.matchMedia = ((m) => (q) => q.includes('reduced-motion') ? { matches: true, addEventListener() {}, removeEventListener() {} } : m(q))(window.matchMedia.bind(window))",
    "no_sticky_blur": "const s=document.createElement('style');s.textContent='.sticky,header{backdrop-filter:none!important;-webkit-backdrop-filter:none!important}';document.head.appendChild(s)",
    "as_is": "",
    "no_refract": "document.documentElement.classList.remove('lg-refract')",
    "no_glint": "const s=document.createElement('style');s.textContent='.lg-glint-ring{animation:none!important;display:none!important}';document.head.appendChild(s)",
    "no_glass_blur": "const s=document.createElement('style');s.textContent='.glass,.lg-glass,.glass-chrome,.glass-well{backdrop-filter:none!important;-webkit-backdrop-filter:none!important}';document.head.appendChild(s)",
    "no_silk_drift": "const s=document.createElement('style');s.textContent='body::before{animation:none!important;transition:none!important}';document.head.appendChild(s)",
}


async def main():
    out = {}
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width": 1440, "height": 900})
        page = await ctx.new_page()
        await login(page)
        for name, js in VARIANTS.items():
            await page.goto(BASE + PAGE)
            await settle(page)
            if js:
                await page.evaluate(f"() => {{ {js} }}")
            cdp = await ctx.new_cdp_session(page)
            await cdp.send("Emulation.setCPUThrottlingRate", {"rate": 4})
            idle = await page.evaluate("""async () => { let n = 0, on = true; const t = () => { n++; if (on) requestAnimationFrame(t); }; requestAnimationFrame(t); await new Promise((r) => setTimeout(r, 700)); on = false; return +(n / 0.7).toFixed(1); }""")
            r = {"idle_fps": idle}
            for k, sel in (("tab", f"{TABS} button:nth-of-type(3)"), ("tab_back", f"{TABS} button:nth-of-type(1)"), ("tab2", f"{TABS} button:nth-of-type(2)")):
                r[k] = await page.evaluate(FPS_JS, sel)
            await cdp.send("Emulation.setCPUThrottlingRate", {"rate": 1})
            out[name] = r
            print(name, json.dumps(r), flush=True)
        await b.close()


if __name__ == "__main__":
    asyncio.run(main())
