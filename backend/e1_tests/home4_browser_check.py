"""HOME H4 browser check (TEST-ONLY fixture uitest HOME1). Exits 1 on any failure.
REQ-3108/3109 whole page: the site runs edge to edge below one slim bar at 390 / 768 / 1024 / 1280 / 1920, the meeting chrome is folded, nothing scrolls
but the site, and OLIVE shows its own horizontal room tabs wherever the frame is ≥771 px wide. Leaving Home brings the chrome back.
Run: python e1_tests/home4_browser_check.py [fullpage ...]"""
import glob
import json
import sys

from playwright.sync_api import sync_playwright

FX = json.load(open("/app/memory/product/home1/fixture.json"))
BASE = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0]
SHELL = sorted(glob.glob("/pw-browsers/chromium_headless_shell-*/chrome-headless-shell-linux-*/chrome-headless-shell"))[-1]
A, B = FX["a"], FX["b"]
OUT = "/app/memory/product/home4"
SIZES = [(390, 844), (768, 1024), (1024, 768), (1280, 800), (1920, 1080)]
out = []


def ctx_for(p, w, h):
    b = p.chromium.launch(executable_path=SHELL)
    c = b.new_context(viewport={"width": w, "height": h}, has_touch=w < 500)
    c.request.post(f"{BASE}/api/auth/login", data={"email": "owner@vvinterio.test", "password": "VVstudio#2026"})
    pg = c.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    return b, c, pg, errs


GEOM = """() => { const r = (s) => { const e = document.querySelector(s); if (!e || !e.offsetParent && getComputedStyle(e).position !== 'fixed') return null; const b = e.getBoundingClientRect(); return [b.left, b.top, b.width, b.height]; };
  return {frame: r('[data-testid=home-frame]'), bar: r('[data-testid=home-bar]'), heart: r('[data-testid=home-heart]'), red: r('[data-testid=vv-meet-bar]'), header: r('[data-testid=present-header]'),
    page: [document.documentElement.scrollWidth, document.documentElement.scrollHeight], vp: [innerWidth, innerHeight]} }"""


def whole_page(g, label):  # Owner feedback #3 (REQ-3120/3121): our chrome stays; the site fills the rest edge to edge
    f, bar, (vw, vh) = g["frame"], g["bar"], g["vp"]
    assert g["red"] and g["header"], (label, "the meeting chrome must show on Home", g)
    assert bar and 44 <= bar[3] <= (100 if vw < 1024 else 52) and bar[1] >= g["header"][1] + g["header"][3], (label, "Home sub-bar under the chrome", bar)
    assert f[0] == 0 and abs(f[2] - vw) < 1 and abs(f[1] - (bar[1] + bar[3])) < 1 and abs(f[1] + f[3] - vh) < 1, (label, "edge to edge to the bottom", f, g["vp"])
    assert g["page"][0] <= vw and g["page"][1] <= vh, (label, "the page itself scrolls", g["page"])
    h = g["heart"]
    assert h and h[1] + h[3] <= f[1] + 0.5, (label, "♥ over the site", h, f)


def olive_tabs(pg):
    fr = pg.frame_locator('[data-testid="home-frame"]')
    fr.locator("body").wait_for(timeout=20000)
    return fr.locator("body").evaluate("""() => { const v = (s) => { const e = document.querySelector(s); return !!e && getComputedStyle(e).display !== 'none' && e.getBoundingClientRect().width > 0; };
      return {tabs: v('#rooms'), dropdown: v('#roomSelect'), width: innerWidth} }""")


def fullpage(p):
    for label, x in (("olive", B), ("tsite", A)):
        for w, h in SIZES:
            b, c, pg, errs = ctx_for(p, w, h)
            pg.goto(f"{BASE}/vv/meet/{x['session']}?chapter=home")
            try:
                pg.wait_for_function("document.querySelector('[data-testid=home-title]')?.textContent.startsWith('Home · ')", timeout=30000)
            except Exception:
                pg.screenshot(path=f"/tmp/h4_fail_{label}_{w}.png")
                raise AssertionError(f"{label} {w}: the site never sent ready/state ({pg.inner_text('[data-testid=home-title]')})")
            pg.wait_for_timeout(1500)
            g = pg.evaluate(GEOM)
            whole_page(g, f"{label} {w}")
            row = {"site": label, "size": f"{w}x{h}", "bar": g["bar"][3], "frame": g["frame"], "frame height": round(g["frame"][3]), "errors": errs}
            pg.wait_for_timeout(800)
            pg.screenshot(path=f"{OUT}/qa_{label}_{w}.png")  # Q-3039 visual QA
            row["tabs"] = pg.locator('[data-testid="home-room-tabs"] button').count()
            row["themed"] = pg.frame_locator('[data-testid="home-frame"]').locator("html").get_attribute("data-themed")
            if label == "tsite":
                assert row["tabs"] == 4 and row["themed"], row  # REQ-3123/3125: our tabs + our theme
            if w in (390, 1024, 1280):
                pg.screenshot(path=f"{OUT}/inside_{'olive' if label == 'olive' else 'tsite_themed'}_{w}.png")
            bar = pg.evaluate("""() => [...document.querySelectorAll('[data-testid=home-bar] button, [data-testid=home-not-connected], [data-testid=home-bar] h1')].filter((e) => { const r = e.getBoundingClientRect(); return r.width > 2 && !e.closest('[data-testid=home-room-tabs]'); })
              .map((e) => { const r = e.getBoundingClientRect(); return [Math.round(r.left), Math.round(r.right), Math.round(r.top), Math.round(r.bottom), e.dataset.testid]; })""")
            bb = g["bar"][1] + g["bar"][3]
            assert all(r[1] <= w + 0.5 and r[0] >= 0 and r[3] <= bb + 0.5 for r in bar), (label, w, bar)
            hit = [(a[4], b2[4]) for i, a in enumerate(bar) for b2 in bar[i + 1:] if a[0] < b2[1] - 0.5 and b2[0] < a[1] - 0.5 and a[2] < b2[3] - 0.5 and b2[2] < a[3] - 0.5]
            assert not hit, (label, w, "bar controls overlap", hit)  # ♥ never overlaps
            tabs_row = pg.evaluate("() => { const n = document.querySelector('[data-testid=home-room-tabs]'); if (!n) return null; const r = n.getBoundingClientRect(); return [Math.round(r.width), n.scrollWidth > n.clientWidth]; }")
            if label == "tsite" and w < 1024:
                assert tabs_row and abs(tabs_row[0] - (w - 40)) <= 1, (w, "own full-width tab row on phones", tabs_row)
            row["tab row"] = tabs_row
            row["header height"] = round(g["header"][3])
            if label == "olive":
                t = olive_tabs(pg)
                row["olive"] = t
                if g["frame"][2] >= 771:  # REQ-3109: OLIVE's own horizontal tabs, never its dropdown
                    assert t["tabs"] and not t["dropdown"], (w, t)
                assert row["tabs"] == 0, row  # REQ-3124: no tabs of ours without open-space
            if w == 1280:  # leaving Home brings the meeting chrome back
                tabs = pg.inner_text('[data-testid="present-chapters"]')
                assert "Staged" in tabs and "Home" in tabs and "Your home" not in tabs, tabs  # REQ-3119
                row["chapter tabs"] = " · ".join(tabs.split())
            out.append(row)
            assert not errs, errs
            b.close()


