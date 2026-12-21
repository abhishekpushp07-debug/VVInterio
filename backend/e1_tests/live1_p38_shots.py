"""LIVE1 phase 38 browser evidence → /app/memory/product/live1/shots/ + results.json: Studio home banner, Missing pictures page with the staff
"Picture missing · Re-upload" tile (exact-ID fixture asset), the same asset in a customer surface stays calm, Live setup at 1280/390 (Owner) and
blocked for a Designer, the import cards' state line. 0 overflow checks. Read only except the exact-ID LIVE1 fixture."""
import json
import os
import sys

from playwright.sync_api import sync_playwright

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import PW, client_for  # noqa: E402
import uitest_live1_fixture as lfx  # noqa: E402
from vb2_shots import SHELL, URL  # noqa: E402

OUT = "/app/memory/product/live1/shots"
OVER = "() => Math.max(document.documentElement.scrollWidth - document.documentElement.clientWidth, document.body.scrollWidth - document.body.clientWidth)"
res = {}


def login(p, email):
    br = p.chromium.launch(executable_path=SHELL)
    pg = br.new_context(viewport={"width": 1280, "height": 900}).new_page()
    pg.goto(f"{URL}/families")
    pg.fill('[data-testid="signin-email-input"]', email)
    pg.fill('[data-testid="signin-password-input"]', PW)
    pg.press('[data-testid="signin-password-input"]', "Enter")
    pg.wait_for_selector('[data-testid="signin-form"]', state="detached", timeout=30000)
    return br, pg


def shot(pg, name):
    pg.wait_for_timeout(800)
    pg.screenshot(path=f"{OUT}/{name}.jpeg", type="jpeg", quality=55)


def main():
    os.makedirs(OUT, exist_ok=True)
    fx = lfx.standing()
    o = client_for("owner@vvinterio.test")
    fx["missing"] = fx["missing"][0]
    print("report", o.post("/live1/missing", json={"asset_id": fx["missing"], "surface": "/studio"}).json())
    with sync_playwright() as p:
        br, pg = login(p, "owner@vvinterio.test")
        for w in (1280, 390):
            pg.set_viewport_size({"width": w, "height": 900})
            pg.goto(f"{URL}/studio/live-setup")
            pg.wait_for_selector('[data-testid="live-setup"]', timeout=30000)
            steps = pg.eval_on_selector_all('[data-testid^="live-step-"][data-testid$="-done"], [data-testid^="live-step-"][data-testid$="-todo"]', "(els) => els.map((e) => e.getAttribute('data-testid'))")
            res[f"live_setup_{w}"] = {"steps": steps, "state": pg.inner_text('[data-testid="live-setup-state"]'), "overflow": pg.evaluate(OVER)}
            print("live setup", w, res[f"live_setup_{w}"])
            shot(pg, f"live_setup_{w}")
            pg.goto(f"{URL}/studio/missing-pictures")
            pg.wait_for_selector(f'[data-testid="missing-row-{fx["missing"]}"] [data-testid="img-missing"]', timeout=30000)
            res[f"missing_{w}"] = {"rows": pg.locator('[data-testid^="missing-row-"]').count(), "tile_reupload": pg.locator(f'[data-testid="missing-row-{fx["missing"]}"] [data-testid="img-missing-reupload"]').count(),
                                   "overflow": pg.evaluate(OVER)}
            print("missing", w, res[f"missing_{w}"])
            shot(pg, f"missing_pictures_{w}")
        pg.set_viewport_size({"width": 1280, "height": 900})
        pg.goto(f"{URL}/studio/home")
        pg.wait_for_selector('[data-testid="home-missing-banner"]', timeout=30000)
        res["banner"] = pg.inner_text('[data-testid="home-missing-banner"]')
        shot(pg, "home_banner_1280")
        pg.goto(f"{URL}/studio/library-import")
        pg.wait_for_selector('[data-testid="vibe-import"]', timeout=60000)
        pg.click('[data-testid="vibe-import-dry"]')
        pg.wait_for_selector('[data-testid="vibe-import-state"]', timeout=5000)
        res["vibe_state_while"] = pg.inner_text('[data-testid="vibe-import-state"]')
        pg.wait_for_selector('[data-testid="vibe-import-dry-result"]', timeout=120000)
        res["vibe_state_after"] = pg.locator('[data-testid="vibe-import-state"]').count()
        print("cards", res["banner"], res["vibe_state_while"], res["vibe_state_after"])
        shot(pg, "import_cards_1280")
        br.close()
        br, pg = login(p, "designer@vvinterio.test")
        pg.goto(f"{URL}/studio/live-setup")
        pg.wait_for_timeout(3000)
        res["designer_live_setup"] = {"page": pg.locator('[data-testid="live-step-owner-done"], [data-testid="live-step-owner-todo"]').count(), "text": pg.inner_text("main")[:120] if pg.locator("main").count() else ""}
        pg.goto(f"{URL}/studio/home")
        pg.wait_for_timeout(2500)
        res["designer_banner"] = pg.locator('[data-testid="home-missing-banner"]').count()
        print("designer", res["designer_live_setup"], res["designer_banner"])
        br.close()
    json.dump(res, open(f"{OUT}/results.json", "w"), indent=1)


if __name__ == "__main__":
    main()
