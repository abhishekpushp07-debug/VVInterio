import json, os, sys
sys.path.insert(0, "/app/backend/e1_tests")
from playwright.sync_api import sync_playwright
from conftest import PW
from vb2_shots import SHELL, URL
FX = json.load(open("/app/memory/product/sel1/fixture.json"))
OUT = "/app/memory/product/live2/shots"
res = {}

def login(b):
    pg = b.new_context(viewport={"width": 1280, "height": 900}).new_page()
    pg.goto(f"{URL}/signin")
    pg.fill('[data-testid="signin-email-input"]', "owner@vvinterio.test"); pg.fill('[data-testid="signin-password-input"]', PW)
    pg.press('[data-testid="signin-password-input"]', "Enter")
    pg.wait_for_selector('[data-testid="signin-form"]', state="detached", timeout=30000)
    pg.evaluate("() => Object.keys(sessionStorage).filter(k => k.startsWith('live1-shown-')).forEach(k => sessionStorage.removeItem(k))")
    return pg

def leave(pg, name):
    pg.wait_for_selector('[data-testid="present-chapters"]', timeout=30000)
    pg.wait_for_timeout(1500)
    meet = pg.url
    pg.evaluate("() => Object.keys(sessionStorage).filter(k => k.startsWith('live1-shown-')).forEach(k => sessionStorage.removeItem(k))")
    pg.click('[data-testid="present-chapters-inspiration"]')
    pg.wait_for_timeout(2500)
    img = pg.locator('[data-testid="p4-woa"] img, [data-testid^="insp2-item-"]').first
    if img.count():  # drill/viewer history first, like the tester's run
        img.click(); pg.wait_for_timeout(1200); pg.go_back(); pg.wait_for_timeout(800)
    pg.go_back()
    pg.wait_for_selector('[data-testid="leave-meeting"]', timeout=10000)
    pg.click('[data-testid="leave-meeting-leave"]')
    pg.wait_for_timeout(2500)
    res[name] = {"live_setup_hijack": "/studio/live-setup" in pg.url, "meeting": meet.split(URL)[-1], "landed": pg.url.split(URL)[-1], "in_meeting": pg.locator('[data-testid="present-chapters"]').count() > 0}
    pg.screenshot(path=f"{OUT}/leave_{name}.jpeg", type="jpeg", quality=50)

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=SHELL)
    for key, label in (("vv", "vv"), ("older", "older")):
        sid = FX[key]["session"]
        pg = login(b)  # deep link /present/<id>
        pg.goto(f"{URL}/present/{sid}"); leave(pg, f"{label}_deeplink")
        t = pg.context.new_page()  # a fresh tab straight into the meeting
        t.goto(f"{URL}/present/{sid}"); leave(t, f"{label}_fresh_tab")
        prof = res[f"{label}_deeplink"]["landed"]  # profile → Present
        pg.goto(f"{URL}{prof}"); pg.wait_for_timeout(2500)
        btn = pg.locator('[data-testid="vv-cust-present"], [data-testid="start-present-btn"]').first
        res[f"{label}_profile_button"] = btn.get_attribute("data-testid") if btn.count() else None
        if btn.count():
            btn.click(); leave(pg, f"{label}_from_profile")
    b.close()
print(json.dumps(res, indent=1))