def pair_tv(b, c, sid, w=1920, h=1080):
    code = c.request.post(f"{BASE}/api/present/{sid}/tv").json()["code"]
    tok = c.request.post(f"{BASE}/api/public/tv/claim", data={"code": code}).json()["token"]
    tc = b.new_context(viewport={"width": w, "height": h})
    tv = tc.new_page()
    tv.goto(f"{BASE}/tv")
    tv.evaluate(f"() => localStorage.setItem('vv_tv_token', {json.dumps(tok)})")
    tv.goto(f"{BASE}/tv")
    return tc, tv


def tv_hash(tv):
    return tv.frame_locator('[data-testid="tv-home-frame"]').locator("body").evaluate("() => location.hash")


def tv_follow(p):  # REQ-3094/3095/3070 · JRN-2304/2305 · Q-3037
    import random
    import statistics
    import time
    b, c, pg, errs = ctx_for(p, 1280, 800)
    pg.goto(f"{BASE}/vv/meet/{A['session']}?chapter=home")
    pg.wait_for_function("document.querySelector('[data-testid=home-title]')?.textContent.startsWith('Home · ')", timeout=30000)
    tc, tv = pair_tv(b, c, A["session"])
    tv.wait_for_selector('[data-testid="tv-home-frame"]', timeout=30000)
    fr = pg.frame_locator('[data-testid="home-frame"]')
    took = []
    for i in range(10):
        [lambda: pg.click(f'[data-testid="home-room-{random.choice(["living", "master", "kitchen", "puja"])}"]'),
         lambda: fr.locator(f'button[data-l="{random.randint(1, 4)}"]').click(),
         lambda: fr.locator(f'button[data-c="{random.randint(0, 11)}"]').click()][i % 3]()
        t = time.time()
        want = fr.locator("body").evaluate("() => location.hash")
        while tv_hash(tv) != want:
            assert time.time() - t < 6, ("TV never followed", want, tv_hash(tv))
            tv.wait_for_timeout(50)
        took.append(round(time.time() - t, 2))
    med = statistics.median(took)
    chrome = {k: tv.locator(f'[data-testid="{k}"]').count() for k in ("home-heart", "note2-step-btn", "home-bar", "present-staff-menu", "home-zoom", "home-fullscreen")}
    hidden = tv.frame_locator('[data-testid="tv-home-frame"]').locator("body").evaluate("() => ['#save', '#openSaved', '#copy'].map((q) => { const e = document.querySelector(q); return !e || getComputedStyle(e).display === 'none' || e.hidden; })")
    assert med <= 2 and max(took) <= 3, took  # Q-3037: plan 2 s, must 3 s
    assert not any(chrome.values()) and all(hidden), (chrome, hidden)
    pg.click('[data-testid="home-room-kitchen"]')
    tv.wait_for_selector('[data-testid="tv-home-tab-kitchen"][data-active="true"]', timeout=5000)  # REQ-3128: read-only tabs follow
    themed = tv.frame_locator('[data-testid="tv-home-frame"]').locator("html").get_attribute("data-themed")
    assert themed == "#B3261E" and tv.locator('[data-testid="tv-home-tabs"] button').count() == 0, themed  # fix 3: the VV red, same token source as the meeting
    tv.wait_for_timeout(600)
    tv.screenshot(path=f"{OUT}/tv_home_1920.png")
    tc.set_offline(True)  # JRN-2305: the TV loses its connection; the presenter moves on
    tv.wait_for_timeout(3000)
    for _ in range(3):
        fr.locator(f'button[data-l="{random.randint(1, 4)}"]').click()
        pg.wait_for_timeout(300)
    want = fr.locator("body").evaluate("() => location.hash")
    tv.wait_for_selector('[data-testid="tv-offline"]', timeout=10000)
    tv.wait_for_timeout(7000)
    tc.set_offline(False)
    t = time.time()
    while tv_hash(tv) != want:
        assert time.time() - t < 10, ("TV didn't catch up after reconnecting", want, tv_hash(tv))
        tv.wait_for_timeout(100)
    back = round(time.time() - t, 2)
    out.append({"tv follow (s)": took, "median": med, "tv chrome": chrome, "site buttons hidden": hidden, "reconnect caught up (s)": back, "errors": errs})
    c.request.post(f"{BASE}/api/present/{A['session']}/tv/end")
    assert not errs, errs
    b.close()


