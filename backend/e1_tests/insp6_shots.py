"""INSP6 browser evidence → /app/memory/product/insp6/shots/ + results.json (read only on the SEL1 meeting; Summary/Heart on a borrowed flat, dropped after):
Summary + Heart fit at 390/1024/1280 (0 sideways overflow, friendly labels); Specific uses the WoA chip bar (chip → its row); False ceiling in both
sections (swap ON); WoA category search — 10 queries timed keystroke → filtered, synonyms, "No category matches" + Clear; the staff WoA page."""
import json
import os
import sys

from playwright.sync_api import sync_playwright

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import PW, client_for  # noqa: E402
import uitest_vb1_fixture as fxm  # noqa: E402
from uitest_card1_fixture import db  # noqa: E402
from vb2_shots import SHELL, URL  # noqa: E402

OUT = "/app/memory/product/insp6/shots"
SID = json.load(open("/app/memory/product/sel1/fixture.json"))["vv"]["session"]
res = json.load(open(f"{OUT}/results.json")) if os.path.exists(f"{OUT}/results.json") else {}
OVER = "() => Math.max(document.documentElement.scrollWidth - document.documentElement.clientWidth, document.body.scrollWidth - document.body.clientWidth)"
ROWS_OVER = """(sel) => [...document.querySelectorAll(sel)].map((e) => { const r = e.getBoundingClientRect(); return Math.max(0, Math.round(r.right - document.documentElement.clientWidth)); }).reduce((a, b) => Math.max(a, b), 0)"""
TYPE = """([sel, text]) => new Promise((res) => { const el = document.querySelector(sel); const set = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set;
  const t = performance.now(); set.call(el, text); el.dispatchEvent(new Event('input', { bubbles: true }));
  requestAnimationFrame(() => requestAnimationFrame(() => res(Math.round(performance.now() - t)))); })"""


def shot(pg, name, sel=None):
    if sel:
        pg.locator(sel).first.scroll_into_view_if_needed()
    pg.wait_for_timeout(700)
    pg.screenshot(path=f"{OUT}/{name}.jpeg", type="jpeg", quality=55)


def chapter(pg, sid, c):
    pg.goto(f"{URL}/present/{sid}")
    pg.wait_for_selector('[data-testid="present-chapters"]', timeout=30000)
    pg.click(f'[data-testid="present-chapters-{c}"]')


