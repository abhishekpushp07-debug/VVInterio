"""VBL1 browser evidence → /app/memory/product/vbl1/shots/: header total, Show All lists every look (no filter + Burgundy) with every page turn timed at 1280
and 390, 0 cards without a loaded picture, no duplicates; the Vibe boards import card (preview dry run, read only); Heart + Summary on a borrowed
flat with a Home Vibe look (Whole home) and LUX-22 (Living room), dropped after. 0 paid calls."""
import json
import os
import sys

from playwright.sync_api import sync_playwright

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import PW, client_for  # noqa: E402
import uitest_vb1_fixture as fxm  # noqa: E402
from uitest_card1_fixture import db  # noqa: E402
from vb2_shots import SHELL, URL  # noqa: E402

OUT = "/app/memory/product/vbl1/shots"
SID = json.load(open("/app/memory/product/sel1/fixture.json"))["vv"]["session"]
CARDS = "[...document.querySelectorAll('[data-testid=vb-showall-grid] [data-testid^=vb-showall-card-]')].filter((c) => !c.getAttribute('data-testid').match(/-(open|looks)$/))"
TURN = """() => new Promise((r) => { const el = document.querySelector('[data-testid="vb-showall-page"]'); const before = el.textContent; const t = performance.now();
  document.querySelector('[data-testid="vb-showall-next"]').click();
  const tick = () => { if (el.textContent !== before) requestAnimationFrame(() => r(performance.now() - t)); else requestAnimationFrame(tick); }; tick(); })"""
res = json.load(open(f"{OUT}/results.json")) if os.path.exists(f"{OUT}/results.json") else {}


def shot(pg, name, sel=None):
    if sel:
        pg.locator(sel).first.scroll_into_view_if_needed()
    pg.wait_for_timeout(700)
    pg.screenshot(path=f"{OUT}/{name}.jpeg", type="jpeg", quality=55)


def board(pg, sid, w):
    pg.set_viewport_size({"width": w, "height": 900})
    pg.goto(f"{URL}/present/{sid}")
    pg.wait_for_selector('[data-testid="present-chapters"]', timeout=30000)
    pg.click('[data-testid="present-chapters-indesign"]')
    pg.wait_for_selector('[data-testid="vb-board"]', timeout=30000)
    pg.wait_for_selector('[data-testid^="vb-card-"] img', timeout=30000)


