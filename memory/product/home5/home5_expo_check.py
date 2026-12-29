"""HOME H5 Expo web checks (TEST-ONLY fixture uitest HOME1; phone app in the Expo web preview). Exits 1 on any failure.
Run: python /app/memory/product/home5/home5_expo_check.py [check ...] [--w=390]
Every heart this script adds is removed again; links / switches it changes are put back in `finally`."""
import glob
import json
import sys
import time

from playwright.sync_api import sync_playwright

FX = json.load(open("/app/memory/product/home1/fixture.json"))
BASE = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0]
EXPO = BASE.replace("://vv-interiors--7a7aqah4.", "://vv-interiors--7a7aqah4.expo.")
SHELL = sorted(glob.glob("/pw-browsers/chromium_headless_shell-*/chrome-headless-shell-linux-*/chrome-headless-shell"))[-1]
A, B, C, NF = FX["a"], FX["b"], FX["c"], FX["noflat"]
TS = FX["tsite"].split("#")[0]
OUT = "/app/memory/product/home5/shots"
W = int(next((a.split("=")[1] for a in sys.argv if a.startswith("--w=")), "390"))
H = {390: 844, 768: 1024}.get(W, 844)
res = []


def ctx(p, w=W, h=H):
    b = p.chromium.launch(executable_path=SHELL)
    c = b.new_context(viewport={"width": w, "height": h}, has_touch=w < 500)
    tok = c.request.post(f"{BASE}/api/auth/login", data={"email": "owner@vvinterio.test", "password": "VVstudio#2026"}).json()["token"]
    pg = c.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    pg.goto(EXPO, wait_until="domcontentloaded")
    pg.wait_for_selector('[data-testid="signin-email-input"]', timeout=60000)
    pg.fill('[data-testid="signin-email-input"]', "owner@vvinterio.test")
    pg.fill('[data-testid="signin-password-input"]', "VVstudio#2026")
    pg.click('[data-testid="signin-submit-btn"]')
    pg.wait_for_timeout(3500)
    return b, c, pg, errs, {"Authorization": f"Bearer {tok}"}


def meet(pg, sid, chapter=None):
    pg.goto(f"{EXPO}/present/{sid}", wait_until="domcontentloaded")
    pg.wait_for_selector('[data-testid="chapter-bar-welcome"]', timeout=60000)
    if chapter:
        pg.locator(f'[data-testid="chapter-bar-{chapter}"]').first.click()


def site(pg):
    return pg.frame_locator('[data-testid="home-host"]').frame_locator("#vvsite")


def home(pg, sid=A["session"]):
    meet(pg, sid, "home")
    pg.wait_for_function("(() => { const l = document.querySelector('[data-testid=home-heart]')?.getAttribute('aria-label') || ''; return (l.includes(' · ') && !l.endsWith('Add a screenshot')) || l.startsWith('Saved for '); })()", timeout=30000)
    pg.wait_for_timeout(800)


def chapters(pg):
    return [t.strip() for t in pg.locator('[data-testid^="chapter-bar-"]').all_inner_texts() if t.strip()]


def shot(pg, name):
    pg.wait_for_timeout(900)  # let a sliding sheet settle
    pg.screenshot(path=f"{OUT}/{name}_{W}.png")


def ov(pg):
    return pg.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")


def designs(c, hd, sid=A["session"]):
    return c.request.get(f"{BASE}/api/home2/{sid}/designs", headers=hd).json()


def heart_state(pg):
    return pg.get_attribute('[data-testid="home-heart"]', "data-state")


def geometry(pg):
    return pg.evaluate("""() => { const r = (s) => { const e = document.querySelector(s); if (!e) return null; const b = e.getBoundingClientRect(); return [Math.round(b.left), Math.round(b.top), Math.round(b.width), Math.round(b.height)]; };
      return {frame: r('[data-testid=home-host]'), bar: r('[data-testid=home-bar]'), tabs: r('[data-testid=home-room-tabs]'), header: r('[data-testid=present-header]'), red: r('[data-testid=vv-meet-bar]'), vp: [innerWidth, innerHeight],
        page: [document.documentElement.scrollWidth, document.documentElement.scrollHeight]} }""")


