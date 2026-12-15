"""LG-C quality checks (read-only):
1 smoothness — fps during toggle / tabs / dialog under 4x CPU throttle (Chromium) on /studio/design-kit
2 reduced motion — no running animations after toggle / tab change
3 Safari (WebKit) + Firefox — no refraction class, clean frosted glass, no page errors (public + staff pages)
4 reduced transparency (?lg=solid, same CSS as the OS setting) — no backdrop blur left on glass
5 TV at 1920x1080 — smallest text on the paired stage (3 m rule: ≥ 24 px body)
6 390 px phones — no horizontal overflow on every area page
7 the two fixed wraps — 'Charcoal' chip row at 1440, TV heading line count at 390"""
import asyncio
import json

from lg_shots import AREAS, BASE, api, db, login, settle, PW
from playwright.async_api import async_playwright

FPS_JS = """async (sel) => { const el = document.querySelector(sel); let n = 0, worst = 0, last = performance.now(); let on = true;
  const tick = (t) => { n++; worst = Math.max(worst, t - last); last = t; if (on) requestAnimationFrame(tick); }; requestAnimationFrame(tick);
  const t0 = performance.now(); el.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true })); el.click(); await new Promise((r) => setTimeout(r, 700)); on = false; const s = (performance.now() - t0) / 1000;
  return { fps: +(n / s).toFixed(1), worst_frame_ms: +worst.toFixed(1) }; }"""
ANIM_JS = "() => document.getAnimations().filter((a) => a.playState === 'running' && a.effect && a.effect.getComputedTiming().duration > 50).length"
OVERFLOW_JS = "() => ({ sw: document.documentElement.scrollWidth, w: innerWidth })"
BLUR_JS = """() => [...document.querySelectorAll('.glass,.lg-glass')].filter((e) => { const c = getComputedStyle(e); return (c.backdropFilter && c.backdropFilter !== 'none') || (c.webkitBackdropFilter && c.webkitBackdropFilter !== 'none'); }).length"""
MINFONT_JS = """() => { let min = 999, where = ''; const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (w.nextNode()) { const t = w.currentNode; const el = t.parentElement; if (!t.textContent.trim() || !el) continue; const r = el.getBoundingClientRect();
    if (r.width < 2 || r.bottom < 0 || r.top > innerHeight) continue; const px = parseFloat(getComputedStyle(el).fontSize); if (px < min) { min = px; where = t.textContent.trim().slice(0, 40); } }
  return { min_px: min, text: where }; }"""


