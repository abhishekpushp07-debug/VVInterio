"""HOME H1 browser check (TEST-ONLY fixture uitest HOME1). Exits 1 on any failure.
- Model A (T-site): connected header, no ♥, own buttons hidden, fit at 1280 / 1024 / 390, full screen + Esc, a forged message ignored, leave and come back.
- Model B (OLIVE, real): plays inside Home (Palettes, Customise, Lock view), header just "Home"; 15 s timeout + Retry on a never-loading link.
- Model C and the no-flat meeting: no Home chapter. "InDesign in meeting" ON shows InDesign next to Home; OFF hides it.
Run: python e1_tests/home1_browser_check.py"""
import glob
import json
import sys
import time

from playwright.sync_api import sync_playwright

FX = json.load(open("/app/memory/product/home1/fixture.json"))
BASE = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0]
SHELL = sorted(glob.glob("/pw-browsers/chromium_headless_shell-*/chrome-headless-shell-linux-*/chrome-headless-shell"))[-1]
FIT = """() => { const f = document.querySelector('[data-testid=home-frame]').getBoundingClientRect(); const d = document.documentElement;
  return {sh: d.scrollHeight, ih: innerHeight, sw: d.scrollWidth, iw: innerWidth, top: f.top, left: f.left, right: f.right, bottom: f.bottom, w: f.width, h: f.height} }"""
out = []


def ctx_for(p, w, h):
    b = p.chromium.launch(executable_path=SHELL)
    c = b.new_context(viewport={"width": w, "height": h}, has_touch=w < 500)
    c.request.post(f"{BASE}/api/auth/login", data={"email": "owner@vvinterio.test", "password": "VVstudio#2026"})
    pg = c.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    return b, c, pg, errs


def bar(pg):
    pg.wait_for_selector('[data-testid="present-header"]', timeout=30000)
    pg.wait_for_timeout(600)
    return pg.locator('[data-testid="present-header"]').inner_text()


def fit_ok(pg, label):
    f = pg.evaluate(FIT)
    ok = f["sh"] <= f["ih"] + 1 and f["sw"] <= f["iw"] + 1 and f["left"] == 0 and abs(f["right"] - f["iw"]) <= 1 and abs(f["bottom"] - f["ih"]) <= 1 and f["top"] <= 52  # H4 REQ-3108: the whole page below one slim bar
    out.append({label: f, "ok": ok})
    assert ok, (label, f)


def model_a(p, w, h):
    b, c, pg, errs = ctx_for(p, w, h)
    pg.goto(f"{BASE}{FX['a']['meet']}?chapter=home")
    fr = pg.frame_locator('[data-testid="home-frame"]')
    pg.wait_for_function("document.querySelector('[data-testid=home-title]')?.textContent.startsWith('Home · ')", timeout=20000)
    t1 = pg.inner_text('[data-testid="home-title"]')
    fr.locator('button[data-s="kitchen"]').click()
    fr.locator('button[data-l="3"]').click()
    pg.wait_for_function("document.querySelector('[data-testid=home-title]')?.textContent === 'Home · Kitchen · Coastal Haze'", timeout=8000)
    fr.locator('button[data-c="4"]').click()
    pg.wait_for_function("document.querySelector('[data-testid=home-title]')?.textContent === 'Home · Kitchen · My colours'", timeout=8000)
    assert fr.locator("#save").is_hidden() and fr.locator("#openSaved").is_hidden() and fr.locator("#copy").is_hidden()
    assert pg.locator('[data-testid="home-heart"]').count() == 1  # H1 REQ-3073 (no ♥) is superseded by H2: exactly one ♥, ours, outside the site
    fit_ok(pg, f"A-{w}")
    pg.evaluate("window.postMessage({vv:'home', v:1, type:'state', space:{id:'x', name:'Forged'}, title:'Forged', link:'x'}, '*')")  # not from our frame
    pg.wait_for_timeout(600)
    assert pg.inner_text('[data-testid="home-title"]') == "Home · Kitchen · My colours"
    if w == 1280:
        pg.click('[data-testid="home-fullscreen"]')
        pg.wait_for_selector('[data-testid="home-stage"][data-full="true"]')
        f = pg.evaluate(FIT)
        assert f["left"] == 0 and f["right"] >= f["iw"] - 1 and f["bottom"] >= f["ih"] - 1 and f["h"] >= f["ih"] - 70, f
        fr.locator('button[data-s="master"]').click()  # still works in full screen
        pg.wait_for_function("document.querySelector('[data-testid=home-title]')?.textContent.startsWith('Home · Master Bedroom')", timeout=8000)
        native = pg.evaluate("!!document.fullscreenElement")
        if native:  # the browser's own Esc (synthetic keys can't press it in headless) → fullscreenchange closes ours
            pg.evaluate("document.exitFullscreen()")
        else:
            pg.click('[data-testid="home-title"]')
            pg.keyboard.press("Escape")
        pg.wait_for_selector('[data-testid="home-stage"][data-full="false"]', timeout=5000)
        pg.click('[data-testid="home-fullscreen"]')
        pg.click('[data-testid="home-fullscreen-close"]')
        pg.wait_for_selector('[data-testid="home-stage"][data-full="false"]', timeout=5000)
        out.append({"native_fullscreen": native})
        pg.click('[data-testid="home-chapters-btn"]')  # JRN-2282: leave and come back (H4: the chapter switch sits in Home's slim bar)
        pg.click('[data-testid="home-chapters-customise"]')
        pg.wait_for_selector('[data-testid="chapter-home"]', state="detached")
        pg.locator('[data-testid="present-header"]').get_by_text("Home", exact=True).click()
        pg.wait_for_function("document.querySelector('[data-testid=home-title]')?.textContent.startsWith('Home · ')", timeout=20000)
    out.append({f"A-{w}": {"first": t1, "errors": errs}})
    assert not errs, errs
    b.close()


