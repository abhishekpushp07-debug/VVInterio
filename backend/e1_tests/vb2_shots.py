"""VB2 milestone screenshots → /app/memory/product/vb2/shots/ (local Playwright, installed headless shell). Usage: python vb2_shots.py a|b
Uses the DRM1 fixture meeting (read only here). Prints first-paint and Show All page-turn timings."""
import glob
import os
import sys
import time

from playwright.sync_api import sync_playwright

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import PW  # noqa: E402

URL = __import__("dotenv").dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"]
SHELL = sorted(glob.glob("/pw-browsers/chromium_headless_shell-*/chrome-headless-shell-linux-*/chrome-headless-shell"))[-1]
OUT = "/app/memory/product/vb2/shots"
SID = __import__("json").load(open("/app/memory/product/drm1/fixture.json"))["vb1"]["session"]


def shot(pg, name):
    pg.wait_for_timeout(700)
    pg.screenshot(path=f"{OUT}/{name}.jpeg", type="jpeg", quality=55)
    print("saved", name)


def board(pg, w, h=900):
    pg.set_viewport_size({"width": w, "height": h})
    t = time.perf_counter()
    pg.goto(f"{URL}/present/{SID}")
    pg.wait_for_selector('[data-testid="present-chapters"]', timeout=30000)
    pg.click('[data-testid="present-chapters-indesign"]')
    pg.wait_for_selector('[data-testid="vb-board"]', timeout=30000)
    pg.wait_for_selector('[data-testid^="vb-card-"] img', timeout=30000)
    print(f"{w}: vibe board painted {time.perf_counter() - t:.2f}s after navigation (cold page load)")
    pg.evaluate("""() => document.querySelector('[data-testid="present-chapters-welcome"]').click()""")
    pg.wait_for_selector('[data-testid="vb-board"]', state="detached")
    warm = pg.evaluate("""() => new Promise((r) => { const t = performance.now(); document.querySelector('[data-testid="present-chapters-indesign"]').click();
        const tick = () => { const i = document.querySelector('[data-testid^="vb-card-"] img'); if (i && i.complete && i.naturalWidth) r(performance.now() - t); else requestAnimationFrame(tick); }; tick(); })""")
    print(f"{w}: warm first paint (chapter tap → first board picture shown) {warm:.0f} ms")


def scene_a(pg):
    for w in (1280, 1024, 390):
        board(pg, w)
        shot(pg, f"a_{w}_rows")
        pg.locator('[data-testid="vb-filters"]').scroll_into_view_if_needed()
        if w == 1280:
            pg.click('[data-testid="vb-chip-colour-burgundy"]')
            shot(pg, "a_1280_filter_burgundy")
            pg.click('[data-testid="vb-chip-room-master-bedroom"]')
            shot(pg, "a_1280_filter_burgundy_master_bedroom")
            pg.click('[data-testid="vb-clear-all"]')
        pg.fill('[data-testid="vb-search"]', "burgundy")
        pg.wait_for_selector('[data-testid$="-LUX-22"]')
        shot(pg, f"a_{w}_search_burgundy")
        pg.fill('[data-testid="vb-search"]', "")
        pg.click('[data-testid="vb-show-all-everything"]')
        pg.wait_for_selector('[data-testid="vb-showall-grid"] img')
        shot(pg, f"a_{w}_show_all")
        if w == 1280:
            times = [pg.evaluate("""() => new Promise((r) => { const t = performance.now(); document.querySelector('[data-testid="vb-showall-next"]').click();
                requestAnimationFrame(() => setTimeout(() => r(performance.now() - t), 0)); })""") for _ in range(6)]
            print("Show All page turns (ms):", [round(x) for x in times], "page", pg.inner_text('[data-testid="vb-showall-page"]'))
            shot(pg, "a_1280_show_all_page6")
        pg.click('[data-testid="vb-showall-back"]')


def scene_scan(pg):
    """Every Show All page: every card's picture must load (naturalWidth > 0)."""
    board(pg, 1280)
    pg.click('[data-testid="vb-show-all-everything"]')
    pg.wait_for_selector('[data-testid="vb-showall-grid"]')
    pages = int(pg.inner_text('[data-testid="vb-showall-page"]').split("/")[-1].strip().split()[0])
    bad, cards = [], 0
    for p in range(pages):
        js_cards = "[...document.querySelectorAll('[data-testid=vb-showall-grid] article')]"
        try:
            pg.wait_for_function(f"() => {js_cards}.length && {js_cards}.every((c) => {{ const i = c.querySelector('img'); return !i || (i.complete && i.naturalWidth > 0); }})", timeout=15000)
        except Exception:  # noqa: BLE001 — counted below
            pass
        top = pg.evaluate(f"() => {js_cards}.map((c) => {{ const i = c.querySelector('img'); return [c.getAttribute('data-testid'), i ? i.naturalWidth : -1, !!c.querySelector('span[style]')]; }})")
        cards += len(top)
        bad += [(p + 1, g[0]) for g in top if g[1] == 0 or (g[1] == -1 and not g[2])]
        if p == 6:
            shot(pg, "a_1280_show_all_page7_after_fix")
        if p < pages - 1:
            pg.click('[data-testid="vb-showall-next"]')
    print(f"Show All scan: {pages} pages, {cards} cards, without a loaded picture: {len(bad)}", bad[:10])


def scene_s(pg):
    pg.set_viewport_size({"width": 1280, "height": 1000})
    pg.goto(f"{URL}/studio/vibe-sources")
    pg.wait_for_selector('[data-testid="vb2-sources-summary"]', timeout=30000)
    shot(pg, "a_1280_studio_sources_excluded")
    pg.click('[data-testid="vb2-only-included"]')
    shot(pg, "a_1280_studio_sources_included")


def main(which):
    os.makedirs(OUT, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=SHELL)
        pg = b.new_context(viewport={"width": 1280, "height": 900}).new_page()
        pg.goto(f"{URL}/present/{SID}")
        pg.fill('[data-testid="signin-email-input"]', "owner@vvinterio.test")
        pg.fill('[data-testid="signin-password-input"]', PW)
        pg.press('[data-testid="signin-password-input"]', "Enter")
        pg.wait_for_selector('[data-testid="signin-form"]', state="detached", timeout=30000)
        {"a": scene_a, "s": scene_s, "scan": scene_scan}[which](pg)
        b.close()


if __name__ == "__main__":
    main(sys.argv[1])
