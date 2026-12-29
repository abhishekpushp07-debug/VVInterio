"""HOME H3 browser check (TEST-ONLY fixture uitest HOME1, family A). Exits 1 on any failure.
Summary shows Home design tiles with colour chips (no prices) at 1280 and 390; Profile → Confirmed selections lists the version's Home designs
and its changes; Create PDF / Make again on the latest version finishes and downloads a PDF.
Run: python e1_tests/home3_browser_check.py"""
import glob
import json
import sys

from playwright.sync_api import sync_playwright

sys.path.insert(1, "/app/backend/e1_tests")
from uitest_live1_fixture import db  # noqa: E402

FX = json.load(open("/app/memory/product/home1/fixture.json"))
BASE = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0]
SHELL = sorted(glob.glob("/pw-browsers/chromium_headless_shell-*/chrome-headless-shell-linux-*/chrome-headless-shell"))[-1]
A = FX["a"]
out = []


def ctx_for(p, w, h):
    b = p.chromium.launch(executable_path=SHELL)
    c = b.new_context(viewport={"width": w, "height": h}, has_touch=w < 500, accept_downloads=True)
    c.request.post(f"{BASE}/api/auth/login", data={"email": "owner@vvinterio.test", "password": "VVstudio#2026"})
    pg = c.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    return b, c, pg, errs


def summary(p):
    for w, h in ((1280, 900), (390, 844)):
        b, c, pg, errs = ctx_for(p, w, h)
        pg.goto(f"{BASE}/vv/meet/{A['session']}?chapter=review")
        pg.locator('[data-testid^="book2-choices-home-"]').first.wait_for(timeout=30000)
        n = pg.locator('[data-testid^="book2-choices-home-"]').count()
        chips = pg.locator('[data-testid^="book2-choices-home-"] span[style]').count()
        assert chips >= n
        body = pg.inner_text("main")
        assert n >= 1 and "₹" not in body, (n, body[:200])
        out.append({f"summary {w}": f"{n} Home design tiles with chips", "errors": errs})
        assert not errs, errs
        b.close()


def profile_and_pdf(p):
    b, c, pg, errs = ctx_for(p, 1280, 900)
    v = db.pre5_versions.find_one({"family_id": A["family"], "home.0": {"$exists": True}}, {"_id": 0, "id": 1, "n": 1}, sort=[("n", -1)])
    pg.goto(f"{BASE}/vv/customers/{A['family']}")
    box = pg.locator(f'[data-testid="confirmed-home-{v["id"]}"]')
    box.wait_for(timeout=30000)
    box.scroll_into_view_if_needed()
    box.locator("summary").click()
    items = box.locator('[data-testid^="confirmed-home-item-"]').count()
    assert items >= 1
    ch = pg.locator(f'[data-testid="confirmed-home-changes-{v["id"]}"]')
    changes = ch.inner_text() if ch.count() else "(no changes vs the version before)"
    mk = pg.locator(f'[data-testid="confirmed-make-{v["id"]}"]')
    mk.scroll_into_view_if_needed()
    mk.click()
    dl = pg.locator(f'[data-testid="confirmed-download-{v["id"]}"]')
    dl.wait_for(timeout=120000)
    with pg.expect_download(timeout=60000) as d:
        dl.click()
    path = d.value.path()
    head = open(path, "rb").read(4)
    assert head == b"%PDF", head
    out.append({"profile": f"Version {v['n']}: {items} Home designs", "changes": changes, "pdf": "made + downloaded", "errors": errs})
    assert not errs, errs
    b.close()


if __name__ == "__main__":
    try:
        with sync_playwright() as p:
            summary(p)
            profile_and_pdf(p)
        print(json.dumps(out, indent=1))
        print("PASS")
    except Exception as e:  # noqa: BLE001
        import traceback
        print(json.dumps(out, indent=1))
        print("FAIL", type(e).__name__, str(e)[:500], traceback.format_exc()[-500:])
        sys.exit(1)
