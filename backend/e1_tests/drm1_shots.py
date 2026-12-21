"""DRM1 milestone screenshots → /app/memory/product/drm1/shots/ (local Playwright, the installed headless shell; nothing downloaded).
Usage: python drm1_shots.py a|b  — restores the DRM1 fixture first and after. Prints timings (5 MB jpg: tile shown / room plan; FIX1 PDF → review sheet)."""
import glob
import json
import os
import sys
import time

from playwright.sync_api import sync_playwright

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import PW  # noqa: E402
from uitest_drm1_fixture import standing  # noqa: E402

URL = __import__("dotenv").dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"]
SHELL = sorted(glob.glob("/pw-browsers/chromium_headless_shell-*/chrome-headless-shell-linux-*/chrome-headless-shell"))[-1]
OUT = "/app/memory/product/drm1/shots"
D = "/app/memory/product/drm1/files/"


def shot(pg, name, sel=None):
    if sel:
        pg.locator(sel).first.scroll_into_view_if_needed()
    pg.wait_for_timeout(500)
    pg.screenshot(path=f"{OUT}/{name}.jpeg", type="jpeg", quality=55)
    print("saved", name)


def heart(pg, sid, w, h=900):
    pg.set_viewport_size({"width": w, "height": h})
    pg.goto(f"{URL}/present/{sid}")
    pg.wait_for_selector('[data-testid="present-chapters"]', timeout=30000)
    pg.click('[data-testid="present-chapters-customise"]')
    pg.wait_for_selector('[data-testid="drm1-panel"]', timeout=30000)


def save_one(pg, path, caption, kind=None, room=None, style=None):
    pg.set_input_files('[data-testid="drm1-file-input"]', [D + path])
    pg.wait_for_selector('[data-testid="drm1-file-0"]')
    if kind:
        pg.click(f'[data-testid="drm1-file-0-kind-{kind}"]')
    if room:
        pg.click(f'[data-testid="drm1-file-0-room"] button:has-text("{room}")')
    if style:
        pg.select_option('[data-testid="drm1-file-0-style"]', style)
    pg.fill('[data-testid="drm1-file-0-caption"]', caption)
    pg.wait_for_timeout(500)
    pg.click('[data-testid="drm1-file-0-save"]')


def scene_a(pg, sid):
    heart(pg, sid, 1280)
    pg.set_input_files('[data-testid="drm1-file-input"]', [D + "sofa-grey.jpg", D + "bed-ref.jpg"])
    pg.wait_for_selector('[data-testid="drm1-file-1"]')
    pg.wait_for_timeout(1500)
    shot(pg, "a_1280_panel_preselected", '[data-testid="drm1-files"]')
    pg.click('[data-testid="drm1-file-1-drop"]')
    pg.fill('[data-testid="drm1-file-0-caption"]', "Grey sofa the family loves")
    pg.click('[data-testid="drm1-file-0-save"]')
    pg.wait_for_selector('[data-testid^="drm1-upload-open-"]', timeout=30000)
    shot(pg, "a_1280_saved", '[data-testid="drm1-panel"]')
    heart(pg, sid, 1024, 800)
    save_one(pg, "calm-bedroom-mood.jpg", "Calm bedroom mood from Pinterest", kind="vibe", room="Master bedroom", style="minimal-1")
    pg.wait_for_selector('[data-testid^="drm1-upload-open-"] >> nth=1', timeout=30000)
    pg.set_input_files('[data-testid="drm1-file-input"]', [D + "lamp.png"])
    pg.wait_for_selector('[data-testid="drm1-file-0"]')
    shot(pg, "a_1024_vibe_saved_and_pending", '[data-testid="drm1-panel"]')
    pg.set_viewport_size({"width": 390, "height": 844})
    shot(pg, "a_390_editor", '[data-testid="drm1-file-0"]')
    shot(pg, "a_390_saved", '[data-testid="drm1-uploads"]')