def kept_frame(p):  # REQ-3096/3097 · JRN-2306/2307 · Q-3038: preloaded on Welcome, kept (never reloaded) across chapters
    import time
    b, c, pg, errs = ctx_for(p, 1280, 800)
    c.request.patch(f"{BASE}/api/present/{A['session']}", data={"chapter": "welcome"})
    pg.goto(f"{BASE}/vv/meet/{A['session']}")
    pg.wait_for_selector('[data-testid="present-header"]', timeout=30000)
    pg.wait_for_timeout(5000)  # JRN-2307: wait on Welcome for 5 s
    fr = pg.frame_locator('[data-testid="home-frame"]')
    pre = fr.locator("body").evaluate("() => { window.__vvMark = 'kept'; return document.readyState; }")
    assert pg.locator('[data-testid="chapter-home-standby"]').count() == 1 and pre == "complete", pre
    assert pg.locator('[data-testid="home-heart"]').count() == 1 and pg.locator('[data-testid="note2-step-btn"]').count() <= 1
    t = time.time()
    pg.click('[data-testid="present-chapters-home"]')
    pg.wait_for_selector('[data-testid="chapter-home"]', timeout=5000)
    first = round(time.time() - t, 2)
    assert pg.inner_text('[data-testid="home-title"]').startswith("Home · "), "already connected on arrival"
    fr.locator('button[data-c="7"]').click()  # JRN-2306: customise, go to Summary, come back
    pg.wait_for_function("document.querySelector('[data-testid=home-title]')?.textContent.endsWith('My colours')", timeout=8000)
    custom = fr.locator("body").evaluate("() => location.hash")
    back = []
    for _ in range(5):
        pg.click('[data-testid="present-chapters-review"]')
        pg.wait_for_selector('[data-testid="present-header"]', timeout=10000)
        pg.wait_for_timeout(400)
        t = time.time()
        pg.click('[data-testid="present-chapters-home"]')
        pg.wait_for_selector('[data-testid="chapter-home"]', timeout=5000)
        back.append(round(time.time() - t, 2))
        mark, h = fr.locator("body").evaluate("() => [window.__vvMark, location.hash]")
        assert mark == "kept" and h == custom, ("the frame reloaded", mark, h, custom)
    assert max(back) <= 1, back  # Q-3038: must 1 s, plan 0.3 (no reload)
    n = pg.locator("iframe[data-testid=home-frame]").count()
    out.append({"preloaded on Welcome": pre, "first Home (s)": first, "back to Home (s)": back, "customised kept": custom, "frames": n, "errors": errs})
    assert n == 1 and not errs, (n, errs)
    c.request.patch(f"{BASE}/api/present/{A['session']}", data={"chapter": "welcome"})
    b.close()


def home_notes(p):  # REQ-3098 · JRN-2308: Notes on the Home step file under the site space's matched flat space
    b, c, pg, errs = ctx_for(p, 1280, 800)
    sid, master = A["session"], next(m["match"] for m in A["matches"] if m["id"] == "master")
    pg.goto(f"{BASE}/vv/meet/{sid}?chapter=home")
    pg.wait_for_function("document.querySelector('[data-testid=home-title]')?.textContent.startsWith('Home · ')", timeout=30000)
    fr = pg.frame_locator('[data-testid="home-frame"]')
    pg.click('[data-testid=\"home-room-master\"]')
    pg.wait_for_function("document.querySelector('[data-testid=home-title]')?.textContent.startsWith('Home · Master Bedroom')", timeout=8000)
    try:
        pg.click('[data-testid="note2-step-btn"]')
        pg.wait_for_selector('[data-testid="note2-panel"]', timeout=10000)
        title = pg.inner_text('[data-testid="note2-panel-title"]')
        room = pg.get_attribute('[data-testid^="note2-room-"][aria-pressed="true"]', "data-testid")
        assert room == f"note2-room-{master}", (room, master)
        pg.fill('[data-testid="note2-list-input-1"]', "Wardrobe handles in brass")
        pg.click('[data-testid="note2-save"]')
        pg.wait_for_function(f"() => document.querySelector('[data-testid=note2-room-{master}]')?.textContent.includes('· 1')", timeout=10000)
        pg.keyboard.press("Escape")
        pg.wait_for_selector('[data-testid="note2-step-count"]', timeout=10000)
        count = pg.inner_text('[data-testid="note2-step-count"]')
        api = c.request.get(f"{BASE}/api/note2/{sid}").json()["steps"].get(f"homesite|{master}", {})
        assert count == "1" and api.get("points") == ["Wardrobe handles in brass"], (count, api)
        pg.click('[data-testid="present-chapters-review"]')
        pg.wait_for_selector('[data-testid="present-header"]', timeout=10000)
        pg.wait_for_function("document.body.innerText.includes('Wardrobe handles in brass')", timeout=20000)
        pg.click('[data-testid="present-chapters-customise"]')
        heart = True
        try:
            pg.wait_for_function("document.body.innerText.includes('Wardrobe handles in brass')", timeout=15000)
        except Exception:
            heart = False
        out.append({"notes panel": title, "filed under": room, "count": count, "in Summary": True, "on Heart page": heart, "errors": errs})
        assert heart and not errs, (heart, errs)
    finally:
        c.request.put(f"{BASE}/api/note2/{sid}/step", data={"step": "homesite", "room": master, "points": []})
        c.request.patch(f"{BASE}/api/present/{sid}", data={"chapter": "welcome"})
    b.close()


