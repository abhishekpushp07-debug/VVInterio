"""LIVE2 browser evidence → live2/shots/ + results.json (preview; exact fixture sessions from sel1/fixture.json; read-only except a Stay/Leave click).
(a) one origin across login / staff home / meeting / TV / share, "Connection lost · Retry" on a network drop and a 503 (still signed in);
(b) the Owner's report reproduced + fixed: section tabs stay visible after a category jump / room drill-down, Crumbs, viewer Back,
    phone/browser back closes one level, then "Leave the meeting?" — VV family and the older (legacy) family, 1280/1024/390;
(c) the VV Interio logo in every listed web place, favicon links."""
import json
import os
import sys
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import PW  # noqa: E402
from vb2_shots import SHELL, URL  # noqa: E402

OUT = "/app/memory/product/live2/shots"
FX = json.load(open("/app/memory/product/sel1/fixture.json"))
VV, OLD = FX["vv"]["session"], FX["older"]["session"]
HOST = urlparse(URL).netloc
res = {"other_origin": [], "signed_out": 0}


def shot(pg, name):
    pg.wait_for_timeout(700)
    pg.screenshot(path=f"{OUT}/{name}.jpeg", type="jpeg", quality=55)


def watch(pg):
    pg.on("request", lambda r: (urlparse(r.url).scheme in ("http", "https") and urlparse(r.url).netloc != HOST and "fonts." not in r.url
                                 and res["other_origin"].append(r.url[:120])))


def login(b, w=1280, h=900):
    pg = b.new_context(viewport={"width": w, "height": h}).new_page()
    watch(pg)
    pg.goto(f"{URL}/signin")
    pg.fill('[data-testid="signin-email-input"]', "owner@vvinterio.test")
    pg.fill('[data-testid="signin-password-input"]', PW)
    pg.dblclick('[data-testid="signin-submit-btn"]') if pg.locator('[data-testid="signin-submit-btn"]').count() else pg.press('[data-testid="signin-password-input"]', "Enter")
    pg.wait_for_selector('[data-testid="signin-form"]', state="detached", timeout=30000)
    try:
        pg.wait_for_url("**/studio/live-setup", timeout=6000)
    except Exception:
        pass
    return pg


def vis(pg, sel):
    return pg.evaluate("""(s) => { const e = document.querySelector(s); if (!e) return null; const r = e.getBoundingClientRect();
      return r.bottom > 0 && r.top < innerHeight && r.height > 0; }""", sel)


def overflow(pg):
    return pg.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")


