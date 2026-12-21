"""MEET3 browser checks (iteration_149 follow-up) on the SEL1 VV fixture meeting: Keep OFF/ON refreshes Final confirmation and Heart Confirm; "PDF in meeting"
ON at 390 (Summary book tools) and on the TV; Make again → r2 on the profile card. The switch is put back OFF at the end. Shots → meet3/shots/."""
import json
import os
import sys

import httpx
from playwright.sync_api import sync_playwright

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import BASE, PW, client_for  # noqa: E402
from meet3_shots import OUT, VV, VV_FID, chapter, shot  # noqa: E402
from vb2_shots import SHELL, URL  # noqa: E402

FINAL = '[data-testid="summary-final-confirm"]'


def state(pg, sel):
    b = pg.locator(sel).first
    return b.is_enabled(), b.inner_text().strip()


def wait_enabled(pg, sel, on):
    pg.wait_for_function("([s, on]) => { const b = document.querySelector(s); return b && b.disabled === !on; }", arg=[sel, on], timeout=15000)


def main():
    o = client_for("owner@vvinterio.test")
    o.post(f"/card1/{VV}/confirm", json={"anyway": True})  # start from "confirmed"
    ok = []
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=SHELL)
        pg = b.new_context(viewport={"width": 1280, "height": 900}).new_page()
        pg.goto(f"{URL}/families")
        pg.fill('[data-testid="signin-email-input"]', "owner@vvinterio.test")
        pg.fill('[data-testid="signin-password-input"]', PW)
        pg.press('[data-testid="signin-password-input"]', "Enter")
        pg.wait_for_selector('[data-testid="signin-form"]', state="detached", timeout=30000)
        try:
            chapter(pg, "review")
            pg.wait_for_selector(FINAL, timeout=30000)
            print("summary start", state(pg, FINAL))
            keep = pg.locator('[data-testid="summary-vibe-keep"][aria-checked="true"]').first
            keep.click()
            wait_enabled(pg, FINAL, True)
            print("summary after Keep OFF", state(pg, FINAL)); ok.append(state(pg, FINAL)[0] and "v" in state(pg, FINAL)[1])
            shot(pg, "check_keep_off_final_1280", FINAL)
            pg.locator('[data-testid="summary-vibe-keep"][aria-checked="false"]').first.click()
            pg.wait_for_timeout(300)
            wait_enabled(pg, FINAL, False)
            print("summary after Keep back ON", state(pg, FINAL)); ok.append(not state(pg, FINAL)[0])
            chapter(pg, "customise")
            pg.wait_for_selector('[data-testid="hub-confirm"]', timeout=30000)
            print("heart start", state(pg, '[data-testid="hub-confirm"]'))
            tick = pg.locator('[data-testid="plan-tick"]').first
            tick.click()
            wait_enabled(pg, '[data-testid="hub-confirm"]', True)
            print("heart after untick", state(pg, '[data-testid="hub-confirm"]')); ok.append(state(pg, '[data-testid="hub-confirm"]')[0])
            shot(pg, "check_heart_untick_1280", '[data-testid="hub-confirm"]')
            pg.locator('[data-testid="plan-tick"]').first.click()
            wait_enabled(pg, '[data-testid="hub-confirm"]', False)
            print("heart after tick back", state(pg, '[data-testid="hub-confirm"]')); ok.append(not state(pg, '[data-testid="hub-confirm"]')[0])

            o.patch("/meet3/settings", json={"pdf_in_meeting": True})
            pg.reload()
            pg.set_viewport_size({"width": 390, "height": 900})
            chapter(pg, "review")
            pg.wait_for_selector('[data-testid="book2-preview-btn"]', timeout=30000)
            pg.wait_for_selector('[data-testid="book-reader"]', timeout=60000)
            n = {t: pg.locator(f'[data-testid="{t}"]').count() for t in ("book2-preview-btn", "book2-options-btn", "book2-draft-pdf-btn", "book-reader", "hub-versions-btn")}
            print("390 Summary with PDF in meeting ON", n); ok.append(all(n.values()))
            shot(pg, "check_pdf_on_summary_390", '[data-testid="book-reader"]')
            o.patch(f"/present/{VV}", json={"chapter": "review", "focus": {"book_page": 2}})
            code = o.post(f"/present/{VV}/tv").json()["code"]
            tok = httpx.post(f"{BASE}/public/tv/claim", json={"code": code}, timeout=30).json()["token"]
            tv = b.new_context(viewport={"width": 1280, "height": 720}).new_page()
            tv.goto(f"{URL}/tv")
            tv.evaluate(f"() => localStorage.setItem('vv_tv_token', {json.dumps(tok)})")
            tv.goto(f"{URL}/tv")
            tv.wait_for_selector('[data-testid="tv-book"]', timeout=30000)
            print("TV shows the book with the switch ON: True"); ok.append(True)
            tv.wait_for_timeout(900)
            tv.screenshot(path=f"{OUT}/check_pdf_on_tv.jpeg", type="jpeg", quality=55)
            o.patch("/meet3/settings", json={"pdf_in_meeting": False})
            tv.wait_for_selector('[data-testid="tv-book"]', state="detached", timeout=30000)
            print("TV drops the book when switched OFF: True"); ok.append(True)

            pg.set_viewport_size({"width": 1280, "height": 900})
            pg.goto(f"{URL}/families/{VV_FID}")
            pg.wait_for_selector('[data-testid^="confirmed-make-"]', timeout=30000)
            row = pg.locator('[data-testid^="confirmed-row-"]').first.get_attribute("data-testid").removeprefix("confirmed-row-")
            before = len(next(r for r in o.get(f"/meet3/families/{VV_FID}/confirmed").json()["rows"] if r["id"] == row)["revisions"])
            if before == 0:  # Create first, then Make again
                pg.click(f'[data-testid="confirmed-make-{row}"]')
                pg.wait_for_selector(f'[data-testid="confirmed-download-{row}"]', timeout=150000)
            pg.click(f'[data-testid="confirmed-make-{row}"]')
            pg.wait_for_selector(f'[data-testid="confirmed-making-{row}"]', timeout=15000)
            pg.wait_for_selector(f'[data-testid="confirmed-revs-{row}"]', timeout=150000)
            lab = pg.locator(f'[data-testid="confirmed-download-{row}"]').inner_text()
            print("profile Make again →", lab, "| earlier:", pg.locator(f'[data-testid="confirmed-revs-{row}"]').inner_text()); ok.append(" r" in lab)
            shot(pg, "check_make_again_r2_1280", f'[data-testid="confirmed-row-{row}"]')
        finally:
            o.patch("/meet3/settings", json={"pdf_in_meeting": False})
            b.close()
    print("ALL PASS" if all(ok) and len(ok) == 8 else f"FAIL {ok}")


if __name__ == "__main__":
    main()
