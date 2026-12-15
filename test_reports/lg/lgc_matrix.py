"""LG-C device matrix (Q-725): 12 key pages × 360 / 768 / 1024 / 1440 × Chromium, WebKit (Safari engine), Firefox.
Broken layout = horizontal overflow > 1 px, or a page error (dev-server HMR chunk reloads ignored), or an empty main area. Screenshots for 4 pages per browser/width."""
import asyncio
import json

from lg_shots import BASE, login, settle
from playwright.async_api import async_playwright

PAGES = [("public-home", "/"), ("public-design", "/designs/minimal-06"), ("public-flat", "/homes/green-meadows/C/1102"), ("public-calc", "/price-calculator"),
         ("tv", "/tv"), ("studio-home", "/studio/home"), ("families", "/families"), ("family", "/families/c2e14e50a00b"), ("indesign", "/indesign"),
         ("masters", "/masters/dcd379aacebe"), ("flat-types", "/masters/flat-types"), ("people", "/people")]
SHOTS = {"public-design", "families", "masters", "tv"}
WIDTHS = [(360, 780), (768, 1024), (1024, 768), (1440, 900)]
NOISE = ("__emergent_overlay__", "Loading chunk", "ChunkLoadError", "ResizeObserver")


async def main():
    out, broken = {}, []
    async with async_playwright() as p:
        for kind in ("chromium", "webkit", "firefox"):
            br = await getattr(p, kind).launch()
            for w, h in WIDTHS:
                ctx = await br.new_context(viewport={"width": w, "height": h})
                page = await ctx.new_page()
                errs = []
                page.on("pageerror", lambda e: errs.append(str(e)[:140]))
                await login(page)
                for name, path in PAGES:
                    errs.clear()
                    await page.goto(BASE + path)
                    await settle(page)
                    r = await page.evaluate("() => ({ over: document.documentElement.scrollWidth - innerWidth, text: (document.querySelector('main') || document.body).innerText.trim().length })")
                    real = [e for e in errs if not any(n in e for n in NOISE)]
                    key = f"{kind}/{w}/{name}"
                    out[key] = {"overflow_px": r["over"], "text_chars": r["text"], "errors": real}
                    if r["over"] > 1 or real or r["text"] < 20:
                        broken.append(key)
                    if name in SHOTS:
                        await page.screenshot(path=f"/app/test_reports/lg/lgc_matrix_{kind}_{w}_{name}.jpg", type="jpeg", quality=45)
                print(kind, w, "done", flush=True)
                await ctx.close()
            await br.close()
    json.dump({"broken": broken, "results": out}, open("/app/test_reports/lg/lgc_matrix.json", "w"), indent=1)
    print("BROKEN", broken)


if __name__ == "__main__":
    asyncio.run(main())