def fresh_look(pg, c, hd):  # a look on the T-site that this family has not hearted yet
    have = {d["link"] for d in designs(c, hd)["designs"] if d.get("hearted")}
    for sp in ("living", "master", "kitchen"):
        pg.click(f'[data-testid="home-room-{sp}"]')
        pg.wait_for_timeout(500)
        for look in range(1, 6):
            site(pg).locator(f'button[data-l="{look}"]').click()
            pg.wait_for_timeout(450)
            link = site(pg).locator("body").evaluate("() => location.href")
            if link not in have and heart_state(pg) == "empty":
                return link
    raise AssertionError("no un-hearted look left")


def set_link(c, hd, model, url):  # TEST-ONLY link switch; undo restores the saved link + its check exactly
    return c.request.put(f"{BASE}/api/vv/models/{model}/home-link", data={"url": url}, headers=hd).json()["undo_id"]


def undo(c, hd, uid):
    if uid:
        c.request.post(f"{BASE}/api/vv/changes/{uid}/undo", headers=hd)


def remove_added(c, hd, before, sid=A["session"]):
    for d in designs(c, hd, sid)["designs"]:
        if d.get("hearted") and d["id"] not in before:
            c.request.delete(f"{BASE}/api/home2/{sid}/designs/{d['id']}", headers=hd)


# ---- checks ----------------------------------------------------------------------------------
def order(p):  # JRN-2335 / JRN-2336
    b, c, pg, errs, hd = ctx(p)
    try:
        meet(pg, A["session"])
        off = chapters(pg)
        assert off[:3] == ["Welcome", "Staged", "Home"] and "InDesign" not in off, off
        c.request.patch(f"{BASE}/api/home1/settings", data={"indesign_in_meeting": True}, headers=hd)
        meet(pg, A["session"])
        on = chapters(pg)
        assert on[:4] == ["Welcome", "Staged", "Home", "InDesign"], on
        shot(pg, "JRN-2335_chapters_indesign_on")
    finally:
        c.request.patch(f"{BASE}/api/home1/settings", data={"indesign_in_meeting": False}, headers=hd)
    meet(pg, A["session"])
    assert "InDesign" not in chapters(pg)
    shot(pg, "JRN-2335_chapters")
    for k in (C, NF):
        meet(pg, k["session"])
        assert "Home" not in chapters(pg), (k["session"], chapters(pg))
    shot(pg, "JRN-2336_no_home_noflat")
    res.append({"order": {"off": off, "on": on}})
    assert not errs, errs
    b.close()


def tsite(p):  # JRN-2337
    b, c, pg, errs, hd = ctx(p)
    home(pg)
    g = geometry(pg)
    f, bar, t, vw, vh = g["frame"], g["bar"], g["tabs"], *g["vp"]
    assert g["red"] and g["header"] and t and t[1] < bar[1], g  # our chrome on top; the tabs row, then the action row
    assert f[0] == 0 and abs(f[2] - vw) <= 1 and abs(f[1] - (bar[1] + bar[3])) <= 1 and abs(f[1] + f[3] - vh) <= 1, g  # edge to edge to the bottom
    assert g["page"][0] <= vw and g["page"][1] <= vh, g
    for k in ("note2-step-btn", "home-zoom", "home-heart", "home-fullscreen"):
        bx = pg.locator(f'[data-testid="{k}"]').bounding_box()
        assert bx and bx["y"] + bx["height"] <= f[1] + 0.5 and bx["x"] >= 0 and bx["x"] + bx["width"] <= vw, (k, bx)
    themed = site(pg).locator("html").get_attribute("data-themed")
    chrome = site(pg).locator("body").evaluate("() => ['#rooms', 'header', '#save'].map((q) => { const e = document.querySelector(q); return !e || getComputedStyle(e).display === 'none'; })")
    pg.click('[data-testid="home-room-kitchen"]')
    pg.wait_for_timeout(800)
    hsh = site(pg).locator("body").evaluate("() => location.hash")
    assert hsh.startswith("#kitchen"), hsh
    assert pg.get_attribute('[data-testid="home-room-kitchen"]', "aria-selected") == "true"
    # sideways scroll of our tabs row
    sw = pg.evaluate("() => { const e = document.querySelector('[data-testid=home-room-tabs]'); return [e.scrollWidth, e.clientWidth]; }")
    shot(pg, "JRN-2337_tsite")
    res.append({"tsite": {"geom": g, "themed": themed, "site_chrome_hidden": chrome, "tabs_scroll": sw, "overflow": ov(pg)}})
    assert themed and all(chrome) and ov(pg) == 0, (themed, chrome)
    assert not errs, errs
    b.close()