def main():
    os.makedirs(OUT, exist_ok=True)
    o = client_for("owner@vvinterio.test")
    assert o.get("/insp6/settings").json()["fc_swap"] is True
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=SHELL)
        pg = b.new_context(viewport={"width": 1280, "height": 900}).new_page()
        pg.goto(f"{URL}/families")
        pg.fill('[data-testid="signin-email-input"]', "owner@vvinterio.test")
        pg.fill('[data-testid="signin-password-input"]', PW)
        pg.press('[data-testid="signin-password-input"]', "Enter")
        pg.wait_for_selector('[data-testid="signin-form"]', state="detached", timeout=30000)

        f = fxm.flat(o, "INSP6 shots") if "--skip-summary" not in sys.argv else None
        try:
            every = {v["code"]: v for v in o.get("/vb1/boards").json()["every"]} if f else {}
            hv, ds = every.get("VB-MB-001"), every.get("LUX-22")
            f and o.post(f"/card1/{f['session']}/heart", json={"key": "board:VB-MB-001", "kind": "board", "title": hv["title"], "asset_id": hv["asset_id"], "whole": True, "look": True, "source": "Vibe Board", "planner": "vb1", "rooms": []})
            f and o.post(f"/card1/{f['session']}/heart", json={"key": "board:LUX-22", "kind": "board", "title": ds["title"], "asset_id": ds["asset_id"], "rooms": [f["rooms"]["Living room"]], "look": True, "source": "Vibe Board", "planner": "vb1"})
            for w in ((390, 1024, 1280) if f else ()):
                pg.set_viewport_size({"width": w, "height": 900})
                chapter(pg, f["session"], "review")
                pg.wait_for_selector('[data-testid^="summary-vibe-item-"]', timeout=30000)
                over = pg.evaluate(OVER)
                rows = pg.evaluate(ROWS_OVER, '[data-testid^="summary-vibe-item-"], [data-testid="summary-vibe-keep"]')
                labels = pg.eval_on_selector_all('[data-testid="summary-vibe-cat"], [data-testid="book2-plan-cat"]', "(els) => els.map((e) => e.innerText)")
                raw = [x for x in labels if x.isupper() and len(x) > 3 or "mahogany" in x.lower()]
                res[f"summary_{w}"] = {"page_overflow_px": over, "rows_past_edge_px": rows, "labels": sorted(set(labels))[:14], "raw_labels": raw}
                print("summary", w, res[f"summary_{w}"])
                shot(pg, f"summary_fit_{w}", '[data-testid^="summary-vibe-"]')
                chapter(pg, f["session"], "customise")
                pg.wait_for_selector('[data-testid="hub-confirm"]', timeout=30000)
                res[f"heart_{w}"] = {"page_overflow_px": pg.evaluate(OVER), "raw_labels": [x for x in pg.eval_on_selector_all('[data-testid^="plan-"] li span span', "(els) => els.map((e) => e.innerText)") if x.isupper() and len(x) > 3]}
                print("heart", w, res[f"heart_{w}"])
                if w == 390:
                    shot(pg, "heart_fit_390", '[data-testid^="plan-vibe-"]')
        finally:
            if f:
                from gal2_borrow import give_back
                for col in ("card1_selections", "card1_vibe_skips", "card1_undo", "card1_audit", "roomplan_edits"):
                    db[col].delete_many({"family_id": f["family"]})
                give_back(f["borrow"])

        import uitest_pre3_fixture as p3fx
        p3fx.drop("uitest INSP6")
        spec = p3fx.make("uitest INSP6")["A"]["session"]  # a VV flat whose Living room has Specific categories (Tiles, Sofa, Cushions)
        for w in (1280, 390):
            pg.set_viewport_size({"width": w, "height": 900})
            chapter(pg, spec, "inspiration")
            pg.click('[data-testid="p3-tab-specific"]')
            pg.wait_for_selector('[data-testid="p3-cats"]', timeout=30000)
            chips = pg.locator('[data-testid^="p3-cat-"]')
            last = chips.nth(chips.count() - 1)
            rid = last.get_attribute("data-testid").removeprefix("p3-cat-")
            last.click()
            pg.wait_for_timeout(1400)
            top = pg.evaluate(f"() => document.querySelector('[data-testid=\"p3-row-{rid}\"]').getBoundingClientRect().top")
            res[f"specific_{w}"] = {"chips": chips.count(), "sticky": pg.evaluate("() => getComputedStyle(document.querySelector('[data-testid=p3-cats]')).position"),
                                    "chip_scrolled_row_top_px": round(top), "page_overflow_px": pg.evaluate(OVER)}
            print("specific", w, res[f"specific_{w}"])
            shot(pg, f"specific_{w}")
            chapter(pg, SID, "inspiration")
            for tab in ("inspirational", "woa"):
                pg.click(f'[data-testid="p3-tab-{tab}"]')
                pg.wait_for_selector('[data-testid="p4-cats"] button', timeout=60000)
                pg.click('[data-testid="p4-cat-c:false ceiling"]')
                pg.wait_for_selector('[data-testid="p4-row-c:false ceiling"] img', timeout=30000)
                pg.wait_for_timeout(1300)
                first = pg.locator('[data-testid="p4-row-grid-c:false ceiling"] > *').first.inner_text()[:60].replace("\n", " ")
                res[f"fc_{tab}_{w}"] = first
                shot(pg, f"fc_{tab}_{w}")
            if w == 1280:
                pg.evaluate("() => window.scrollTo(0, 0)")
                order = pg.eval_on_selector_all('[data-testid="p4-cats"] button', "(els) => els.slice(0, 14).map((e) => e.innerText.replace(/\\d+$/, '').trim())")
                times, found = [], {}
                for q in ("tv cabinet", "beds", "ceiling", "almirah", "sofa", "couch", "mandir", "desk", "shoe rack", "xyzq"):
                    times.append(pg.evaluate(TYPE, ['[data-testid="p4-cat-search"]', q]))
                    found[q] = pg.eval_on_selector_all('[data-testid="p4-cats"] button', "(els) => els.map((e) => e.innerText.replace(/\\d+$/, '').trim())")[:5]
                    if q == "almirah":
                        shot(pg, "woa_search_almirah_1280")
                nomatch = pg.locator('[data-testid="p4-cat-nomatch"]').inner_text()
                shot(pg, "woa_search_nomatch_1280")
                pg.click('[data-testid="p4-cat-nomatch-clear"]')
                pg.wait_for_selector('[data-testid^="p4-cat-c:"]', timeout=10000)
                res["woa_search"] = {"order_no_search": order, "ms": times, "max_ms": max(times), "found": found, "nomatch": nomatch, "after_clear_chips": pg.locator('[data-testid="p4-cats"] button').count(), "rows_shown_first": pg.eval_on_selector_all('[data-testid^="p4-row-toggle-"]', "(els) => els.slice(0, 4).map((e) => e.innerText.replace(/\\s*\\d+$/, ''))")}
                print("woa search", res["woa_search"])
        p3fx.drop("uitest INSP6")
        pg.set_viewport_size({"width": 1280, "height": 900})
        pg.goto(f"{URL}/woa/categories")
        pg.wait_for_selector('[data-testid="woa-cat-search"]', timeout=30000)
        pg.wait_for_selector('[data-testid^="woa-categories-"] >> nth=1', timeout=30000)
        staff_order = pg.eval_on_selector_all('[data-testid="woa-categories-list"] a', "(els) => els.slice(0, 14).map((e) => e.innerText.replace(/\\d+$/, '').trim())")
        pg.fill('[data-testid="woa-cat-search"]', "almirah")
        pg.wait_for_timeout(300)
        res["staff_woa"] = {"order": staff_order, "almirah": pg.eval_on_selector_all('[data-testid="woa-categories-list"] a', "(els) => els.map((e) => e.innerText)")}
        shot(pg, "staff_woa_search_1280")
        print("staff", res["staff_woa"])
        b.close()
    json.dump(res, open(f"{OUT}/results.json", "w"), indent=1)


if __name__ == "__main__":
    main()