def model_b(p, w, h):
    b, c, pg, errs = ctx_for(p, w, h)
    pg.goto(f"{BASE}{FX['b']['meet']}?chapter=home")
    pg.wait_for_selector('[data-testid="home-loading"]', state="detached", timeout=25000)
    fr = pg.frame_locator('[data-testid="home-frame"]')
    fr.locator("#grid button.palette").nth(3).wait_for(timeout=20000)
    t0 = fr.locator("#title").inner_text()
    fr.locator("#grid button.palette").nth(6).click()
    pg.wait_for_timeout(800)
    t1 = fr.locator("#title").inner_text()
    l0 = fr.locator("#lock").inner_text()
    fr.locator("#lock").click()
    pg.wait_for_timeout(500)
    l1 = fr.locator("#lock").inner_text()
    fr.locator("#custom").click()
    pg.wait_for_timeout(500)
    edit = fr.locator("#edit").is_visible()
    title = pg.inner_text('[data-testid="home-title"]')
    out.append({f"B-{w}": {"palette": [t0, t1], "lock": [l0, l1], "customise": edit, "header": title, "errors": errs}})
    assert t0 != t1 and l0 != l1 and edit and title.startswith("Home") and not errs  # the Owner added VV Connect to OLIVE on 29 Dec → "Home · <space> · <look>"
    fit_ok(pg, f"B-{w}")
    b.close()


def no_home(p):
    b, c, pg, errs = ctx_for(p, 1280, 800)
    for k, path in (("c", FX["c"]["meet"]), ("noflat", FX["noflat"]["present"])):
        c.request.patch(f"{BASE}/api/present/{FX[k]['session']}", data={"chapter": "welcome"})  # a meeting left on Home keeps that tab while it is open
        pg.goto(f"{BASE}{path}")
        txt = bar(pg)
        assert "\nHome\n" not in f"\n{txt}\n" and "InDesign" not in txt, (k, txt)
    c.request.patch(f"{BASE}/api/present/{FX['a']['session']}", data={"chapter": "welcome"})  # H4: a meeting on Home has no chapter header (whole page)
    c.request.patch(f"{BASE}/api/home1/settings", data={"indesign_in_meeting": True})
    pg.goto(f"{BASE}{FX['a']['meet']}")
    on = bar(pg)
    c.request.patch(f"{BASE}/api/home1/settings", data={"indesign_in_meeting": False})
    pg.goto(f"{BASE}{FX['a']['meet']}")
    off = bar(pg)
    out.append({"indesign_on": on.split("\n")[:6], "indesign_off": off.split("\n")[:6]})
    assert on.split("\n").index("InDesign") == on.split("\n").index("Home") + 1 and "InDesign" not in off
    b.close()


def timeout(p):
    b, c, pg, errs = ctx_for(p, 1280, 800)
    mid = FX["b"]["model"]
    put = c.request.put(f"{BASE}/api/vv/models/{mid}/home-link", data={"url": f"{BASE}/api/home1/tsite/hang"})
    try:
        pg.goto(f"{BASE}{FX['b']['meet']}?chapter=home")
        pg.wait_for_selector('[data-testid="home-loading"]', timeout=30000)
        t = time.time()
        pg.wait_for_selector('[data-testid="home-slow"]', timeout=25000)
        took = time.time() - t
        assert "Home is taking long to open" in pg.inner_text('[data-testid="home-slow"]') and 13 <= took <= 18, took
        pg.click('[data-testid="home-retry"]')
        pg.wait_for_selector('[data-testid="home-loading"]', timeout=3000)
        pg.click('[data-testid="home-chapters-btn"]')
        pg.click('[data-testid="home-chapters-review"]')
        pg.wait_for_selector('[data-testid="chapter-home"]', state="detached", timeout=8000)
        out.append({"timeout_s": round(took, 1)})
    finally:
        c.request.post(f"{BASE}/api/vv/changes/{put.json()['undo_id']}/undo")  # OLIVE back exactly as it was (link, Connected check, space matches)
    b.close()


if __name__ == "__main__":
    try:
        with sync_playwright() as p:
            only = sys.argv[1:]
            if not only:
                for w, h in ((1280, 800), (1024, 768), (390, 844)):
                    model_a(p, w, h)
                    model_b(p, w, h)
            for f in (no_home, timeout):
                if not only or f.__name__ in only:
                    f(p)
        print(json.dumps(out, indent=1))
        print("PASS")
    except AssertionError as e:
        print(json.dumps(out, indent=1))
        print("FAIL", str(e)[:600])
        sys.exit(1)