def olive(p):  # JRN-2338
    b, c, pg, errs, hd = ctx(p)
    home(pg, B["session"])
    assert pg.locator('[data-testid="home-room-tabs"]').count() == 0
    assert pg.locator('[data-testid="home-heart"]').count() == 1 and pg.locator('[data-testid="home-zoom"]').count() == 1
    own = site(pg).locator("body").evaluate("() => { const v = (s) => { const e = document.querySelector(s); return !!e && getComputedStyle(e).display !== 'none' && e.getBoundingClientRect().width > 0; }; return {tabs: v('#rooms'), dropdown: v('#roomSelect')}; }")
    assert own["tabs"] or own["dropdown"], own
    shot(pg, "JRN-2338_olive")
    res.append({"olive": {"own_nav": own, "overflow": ov(pg)}})
    assert not errs, errs
    b.close()


def heart(p):  # JRN-2339 · Q-3040
    b, c, pg, errs, hd = ctx(p)
    before = {d["id"] for d in designs(c, hd)["designs"]}
    n0 = len([d for d in designs(c, hd)["designs"] if d.get("hearted")])
    try:
        home(pg)
        link = fresh_look(pg, c, hd)
        t = time.time()
        pg.locator('[data-testid="home-heart"]').dblclick()
        pg.locator('[data-testid="home-heart"]').click()
        pg.wait_for_selector('[data-testid="home-heart"][data-state="filled"]', timeout=8000)
        took = round(time.time() - t, 2)
        lab = pg.get_attribute('[data-testid="home-heart"]', "aria-label")
        n1 = len([d for d in designs(c, hd)["designs"] if d.get("hearted")])
        assert n1 == n0 + 1 and lab.startswith("Saved for ") and took <= 6, (n0, n1, lab, took)
        pg.click('[data-testid="home-heart"]')
        pg.wait_for_selector('[data-testid="home-heart-menu"]')
        pg.wait_for_selector('[data-testid="home-heart-note-btn"]', timeout=8000)
        shot(pg, "JRN-2339_saved_menu")
        pg.click('[data-testid="home-heart-remove"]')
        pg.wait_for_selector('[data-testid="home-heart"][data-state="empty"]', timeout=8000)
        pg.click('[data-testid="toast-action"]')
        pg.wait_for_selector('[data-testid="home-heart"][data-state="filled"]', timeout=8000)
        shot(pg, "JRN-2339_saved")
        # an unmatched site space → "Which space is this for?" once, then remembered
        c.request.put(f"{BASE}/api/vv/models/{A['model']}/home-link/match", data={"site_space": "puja", "model_space": None}, headers=hd)
        pg.click('[data-testid="home-room-puja"]')
        pg.wait_for_timeout(600)
        have = {d["link"] for d in designs(c, hd)["designs"] if d.get("hearted")}
        for look in range(1, 6):
            site(pg).locator(f'button[data-l="{look}"]').click()
            pg.wait_for_timeout(450)
            if site(pg).locator("body").evaluate("() => location.href") not in have and heart_state(pg) == "empty":
                break
        pg.click('[data-testid="home-heart"]')
        pg.wait_for_selector('[data-testid="home-which-space"]', timeout=10000)
        shot(pg, "JRN-2339_which_space")
        bal = next(s["id"] for s in designs(c, hd)["spaces"] if s["name"] == "Balcony")
        pg.click(f'[data-testid="home-which-space-{bal}"]')
        pg.wait_for_selector('[data-testid="home-heart"][data-state="filled"]', timeout=15000)
        assert "Saved for Balcony" in pg.get_attribute('[data-testid="home-heart"]', "aria-label")
        remembered = c.request.get(f"{BASE}/api/home1/meetings/{A['session']}", headers=hd).json()["home"]["matches"].get("puja")
        res.append({"heart": {"seconds": took, "double_tap_saved": n1 - n0, "link": link, "which_space_remembered": remembered == bal}})
        assert remembered == bal
        assert not errs, errs
    finally:
        c.request.put(f"{BASE}/api/vv/models/{A['model']}/home-link/match", data={"site_space": "puja", "model_space": None}, headers=hd)
        remove_added(c, hd, before)
    b.close()


