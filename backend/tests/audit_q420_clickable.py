"""Q-420 DOM audit: every visible content image (≥48 px) on the audited pages sits inside a link or button. Prints offenders per page."""
import asyncio
import json
import sys
from playwright.async_api import async_playwright

BASE = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0]
JS = """() => [...document.querySelectorAll('img')].filter(i => { const r = i.getBoundingClientRect();
  return r.width >= 48 && r.height >= 48 && i.complete && i.naturalWidth > 0 && !i.closest('a,button,[role=button],[data-testid=viewer],[aria-hidden=true],header,[data-testid=tv-screen]') && getComputedStyle(i).visibility !== 'hidden'; })
  .map(i => (i.alt || i.src.split('/').slice(-2).join('/')).slice(0, 60))"""


async def main():
    async with async_playwright() as p:
        br = await p.chromium.launch()
        c = await br.new_context(viewport={"width": 1440, "height": 900})
        await c.request.post(f"{BASE}/api/auth/login", data={"email": "owner@vvinterio.test", "password": __import__("dotenv").dotenv_values("/app/backend/.env")["SEED_STAFF_PASSWORD"]})
        g = lambda path: c.request.get(f"{BASE}/api{path}")
        site = await (await g("/public/site")).json()
        slug = site["inspiration"][0]["slug"]
        item = (await (await g("/library/items?limit=1")).json())["items"][0]["key"]
        pkg = (await (await g("/packages")).json())
        pkg = (pkg.get("packages") if isinstance(pkg, dict) else pkg)[0]["id"]
        tour = await (await g("/demo/tour")).json()
        sid = (await (await c.request.post(f"{BASE}/api/families/{tour['family_id']}/present")).json())["id"]
        pages = ["/", "/inspiration", f"/inspiration/{slug}", "/homes/green-meadows", "/starter", f"/woa/item/{item}", "/studio/growth", "/studio/rights", f"/packages/{pkg}",
                 "/societies/dcd379aacebe/looks", "/boards", "/library"]
        chapters = ["indesign", "customise", "moodboards", "review"]
        bad, pg = {}, await c.new_page()
        for path in pages + [f"present:{ch}" for ch in chapters]:
            if path.startswith("present:"):
                await c.request.patch(f"{BASE}/api/present/{sid}", data={"chapter": path.split(":")[1]})
                await pg.goto(f"{BASE}/present/{sid}", wait_until="domcontentloaded")
            else:
                await pg.goto(f"{BASE}{path}", wait_until="domcontentloaded")
            await pg.wait_for_timeout(4500)
            for _ in range(3):
                await pg.mouse.wheel(0, 2500)
                await pg.wait_for_timeout(600)
            off = await pg.evaluate(JS)
            print(f"{path}: {len(off)} non-clickable", off[:4])
            if off:
                bad[path] = off
        await c.request.post(f"{BASE}/api/present/{sid}/end")
        await br.close()
        print("Q420_TOTAL", sum(len(v) for v in bad.values()))
        json.dump(bad, open("/tmp/q420.json", "w"), indent=1)
        sys.exit(1 if bad else 0)

asyncio.run(main())