def scene_b(pg, sid):
    heart(pg, sid, 1280)
    save_one(pg, "big-5mb-sofa.jpg", "Big sofa photo from the family's phone")
    t0 = time.perf_counter()
    pg.wait_for_selector('[data-testid="drm1-saving"]', timeout=5000)
    t_tile = time.perf_counter() - t0
    shot(pg, "b_1280_5mb_saving_tile", '[data-testid="drm1-uploads"]')
    pg.wait_for_selector('[data-testid^="drm1-upload-open-"]', timeout=60000)
    t_saved = time.perf_counter() - t0
    plan = pg.evaluate("""async (sid) => { const r = await fetch(`/api/roomplan/${sid}`, {credentials: 'include'}); const d = await r.json();
        return d.rooms.some((x) => x.products.some((p) => p.source === 'upload')); }""", sid)
    t_plan = time.perf_counter() - t0
    print(json.dumps({"5mb_tile_shown_s": round(t_tile, 2), "5mb_saved_s": round(t_saved, 2), "5mb_room_plan_s": round(t_plan, 2), "plan_has_upload": plan}))
    t0 = time.perf_counter()
    save_one(pg, "fix1-complex.pdf", "uitest FIX1 complex catalogue")
    pg.wait_for_selector('[data-testid^="drm1-upload-status-"]:has-text("Ready to review")', timeout=180000)
    print(json.dumps({"fix1_pdf_to_review_sheet_s": round(time.perf_counter() - t0, 1)}))
    pg.click('[data-testid^="drm1-upload-open-"] >> nth=0')
    pg.wait_for_selector('[data-testid^="drm1-review-item-"]', timeout=30000)
    pg.wait_for_timeout(1200)
    shot(pg, "b_1280_review_sheet")
    first = pg.locator('[data-testid^="drm1-review-item-pick-"]').first
    first.click()
    shot(pg, "b_1280_review_box_adjust")
    pg.set_viewport_size({"width": 390, "height": 844})
    shot(pg, "b_390_review_sheet")
    pg.set_viewport_size({"width": 1280, "height": 900})
    pg.click('[data-testid="drm1-review-add"]')
    pg.wait_for_timeout(2500)
    pg.click('[data-testid="drm1-review-back"]')
    pg.click('[data-testid^="drm1-upload-pages-"] >> nth=0')
    pg.wait_for_timeout(2000)
    shot(pg, "b_1280_pdf_in_app_viewer")
    pg.keyboard.press("Escape")
    code = pg.request.post(f"{URL}/api/present/{sid}/tv").json()["code"]
    tv = pg.context.new_page()
    tv.set_viewport_size({"width": 1920, "height": 1080})
    tv.goto(f"{URL}/tv")
    tv.click('[data-testid="tv-code-input"] input')
    tv.keyboard.type(code)
    tv.wait_for_timeout(2500)
    pg.click('[data-testid^="drm1-upload-open-"] >> nth=1')
    t0 = time.perf_counter()
    tv.wait_for_selector('img[src*="/api/"]', timeout=10000)
    tv.wait_for_timeout(1500)
    print(json.dumps({"tv_mirror_s_upper_bound": round(time.perf_counter() - t0, 1)}))
    tv.screenshot(path=f"{OUT}/b_tv_upload_mirror.jpeg", type="jpeg", quality=55)
    print("saved b_tv_upload_mirror")
    shot(pg, "b_1280_viewer_upload")
    pg.keyboard.press("Escape")
    pg.request.post(f"{URL}/api/present/{sid}/tv/end")
    pg.goto(f"{URL}/studio/image-library")
    pg.wait_for_selector('[data-testid="lib1-tabs"]', timeout=30000)
    pg.get_by_text("From meetings", exact=True).click()
    pg.wait_for_selector('[data-testid="drm1-studio-list"]', timeout=30000)
    shot(pg, "b_1280_studio_from_meetings")