def md_blocks():
    blocks, cur = [], []
    for x in open("/app/memory/product/hlink1/requirement.md").read().splitlines() + [""]:
        if x.startswith("> "):
            cur.append(x[2:])
        elif cur:
            blocks.append("\n".join(cur))
            cur = []
    return blocks


def model_page(p):  # REQ-3100/3101/3127 · JRN-2310/2311/2332: preview tile + Open site; Most hearted looks (Owner, not Consultant); Update available + Copy update
    b, c, pg, errs = ctx_for(p, 1280, 900)
    c.grant_permissions(["clipboard-read", "clipboard-write"], origin=BASE)
    pg.goto(f"{BASE}/vv/models/{B['model']}")
    pg.wait_for_selector('[data-testid="vv-home-update"]', timeout=30000)
    upd_label = pg.inner_text('[data-testid="vv-home-update"]')
    conn = pg.inner_text('[data-testid="vv-home-connected"]')
    pg.click('[data-testid="vv-home-copy-update"]')
    pg.wait_for_timeout(500)
    clip_update = pg.evaluate("() => navigator.clipboard.readText()")
    pg.click('[data-testid="vv-home-copy-instruction"]')
    pg.wait_for_timeout(500)
    clip_ins = pg.evaluate("() => navigator.clipboard.readText()")
    ins, upd = md_blocks()
    assert "Update available — tabs & theme" in upd_label and conn.startswith("Connected · ") and clip_update == upd and clip_ins == ins, (upd_label, conn, clip_update[:80])
    out.append({"model B box": f"{conn} · Update available — tabs & theme", "copy update == spec": True, "copy instruction == spec": True})
    pg.wait_for_selector('[data-testid="vv-home-preview-frame"]', timeout=30000)
    pg.locator('[data-testid="vv-model-home-link"]').scroll_into_view_if_needed()
    pg.wait_for_selector('[data-testid="vv-home-top-looks"]', timeout=20000)
    href, target = pg.get_attribute('[data-testid="vv-home-open-site"]', "href"), pg.get_attribute('[data-testid="vv-home-open-site"]', "target")
    with c.expect_page(timeout=20000) as np:
        pg.click('[data-testid="vv-home-open-site"]')
    for _ in range(60):
        if np.value.url.startswith("https://"):
            break
        pg.wait_for_timeout(250)
    tab = np.value.url
    looks = pg.locator('[data-testid^="vv-home-top-look-"]').all_inner_texts()
    pg.wait_for_timeout(2500)
    pg.locator('[data-testid="vv-model-home-link"]').screenshot(path=f"{OUT}/model_home_box.png")
    assert href.startswith("https://vv-interio-olive") and target == "_blank" and tab.startswith("https://vv-interio-olive") and looks, (href, tab, looks)
    b.close()
    b2 = p.chromium.launch(executable_path=SHELL)
    c2 = b2.new_context(viewport={"width": 1280, "height": 900})
    c2.request.post(f"{BASE}/api/auth/login", data={"email": "consultant@vvinterio.test", "password": "VVstudio#2026"})
    pg2 = c2.new_page()
    pg2.goto(f"{BASE}/vv/models/{B['model']}")
    pg2.wait_for_selector('[data-testid="vv-model-home-link"]', timeout=30000)
    pg2.wait_for_timeout(2500)
    cons = pg2.locator('[data-testid="vv-home-top-looks"]').count()
    out.append({"open site": tab, "top looks": looks, "consultant sees top looks": cons, "errors": errs})
    assert cons == 0 and not errs
    b2.close()


def blocked(p):  # REQ-3102 · JRN-2312: a site that refuses frames — staff message, no Home on the TV
    b, c, pg, errs = ctx_for(p, 1280, 800)
    C = FX["c"]
    deny = f"{BASE}/api/home1/tsite/deny"
    c.request.put(f"{BASE}/api/vv/models/{C['model']}/home-link", data={"url": deny})
    try:
        pg.goto(f"{BASE}/vv/models/{C['model']}")
        pg.click('[data-testid="vv-home-check-again"]')  # the page's own Connected check (10 s) + the server reads the site's frame headers
        pg.wait_for_selector('[data-testid="vv-home-blocked"]', timeout=30000)
        msg = pg.inner_text('[data-testid="vv-home-blocked"]')
        assert pg.locator('[data-testid="vv-home-preview"]').count() == 0
        pg.goto(f"{BASE}/vv/meet/{C['session']}?chapter=home")
        pg.wait_for_selector('[data-testid="home-blocked"]', timeout=30000)
        staff = pg.inner_text('[data-testid="home-blocked"]')
        tc, tv = pair_tv(b, c, C["session"])
        tv.wait_for_selector('[data-testid="tv-screen"]', timeout=30000)
        tv.wait_for_timeout(2500)
        on_tv = tv.locator('[data-testid="tv-home-site"]').count()
        out.append({"model page": msg, "meeting (staff)": staff.split("\n")[0], "TV home": on_tv, "errors": errs})
        assert "can't open inside the meeting" in msg and "can't open inside the meeting" in staff and on_tv == 0 and pg.locator('[data-testid="home-frame"]').count() == 0
    finally:
        c.request.post(f"{BASE}/api/present/{C['session']}/tv/end")
        c.request.patch(f"{BASE}/api/present/{C['session']}", data={"chapter": "welcome"})
        c.request.delete(f"{BASE}/api/vv/models/{C['model']}/home-link")
    b.close()


BAR3 = """() => { const r = (q) => { const e = document.querySelector(q); if (!e) return null; const b = e.getBoundingClientRect(); return [Math.round(b.left), Math.round(b.top), Math.round(b.right), Math.round(b.bottom)]; };
  return {zoom: r('[data-testid=home-zoom]'), heart: r('[data-testid=home-heart]'), full: r('[data-testid=home-fullscreen]'), frame: r('[data-testid=home-frame]'), vw: innerWidth} }"""