def meeting_vv(pg, w):
    r = {}
    pg.goto(f"{URL}/present/{VV}")
    pg.wait_for_selector('[data-testid="present-chapters"]', timeout=30000)
    pg.click('[data-testid="present-chapters-inspiration"]')
    pg.wait_for_selector('[data-testid="p3-tabs"]', timeout=30000)
    pg.click('[data-testid="p3-tab-woa"]')
    pg.wait_for_selector('[data-testid="p4-woa"]', timeout=60000)
    cat = pg.locator('[data-testid^="p4-cat-"]').nth(3)
    cat.click()  # the Owner's report: into a sub-category, far down the page
    pg.wait_for_timeout(1500)
    pg.mouse.wheel(0, 2500)
    pg.wait_for_timeout(800)
    r["scrolled"] = pg.evaluate("() => scrollY")
    r["tabs_visible_after_jump"] = vis(pg, '[data-testid="p3-tabs"]')
    r["before_fix_repro"] = pg.evaluate("""() => { const t = document.querySelector('[data-testid="p3-tabs"]'); const keep = t.style.position; t.style.position = 'static';
      const r = t.getBoundingClientRect(); const seen = r.bottom > 0 && r.top < innerHeight; t.style.position = keep; return {tabs_visible_without_sticky: seen}; }""")
    r["catbar_visible"] = vis(pg, '[data-testid="p4-catbar"]') if pg.locator('[data-testid="p4-catbar"]').count() else None
    shot(pg, f"vv_woa_deep_tabs_{w}")
    pg.evaluate("() => scrollTo(0, 0)")
    room = pg.locator('[data-testid^="p4-room-"]:not([data-testid="p4-room-all"])').first
    if room.count():
        room.click()
        pg.wait_for_selector('[data-testid="p4-crumbs"]', timeout=20000)
        r["crumbs"] = pg.locator('[data-testid="p4-crumbs"]').inner_text().replace("\n", " ")
        pg.mouse.wheel(0, 1800)
        pg.wait_for_timeout(600)
        r["tabs_visible_in_room"] = vis(pg, '[data-testid="p3-tabs"]')
        shot(pg, f"vv_room_crumbs_{w}")
        pg.go_back()  # phone / browser back → out of the room, still in the meeting
        pg.wait_for_timeout(1200)
        r["back_left_room"] = pg.locator('[data-testid="p4-crumbs"]').count() == 0 and "/meet/" in pg.url
    card = pg.locator('[data-testid="p4-woa"] [data-testid^="card-open-"], [data-testid="p4-woa"] button[aria-label="Open"]').first
    if not card.count():
        card = pg.locator('[data-testid="p4-woa"] img').first
    card.click()
    pg.wait_for_selector('[data-testid="card-viewer"]', timeout=20000)
    r["viewer_back_visible"] = vis(pg, '[data-testid="card-viewer-back"]')
    shot(pg, f"vv_viewer_back_{w}")
    pg.go_back()
    pg.wait_for_timeout(1000)
    r["back_closed_viewer"] = pg.locator('[data-testid="card-viewer"]').count() == 0 and "/meet/" in pg.url
    pg.go_back()  # top level of the chapter → asks first
    pg.wait_for_selector('[data-testid="leave-meeting"]', timeout=10000)
    shot(pg, f"vv_leave_meeting_{w}")
    pg.click('[data-testid="leave-meeting-stay"]')
    pg.wait_for_timeout(800)
    r["stay_kept_meeting"] = "/meet/" in pg.url and pg.locator('[data-testid="p3-tabs"]').count() == 1
    r["overflow"] = overflow(pg)
    return r


def meeting_legacy(pg, w):
    r = {}
    pg.goto(f"{URL}/present/{OLD}")
    pg.wait_for_selector('[data-testid="present-chapters"]', timeout=30000)
    pg.click('[data-testid="present-chapters-inspiration"]')
    pg.wait_for_selector('[data-testid="insp2-tabs"], [data-testid="p3-tabs"]', timeout=60000)
    tabs = '[data-testid="insp2-tabs"]' if pg.locator('[data-testid="insp2-tabs"]').count() else '[data-testid="p3-tabs"]'
    r["tabs"] = tabs
    pg.mouse.wheel(0, 2500)
    pg.wait_for_timeout(800)
    r["scrolled"] = pg.evaluate("() => scrollY")
    r["tabs_visible_scrolled"] = vis(pg, tabs)
    shot(pg, f"legacy_tabs_scrolled_{w}")
    tile = pg.locator('[data-testid^="insp2-item-"], [data-testid^="insp2-card-"]').first
    if tile.count():
        tile.click()
        pg.wait_for_selector('[data-testid="insp2-viewer"]', timeout=20000)
        r["viewer_back_visible"] = vis(pg, '[data-testid="insp2-viewer-back"]')
        shot(pg, f"legacy_viewer_back_{w}")
        pg.go_back()
        pg.wait_for_timeout(1000)
        r["back_closed_viewer"] = pg.locator('[data-testid="insp2-viewer"]').count() == 0 and "/meet/" in pg.url
    r["overflow"] = overflow(pg)
    return r


def connection(b):
    pg = login(b)
    pg.goto(f"{URL}/studio/home")
    pg.wait_for_selector('[data-testid="home-welcome"]', timeout=30000)
    pg.route("**/api/auth/me", lambda route: route.abort())
    pg.reload()
    pg.wait_for_selector('[data-testid="connection-lost"]', timeout=20000)
    shot(pg, "connection_lost_network")
    out = {"network_drop_banner": True, "still_on": pg.url.split(HOST)[-1]}
    pg.unroute("**/api/auth/me")
    pg.click('[data-testid="connection-lost-retry"]')
    pg.wait_for_selector('[data-testid="home-welcome"]', timeout=20000)
    out["retry_signed_in"] = True
    pg.route("**/api/auth/me", lambda route: route.fulfill(status=503, body='{"error":{"message":"down"}}', content_type="application/json"))
    pg.reload()
    pg.wait_for_selector('[data-testid="connection-lost"]', timeout=20000)
    out["503_not_signed_out"] = "/signin" not in pg.url
    pg.unroute("**/api/auth/me")
    for _ in range(3):  # reloads + a new tab keep the session
        pg.reload()
        pg.wait_for_selector('[data-testid="home-welcome"]', timeout=30000)
    t2 = pg.context.new_page()
    t2.goto(f"{URL}/studio/home")
    t2.wait_for_selector('[data-testid="home-welcome"]', timeout=30000)
    out["new_tab_signed_in"] = True
    res["signed_out"] += sum(1 for p in (pg, t2) if "/signin" in p.url)
    return out


