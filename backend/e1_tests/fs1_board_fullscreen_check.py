"""FS1 browser check — InDesign → Home ♥ → open a board → full screen. Clicks hb-detail-zoom at 1280 px and 390 px and asserts the shared
full-screen viewer is visible with the board image (contain), loaded; ‹ › steps within the space; Esc closes ONLY the viewer (board detail stays);
with a paired TV the viewer's board reaches /public/tv/state. IND4 fixture family A. Exit 1 on any failure.
Run: python e1_tests/fs1_board_fullscreen_check.py"""
import glob
import json
import os
import sys

from playwright.sync_api import sync_playwright

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(1, "/app/backend")
from conftest import client_for  # noqa: E402

SID = "2c711e8374c4"  # memory/product/ind4/tester_facts.md — family A
BASE = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0]
SHELL = sorted(glob.glob("/pw-browsers/chromium_headless_shell-*/chrome-headless-shell-linux-*/chrome-headless-shell"))[-1]


def check(p, width, height, tv=None):
    b = p.chromium.launch(executable_path=SHELL)
    ctx = b.new_context(viewport={"width": width, "height": height}, has_touch=width < 500)
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)[:200]))
    ctx.request.post(f"{BASE}/api/auth/login", data={"email": "owner@vvinterio.test", "password": "VVstudio#2026"})
    ctx.request.patch(f"{BASE}/api/present/{SID}", data={"chapter": "indesign", "sub": "home"})
    page.goto(f"{BASE}/present/{SID}")
    page.locator('[data-testid^="hb-open-"]').first.click(timeout=30000)
    page.locator('[data-testid="hb-detail-zoom"]').click(timeout=10000)
    img = page.locator('[data-testid="viewer-image"]')
    img.wait_for(state="visible", timeout=10000)
    page.wait_for_function("() => { const i = document.querySelector('[data-testid=viewer-image]'); return i && i.complete && i.naturalWidth > 0 }", timeout=15000)
    info = page.evaluate("""() => { const i = document.querySelector('[data-testid=viewer-image]'); const r = i.getBoundingClientRect();
        return { src: i.getAttribute('src'), fit: getComputedStyle(i).objectFit, w: r.width, h: r.height, vw: innerWidth, vh: innerHeight,
                 counter: document.querySelector('[data-testid=viewer-counter]')?.textContent } }""")
    out = {"width": width, **info, "errors": errors}
    assert "/media/" in info["src"] and info["fit"] == "contain" and info["w"] > 100 and info["w"] <= info["vw"] and info["h"] <= info["vh"], out
    assert info["counter"].startswith("1 / "), out
    if tv:
        st = tv.get(f"/public/tv/state?token={tv.token}").json()
        out["tv_viewer"] = (st.get("viewer") or {}).get("asset_id") is not None
        assert out["tv_viewer"] and st["viewer"]["asset_id"] in info["src"], out
    if width >= 640:
        page.locator('[data-testid="viewer-next"]').click()
        page.wait_for_function("() => document.querySelector('[data-testid=viewer-counter]')?.textContent.startsWith('2 / ')", timeout=5000)
    page.keyboard.press("Escape")
    page.locator('[data-testid="viewer-image"]').wait_for(state="detached", timeout=5000)
    out["detail_still_open"] = page.locator('[data-testid="hb-detail"]').is_visible()
    assert out["detail_still_open"] and not errors, out
    page.screenshot(path=f"/tmp/fs1_{width}.jpg", type="jpeg", quality=30)
    b.close()
    return out


class TV:
    def __init__(self):
        import httpx
        o = client_for("owner@vvinterio.test")
        code = o.post(f"/present/{SID}/tv").json()["code"]
        self.c = httpx.Client(base_url=f"{BASE}/api", timeout=20)
        self.token = self.c.post("/public/tv/claim", json={"code": code}).json()["token"]
        self.o = o

    def get(self, path):
        return self.c.get(path)

    def end(self):
        self.o.post(f"/present/{SID}/tv/end")


if __name__ == "__main__":
    res, ok = [], True
    with sync_playwright() as p:
        tv = TV()
        try:
            for w, h, t in ((1280, 800, None), (390, 844, None), (1280, 800, tv)):
                try:
                    res.append(check(p, w, h, t))
                except AssertionError as e:
                    ok = False
                    res.append({"width": w, "tv": bool(t), "FAIL": str(e)[:400]})
        finally:
            tv.end()
    print(json.dumps(res, indent=1))
    sys.exit(0 if ok else 1)