async def main():
    out = {}
    tok = api("POST", "/auth/login", {"email": "owner@vvinterio.test", "password": PW})["token"]
    async with async_playwright() as p:
        b = await p.chromium.launch()
        # 1 + 2
        for motion in ("no-preference", "reduce"):
            ctx = await b.new_context(viewport={"width": 1440, "height": 900}, reduced_motion=motion)
            page = await ctx.new_page()
            await login(page)
            await page.goto(BASE + "/studio/design-kit")
            await settle(page)
            cdp = await ctx.new_cdp_session(page)
            await cdp.send("Emulation.setCPUThrottlingRate", {"rate": 4})
            r = {}
            for name, sel in (("toggle", "[data-testid=lg-toggle]"), ("tabs", "[data-testid=lg-tabs] button:nth-of-type(2)"),
                              ("rooms", "[data-testid=lg-rooms] button:nth-of-type(3)"), ("dialog", "[data-testid=lg-open-dialog]")):
                try:
                    r[name] = await page.evaluate(FPS_JS, sel)
                    if motion == "reduce":
                        r[name]["running_animations_after_80ms"] = await page.evaluate("() => new Promise((res) => setTimeout(() => res(document.getAnimations().filter((a) => a.playState === 'running').length), 80))")
                    if name == "dialog":
                        await page.keyboard.press("Escape")
                        await page.wait_for_timeout(400)
                except Exception as e:
                    r[name] = {"error": str(e)[:120]}
            out[f"motion_{motion}_cpu4x"] = r
            await ctx.close()
        # 4 reduced transparency
        ctx = await b.new_context(viewport={"width": 1440, "height": 900})
        page = await ctx.new_page()
        await login(page)
        rt = {}
        for path in ("/studio/home", "/families", "/studio/design-kit", "/masters/dcd379aacebe"):
            await page.goto(BASE + path + ("&" if "?" in path else "?") + "lg=solid")
            await settle(page)
            rt[path] = {"glass_with_blur": await page.evaluate(BLUR_JS), "solid_class": await page.evaluate("document.documentElement.classList.contains('lg-solid')")}
        out["reduced_transparency"] = rt
        # 6 phones 390
        await ctx.close()
        ctx = await b.new_context(viewport={"width": 390, "height": 844})
        page = await ctx.new_page()
        await login(page)
        ov = {}
        for a, pages in AREAS.items():
            for name, path in pages:
                if path in ("PRESENT", "TV"):
                    continue
                await page.goto(BASE + path)
                await settle(page)
                r = await page.evaluate(OVERFLOW_JS)
                ov[f"{a}/{name}"] = r["sw"] - r["w"]
        out["phone_390_overflow_px"] = {k: v for k, v in ov.items() if v > 0} or "none"
        # 7 wraps
        await page.goto(BASE + "/tv")
        await settle(page)
        out["tv_heading_lines_390"] = await page.evaluate("() => { const h = document.querySelector('[data-testid=tv-pairing] h1'); return Math.round(h.getBoundingClientRect().height / parseFloat(getComputedStyle(h).lineHeight)); }")
        await ctx.close()
        ctx = await b.new_context(viewport={"width": 1440, "height": 900})
        page = await ctx.new_page()
        await page.goto(BASE + "/designs/minimal-06")
        await settle(page)
        out["palette_rows_1440"] = await page.evaluate("() => new Set([...document.querySelectorAll('[data-testid=public-design-palette] > span')].map((s) => Math.round(s.getBoundingClientRect().top))).size")
        await ctx.close()
        # 5 TV stage 1920x1080
        fam = api("POST", "/families", {"name": "TEST_LG TV", "mobile": "9876509933"}, tok)["id"]
        sid = api("POST", f"/families/{fam}/present", {}, tok)["id"]
        try:
            code = api("POST", f"/present/{sid}/tv", {}, tok)["code"]
            ctx = await b.new_context(viewport={"width": 1920, "height": 1080})
            tv = await ctx.new_page()
            await tv.goto(BASE + "/tv")
            await settle(tv)
            out["tv_pairing_min_text"] = await tv.evaluate(MINFONT_JS)
            await tv.click("[data-testid=tv-code-input-0]")
            await tv.keyboard.type(code, delay=60)
            await settle(tv)
            await tv.wait_for_timeout(2500)
            out["tv_stage_min_text"] = await tv.evaluate(MINFONT_JS)
            await tv.screenshot(path="/app/test_reports/lg/lgc_tv_1920.jpg", type="jpeg", quality=70)
            await ctx.close()
        finally:
            db.projects.delete_one({"id": fam, "name": {"$regex": "TEST_LG"}})
            db.present_sessions.delete_many({"family_id": fam})
            db.tv_links.delete_many({"session_id": sid})
        await b.close()
        # 3 WebKit + Firefox
        for kind in ("webkit", "firefox"):
            try:
                br = await getattr(p, kind).launch()
            except Exception as e:
                out[kind] = {"launch_error": str(e).splitlines()[0][:160]}
                continue
            ctx = await br.new_context(viewport={"width": 1440, "height": 900})
            page = await ctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)[:140]))
            res = {}
            for path in ("/", "/designs/minimal-06", "/tv"):
                await page.goto(BASE + path)
                await settle(page)
                res[path] = {"refract_class": await page.evaluate("document.documentElement.classList.contains('lg-refract')"), "area": await page.evaluate("document.documentElement.dataset.area || null")}
                await page.screenshot(path=f"/app/test_reports/lg/lgc_{kind}_{path.strip('/').replace('/', '_') or 'home'}_1440.jpg", type="jpeg", quality=60)
            await login(page)
            await page.goto(BASE + "/families")
            await settle(page)
            res["/families"] = {"refract_class": await page.evaluate("document.documentElement.classList.contains('lg-refract')")}
            await page.screenshot(path=f"/app/test_reports/lg/lgc_{kind}_families_1440.jpg", type="jpeg", quality=60)
            res["page_errors"] = errs
            out[kind] = res
            await br.close()
    json.dump(out, open("/app/test_reports/lg/lgc_quality.json", "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    asyncio.run(main())
