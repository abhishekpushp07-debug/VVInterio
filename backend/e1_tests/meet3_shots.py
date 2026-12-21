"""MEET3 screenshots → /app/memory/product/meet3/shots/ (read only: opens pages, never taps Confirm / Keep / Create). SEL1 fixture meetings."""
import json
import os
import sys

from playwright.sync_api import sync_playwright

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import PW  # noqa: E402
from uitest_live1_fixture import db  # noqa: E402
from vb2_shots import SHELL, URL  # noqa: E402

OUT = "/app/memory/product/meet3/shots"
FX = json.load(open("/app/memory/product/sel1/fixture.json"))
VV = FX["vv"]["session"]
VV_FID = db.present_sessions.find_one({"id": VV}, {"_id": 0, "family_id": 1})["family_id"]
OLD_FID = FX["older"]["family"]


def shot(pg, name, sel=None):
    if sel:
        pg.locator(sel).first.scroll_into_view_if_needed()
    pg.wait_for_timeout(900)
    pg.screenshot(path=f"{OUT}/{name}.jpeg", type="jpeg", quality=55)
    print("saved", name)


def chapter(pg, c):
    pg.goto(f"{URL}/present/{VV}")
    pg.wait_for_selector('[data-testid="present-chapters"]', timeout=30000)
    pg.click(f'[data-testid="present-chapters-{c}"]')


def main():
    os.makedirs(OUT, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=SHELL)
        pg = b.new_context(viewport={"width": 1280, "height": 900}).new_page()
        pg.goto(f"{URL}/families")
        pg.fill('[data-testid="signin-email-input"]', "owner@vvinterio.test")
        pg.fill('[data-testid="signin-password-input"]', PW)
        pg.press('[data-testid="signin-password-input"]', "Enter")
        pg.wait_for_selector('[data-testid="signin-form"]', state="detached", timeout=30000)
        for w in (1280, 390):
            pg.set_viewport_size({"width": w, "height": 900})
            chapter(pg, "customise")
            pg.wait_for_selector('[data-testid="hub-confirm"]', timeout=30000)
            print(w, "heart: confirm visible", pg.is_visible('[data-testid="hub-confirm"]'), "| versions/download shown (PDF switch OFF):",
                  pg.locator('[data-testid="hub-versions-btn"], [data-testid="hub-download"]').count())
            shot(pg, f"heart_confirm_{w}")
            chapter(pg, "review")
            pg.wait_for_selector('[data-testid="book2-choices"]', timeout=30000)
            vibe = pg.locator('[data-testid^="summary-vibe-"][data-testid$="0"], [data-testid^="summary-vibe-item-"]')
            print(w, "summary: vibe items", pg.locator('[data-testid^="summary-vibe-item-"]').count(), "| 'From your vibe' captions:",
                  pg.locator('text=From your vibe').count(), "| draft PDF btn:", pg.locator('[data-testid="book2-draft-pdf-btn"]').count(),
                  "| preview/options/book reader:", pg.locator('[data-testid="book2-preview-btn"], [data-testid="book2-options-btn"], [data-testid="book-reader"], [data-testid="book1-chapter"]').count(),
                  "| 'Your beautiful home as imagined':", pg.locator("text=Your beautiful home as imagined").count())
            shot(pg, f"summary_vibe_{w}", '[data-testid^="summary-vibe-item-"]' if vibe.count() else '[data-testid="book2-choices"]')
            shot(pg, f"summary_final_{w}", '[data-testid="summary-final-confirm"]')
            for fid, tag in ((OLD_FID, "older"), (VV_FID, "vv")):
                pg.goto(f"{URL}/families/{fid}")
                pg.wait_for_selector('[data-testid="confirmed-selections"] li', timeout=30000)
                shot(pg, f"profile_card_{tag}_{w}", '[data-testid="confirmed-selections"]')
                if tag == "vv":
                    pg.locator('[data-testid^="confirmed-book-options-"]').first.click()
                    pg.wait_for_selector('[data-testid="book2-options-save"]', timeout=30000)
                    shot(pg, f"profile_book_options_{w}")
        pg.set_viewport_size({"width": 1280, "height": 900})
        pg.goto(f"{URL}/families")
        pg.wait_for_selector('[data-testid^="family-row-"]', timeout=30000)
        print("families list: 'PDF to make' chips", pg.locator('[data-testid^="family-pdf-to-make-"]').count())
        b.close()


if __name__ == "__main__":
    main()