def errors(p):  # JRN-2340
    b, c, pg, errs, hd = ctx(p)
    before = {d["id"] for d in designs(c, hd)["designs"]}
    uid = None
    try:
        uid = set_link(c, hd, A["model"], f"{TS}?noreply=1#living/2")
        home(pg)
        pg.click('[data-testid="home-heart"]')
        pg.wait_for_selector('[data-testid="home-heart-error"]', timeout=10000)
        e1 = pg.inner_text('[data-testid="home-heart-error"]')
        assert "Couldn't take this design — try again" in e1 and "Ref VV-" in e1 and pg.locator('[data-testid="home-heart-retry"]').count() == 1, e1
        shot(pg, "JRN-2340_no_reply")
        pg.click('[data-testid="home-zoom"]')
        pg.wait_for_function("document.querySelector('[data-testid=home-heart-error]')?.textContent.includes('zoom')", timeout=10000)
        e2 = pg.inner_text('[data-testid="home-heart-error"]')
        assert "Couldn't open zoom — try again" in e2 and "Ref VV-" in e2, e2
        undo(c, hd, uid)
        uid = None
        c.request.put(f"{BASE}/api/home2/test/fail-switch", data={"fail_save": True}, headers=hd)
        home(pg)
        fresh_look(pg, c, hd)
        pg.click('[data-testid="home-heart"]')
        pg.wait_for_selector('[data-testid="home-heart-error"]', timeout=10000)
        e3 = pg.inner_text('[data-testid="home-heart-error"]')
        assert "Couldn't save — Ref VV-" in e3 and heart_state(pg) == "empty", e3
        shot(pg, "JRN-2340_save_fail")
        after = {d["id"] for d in designs(c, hd)["designs"]}
        res.append({"errors": {"no_reply": e1.split("\n")[0], "zoom": e2.split("\n")[0], "save": e3.split("\n")[0], "saved_nothing": after == before}})
        assert after == before
        assert not errs, errs
    finally:
        c.request.put(f"{BASE}/api/home2/test/fail-switch", data={"fail_save": False}, headers=hd)
        undo(c, hd, uid)
        remove_added(c, hd, before)
    b.close()


