"""HOME H2 browser check (TEST-ONLY fixture uitest HOME1). Exits 1 on any failure.
T-site hearts at 1280 / 1024 / 390 (filled "Saved for", double tap = one, ♥ never over the site), Remove + Undo, "Which space is this for?",
no reply (6 s) / slow / bad / 9 MB picture, the server-fail switch (Ref + Retry), the OLIVE screenshot fallback (+ HEIC refused) at 1280 / 1024 / 390,
Heart page viewer + Finishes + Open in Home, and the share link. Run: python e1_tests/home2_browser_check.py"""
import glob
import io
import json
import sys
import time

from PIL import Image
from playwright.sync_api import sync_playwright

FX = json.load(open("/app/memory/product/home1/fixture.json"))
BASE = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0]
SHELL = sorted(glob.glob("/pw-browsers/chromium_headless_shell-*/chrome-headless-shell-linux-*/chrome-headless-shell"))[-1]
A, B = FX["a"], FX["b"]
TS = FX["tsite"].split("#")[0]
out = []


def ctx_for(p, w, h):
    b = p.chromium.launch(executable_path=SHELL)
    c = b.new_context(viewport={"width": w, "height": h}, has_touch=w < 500)
    c.request.post(f"{BASE}/api/auth/login", data={"email": "owner@vvinterio.test", "password": "VVstudio#2026"})
    pg = c.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
    return b, c, pg, errs


def n_designs(c):
    return len(c.request.get(f"{BASE}/api/home2/{A['session']}/designs").json()["designs"])


def clear_overlap(pg, label):
    r = pg.evaluate("""() => { const h = document.querySelector('[data-testid=home-heart]').getBoundingClientRect(); const f = document.querySelector('[data-testid=home-frame]').getBoundingClientRect();
      return {h: [h.left, h.top, h.right, h.bottom], f: [f.left, f.top, f.right, f.bottom]} }""")
    h, f = r["h"], r["f"]
    over = not (h[2] <= f[0] or h[0] >= f[2] or h[3] <= f[1] or h[1] >= f[3])
    out.append({f"{label} heart vs frame": r, "overlap": over})
    assert not over, (label, r)


def fresh(pg):  # a design this family hasn't hearted yet (re-runs leave hearts behind)
    fr = pg.frame_locator('[data-testid="home-frame"]')
    import random
    for _ in range(12):
        if pg.get_attribute('[data-testid="home-heart"]', "data-state") == "empty":
            return
        fr.locator(f'button[data-p="{random.randint(0, 3)}"]').click()
        fr.locator(f'button[data-c="{random.randint(0, 11)}"]').click()
        pg.wait_for_timeout(500)
    raise AssertionError("no un-hearted design found")


def open_home(pg, sid, connected=True):
    pg.goto(f"{BASE}/vv/meet/{sid}?chapter=home")
    if connected:
        pg.wait_for_function("document.querySelector('[data-testid=home-title]')?.textContent.startsWith('Home · ')", timeout=25000)
    else:
        pg.wait_for_selector('[data-testid="home-heart"]', timeout=25000)
    pg.wait_for_timeout(800)


def tsite_sizes(p):
    for w, h in ((1280, 800), (1024, 768), (390, 844)):
        b, c, pg, errs = ctx_for(p, w, h)
        open_home(pg, A["session"])
        fr = pg.frame_locator('[data-testid="home-frame"]')
        pg.click('[data-testid=\"home-room-master\"]')
        fr.locator(f'button[data-l="{2 + (w % 3)}"]').click()
        fr.locator(f'button[data-c="{w % 12}"]').click()
        pg.wait_for_timeout(500)
        fresh(pg)
        clear_overlap(pg, f"T-site {w}")
        n0 = n_designs(c)
        pg.locator('[data-testid="home-heart"]').dblclick()
        pg.wait_for_selector('[data-testid="home-heart"][data-state="filled"]', timeout=15000)
        assert "Saved for Master bedroom" in pg.get_attribute('[data-testid="home-heart"]', "aria-label")
        pg.wait_for_timeout(2500)
        assert n_designs(c) == n0 + 1, "double tap saved two"
        out.append({f"T-site {w}": "saved one, filled", "errors": errs})
        assert not errs, errs
        b.close()


