"""LG-C performance budgets: bundle size + FCP, pre-LG build (git 649ac82^) vs current build, both production builds served locally.
FCP: 5 key public pages × desktop (1440) + mobile (390, 4x CPU), interleaved runs, median."""
import asyncio
import glob
import gzip
import http.server
import json
import os
import socketserver
import statistics
import threading

from playwright.async_api import async_playwright

BUILDS = {"pre_lg": ("/tmp/prelg_build", 5071), "now": ("/tmp/lgbuild", 5072)}
PAGES = ["/", "/designs/minimal-06", "/homes", "/price-calculator", "/book-visit"]
RUNS = 3


def size(root):
    out = {}
    for kind in ("js", "css"):
        files = glob.glob(f"{root}/static/{kind}/*.{kind}")
        main = [f for f in files if os.path.basename(f).startswith("main.")]
        gz = lambda fs: round(sum(len(gzip.compress(open(f, "rb").read(), 9)) for f in fs) / 1024, 1)
        out[kind] = {"main_gz_kb": gz(main), "all_gz_kb": gz(files), "files": len(files)}
    media = glob.glob(f"{root}/static/media/*")
    out["media_kb"] = round(sum(os.path.getsize(f) for f in media) / 1024, 1)
    return out


def serve(root, port):
    class SPA(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a, **k):
            super().__init__(*a, directory=root, **k)

        def log_message(self, *a):
            pass

        def send_head(self):
            if not os.path.exists(os.path.join(root, self.path.split("?")[0].lstrip("/"))):
                self.path = "/index.html"
            return super().send_head()
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    s = socketserver.ThreadingTCPServer(("127.0.0.1", port), SPA)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s


async def fcp(p, port, path, mobile):
    b = await p.chromium.launch()
    ctx = await b.new_context(viewport={"width": 390, "height": 844} if mobile else {"width": 1440, "height": 900}, is_mobile=mobile)
    page = await ctx.new_page()
    if mobile:
        cdp = await ctx.new_cdp_session(page)
        await cdp.send("Emulation.setCPUThrottlingRate", {"rate": 4})
    await page.goto(f"http://127.0.0.1:{port}{path}", wait_until="load")
    await page.wait_for_timeout(800)
    v = await page.evaluate("(performance.getEntriesByName('first-contentful-paint')[0] || {}).startTime || null")
    await b.close()
    return v


async def main():
    res = {"bundle": {k: size(v[0]) for k, v in BUILDS.items()}}
    srv = [serve(*v) for v in BUILDS.values()]
    raw = {}
    async with async_playwright() as p:
        await fcp(p, 5072, "/", False)
        for _ in range(RUNS):
            for path in PAGES:
                for mobile in (False, True):
                    for k, (_, port) in BUILDS.items():
                        raw.setdefault(f"{path}|{'mobile' if mobile else 'desktop'}", {}).setdefault(k, []).append(await fcp(p, port, path, mobile))
    for s in srv:
        s.shutdown()
    rows = {}
    for key, v in raw.items():
        a, b = statistics.median([x for x in v["pre_lg"] if x]), statistics.median([x for x in v["now"] if x])
        rows[key] = {"pre_lg_ms": round(a, 1), "now_ms": round(b, 1), "added_ms": round(b - a, 1)}
    res["fcp"] = rows
    res["max_added_ms"] = max(r["added_ms"] for r in rows.values())
    res["budget"] = {"must_ms": 150, "plan_ms": 50}
    json.dump(res, open("/app/test_reports/lg/lgc_perf.json", "w"), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    asyncio.run(main())