def notconnected(p):  # JRN-2341
    b, c, pg, errs, hd = ctx(p)
    before = {d["id"] for d in designs(c, hd, B["session"])["designs"]}
    uid = None
    try:
        uid = set_link(c, hd, B["model"], f"{TS}?silent=1#living/1")
        meet(pg, B["session"], "home")
        pg.wait_for_selector('[data-testid="home-heart"]', timeout=30000)
        pg.wait_for_timeout(3000)
        assert pg.locator('[data-testid="home-zoom"]').count() == 0
        pg.click('[data-testid="home-heart"]')
        pg.wait_for_selector('[data-testid="home-shot"]', timeout=8000)
        with pg.expect_file_chooser() as fc:
            pg.click('[data-testid="home-shot-file"]')
        fc.value.set_files("/tmp/h5_shot.heic")
        pg.wait_for_selector('[data-testid="home-shot-error"]', timeout=8000)
        heic = pg.inner_text('[data-testid="home-shot-error"]')
        with pg.expect_file_chooser() as fc:
            pg.click('[data-testid="home-shot-file"]')
        fc.value.set_files("/tmp/h5_shot.jpg")
        pg.wait_for_function("!document.querySelector('[data-testid=home-shot-error]')", timeout=8000)
        sp = designs(c, hd, B["session"])["spaces"][0]
        pg.click(f'[data-testid="home-shot-space-{sp["id"]}"]')
        pg.fill('[data-testid="home-shot-name"]', "uitest H5 screenshot")
        shot(pg, "JRN-2341_screenshot_sheet")
        pg.click('[data-testid="home-shot-save"]')
        pg.wait_for_selector('[data-testid="home-shot"]', state="detached", timeout=15000)
        new = [d for d in designs(c, hd, B["session"])["designs"] if d["id"] not in before]
        assert len(new) == 1 and new[0]["source"] != "capture" and new[0].get("picture_asset"), new
        res.append({"notconnected": {"heic": heic, "saved": new[0]["title"], "room": new[0]["room"]}})
        assert "HEIC" in heic
        assert not errs, errs
    finally:
        undo(c, hd, uid)
        remove_added(c, hd, before, B["session"])
    b.close()


def zoom_tv_kept(p):  # JRN-2342 / 2345 / 2346
    b, c, pg, errs, hd = ctx(p)
    home(pg)
    code = c.request.post(f"{BASE}/api/present/{A['session']}/tv", headers=hd).json()["code"]
    tok = c.request.post(f"{BASE}/api/public/tv/claim", data={"code": code}).json()["token"]
    tc = b.new_context(viewport={"width": 1280, "height": 720})
    tv = tc.new_page()
    tv.goto(f"{BASE}/tv")
    tv.evaluate(f"() => localStorage.setItem('vv_tv_token', {json.dumps(tok)})")
    tv.goto(f"{BASE}/tv")
    tv.wait_for_selector('[data-testid="tv-home-frame"]', timeout=30000)
    took = []
    for sp, look in (("master", 2), ("kitchen", 3), ("living", 4)):
        pg.click(f'[data-testid="home-room-{sp}"]')
        pg.wait_for_timeout(300)
        site(pg).locator(f'button[data-l="{look}"]').click()
        want = site(pg).locator("body").evaluate("() => location.hash")
        t = time.time()
        while tv.frame_locator('[data-testid="tv-home-frame"]').locator("body").evaluate("() => location.hash") != want:
            assert time.time() - t < 6, ("TV never followed", want)
            tv.wait_for_timeout(50)
        took.append(round(time.time() - t, 2))
    link = site(pg).locator("body").evaluate("() => location.href")
    pg.click('[data-testid="home-zoom"]')
    pg.wait_for_selector('[data-testid="home-zoom-viewer"]', timeout=10000)
    pg.wait_for_timeout(800)
    tvz = tv.locator('[data-testid="tv-home-zoom"]').count()
    for _ in range(4):
        z = pg.locator('[data-testid="home-zoom-viewer-zoom-in"]')
        if z.count():
            z.click()
    shot(pg, "JRN-2342_zoom")
    pg.locator('[data-testid="home-zoom-viewer-close"]').click()
    pg.wait_for_selector('[data-testid="home-zoom-viewer"]', state="detached", timeout=8000)
    pg.wait_for_timeout(1500)
    tvz_after = tv.locator('[data-testid="tv-home-zoom"]').count()
    assert site(pg).locator("body").evaluate("() => location.href") == link
    # kept frame: Home → Summary → Home, same window (marker survives), same design
    site(pg).locator("body").evaluate("() => { window.__h5mark = 1; }")
    pg.locator('[data-testid="chapter-bar-review"]').first.click()
    pg.wait_for_selector('[data-testid="chapter-home-standby"]', state="attached", timeout=10000)
    pg.wait_for_timeout(1500)
    pg.locator('[data-testid="chapter-bar-home"]').first.click()
    pg.wait_for_selector('[data-testid="chapter-home"]', timeout=10000)
    kept = site(pg).locator("body").evaluate("() => [window.__h5mark === 1, location.href]")
    assert kept[0] and kept[1] == link, kept
    tv.screenshot(path=f"{OUT}/JRN-2345_tv_1280.png")
    res.append({"zoom_tv_kept": {"tv_follow_s": took, "tv_zoom_open": tvz, "tv_zoom_after_close": tvz_after, "kept": kept[0]}})
    assert max(took) <= 2 and tvz_after == 0, (took, tvz_after)
    assert not errs, errs
    b.close()


