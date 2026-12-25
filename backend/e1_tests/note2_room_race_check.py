"""NOTE2 race check (browser): on Home Jewels pick a room and tap Notes at once — the panel opens on THAT room. Run: python e1_tests/note2_room_race_check.py"""
import os
import sys

from playwright.sync_api import sync_playwright

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import PW  # noqa: E402
from vb2_shots import SHELL, URL  # noqa: E402

SID = os.environ.get("NOTE2_SID", "5de46e07c8b8")  # tscheck Meas Family (VV with model, 2 rooms)


def main():
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=SHELL)
        pg = b.new_page(viewport={"width": 1280, "height": 860})
        pg.goto(f"{URL}/families")
        pg.fill('[data-testid="signin-email-input"]', "owner@vvinterio.test")
        pg.fill('[data-testid="signin-password-input"]', PW)
        pg.press('[data-testid="signin-password-input"]', "Enter")
        pg.wait_for_selector('[data-testid="signin-form"]', state="detached", timeout=30000)
        pg.goto(f"{URL}/present/{SID}")
        pg.locator('[data-testid="present-chapters"]').get_by_text("Home Jewels", exact=True).click()
        pg.wait_for_selector('[data-testid="jewels-rooms"] button', timeout=30000)
        rooms = pg.locator('[data-testid="jewels-rooms"] button')
        bad = []
        for i in list(range(rooms.count())) + [0]:
            name = rooms.nth(i).inner_text().strip()
            rooms.nth(i).click()
            pg.click('[data-testid="note2-step-btn"]')  # no wait: the race
            pg.wait_for_selector('[data-testid="note2-rooms"]', timeout=15000)
            got = pg.locator('[data-testid^="note2-room-"][aria-pressed="true"]').inner_text().split(" · ")[0].strip()
            print(f"picked {name!r} → panel {got!r}")
            if got != name:
                bad.append((name, got))
            pg.keyboard.press("Escape")
            pg.wait_for_selector('[data-testid="note2-panel"]', state="detached", timeout=10000)
        b.close()
    assert not bad, bad
    print("PASS")


if __name__ == "__main__":
    main()