def scan(pg, tag):
    pg.wait_for_selector('[data-testid="vb-showall-grid"]')
    pages = int(pg.inner_text('[data-testid="vb-showall-page"]').split("/")[-1].strip())
    times, bad, codes = [], [], []
    for p in range(pages):
        try:
            pg.wait_for_function(f"() => {CARDS}.length && {CARDS}.every((c) => {{ const i = c.querySelector('img'); return !i || (i.complete && i.naturalWidth > 0); }})", timeout=15000)
        except Exception:  # noqa: BLE001 — counted below
            pass
        top = pg.evaluate(f"() => {CARDS}.map((c) => {{ const i = c.querySelector('img'); return [c.getAttribute('data-testid'), i ? i.naturalWidth : -1, !!c.querySelector('span[style]')]; }})")
        codes += [t[0] for t in top]
        bad += [(p + 1, t[0]) for t in top if t[1] == 0 or (t[1] == -1 and not t[2])]
        if p < pages - 1:
            times.append(pg.evaluate(TURN))
    res[tag] = {"pages": pages, "cards": len(codes), "unique": len(set(codes)), "no_picture": len(bad), "bad": bad[:6], "turn_ms_max": round(max(times or [0])),
                "turn_ms_median": round(sorted(times)[len(times) // 2]) if times else 0, "turns": len(times), "all": [round(x) for x in times]}
    print(tag, res[tag])


def main():
    os.makedirs(OUT, exist_ok=True)
    o = client_for("owner@vvinterio.test")
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=SHELL)
        pg = b.new_context(viewport={"width": 1280, "height": 900}).new_page()
        pg.goto(f"{URL}/families")
        pg.fill('[data-testid="signin-email-input"]', "owner@vvinterio.test")
        pg.fill('[data-testid="signin-password-input"]', PW)
        pg.press('[data-testid="signin-password-input"]', "Enter")
        pg.wait_for_selector('[data-testid="signin-form"]', state="detached", timeout=30000)
        for w in ((1280, 390) if "--skip" not in sys.argv else ()) if "--w1280" not in sys.argv else (1280,):
            board(pg, SID, w)
            res[f"header_{w}"] = pg.inner_text('[data-testid="vb-count"]')
            print(w, "header:", res[f"header_{w}"], "| button:", pg.inner_text('[data-testid="vb-show-all-everything"]'))
            pg.click('[data-testid="vb-show-all-everything"]')
            pg.wait_for_selector('[data-testid="vb-showall-grid"] img', timeout=30000)
            shot(pg, f"show_all_{w}")
            scan(pg, f"show_all_{w}")
            pg.click('[data-testid="vb-showall-back"]')
            pg.locator('[data-testid="vb-filters"]').scroll_into_view_if_needed()
            pg.click('[data-testid="vb-chip-colour-burgundy"]')
            pg.click('[data-testid="vb-show-all-everything"]')
            scan(pg, f"show_all_burgundy_{w}")
            if w == 1280:
                shot(pg, "show_all_burgundy_1280")
            pg.keyboard.press("Escape")
        if "--board" in sys.argv:
            json.dump(res, open(f"{OUT}/results.json", "w"), indent=1)
            return
        pg.set_viewport_size({"width": 1280, "height": 900})
        pg.goto(f"{URL}/studio/library-import")
        try:
            pg.wait_for_selector('[data-testid="vibe-import"]', timeout=30000)
        except Exception:
            print("IMPORT PAGE:", pg.url, pg.inner_text("body")[:300].replace("\n", " | "))
            pg.screenshot(path=f"{OUT}/debug.jpeg", type="jpeg", quality=40)
            raise
        pg.click('[data-testid="vibe-import-dry"]')
        pg.wait_for_selector('[data-testid="vibe-import-dry-result"]', timeout=120000)
        shot(pg, "vibe_import_card_1280", '[data-testid="vibe-import"]')
        res["dry_preview"] = pg.inner_text('[data-testid="vibe-import-dry-result"]').replace("\n", " ")[:300]

        f = fxm.flat(o, "VBL1 shots")
        try:
            every = {v["code"]: v for v in o.get("/vb1/boards").json()["every"]}
            hv, ds = every["VB-MB-001"], every["LUX-22"]
            o.post(f"/card1/{f['session']}/heart", json={"key": "board:VB-MB-001", "kind": "board", "title": hv["title"], "asset_id": hv["asset_id"], "whole": True, "look": True,
                                                         "source": "Vibe Board", "planner": "vb1", "rooms": []})
            o.post(f"/card1/{f['session']}/heart", json={"key": "board:LUX-22", "kind": "board", "title": ds["title"], "asset_id": ds["asset_id"], "rooms": [f["rooms"]["Living room"]],
                                                         "look": True, "source": "Vibe Board", "planner": "vb1"})
            for w in (1280, 390):
                pg.set_viewport_size({"width": w, "height": 900})
                pg.goto(f"{URL}/present/{f['session']}")
                pg.wait_for_selector('[data-testid="present-chapters"]', timeout=30000)
                pg.click('[data-testid="present-chapters-customise"]')
                pg.wait_for_selector('[data-testid^="plan-vibe-"], [data-testid^="book2-vibe-"], [data-testid="hub-confirm"]', timeout=30000)
                shot(pg, f"heart_homevibe_design_{w}", '[data-testid^="plan-vibe-"]')
                pg.click('[data-testid="present-chapters-review"]')
                pg.wait_for_selector('[data-testid="book2-choices"]', timeout=30000)
                shot(pg, f"summary_homevibe_design_{w}", '[data-testid^="book2-vibe-"]')
                print(w, "summary vibe heads:", pg.locator('[data-testid^="book2-vibe-"]').count())
        finally:
            from gal2_borrow import give_back
            for c in ("card1_selections", "card1_vibe_skips", "card1_undo", "card1_audit", "roomplan_edits"):
                db[c].delete_many({"family_id": f["family"]})
            give_back(f["borrow"])
        b.close()
    json.dump(res, open(f"{OUT}/results.json", "w"), indent=1)


if __name__ == "__main__":
    main()