def designs_n(c, sid):
    return len(c.request.get(f"{BASE}/api/home2/{sid}/designs").json()["designs"])


def zoom(p):  # REQ-3112–3118 · JRN-2322–2327
    import time
    sid = A["session"]
    for w, h in ((390, 844), (1024, 768), (1280, 800)):
        b, c, pg, errs = ctx_for(p, w, h)
        pg.goto(f"{BASE}/vv/meet/{sid}?chapter=home")
        pg.wait_for_function("document.querySelector('[data-testid=home-title]')?.textContent.startsWith('Home · ')", timeout=30000)
        fr = pg.frame_locator('[data-testid="home-frame"]')
        fr.locator('button[data-c="5"]').click()  # customise
        pg.wait_for_function("document.querySelector('[data-testid=home-title]')?.textContent.endsWith('My colours')", timeout=8000)
        custom, n0 = fr.locator("body").evaluate("() => location.hash"), designs_n(c, sid)
        g = pg.evaluate(BAR3)
        for k in ("zoom", "heart", "full"):  # JRN-2327: all three in the slim bar, on screen, never over the site
            assert g[k] and g[k][2] <= g["vw"] and g[k][3] <= g["frame"][1] + 1 and g[k][0] >= 0, (w, k, g)
        label = "icon only" if g["zoom"][2] - g["zoom"][0] <= 44 else pg.inner_text('[data-testid="home-zoom"]').strip()
        tv = tc = None
        if w == 1280:
            tc, tv = pair_tv(b, c, sid)
            tv.wait_for_selector('[data-testid="tv-home-frame"]', timeout=30000)
        pg.click('[data-testid="home-zoom"]')
        pg.wait_for_selector('[data-testid="viewer-image"]', timeout=10000)
        src = pg.get_attribute('[data-testid="viewer-image"]', "src") or ""
        assert src.startswith("data:image/"), src[:40]
        pg.click('[data-testid="viewer-zoom-in"]')
        pg.click('[data-testid="viewer-zoom-in"]')
        pg.wait_for_timeout(700)
        zoomed = pg.evaluate("() => getComputedStyle(document.querySelector('[data-testid=viewer-image]')).transform")
        assert zoomed.startswith("matrix(2"), zoomed  # ± works (fit-to-screen start, 0.5 a step)
        row = {"size": w, "zoom label": label, "viewer": "data picture", "after ±": zoomed}
        if tv:
            t = time.time()
            tv.wait_for_selector('[data-testid="tv-home-zoom-image"]', timeout=5000)
            tv.wait_for_function("document.querySelector('[data-testid=tv-home-zoom-image]')?.naturalWidth > 0", timeout=5000)
            row["TV opened (s)"] = round(time.time() - t, 2)
            tv.screenshot(path=f"{OUT}/tv_zoom_1920.png")
        pg.screenshot(path=f"{OUT}/zoom_viewer_{w}.png")
        pg.click('[data-testid="viewer-close"]')  # JRN-2323: X …
        pg.wait_for_selector('[data-testid="viewer"]', state="detached", timeout=5000)
        if tv:
            t = time.time()
            tv.wait_for_selector('[data-testid="tv-home-zoom"]', state="detached", timeout=5000)
            row["TV closed (s)"] = round(time.time() - t, 2)
        pg.click('[data-testid="home-zoom"]')  # … then Esc
        pg.wait_for_selector('[data-testid="viewer-image"]', timeout=10000)
        pg.keyboard.press("Escape")
        pg.wait_for_selector('[data-testid="viewer"]', state="detached", timeout=5000)
        after = fr.locator("body").evaluate("() => location.hash")
        assert after == custom and designs_n(c, sid) == n0 and pg.inner_text('[data-testid="home-title"]').endswith("My colours"), (after, custom)
        assert (label == "Zoom" if w >= 1280 else label == "icon only"), label  # labels at ≥1280 (#3 fix 1)
        row.update({"design kept": after, "designs added": designs_n(c, sid) - n0, "errors": errs})
        out.append(row)
        if tc:
            c.request.post(f"{BASE}/api/present/{sid}/tv/end")
            assert row["TV opened (s)"] <= 2 and row["TV closed (s)"] <= 2, row
        assert not errs, errs
        b.close()


def zoom_fail_and_hidden(p):  # JRN-2324 (no reply → 6 s → message + Retry) and JRN-2325 (not connected → no Zoom)
    import time
    b, c, pg, errs = ctx_for(p, 1280, 800)
    TS = FX["tsite"].split("#")[0]
    put = c.request.put(f"{BASE}/api/vv/models/{A['model']}/home-link", data={"url": f"{TS}?noreply=1#living/1"})
    try:
        pg.goto(f"{BASE}/vv/meet/{A['session']}?chapter=home")
        pg.wait_for_function("document.querySelector('[data-testid=home-title]')?.textContent.startsWith('Home · ')", timeout=30000)
        t = time.time()
        pg.click('[data-testid="home-zoom"]')
        pg.wait_for_selector('[data-testid="home-zoom-error"]', timeout=10000)
        took, msg = round(time.time() - t, 1), pg.get_attribute('[data-testid="home-zoom-retry"]', "aria-label")
        assert 5.5 <= took <= 8 and msg.startswith("Couldn't open zoom — try again · Ref VV-") and pg.locator('[data-testid="viewer"]').count() == 0, (took, msg)
    finally:
        c.request.post(f"{BASE}/api/vv/changes/{put.json()['undo_id']}/undo")
    put = c.request.put(f"{BASE}/api/vv/models/{B['model']}/home-link", data={"url": f"{TS}?silent=1#living/1"})
    try:
        pg.goto(f"{BASE}/vv/meet/{B['session']}?chapter=home")
        pg.wait_for_selector('[data-testid="home-heart"]', timeout=30000)
        pg.wait_for_timeout(1500)
        hidden, full = pg.locator('[data-testid="home-zoom"]').count() == 0, pg.locator('[data-testid="home-fullscreen"]').count() == 1
        assert hidden and full, (hidden, full)
    finally:
        c.request.post(f"{BASE}/api/vv/changes/{put.json()['undo_id']}/undo")
    out.append({"no reply": f"{took} s → {msg} + Retry", "not connected": "no Zoom, Full screen kept", "errors": errs})
    assert not errs, errs
    b.close()


