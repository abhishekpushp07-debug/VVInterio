"""LG public-page speed: FCP on /designs/minimal-06 from a PRODUCTION build (served locally), median of N runs.
A = shipped (silk after first paint) · B = no silk at all (silk request blocked) · C = old eager silk (class set before first paint)."""
import asyncio
import http.server
import json
import os
import socketserver
import statistics
import threading

from playwright.async_api import async_playwright

ROOT, PORT, RUNS = "/tmp/lgbuild", 5055, 12


class SPA(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=ROOT, **k)

    def log_message(self, *a):
        pass

    def send_head(self):
        if not os.path.exists(os.path.join(ROOT, self.path.split("?")[0].lstrip("/"))):
            self.path = "/index.html"
        return super().send_head()


async def one(p, mode, out):
    if True:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width": 1440, "height": 900})
        page = await ctx.new_page()
        if mode == "B":
            await page.route("**/silk*.svg", lambda r: r.abort())
        if mode == "C":
            await page.add_init_script("document.documentElement.classList.add('lg-silk-on')")
        await page.goto(f"http://127.0.0.1:{PORT}/designs/minimal-06", wait_until="load")
        await page.wait_for_timeout(1500)
        fcp = await page.evaluate("(performance.getEntriesByName('first-contentful-paint')[0] || {}).startTime || null")
        silk = await page.evaluate("document.documentElement.classList.contains('lg-silk-on')")
        out.append({"fcp": fcp, "silk_on": silk})
        await b.close()


def summary(out):
    vals = [x["fcp"] for x in out if x["fcp"]]
    return {"median_ms": round(statistics.median(vals), 1), "runs": [round(v, 1) for v in vals], "silk_on_after_load": out[-1]["silk_on"]}


async def main():
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    srv = socketserver.ThreadingTCPServer(("127.0.0.1", PORT), SPA)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    raw = {"A": [], "B": [], "C": []}
    async with async_playwright() as p:
        await one(p, "A", [])  # warm-up
        for _ in range(RUNS):  # interleaved so drift hits all modes equally
            for m in ("B", "A", "C"):
                await one(p, m, raw[m])
    res = {m: summary(v) for m, v in raw.items()}
    srv.shutdown()
    res["added_fcp_ms_shipped_vs_no_silk"] = round(res["A"]["median_ms"] - res["B"]["median_ms"], 1)
    res["added_fcp_ms_old_eager_vs_no_silk"] = round(res["C"]["median_ms"] - res["B"]["median_ms"], 1)
    res["budget_ms"] = 50
    res["pass"] = res["added_fcp_ms_shipped_vs_no_silk"] <= 50
    json.dump(res, open("/app/test_reports/lg/speed_fcp_minimal06.json", "w"), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    asyncio.run(main())