def menu_remove_and_which_space(p):
    b, c, pg, errs = ctx_for(p, 1280, 800)
    open_home(pg, A["session"])
    fr = pg.frame_locator('[data-testid="home-frame"]')
    pg.click('[data-testid=\"home-room-kitchen\"]')
    fr.locator('button[data-l="4"]').click()
    pg.wait_for_timeout(500)
    fresh(pg)
    pg.locator('[data-testid="home-heart"]').click()
    pg.wait_for_selector('[data-testid="home-heart"][data-state="filled"]', timeout=15000)
    pg.click('[data-testid="home-heart"]')
    pg.wait_for_selector('[data-testid="home-heart-menu"]')
    pg.wait_for_selector('[data-testid="home-heart-note-btn"]', timeout=8000)
    pg.click('[data-testid="home-heart-remove"]')
    pg.wait_for_selector('[data-testid="home-heart"][data-state="empty"]', timeout=8000)
    pg.locator("[data-sonner-toast] button", has_text="Undo").click()
    pg.wait_for_selector('[data-testid="home-heart"][data-state="filled"]', timeout=8000)
    c.request.put(f"{BASE}/api/vv/models/{A['model']}/home-link/match", data={"site_space": "puja", "model_space": None})
    pg.click('[data-testid=\"home-room-puja\"]')
    pg.wait_for_timeout(400)
    fresh(pg)
    pg.locator('[data-testid="home-heart"]').click()
    pg.wait_for_selector('[data-testid="home-which-space"]', timeout=10000)
    bal = next(s["id"] for s in c.request.get(f"{BASE}/api/home2/{A['session']}/designs").json()["spaces"] if s["name"] == "Balcony")
    pg.click(f'[data-testid="home-which-space-{bal}"]')
    pg.wait_for_selector('[data-testid="home-heart"][data-state="filled"]', timeout=15000)
    assert "Saved for Balcony" in pg.inner_text('[data-testid="home-heart"]')
    c.request.put(f"{BASE}/api/vv/models/{A['model']}/home-link/match", data={"site_space": "puja", "model_space": None})
    out.append({"remove+undo, which space": "ok", "errors": errs})
    assert not errs, errs
    b.close()


def misbehaving_sites(p):
    b, c, pg, errs = ctx_for(p, 1280, 800)
    mid = A["model"]
    try:
        for q, expect, wait in (("noreply=1", "Couldn't take this design — try again", 9), ("slow=8", "Couldn't take this design — try again", 9),
                                ("badpic=1", "Ref ", 15), ("bigpic=1", "larger than 8 MB", 25), ("slow=2", None, 15)):
            c.request.put(f"{BASE}/api/vv/models/{mid}/home-link", data={"url": f"{TS}?{q}#living/{2 + len(q) % 3}"})
            open_home(pg, A["session"])
            fresh(pg)
            n0 = n_designs(c)
            t = time.time()
            pg.locator('[data-testid="home-heart"]').click()
            if expect:
                pg.wait_for_selector('[data-testid="home-heart-error"]', timeout=wait * 1000)
                msg = pg.inner_text('[data-testid="home-heart-error"]')
                assert expect in msg, (q, msg)
                assert n_designs(c) == n0 and pg.locator('[data-testid="home-heart-retry"]').count() == 1
                out.append({q: msg, "after_s": round(time.time() - t, 1)})
            else:
                pg.wait_for_selector('[data-testid="home-heart"][data-state="filled"]', timeout=wait * 1000)
                out.append({q: "saved (slow but < 6 s)"})
        c.request.put(f"{BASE}/api/vv/models/{mid}/home-link", data={"url": FX["tsite"]})
        c.request.put(f"{BASE}/api/home2/test/fail-switch", data={"fail_save": True})
        open_home(pg, A["session"])
        pg.frame_locator('[data-testid="home-frame"]').locator('button[data-l="5"]').click()
        pg.wait_for_timeout(400)
        fresh(pg)
        pg.locator('[data-testid="home-heart"]').click()
        pg.wait_for_selector('[data-testid="home-heart-error"]', timeout=15000)
        msg = pg.inner_text('[data-testid="home-heart-error"]')
        assert msg.startswith("Couldn't save — Ref VV-") and pg.get_attribute('[data-testid="home-heart"]', "data-state") == "empty", msg
        c.request.put(f"{BASE}/api/home2/test/fail-switch", data={"fail_save": False})
        pg.click('[data-testid="home-heart-retry"]')
        pg.wait_for_selector('[data-testid="home-heart"][data-state="filled"]', timeout=15000)
        out.append({"fail switch": msg, "retry": "saved"})
    finally:
        c.request.put(f"{BASE}/api/home2/test/fail-switch", data={"fail_save": False})
        c.request.put(f"{BASE}/api/vv/models/{mid}/home-link", data={"url": FX["tsite"]})
        for d in c.request.get(f"{BASE}/api/home2/{A['session']}/designs").json()["designs"]:  # H4: drop the designs saved on test-switch links (?slow=…)
            if "?" in (d.get("link") or ""):
                c.request.delete(f"{BASE}/api/home2/{A['session']}/designs/{d['id']}")
    assert not errs, errs
    b.close()