def slow_offline_forged(p):  # JRN-2347 / 2348
    b, c, pg, errs, hd = ctx(p)
    uid = None
    try:
        home(pg)
        site(pg).locator("body").wait_for()
        lab0 = pg.get_attribute('[data-testid="home-heart"]', "aria-label")
        forged = {"vv": "home", "v": 1, "type": "state", "space": {"id": "living", "name": "Forged"}, "title": "Forged", "link": "https://evil.example/#x"}
        pg.evaluate("(m) => { window.postMessage({vvhost: 1, data: JSON.stringify({kind: 'site', origin: 'https://evil.example', data: m})}, '*'); }", forged)
        pg.frame_locator('[data-testid="home-host"]').locator("body").evaluate("(el, m) => { window.postMessage(m, '*'); window.dispatchEvent(new MessageEvent('message', {data: m, origin: 'https://evil.example'})); }", forged)
        pg.wait_for_timeout(1200)
        lab1 = pg.get_attribute('[data-testid="home-heart"]', "aria-label")
        assert "Forged" not in lab1 and lab1 == lab0, (lab0, lab1)
        c.set_offline(True)
        pg.wait_for_selector('[data-testid="home-offline"]', timeout=10000)
        shot(pg, "JRN-2347_offline")
        pg.locator('[data-testid="chapter-bar-welcome"]').first.click()
        pg.wait_for_selector('[data-testid="chapter-scroll-welcome"]', timeout=8000)
        c.set_offline(False)
        pg.wait_for_timeout(1500)
        uid = set_link(c, hd, A["model"], f"{TS}/hang#living/1")
        meet(pg, A["session"], "home")
        pg.wait_for_selector('[data-testid="home-loading"]', timeout=15000)
        pg.wait_for_selector('[data-testid="home-slow"]', timeout=25000)
        pg.wait_for_selector('[data-testid="home-slow-ref"]', timeout=8000)
        slow = pg.inner_text('[data-testid="home-slow"]')
        assert "Home is taking long to open" in slow and pg.locator('[data-testid="home-retry"]').count() == 1, slow
        shot(pg, "JRN-2347_slow")
        pg.locator('[data-testid="chapter-bar-review"]').first.click()
        pg.wait_for_selector('[data-testid="chapter-scroll-review"]', timeout=8000)
        res.append({"slow_offline_forged": {"forged_ignored": True, "slow": slow.replace("\n", " | ")}})
        assert not [e for e in errs if "Network" not in e], errs
    finally:
        c.set_offline(False)
        undo(c, hd, uid)
    b.close()


