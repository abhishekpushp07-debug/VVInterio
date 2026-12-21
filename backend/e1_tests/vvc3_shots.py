"""VVC3 browser evidence → /app/memory/product/vvc3/shots/ + results.json, on a borrowed VV family with a uitest deal + payment (dropped after):
the VV list renamed (no visible "Customer"), the VV profile's section order, 0 sideways overflow at 390/1024/1280, long sections folded on the
phone, the payment on the VV profile and the same family's payment line on the Families list."""
import json
import os
import sys

from playwright.sync_api import sync_playwright

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import PW, client_for  # noqa: E402
from uitest_card1_fixture import db  # noqa: E402
from vb2_shots import SHELL, URL  # noqa: E402

OUT = "/app/memory/product/vvc3/shots"
OVER = "() => Math.max(document.documentElement.scrollWidth - document.documentElement.clientWidth, document.body.scrollWidth - document.body.clientWidth)"
WORD = "() => (document.querySelector('main') || document.body).innerText.split('\\n').filter((l) => /customer/i.test(l)).slice(0, 8)"
res = {}


def shot(pg, name, sel=None):
    if sel:
        pg.locator(sel).first.scroll_into_view_if_needed()
    pg.wait_for_timeout(700)
    pg.screenshot(path=f"{OUT}/{name}.jpeg", type="jpeg", quality=55)


def main():
    os.makedirs(OUT, exist_ok=True)
    o = client_for("owner@vvinterio.test")
    sys.path.insert(0, "/app/backend")
    import gal2_borrow
    b = gal2_borrow.borrow(o, "VVC3 shots", model=True)
    cid = b["Olive"]["customer"]
    try:
        o.put(f"/cus2/families/{cid}/deal", json={"value": 873421, "scope": "uitest VVC3 scope"})
        o.post(f"/cus2/families/{cid}/payments", json={"date": "2026-12-21", "amount": 123457, "mode": "UPI", "reference": "uitest-vvc3", "received_by": "uitest"})
        vv = o.get(f"/vv/customers/{cid}").json()
        pid, name = vv["project"]["id"], vv["family_name"]
        with sync_playwright() as p:
            br = p.chromium.launch(executable_path=SHELL)
            pg = br.new_context(viewport={"width": 1280, "height": 900}).new_page()
            pg.goto(f"{URL}/families")
            pg.fill('[data-testid="signin-email-input"]', "owner@vvinterio.test")
            pg.fill('[data-testid="signin-password-input"]', PW)
            pg.press('[data-testid="signin-password-input"]', "Enter")
            pg.wait_for_selector('[data-testid="signin-form"]', state="detached", timeout=30000)
            pg.goto(f"{URL}/vv/customers?project={pid}")
            pg.wait_for_selector('[data-testid="vv-customers-list"] a', timeout=30000)
            res["list"] = {"title": pg.locator("h1").first.inner_text(), "tab": pg.inner_text('[data-testid="vv-tab-customers"]'), "customer_lines": pg.evaluate(WORD),
                           "search_label": pg.get_attribute('[data-testid="vv-customers-search"]', "aria-label"), "overflow": pg.evaluate(OVER)}
            print("list", res["list"])
            shot(pg, "vv_list_renamed_1280")
            for w in (1280, 1024, 390):
                pg.set_viewport_size({"width": w, "height": 900})
                pg.goto(f"{URL}/vv/customers/{cid}?project={pid}")
                pg.wait_for_selector('[data-testid="vv-sec-timeline"]', timeout=30000)
                pg.wait_for_timeout(1500)
                order = pg.eval_on_selector_all('[data-testid^="vv-sec-"]:not([data-testid$="-toggle"])', "(els) => els.map((e) => e.querySelector('h2')?.innerText)")
                folded = pg.eval_on_selector_all('[data-testid$="-toggle"]', "(els) => els.filter((e) => e.getAttribute('aria-expanded') === 'false').map((e) => e.innerText.replace(/^\\d+\\s*/, ''))")
                if w == 390:
                    pg.click('[data-testid="vv-sec-payments-toggle"]')
                pg.wait_for_selector('[data-testid="vv-sec-payments"] >> text=VV-R-', timeout=30000)
                pay = pg.locator('[data-testid="vv-sec-payments"]').inner_text()
                res[f"profile_{w}"] = {"order": order, "folded_on_open": folded, "overflow": pg.evaluate(OVER), "payment_shown": "1,23,457" in pay, "customer_lines": pg.evaluate(WORD)}
                print("profile", w, res[f"profile_{w}"])
                shot(pg, f"vv_profile_top_{w}")
                shot(pg, f"vv_profile_payment_{w}", '[data-testid="vv-sec-payments"]')
            pg.set_viewport_size({"width": 1280, "height": 900})
            pg.goto(f"{URL}/families?q={name}")
            pg.wait_for_timeout(2500)
            line = pg.locator('[data-testid^="family-paid-"]').all_inner_texts()
            res["families_list_paid"] = line[:3]
            print("families list paid", line[:3])
            shot(pg, "families_list_payment_1280")
            br.close()
    finally:
        pays = db.payments.distinct("id", {"family_id": cid})
        for c in ("deals", "payments", "agreements", "family_docs"):
            db[c].delete_many({"family_id": cid})
        db.store_files.delete_many({"ref_id": {"$in": pays}})
        gal2_borrow.give_back(b)
    json.dump(res, open(f"{OUT}/results.json", "w"), indent=1)


if __name__ == "__main__":
    main()