def seed_book(sid):
    """API: a product (Dining, with an amount in the caption), a vibe (Master bedroom, Minimal look), a PDF (Living) whose products are added."""
    from conftest import client_for
    o = client_for("owner@vvinterio.test")
    rs = {r["name"]: r["id"] for r in o.get(f"/drm1/{sid}").json()["rooms"]}

    def up(path, kind, room, cap, cat="", style=""):
        return o.post(f"/drm1/{sid}/upload", data={"kind": kind, "caption": cap, "room_id": rs[room], "category": cat, "style_id": style},
                      files={"file": (path, open(D + path, "rb"), "application/pdf" if path.endswith(".pdf") else "image/png" if path.endswith(".png") else "image/jpeg")}).json()
    up("lamp.png", "product", "Dining", "Brass lamp from their old flat, about ₹12,000", "table_lamp")
    up("calm-bedroom-mood.jpg", "vibe", "Master bedroom", "Calm bedroom mood from Pinterest", style="minimal-1")
    u = up("living-catalogue.pdf", "pdf", "Living room", "Living catalogue from the showroom")
    for _ in range(60):
        if o.get(f"/drm1/{sid}/uploads/{u['id']}/status").json()["status"] != "reading":
            break
        time.sleep(1.5)
    r = o.get(f"/drm1/{sid}/uploads/{u['id']}/review").json()
    o.post(f"/drm1/{sid}/uploads/{u['id']}/add", json={"ids": [i["id"] for g in r["pages"] for i in g["items"] if i["category"]]})
    pdf = o.get(f"/book2/{sid}/draft.pdf").content
    open("/tmp/drm1_book.pdf", "wb").write(pdf)
    pages = o.get(f"/book2/{sid}/book").json()["pages"]
    import subprocess
    for p in pages:
        if (p["kind"] == "selections" and p["title"] in ("Dining", "Living room")) or (p["kind"] == "loved" and p["title"].endswith("Master bedroom")) or p["title"].startswith("From your PDF"):
            name = f"c_pdf_p{p['n']:02d}_" + "".join(ch if ch.isalnum() else "_" for ch in p["title"])[:30]
            subprocess.run(["pdftoppm", "-jpeg", "-r", "70", "-f", str(p["n"]), "-l", str(p["n"]), "-singlefile", "/tmp/drm1_book.pdf", f"{OUT}/{name}"], check=True)
            print("saved", name)
    return pages


def scene_c(pg, sid):
    pages = seed_book(sid)
    want = [p["n"] for p in pages if (p["kind"] == "selections" and p["title"] == "Dining") or p["title"].startswith("From your PDF")]
    pg.set_viewport_size({"width": 1280, "height": 900})
    pg.goto(f"{URL}/present/{sid}")
    pg.wait_for_selector('[data-testid="present-chapters"]', timeout=30000)
    pg.click('[data-testid="present-chapters-review"]')
    pg.click('[data-testid="book2-preview-btn"]')
    R = '[data-testid="book2-draft"] [data-testid="book-reader"]'
    pg.wait_for_selector(R, timeout=30000)
    for n in want:
        while not pg.locator(f'{R} [data-testid="book-page-{n}"]').count():
            pg.click(f'{R} [data-testid="book-next-btn"]')
        pg.wait_for_timeout(1300)
        shot(pg, f"c_reader_p{n:02d}", f'{R} [data-testid="book-page-{n}"]')


def main(which):
    os.makedirs(OUT, exist_ok=True)
    fx = standing()
    sid = fx["vb1"]["session"]
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(executable_path=SHELL)
            pg = b.new_context(viewport={"width": 1280, "height": 900}).new_page()
            pg.goto(f"{URL}/present/{sid}")
            pg.fill('[data-testid="signin-email-input"]', "owner@vvinterio.test")
            pg.fill('[data-testid="signin-password-input"]', PW)
            pg.press('[data-testid="signin-password-input"]', "Enter")
            pg.wait_for_selector('[data-testid="signin-form"]', state="detached", timeout=30000)
            {"a": scene_a, "b": scene_b, "c": scene_c}[which](pg, sid)
            b.close()
    finally:
        standing()


if __name__ == "__main__":
    main(sys.argv[1])