def open_a(pg, sid=None):
    pg.goto(f"{BASE}/vv/meet/{sid or A['session']}?chapter=home")
    pg.wait_for_function("document.querySelector('[data-testid=home-title]')?.textContent.startsWith('Home · ')", timeout=30000)


def offline_and_hint(p):  # REQ-3103/3104 · JRN-2313/2314
    b, c, pg, errs = ctx_for(p, 1280, 800)
    open_a(pg)
    c.set_offline(True)
    pg.wait_for_selector('[data-testid="home-offline"]', timeout=5000)
    msg = pg.inner_text('[data-testid="home-offline"]')
    pg.focus('[data-testid="present-chapters-review"]')  # keyboard: the preview host's own offline overlay takes pointer events
    pg.keyboard.press("Enter")
    pg.wait_for_selector('[data-testid="present-header"]', timeout=5000)
    other = pg.locator('[data-testid="present-mode"]').count()
    c.set_offline(False)
    pg.wait_for_timeout(1500)
    host = pg.locator("[data-emergent-overlay-host] button")  # the preview host's dev overlay (not the app) reports the offline fetches
    for i in range(host.count()):
        if host.nth(i).inner_text().strip() == "✕":
            host.nth(i).click()
            break
    pg.click('[data-testid="present-chapters-home"]', timeout=8000)
    pg.wait_for_selector('[data-testid="home-offline"]', state="detached", timeout=5000)
    assert msg == "No internet — Home needs a connection" and other == 1 and pg.locator('[data-testid="home-not-connected"]').count() == 0, msg
    TS = FX["tsite"].split("#")[0]
    put = c.request.put(f"{BASE}/api/vv/models/{B['model']}/home-link", data={"url": f"{TS}?silent=1#living/1"})
    try:
        pg.goto(f"{BASE}/vv/meet/{B['session']}?chapter=home")
        pg.wait_for_selector('[data-testid="home-not-connected"]', timeout=30000)
        hint = pg.get_attribute('[data-testid="home-not-connected"]', "title")
        tc, tv = pair_tv(b, c, B["session"])
        tv.wait_for_selector('[data-testid="tv-home-frame"]', timeout=30000)
        tv.wait_for_timeout(1500)
        on_tv = tv.locator('[data-testid="home-not-connected"]').count() + tv.get_by_text("will ask for a screenshot").count()
    finally:
        c.request.post(f"{BASE}/api/present/{B['session']}/tv/end")
        c.request.post(f"{BASE}/api/vv/changes/{put.json()['undo_id']}/undo")
    out.append({"offline": msg, "other chapters": "Summary opened offline", "hint": hint, "hint on TV": on_tv,
                "errors (offline Summary fetches, pre-existing, not Home)": errs})
    assert all(e == "Network Error" for e in errs), errs
    assert hint == "Not connected — ♥ will ask for a screenshot" and on_tv == 0
    b.close()


def keyboard_and_motion(p):  # REQ-3106 · JRN-2316
    b = p.chromium.launch(executable_path=SHELL)
    c = b.new_context(viewport={"width": 1280, "height": 800}, reduced_motion="reduce")
    c.request.post(f"{BASE}/api/auth/login", data={"email": "owner@vvinterio.test", "password": "VVstudio#2026"})
    pg = c.new_page()
    open_a(pg)
    pg.focus('[data-testid="home-room-living"]')
    seen = []
    for _ in range(10):
        t = pg.evaluate("""() => { const e = document.activeElement; const cs = getComputedStyle(e);
          return [e.dataset.testid || e.tagName, e.getAttribute('aria-label') || e.getAttribute('title') || e.innerText.trim().slice(0, 30), cs.boxShadow !== 'none' || cs.outlineStyle !== 'none'] }""")
        seen.append(t)
        pg.keyboard.press("Tab")
    ids = [x[0] for x in seen]
    for k in ("home-room-living", "home-room-master", "note2-step-btn", "home-zoom", "home-heart", "home-fullscreen"):
        assert k in ids, (k, ids)
    assert all(x[2] for x in seen if x[0] in ("home-room-living", "home-zoom", "home-heart", "home-fullscreen")), seen
    assert all(x[1] for x in seen if x[0].startswith("home-")), seen
    pg.focus('[data-testid="note2-step-btn"]')
    pg.keyboard.press("Enter")
    pg.wait_for_selector('[data-testid="note2-panel"]', timeout=10000)
    pg.keyboard.press("Escape")
    pg.wait_for_selector('[data-testid="note2-panel"]', state="detached", timeout=5000)
    motion = pg.evaluate("() => ['home-heart', 'home-zoom', 'home-fullscreen', 'home-room-living'].map((k) => getComputedStyle(document.querySelector(`[data-testid=${k}]`)).transitionDuration)")
    out.append({"tab order": [f"{a} ({l})" for a, l, _ in seen], "reduced motion transitions": motion})
    assert all(float(x.strip().rstrip("s")) < 0.01 for m in motion for x in m.split(",")), motion  # the app's global reduce rule uses 1e-06s
    b.close()