def olive_capture(p):  # the real OLIVE site now speaks VV Connect (added by the Owner): ♥ → capture → saved
    b, c, pg, errs = ctx_for(p, 1280, 800)
    pg.goto(f"{BASE}/vv/models/{B['model']}")  # the model page's Connected check now finds OLIVE's spaces
    pg.locator('[data-testid="vv-home-check-again"]').click()
    pg.wait_for_selector('[data-testid="vv-home-connected"]', timeout=20000)
    chk = pg.inner_text('[data-testid="vv-home-connected"]')
    sp = pg.inner_text('[data-testid="vv-home-spaces"]').replace("\n", " | ")
    open_home(pg, B["session"])
    fr = pg.frame_locator('[data-testid="home-frame"]')
    fr.locator("#grid button.palette").nth(7).click()
    pg.wait_for_timeout(800)
    clear_overlap(pg, "OLIVE connected 1280")
    if pg.get_attribute('[data-testid="home-heart"]', "data-state") != "filled":
        pg.locator('[data-testid="home-heart"]').click()
    try:
        pg.wait_for_selector('[data-testid="home-heart"][data-state="filled"], [data-testid="home-which-space"]', timeout=20000)
    except Exception:
        raise AssertionError(f"OLIVE ♥: {pg.locator('[data-testid=home-heart-error]').all_inner_texts()}")
    if pg.locator('[data-testid="home-which-space"]').count():
        pg.locator('[data-testid^="home-which-space-"]').first.click()
        pg.wait_for_selector('[data-testid="home-heart"][data-state="filled"]', timeout=20000)
    d = c.request.get(f"{BASE}/api/home2/{B['session']}/designs").json()["designs"]
    cap = [x for x in d if x["source"] == "capture"]
    out.append({"OLIVE check": chk, "OLIVE spaces": sp, "OLIVE capture": pg.get_attribute('[data-testid="home-heart"]', "aria-label"), "colours": len(cap[-1]["colours"]), "finishes": len(cap[-1]["finishes"]), "errors": errs})
    assert cap and cap[-1]["picture_asset"] and not errs
    b.close()


def olive_fallback(p):  # an unconnected site (T-site ?silent=1 stands in, since OLIVE is connected now) → Add screenshot
    png = io.BytesIO()
    Image.new("RGB", (1400, 900), (120, 140, 110)).save(png, "PNG")
    silent = f"{TS}?silent=1#living/1"
    for w, h in ((1280, 800), (1024, 768), (390, 844)):
        b, c, pg, errs = ctx_for(p, w, h)
        c.request.put(f"{BASE}/api/vv/models/{B['model']}/home-link", data={"url": silent})
        c.request.put(f"{BASE}/api/vv/models/{B['model']}/home-link/check", data={"url": silent, "connected": False, "spaces": []})
        open_home(pg, B["session"], connected=False)
        pg.wait_for_selector('[data-testid="home-loading"]', state="detached", timeout=25000)
        clear_overlap(pg, f"unconnected {w}")
        pg.locator('[data-testid="home-heart"]').click()
        pg.wait_for_selector('[data-testid="home-shot"]')
        pg.set_input_files('[data-testid="home-shot-file"]', files=[{"name": "IMG_2041.HEIC", "mimeType": "image/heic", "buffer": b"\x00\x00\x00\x18ftypheic"}])
        assert "HEIC photos can't be read here" in pg.inner_text('[data-testid="home-shot-error"]')
        pg.set_input_files('[data-testid="home-shot-file"]', files=[{"name": "final.png", "mimeType": "image/png", "buffer": png.getvalue()}])
        pg.select_option('[data-testid="home-shot-space"]', index=1)
        pg.fill('[data-testid="home-shot-name"]', f"Final living {w}")
        pg.click('[data-testid="home-shot-save"]')
        pg.wait_for_selector('[data-testid="home-shot"]', state="detached", timeout=20000)
        out.append({f"unconnected {w}": "screenshot saved", "errors": errs})
        c.request.put(f"{BASE}/api/vv/models/{B['model']}/home-link", data={"url": FX["olive"]})
        assert not errs, errs
        b.close()