def logos(b):
    out = {}
    anon = b.new_context(viewport={"width": 1280, "height": 900}).new_page()
    watch(anon)
    anon.goto(f"{URL}/signin")
    anon.wait_for_selector('[data-testid="signin-logo"]', timeout=20000)
    out["signin"] = anon.locator('[data-testid="signin-logo"]').get_attribute("data-vv-logo")
    out["favicons"] = anon.evaluate("() => [...document.querySelectorAll('link[rel=icon],link[rel=apple-touch-icon]')].map(l => l.getAttribute('href'))")
    out["title"] = anon.title()
    shot(anon, "logo_signin_1280")
    anon.goto(f"{URL}/")
    anon.wait_for_timeout(3000)
    out["site_header"] = anon.locator('[data-testid="site-brand-logo"]').count()
    out["site_footer"] = anon.locator('[data-testid="site-footer-logo"]').get_attribute("data-vv-logo") if anon.locator('[data-testid="site-footer-logo"]').count() else None
    shot(anon, "logo_site_header_1280")
    tv = b.new_context(viewport={"width": 1280, "height": 720}).new_page()
    watch(tv)
    tv.goto(f"{URL}/tv")
    tv.wait_for_selector('[data-testid="tv-brand-logo"]', timeout=20000)
    shot(tv, "logo_tv_idle_1280")
    pg = login(b)
    pg.goto(f"{URL}/studio/home")
    pg.wait_for_selector('[data-testid="home-logo"]', timeout=20000)
    out["staff_home"] = pg.locator('[data-testid="home-logo"]').get_attribute("data-vv-logo")
    out["sidebar_mark"] = pg.locator('[data-testid="sidebar-brand-mark"]').count()
    shot(pg, "logo_staff_home_1280")
    pg.goto(f"{URL}/present/{VV}")
    pg.wait_for_selector('[data-testid="present-brand-mark"]', timeout=30000)
    pg.click('[data-testid="present-chapters-welcome"]')
    pg.wait_for_timeout(2500)
    out["meeting_mark"] = pg.locator('[data-testid="present-brand-mark"]').count()
    out["welcome_logo"] = pg.locator('[data-testid="welcome-logo"]').count()
    shot(pg, "logo_meeting_welcome_1280")
    out["stretched"] = pg.evaluate("""() => [...document.querySelectorAll('img[src*="/api/public/brand/"]')].filter(i => i.naturalWidth && i.clientWidth && i.clientHeight
        && Math.abs(i.clientWidth / i.clientHeight - i.naturalWidth / i.naturalHeight) > 0.03 && getComputedStyle(i).objectFit !== 'contain').length""")
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=SHELL)
        for name, fn in (("logos", lambda: logos(b)), ("connection", lambda: connection(b))):
            try:
                res[name] = fn()
            except Exception as e:  # noqa: BLE001
                res[f"{name}_error"] = f"{type(e).__name__}: {str(e)[:300]}"
        for w, h in ((1280, 900), (1024, 800), (390, 844)):
            pg = login(b, w, h)
            for name, fn in (("vv", meeting_vv), ("legacy", meeting_legacy)):
                try:
                    res[f"{name}_{w}"] = fn(pg, w)
                except Exception as e:  # noqa: BLE001
                    res[f"{name}_{w}_error"] = f"{type(e).__name__}: {str(e)[:300]}"
                    shot(pg, f"err_{name}_{w}")
        b.close()
    res["other_origin"] = sorted(set(res["other_origin"]))[:20]
    print(json.dumps(res, indent=1))
    json.dump(res, open(f"{OUT}/results.json", "w"), indent=1)


if __name__ == "__main__":
    main()