def refs(p):  # REQ-3107 · JRN-2318: frame timeout, capture failure, save failure → Ref → Studio Error log
    b, c, pg, errs = ctx_for(p, 1280, 800)
    TS = FX["tsite"].split("#")[0]
    found = {}

    def logged(ref):
        return c.request.get(f"{BASE}/api/errlog", params={"q": ref}).json()["total"] >= 1

    put = c.request.put(f"{BASE}/api/vv/models/{A['model']}/home-link", data={"url": f"{TS}/hang#living/1"})
    try:
        pg.goto(f"{BASE}/vv/meet/{A['session']}?chapter=home")
        pg.wait_for_selector('[data-testid="home-slow-ref"]', timeout=30000)
        r = pg.inner_text('[data-testid="home-slow-ref"]').split("Ref ")[1]
        found["frame timeout"] = (r, logged(r))
    finally:
        c.request.post(f"{BASE}/api/vv/changes/{put.json()['undo_id']}/undo")
    put = c.request.put(f"{BASE}/api/vv/models/{A['model']}/home-link", data={"url": f"{TS}?noreply=1#living/2"})
    try:
        open_a(pg)
        pg.click('[data-testid="home-heart"]')
        pg.wait_for_selector('[data-testid="home-heart-error"]', timeout=12000)
        r = pg.inner_text('[data-testid="home-heart-error"]').split("Ref ")[1].split()[0]
        found["capture failure"] = (r, logged(r))
    finally:
        c.request.post(f"{BASE}/api/vv/changes/{put.json()['undo_id']}/undo")
    c.request.put(f"{BASE}/api/home2/test/fail-switch", data={"fail_save": True})
    try:
        open_a(pg)
        pg.frame_locator('[data-testid="home-frame"]').locator('button[data-c="11"]').click()
        pg.wait_for_timeout(800)
        pg.click('[data-testid="home-heart"]')
        pg.wait_for_selector('[data-testid="home-heart-error"]', timeout=15000)
        r = pg.inner_text('[data-testid="home-heart-error"]').split("Ref ")[1].split()[0]
        found["save failure"] = (r, logged(r))
    finally:
        c.request.put(f"{BASE}/api/home2/test/fail-switch", data={"fail_save": False})
    out.append({"refs": found, "errors": errs})
    assert len(found) == 3 and all(v[1] for v in found.values()), found
    b.close()


def old_site(p):  # JRN-2331: a site without the update (?features=0, like today's OLIVE) — no tabs of ours, its own room navigation works
    b, c, pg, errs = ctx_for(p, 1280, 800)
    TS = FX["tsite"].split("#")[0]
    put = c.request.put(f"{BASE}/api/vv/models/{A['model']}/home-link", data={"url": f"{TS}?features=0#living/1"})
    try:
        open_a(pg)
        pg.wait_for_timeout(1000)
        tabs = pg.locator('[data-testid="home-room-tabs"]').count()
        fr = pg.frame_locator('[data-testid="home-frame"]')
        fr.locator('button[data-s="kitchen"]').click()
        pg.wait_for_function("document.querySelector('[data-testid=home-title]')?.textContent.startsWith('Home · Kitchen')", timeout=8000)
        themed = fr.locator("html").get_attribute("data-themed")
        bar = {k: pg.locator(f'[data-testid="home-bar"] [data-testid="{k}"]').count() for k in ("note2-step-btn", "home-zoom", "home-heart", "home-fullscreen")}
        assert tabs == 0 and themed is None and all(bar.values()), (tabs, themed, bar)
        out.append({"old site": "no tabs of ours, own room tabs work, not themed", "sub-bar": bar, "errors": errs})
    finally:
        c.request.post(f"{BASE}/api/vv/changes/{put.json()['undo_id']}/undo")
    assert not errs, errs
    b.close()


def header_1024(p):  # #3 fix 2: one header row at 1024 on EVERY chapter (Home identical to the others)
    b, c, pg, errs = ctx_for(p, 1024, 768)
    sid = A["session"]
    rows = {}
    for ch in ("welcome", "flat", "home", "inspiration", "jewels", "customise", "review"):
        c.request.patch(f"{BASE}/api/present/{sid}", data={"chapter": ch})
        pg.goto(f"{BASE}/vv/meet/{sid}?chapter={ch}")
        pg.wait_for_selector('[data-testid="present-header"]', timeout=30000)
        pg.wait_for_timeout(1200)
        h = pg.evaluate("""() => { const e = document.querySelector('[data-testid=present-header]'); const r = e.getBoundingClientRect();
          const kids = [...e.children].map((k) => Math.round(k.getBoundingClientRect().top)); return [Math.round(r.height), Math.max(...kids) - Math.min(...kids), e.scrollWidth <= e.clientWidth + 1, document.documentElement.scrollWidth <= innerWidth] }""")
        rows[ch] = h
        if ch == "home":
            rows["home frame height"] = pg.evaluate("() => Math.round(document.querySelector('[data-testid=home-frame]').getBoundingClientRect().height)")
            pg.screenshot(path=f"{OUT}/header_1024_home.png")
        if ch == "review":
            pg.screenshot(path=f"{OUT}/header_1024_summary.png")
        assert h[0] <= 80 and h[1] <= 12 and h[2] and h[3], (ch, h)
    c.request.patch(f"{BASE}/api/present/{sid}", data={"chapter": "welcome"})
    out.append({"1024 header [height, row spread, fits, no page overflow]": rows, "errors": errs})
    assert rows["home frame height"] >= 560 and not errs, rows
    b.close()