def heart_page_and_share(p):
    b, c, pg, errs = ctx_for(p, 1280, 900)
    pg.goto(f"{BASE}/vv/meet/{A['session']}?chapter=customise")
    home = pg.locator('[data-testid^="heart-"][data-testid$="-home"]').first
    home.wait_for(timeout=30000)
    t = home.get_attribute("data-testid").rsplit("-home", 1)[0]
    pg.locator(f'[data-testid="{t}"]').scroll_into_view_if_needed()
    assert pg.locator(f'[data-testid="{t}-colours"] span').count() >= 2
    pg.click(f'[data-testid="{t}-finishes"]')
    pg.wait_for_selector(f'[data-testid="{t}-finishes-sheet"]')
    assert pg.locator(f'[data-testid^="{t}-finish-"]').count() >= 3
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(400)
    pg.click(f'[data-testid="{t}-open"]')
    pg.wait_for_selector('[role="dialog"]', timeout=8000)
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(400)
    pg.click(f'[data-testid="{t}-open-home"]')
    pg.wait_for_selector('[data-testid="home-heart"][data-state="filled"]', timeout=25000)  # opened on that design → ♥ filled
    tok = c.request.post(f"{BASE}/api/families/{A['family']}/shares", data={"unit_id": A["unit"]}).json()["token"]
    pg.goto(f"{BASE}/s/{tok}")
    pg.wait_for_selector('[data-testid="share-homes"]', timeout=30000)
    n = pg.locator('[data-testid^="share-home-"]').count()
    txt = pg.inner_text('[data-testid="share-homes"]')
    assert n >= 1 and "₹" not in txt and "price" not in txt.lower()
    out.append({"heart page + share": f"{n} Home designs on the share link", "errors": errs})
    assert not errs, errs
    b.close()


def tower_link(p):  # REQ-3082 / JRN-2292
    b, c, pg, errs = ctx_for(p, 1280, 900)
    C, tid = FX["c"], FX["tower"]
    try:
        pg.goto(f"{BASE}/vv/towers/{tid}")
        box = pg.locator('[data-testid="vv-tower-home-link"]')
        box.wait_for(timeout=30000)
        walk = pg.locator('[data-testid^="vv-tower-walk"]').first.bounding_box()
        assert box.bounding_box()["y"] > walk["y"]  # right after the Walkthrough box
        inp = pg.locator('[data-testid="vv-tower-home-link"] [data-testid="vv-home-link-input"]')
        inp.scroll_into_view_if_needed()
        inp.fill(FX["olive"])
        inp.press("Enter")
        pg.wait_for_selector('[data-testid="vv-tower-home-link"] [data-testid="vv-home-not-connected"], [data-testid="vv-tower-home-link"] [data-testid="vv-home-connected"]', timeout=20000)
        pg.goto(f"{BASE}/vv/models/{C['model']}")
        pg.wait_for_selector('[data-testid="vv-home-inherited"]', timeout=30000)
        txt = pg.inner_text('[data-testid="vv-home-inherited"]')
        assert "tower's Home link" in txt and pg.locator('[data-testid="vv-home-set-own"]').count() == 1
        pg.goto(f"{BASE}/vv/meet/{C['session']}?chapter=home")
        try:
            pg.wait_for_selector('[data-testid="home-frame"]', timeout=25000)
        except Exception:
            pg.screenshot(path="/tmp/home2_tower_fail.jpg")
            raise AssertionError(f"no Home frame on meeting C: {pg.url} {pg.inner_text('body')[:300]}")
        assert pg.get_attribute('[data-testid="home-frame"]', "src").startswith("https://vv-interio-olive")
        out.append({"tower link": txt, "meeting C": "Home shows the tower's OLIVE link", "errors": errs})
        assert not errs, errs
    finally:
        c.request.delete(f"{BASE}/api/vv/towers/{tid}/home-link")
        c.request.patch(f"{BASE}/api/present/{C['session']}", data={"chapter": "welcome"})
    b.close()


if __name__ == "__main__":
    try:
        with sync_playwright() as p:
            only = [a for a in sys.argv[1:]]
            for f in (tower_link, tsite_sizes, menu_remove_and_which_space, misbehaving_sites, olive_fallback, olive_capture, heart_page_and_share):
                if not only or f.__name__ in only:
                    f(p)
        print(json.dumps(out, indent=1))
        print("PASS")
    except Exception as e:  # noqa: BLE001
        print(json.dumps(out, indent=1))
        import traceback
        print("FAIL", type(e).__name__, str(e)[:700], traceback.format_exc()[-600:])
        sys.exit(1)