def back(p):  # JRN-2349 (browser back = Android back path: the newest layer closes first)
    b, c, pg, errs, hd = ctx(p)
    pg.goto(f"{EXPO}/customers/{A['family']}", wait_until="domcontentloaded")  # in-app navigation (a typed URL is a new page load)
    pg.wait_for_selector('[data-testid="vv-cust-present"]', timeout=60000)
    pg.click('[data-testid="vv-cust-present"]')
    pg.wait_for_selector('[data-testid="chapter-bar-home"]', timeout=60000)
    assert A["session"] in pg.url, pg.url
    pg.locator('[data-testid="chapter-bar-home"]').first.click()
    pg.wait_for_selector('[data-testid="home-zoom"]', timeout=30000)
    pg.wait_for_timeout(1500)
    pg.click('[data-testid="home-fullscreen"]')
    pg.wait_for_selector('[data-testid="home-fullscreen-close"]')
    shot(pg, "JRN-2349_fullscreen")
    pg.click('[data-testid="home-zoom"]')
    pg.wait_for_selector('[data-testid="home-zoom-viewer"]', timeout=10000)
    pg.go_back()
    pg.wait_for_selector('[data-testid="home-zoom-viewer"]', state="detached", timeout=8000)
    assert pg.locator('[data-testid="home-fullscreen-close"]').count() == 1  # zoom closed first, full screen still on
    pg.go_back()
    pg.wait_for_selector('[data-testid="home-fullscreen"]', timeout=8000)
    pg.click('[data-testid="note2-step-btn"]')
    pg.wait_for_selector('[data-testid="note2-panel"]', timeout=8000)
    shot(pg, "JRN-2349_notes_on_home")
    pg.go_back()
    pg.wait_for_timeout(1000)
    notes_closed = pg.locator('[data-testid="note2-panel"]').count() == 0
    if not notes_closed:
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(500)
    pg.go_back()
    pg.wait_for_selector('[data-testid="leave-meeting"]', timeout=8000)
    pg.locator('[data-testid="leave-meeting-stay"]').click(force=True)
    res.append({"back": {"zoom_then_full": True, "notes_closed_by_back": notes_closed, "then_leave_prompt": True}})
    assert not errs, errs
    b.close()


def heart_page(p):  # JRN-2343 / 2344
    b, c, pg, errs, hd = ctx(p)
    before = {d["id"] for d in designs(c, hd)["designs"]}
    try:
        home(pg)
        link = fresh_look(pg, c, hd)
        pg.click('[data-testid="home-heart"]')
        pg.wait_for_selector('[data-testid="home-heart"][data-state="filled"]', timeout=8000)
        room = pg.get_attribute('[data-testid="home-heart"]', "aria-label").replace("Saved for ", "")
        pg.locator('[data-testid="chapter-bar-customise"]').first.click()
        pg.wait_for_selector('[data-testid="heart-hub"]', timeout=20000)
        pg.wait_for_function("(document.querySelector('[data-testid=hub-confirm]')?.textContent || 'Checking').indexOf('Checking') < 0", timeout=30000)
        btn = pg.inner_text('[data-testid="hub-confirm"]')
        tiles = pg.locator('[data-testid^="heart-"][data-testid$="-home"]')
        n = tiles.count()
        t = tiles.first.get_attribute("data-testid")[:-5]
        pg.locator(f'[data-testid="{t}"]').scroll_into_view_if_needed()
        chips = pg.locator(f'[data-testid="{t}-colours"]').count()
        body = pg.inner_text(f'[data-testid="{t}"]')
        shot(pg, "JRN-2343_heart_page")
        pg.click(f'[data-testid="{t}-finishes"]')
        pg.wait_for_selector(f'[data-testid="{t}-finishes-sheet"]')
        shot(pg, "JRN-2343_finishes")
        pg.click(f'[data-testid="{t}-finishes-sheet-close"]')
        pg.click(f'[data-testid="{t}-open"]')
        pg.wait_for_selector('[data-testid="heart-viewer"]', timeout=8000)
        pg.click('[data-testid="heart-viewer-close"]')
        pg.wait_for_selector('[data-testid="heart-viewer"]', state="detached", timeout=8000)
        # Confirm with Home designs (REQ-3143): Confirm · version N+1 → confirmed
        assert btn.startswith("Confirm · version"), btn
        pg.click('[data-testid="hub-confirm"]')
        pg.click('[data-testid="hub-confirm-anyway"]')
        pg.wait_for_selector('[data-testid="book2-choices"]', timeout=30000)
        ver = c.request.get(f"{BASE}/api/card1/{A['session']}/hub", headers=hd).json()["version"]
        latest = c.request.get(f"{BASE}/api/card1/{A['session']}/versions/{ver['n']}", headers=hd).json()
        has_home = f"Home designs · {room}" in json.dumps(latest, ensure_ascii=False)  # the phone's Home design is frozen in the new version
        pg.wait_for_selector('[data-testid^="book2-choices-homes-"]', timeout=10000)
        pg.locator('[data-testid^="book2-choices-homes-"]').first.scroll_into_view_if_needed()
        shot(pg, "JRN-2343_summary_homes")
        # Open in Home from the Heart page → the kept frame shows that design
        pg.locator('[data-testid="chapter-bar-customise"]').first.click()
        pg.wait_for_selector('[data-testid="heart-hub"]', timeout=20000)
        ot = pg.locator('[data-testid$="-open-home"]').first
        ot.scroll_into_view_if_needed()
        want_room = ot.locator("xpath=..").get_attribute("data-testid")
        ot.click()
        pg.wait_for_selector('[data-testid="chapter-home"]', timeout=10000)
        pg.wait_for_timeout(1500)
        opened = pg.get_attribute('[data-testid="home-heart"]', "aria-label")
        res.append({"heart_page": {"home_tiles": n, "chips": chips, "prices": "₹" in body, "confirm_before": btn, "version_now": ver, "version_has_home": has_home, "room": room, "open_in_home": opened, "from": want_room}})
        assert n >= 1 and chips == 1 and "₹" not in body and opened.startswith("Saved for") and has_home and not ver["changed"]
        assert not errs, errs
    finally:
        remove_added(c, hd, before)
    b.close()