def test_my_site(p):  # H6 REQ-3146 · JRN-2351: T-site, features=0, OLIVE, hang, deny — nothing saved
    b, c, pg, errs = ctx_for(p, 1280, 900)
    TS, C = FX["tsite"].split("#")[0], FX["c"]
    cases = {"tsite": FX["tsite"], "features0": f"{TS}?features=0#living/1", "olive": FX["olive"], "hang": f"{TS}/hang#living/1", "deny": f"{TS}/deny"}
    res = {}
    try:
        for name, url in cases.items():
            c.request.put(f"{BASE}/api/vv/models/{C['model']}/home-link", data={"url": url})
            n0 = c.request.get(f"{BASE}/api/vv/models/{C['model']}/home-link").json()
            pg.goto(f"{BASE}/vv/models/{C['model']}")
            pg.click('[data-testid="vv-home-test-btn"]')
            pg.wait_for_function("() => { const r = [...document.querySelectorAll('[data-testid^=vv-home-test-][data-result]')]; return r.length === 11 && r.every((x) => x.dataset.result !== 'running'); }", timeout=60000)
            res[name] = {x.get_attribute("data-testid")[13:]: x.get_attribute("data-result") for x in pg.locator('[data-testid^="vv-home-test-"][data-result]').all()}
            assert c.request.get(f"{BASE}/api/vv/models/{C['model']}/home-link").json() == n0, "Test my site saved something"
            if name == "features0":
                pg.locator('[data-testid="vv-home-test"]').screenshot(path=f"{OUT}/../home6/test_my_site_features0.png")
                res["features0 fix"] = pg.inner_text('[data-testid="vv-home-test-features-fix"]')
        # polish: /deny while a /hang test is still running in another tab → the frame row is a real ✗, never "can't tell"
        c.request.put(f"{BASE}/api/vv/models/{C['model']}/home-link", data={"url": cases["hang"]})
        pg.goto(f"{BASE}/vv/models/{C['model']}")
        pg.click('[data-testid="vv-home-test-btn"]')
        c.request.put(f"{BASE}/api/vv/models/{C['model']}/home-link", data={"url": cases["deny"]})
        p2 = c.new_page()
        p2.goto(f"{BASE}/vv/models/{C['model']}")
        p2.click('[data-testid="vv-home-test-btn"]')
        p2.wait_for_function("() => { const r = [...document.querySelectorAll('[data-testid^=vv-home-test-][data-result]')]; return r.length === 11 && r.every((x) => x.dataset.result !== 'running'); }", timeout=90000)
        res["deny during hang"] = p2.get_attribute('[data-testid="vv-home-test-frame"][data-result]', "data-result")
        p2.close()
    finally:
        c.request.delete(f"{BASE}/api/vv/models/{C['model']}/home-link")
    out.append({"test my site": res, "errors": errs})
    t = res["tsite"]
    assert all(v == "ok" for v in t.values()), t
    assert res["features0"]["features"] == "fail" and res["features0"]["openSpace"] == "fail" and res["features0"]["capture"] == "ok" and "Copy update" in res["features0 fix"]
    assert res["olive"]["ready"] == "ok" and res["olive"]["features"] == "fail"
    assert res["hang"]["ready"] == "fail" and res["deny"]["frame"] == "fail" and res["deny during hang"] == "fail", res
    b.close()


def home_sites(p):  # H6 REQ-3154/3155 · JRN-2354/2355: Studio guide + rollout board (real towers; test projects behind a toggle)
    res = {}
    for w, h in ((390, 844), (1280, 800)):
        b, c, pg, errs = ctx_for(p, w, h)
        pg.goto(f"{BASE}/studio")
        pg.click('[data-testid="studio-home-sites-link"]')
        pg.wait_for_selector('[data-testid="home-rollout-count"]', timeout=30000)
        towers = [t.inner_text().split("\n")[0] for t in pg.locator('[data-testid^="home-rollout-tower-"]').all()]
        res[w] = {"guide": pg.locator('[data-testid^="home-guide-"]').count(), "towers": towers, "count": pg.inner_text('[data-testid="home-rollout-count"]'),
                  "overflow": pg.evaluate("document.documentElement.scrollWidth > innerWidth"), "errors": errs}
        pg.screenshot(path=f"{OUT}/../home6/home_sites_{w}.png", full_page=False)
        if w == 1280:
            pg.check('[data-testid="home-rollout-tests"]')
            pg.wait_for_selector(f'[data-testid="home-rollout-model-{A["model"]}"]', timeout=30000)
            res["test model status"] = pg.get_attribute(f'[data-testid="home-rollout-model-{A["model"]}"]', "data-status")
        b.close()
    out.append({"home sites": res})
    for w in (390, 1280):
        assert res[w]["guide"] == 7 and {"Pearl", "Aqua", "Marine", "Aries", "Orion"} <= set(res[w]["towers"]) and not res[w]["overflow"] and not res[w]["errors"], res[w]
    assert res["test model status"] in ("ready", "update"), res


if __name__ == "__main__":
    try:
        with sync_playwright() as p:
            only = [a for a in sys.argv[1:] if not a.startswith("--")]
            pick = [z for z in SIZES if f"--w={z[0]}" in sys.argv]
            SIZES[:] = pick or SIZES
            for f in (fullpage, tv_follow, kept_frame, home_notes, model_page, blocked, zoom, zoom_fail_and_hidden, offline_and_hint, keyboard_and_motion, refs, old_site, header_1024, test_my_site, home_sites):
                if not only or f.__name__ in only:
                    f(p)
        print(json.dumps(out, indent=1))
        print("PASS")
    except Exception as e:  # noqa: BLE001
        print(json.dumps(out, indent=1))
        import traceback
        print("FAIL", type(e).__name__, str(e)[:700], traceback.format_exc()[-600:])
        sys.exit(1)
