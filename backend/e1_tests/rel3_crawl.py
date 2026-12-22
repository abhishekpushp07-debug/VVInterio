"""REL3 P1: scripted crawl of every web route as each role (+ public) at 1280 and 390 → /app/memory/product/rel3/crawl/<role>.json.
Read-only: every non-GET /api call made by a page is answered with a fake 204 (counted, never sent), so nothing real changes.
Console "Failed to load resource" lines are not double-counted: every failing call is in `calls` with its URL. Invalid-token probes expect their
designed 404 / 410. Records console errors, unexpected 4xx/5xx (401/403 role refusals excluded), broken pictures, horizontal overflow, first content > 3 s.
Param routes are resolved from links harvested on the pages (one per pattern). Usage: python rel3_crawl.py <role|public> [route-filter]"""
import json
import os
import re
import sys
import time

from playwright.sync_api import sync_playwright

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import PW  # noqa: E402
from vb2_shots import SHELL, URL  # noqa: E402

OUT = "/app/memory/product/rel3/crawl"
SRC = "/app/frontend/src"
ROLES = {"owner": "owner@vvinterio.test", "consultant": "consultant@vvinterio.test", "designer": "designer@vvinterio.test",
         "estimator": "estimator@vvinterio.test", "frontdesk": "frontdesk@vvinterio.test"}
PUBLIC = ["/", "/homes", "/portfolio", "/process", "/visit", "/book-visit", "/why-vv", "/inspiration", "/films", "/privacy", "/terms", "/health",
          "/signin", "/tv", "/price-calculator", "/s/rel3-not-a-token", "/q/rel3-not-a-token", "/f/rel3-not-a-token", "/share/favourites/rel3-not-a-token",
          "/estimate/rel3-not-a-token", "/experience/"]
SKIP = {"*", "/signin"}
WIDTHS = (1280, 390)
HOST = URL.split("://", 1)[1].rstrip("/")
IGNORE = re.compile(r"Failed to load resource|Download the React DevTools|\[HMR\]|webpack|ResizeObserver loop|net::ERR_ABORTED|favicon", re.I)


def routes():
    out = []
    for f in ("StaffRoutes.jsx",):
        for p in re.findall(r'path="([^"]+)"', open(f"{SRC}/{f}").read()):
            if p not in SKIP:
                out.append(p if p.startswith("/") else "/" + p)
    return list(dict.fromkeys(out))


def seeds():
    """One real id per param route the pages don't link to (read-only visits; writes are faked)."""
    from uitest_card1_fixture import db
    one = lambda c, q=None, f="id": (db[c].find_one(q or {}, {"_id": 0, f: 1}, sort=[("_id", -1)]) or {}).get(f)  # noqa: E731
    soc = one("sites", {"vv1": {"$ne": True}, "test_only": {"$ne": True}}) or "5c38b20e89f9"
    fam = one("projects", {"kind": "family", "flats.0": {"$exists": True}, "archived": {"$ne": True}})
    ps = one("present_sessions", {"family_id": {"$in": db.projects.distinct("id", {"kind": "family", "archived": {"$ne": True}})}, "ended_at": None})  # REL3: an open meeting of a live family
    unit = one("units", {"site_id": soc, "tower_id": {"$exists": True}, "label": {"$exists": True}}, "label")
    # /vv/meet/:sid and /vv/customers/:fid need a Veena Vatika family — preview has none (listed in findings, not seeded with a wrong-kind id)
    out = {"/present/:sid": f"/present/{ps}", "/vv/models/:mid": f"/vv/models/{one('models', {'deleted_at': None})}",
           "/vv/pdfs/:jid": f"/vv/pdfs/{one('pdf_jobs', {'status': 'done', 'place_kind': 'vv_model', 'archived_at': None})}",
           "/add/towers/:tid/flats/new": f"/add/towers/{one('towers')}/flats/new", "/societies/:id": f"/societies/{soc}", "/societies/:id/looks": f"/societies/{soc}/looks",
           "/societies/:id/flats/:label": f"/societies/{soc}/flats/{unit}", "/flat-types/:id": f"/flat-types/{one('layouts', {'site_id': soc})}",
           "/families/:id/pricing": f"/families/{fam}/pricing", "/studio/quotations/:qid": f"/studio/quotations/{one('quotations')}"}
    return {k: v for k, v in out.items() if "None" not in v}


def pattern(r):
    return re.compile("^" + re.sub(r":[a-z]+", r"[^/]+", r.rstrip("*")) + "$", re.I)


def login(pg, email):
    pg.goto(f"{URL}/signin")
    pg.fill('[data-testid="signin-email-input"]', email)
    pg.fill('[data-testid="signin-password-input"]', PW)
    pg.press('[data-testid="signin-password-input"]', "Enter")
    pg.wait_for_selector('[data-testid="signin-form"]', state="detached", timeout=30000)
    pg.wait_for_timeout(1500)