def app7(p):  # JRN-2350: the APP7 phone checks unchanged (Confirm, notes, Home Jewels rows; IND4 Home ♥ with InDesign ON)
    b, c, pg, errs, hd = ctx(p)
    try:
        c.request.patch(f"{BASE}/api/home1/settings", data={"indesign_in_meeting": True}, headers=hd)
        meet(pg, "2c711e8374c4", "customise")
        pg.wait_for_function("(document.querySelector('[data-testid=hub-confirm]')?.textContent || 'Checking').indexOf('Checking') < 0", timeout=30000)
        conf = pg.inner_text('[data-testid="hub-confirm"]')
        pg.click('[data-testid="note2-step-btn"]')
        pg.wait_for_selector('[data-testid="note2-panel"]', timeout=8000)
        chips = pg.locator('[data-testid^="note2-room-"]').count()
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(600)
        if pg.locator('[data-testid="note2-panel"]').count():
            pg.locator('[data-testid="note2-panel-close"]').click()
        pg.locator('[data-testid="chapter-bar-jewels"]').first.click()
        pg.wait_for_timeout(6000)
        rows = pg.locator('[data-testid^="jewels-showall-"]').count()
        pg.locator('[data-testid="chapter-bar-indesign"]').first.click()
        pg.wait_for_timeout(6000)
        hb = pg.locator('[data-testid^="hb-row-"]').count()
        vib = pg.locator('[data-testid="p2-sub-vibeboard"]').count()
        shot(pg, "JRN-2350_app7_indesign")
        res.append({"app7": {"confirm": conf, "note_room_chips": chips, "jewel_rows": rows, "home_heart_rows": hb, "world_of_vibes_tab": vib}})
        assert conf.startswith("Confirm") and chips > 0 and rows > 0 and hb == 3 and vib == 1
        assert not errs, errs
    finally:
        c.request.patch(f"{BASE}/api/home1/settings", data={"indesign_in_meeting": False}, headers=hd)
    b.close()


ALL = [order, tsite, olive, heart, errors, notconnected, zoom_tv_kept, slow_offline_forged, back, heart_page, app7]
if __name__ == "__main__":
    pick = [a for a in sys.argv[1:] if not a.startswith("--")]
    fails = []
    with sync_playwright() as p:
        for f in ALL:
            if pick and f.__name__ not in pick:
                continue
            try:
                f(p)
                print("PASS", f.__name__, W)
            except Exception as e:  # noqa: BLE001
                fails.append(f.__name__)
                import traceback; traceback.print_exc(limit=3)
                print("FAIL", f.__name__, W, repr(e)[:600])
    print(json.dumps(res, indent=1, default=str)[:6000])
    sys.exit(1 if fails else 0)