def visit(pg, path, st):
    st.update(console=[], calls=[], writes=0, missing=[])
    t = time.time()
    try:
        pg.goto(URL + path, wait_until="domcontentloaded", timeout=30000)
        pg.wait_for_function("document.body && document.body.innerText.trim().length > 20", timeout=15000)
        first = round(time.time() - t, 2)
    except Exception as e:  # noqa: BLE001
        first = None
        st["console"].append(f"load: {str(e)[:160]}")
    try:
        pg.wait_for_load_state("networkidle", timeout=8000)
    except Exception:  # noqa: BLE001 — polling pages never go idle
        pass
    pg.wait_for_timeout(600)
    info = pg.evaluate("""() => ({
      overflow: document.documentElement.scrollWidth - window.innerWidth,
      broken: [...document.images].filter(i => i.complete && i.naturalWidth === 0 && i.offsetParent !== null && !i.closest('[data-fallback]')).map(i => i.currentSrc || i.src).slice(0, 5),
      links: [...document.querySelectorAll('a[href]')].map(a => a.getAttribute('href')).filter(h => h && h.startsWith('/')).slice(0, 400),
      final: location.pathname})""")
    return {"path": path, "final": info["final"], "first_s": first, "console": st["console"][:6], "calls": st["calls"][:6], "writes_blocked": st["writes"], "missing_pictures": len(st["missing"]),
            "broken": info["broken"], "overflow": info["overflow"], "links": info["links"]}


def run(role, filt=None):
    os.makedirs(OUT, exist_ok=True)
    todo = PUBLIC if role == "public" else routes()
    pats = {r: pattern(r) for r in todo if ":" in r}
    static = [r for r in todo if ":" not in r]
    if filt:
        static = [r for r in static if filt in r]
    res, done_pat = [], set()
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=SHELL, args=["--no-sandbox"])
        for w in WIDTHS:
            ctx = b.new_context(viewport={"width": w, "height": 900})
            pg = ctx.new_page()
            st = {"console": [], "calls": [], "writes": 0, "missing": []}

            def on_route(route, req):
                if "/api/" in req.url and req.method != "GET" and "/api/auth/" not in req.url:
                    st["writes"] += 1
                    return route.fulfill(status=204, body="")
                rest = req.url.split(HOST, 1)[1]  # served from inside the pod (the app itself), so the preview edge's bot check never rate-limits the crawl
                local = ("http://127.0.0.1:8001" if rest.startswith("/api/") else "http://127.0.0.1:3000") + rest
                try:
                    return route.fulfill(response=route.fetch(url=local, headers={**req.headers, "host": "127.0.0.1"}, max_redirects=0, timeout=60000))
                except Exception:  # noqa: BLE001 — a page navigated away mid-request
                    return route.abort()
            pg.route(lambda u: u.startswith(URL), on_route)
            pg.on("console", lambda m: m.type == "error" and not IGNORE.search(m.text) and st["console"].append(m.text[:240]))
            pg.on("pageerror", lambda e: st["console"].append(f"pageerror: {str(e)[:240]}"))
            pg.on("response", lambda r: "/api/media/" in r.url and r.status == 404 and st["missing"].append(r.url.split("/api", 1)[1][:80]))  # a gone picture → its calm tile
            pg.on("response", lambda r: "/api/" in r.url and r.status >= 400 and not ("/api/media/" in r.url and r.status == 404) and r.status not in (401, 403) and not ("rel3-not-a-token" in r.url and r.status in (404, 410)) and st["calls"].append(f"{r.status} {r.request.method} {r.url.split('/api', 1)[1][:120]}"))
            if role != "public":
                login(pg, ROLES[role])
            queue = list(static) + ([] if role == "public" or filt else list(seeds().values()))
            seen = set()
            while queue:
                path = queue.pop(0)
                if path in seen:
                    continue
                seen.add(path)
                r = visit(pg, path, st)
                r["width"] = w
                for h in r.pop("links"):
                    h = h.split("?")[0].split("#")[0]
                    for pr, rx in pats.items():
                        if pr not in done_pat and rx.match(h):
                            done_pat.add(pr)
                            if h not in seen and h not in queue:
                                queue.append(h)
                res.append(r)
            ctx.close()
            done_pat = set()
        b.close()
    unresolved = [pr for pr in pats if not any(pats[pr].match(x["path"]) for x in res)]
    bad = [x for x in res if x["console"] or x["calls"] or x["broken"] or x["overflow"] > 1 or not x["first_s"] or x["first_s"] > 3]
    json.dump({"role": role, "pages": len(res), "issues": len(bad), "unresolved_param_routes": unresolved, "results": res}, open(f"{OUT}/{role}{'-' + re.sub(r'[^a-z0-9]+', '_', filt) if filt else ''}.json", "w"), indent=1)
    print(role, "pages", len(res), "issues", len(bad), "unresolved", len(unresolved))


if __name__ == "__main__":
    run(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
