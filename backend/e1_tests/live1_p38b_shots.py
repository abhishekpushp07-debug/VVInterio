"""LIVE1 P38 follow-up browser checks → live1/shots/ + results_b.json.
JRN-1842: the exact-ID missing fixture asset stays a calm tile (no "missing" text) in the meeting, the TV and the book preview.
JRN-1845/1846: the Library import card runs the fixture bundle on a throwaway DB (vvtest_live1_ui) through a local proxy — % + stage,
a forced Crops failure shows "Stopped at Crops · Ref", Retry finishes it. Real imports are blocked in the page. Owner "PDF in meeting" is put back OFF."""
import json
import re
import os
import sys

import httpx
from playwright.sync_api import sync_playwright
from pymongo import MongoClient

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import BASE, PW, client_for  # noqa: E402
import uitest_live1_fixture as lfx  # noqa: E402
from vb2_shots import SHELL, URL  # noqa: E402

OUT = "/app/memory/product/live1/shots"
LOCAL = "http://127.0.0.1:8001"
TW = "vvtest_live1_ui"
cli = MongoClient(os.environ["MONGO_URL"])
db = cli[os.environ["DB_NAME"]]
res = {}
AUTH = {}


def shot(pg, name):
    pg.wait_for_timeout(900)
    pg.screenshot(path=f"{OUT}/{name}.jpeg", type="jpeg", quality=55)


def calm(pg, aid):
    """How the missing asset renders here: references, staff tile, visible broken images, any 'missing' wording."""
    return pg.evaluate("""(aid) => {
      const imgs = [...document.querySelectorAll('img')].filter(i => (i.currentSrc || i.src || '').includes(aid));
      const shown = imgs.filter(i => i.complete && i.naturalWidth === 0 && getComputedStyle(i).visibility !== 'hidden' && i.offsetParent);
      return {refs: imgs.length + document.querySelectorAll('[data-asset="' + aid + '"]').length,
              staff_tile: document.querySelectorAll('[data-testid="img-missing"]').length,
              broken_visible: shown.length,
              missing_text: /missing/i.test(document.body.innerText)};
    }""", aid)


def login(b):
    pg = b.new_context(viewport={"width": 1280, "height": 900}).new_page()
    pg.goto(f"{URL}/families")
    pg.fill('[data-testid="signin-email-input"]', "owner@vvinterio.test")
    pg.fill('[data-testid="signin-password-input"]', PW)
    pg.press('[data-testid="signin-password-input"]', "Enter")
    pg.wait_for_selector('[data-testid="signin-form"]', state="detached", timeout=30000)
    try:  # Live setup auto-shows once per session after a deploy — let it happen first
        pg.wait_for_url("**/studio/live-setup", timeout=8000)
    except Exception:
        pass
    return pg


def meeting_tv_book(b, o, fx):
    aid = fx["missing"][0] if isinstance(fx["missing"], list) else fx["missing"]
    sid = (db.present_sessions.find_one({"family_id": fx["family"]}, {"_id": 0, "id": 1}, sort=[("created_at", -1)]) or {}).get("id")
    res["session"] = sid
    pg = login(b)
    try:
        pg.goto(f"{URL}/present/{sid}")
        pg.wait_for_selector('[data-testid="present-chapters"]', timeout=30000)
        pg.click('[data-testid="present-chapters-review"]')
        pg.wait_for_timeout(2500)
        res["meeting"] = calm(pg, aid)
        shot(pg, "jrn1842_meeting_1280")
        o.patch("/meet3/settings", json={"pdf_in_meeting": True})
        pg.reload()
        pg.click('[data-testid="present-chapters-review"]')
        pg.wait_for_selector('[data-testid="book2-preview-btn"]', timeout=30000)
        if not pg.locator('[data-testid="book-reader"]').count():
            pg.click('[data-testid="book2-preview-btn"]')
        pg.wait_for_selector('[data-testid="book-reader"]', timeout=60000)
        pg.wait_for_timeout(2500)
        for n in range(10):  # page through the draft book to the page with the missing fixture picture
            if pg.locator(f'[data-testid="book-reader"] img[src*="{aid}"]').count():
                break
            pg.click('[data-testid="book-next-btn"]')
            pg.wait_for_timeout(700)
        pg.locator(f'[data-testid="book-reader"] img[src*="{aid}"]').first.scroll_into_view_if_needed()
        pg.wait_for_timeout(1500)
        res["book_preview"] = calm(pg, aid)
        res["book_preview"]["in_reader"] = pg.evaluate("(aid) => [...document.querySelectorAll('[data-testid=book-reader] img')].filter(i => (i.currentSrc || i.src).includes(aid)).map(i => getComputedStyle(i).visibility)", aid)
        shot(pg, "jrn1842_book_preview_1280")
        o.patch(f"/present/{sid}", json={"chapter": "review"})
        code = o.post(f"/present/{sid}/tv").json()["code"]
        tok = httpx.post(f"{BASE}/public/tv/claim", json={"code": code}, timeout=30).json()["token"]
        tv = b.new_context(viewport={"width": 1280, "height": 720}).new_page()
        tv.goto(f"{URL}/tv")
        tv.evaluate(f"() => localStorage.setItem('vv_tv_token', {json.dumps(tok)})")
        tv.goto(f"{URL}/tv")
        tv.wait_for_selector('[data-testid="tv-book"]', timeout=30000)
        for n in range(1, 10):  # walk the book on the TV until the page with the missing fixture picture
            o.patch(f"/present/{sid}", json={"chapter": "review", "focus": {"book_page": n, "book_draft": True}})
            tv.wait_for_timeout(2500)
            res["tv"] = {**calm(tv, aid), "book_page": n}
            if res["tv"]["refs"]:
                break
        shot(tv, "jrn1842_tv_1280")
    finally:
        o.patch("/meet3/settings", json={"pdf_in_meeting": False})
        res["pdf_in_meeting_after"] = o.get("/meet3/settings").json().get("pdf_in_meeting")


def library_import(b):
    cli.drop_database(TW)
    cli[TW].lib1_inventory.insert_many([{"id": f"live1-inv-{i:04d}", "owned": False, "ai": None, "rule": {"category": "vase"}, "staff": None} for i in range(600)])
    bundle = json.load(open("/app/memory/product/live1/fixture_bundle.json"))
    first = {"fail": True}
    seen = {"stages": set(), "pcts": set(), "real_import_blocked": 0}

    def proxy(route, req):
        try:
            _proxy(route, req)
        except Exception as e:
            seen.setdefault("calls", []).append([req.method, req.url[-60:], "EXC", repr(e)[:200]])
            route.abort()

    def _proxy(route, req):  # every import-job call → local test request on the throwaway DB
        u = req.url.split("/api", 1)[1]
        sep = "&" if "?" in u else "?"
        h = {"authorization": AUTH["h"], "x-vv-test": "tscheck", "content-type": "application/json"}  # the same Owner, as a local test request
        if req.method == "POST" and u.rstrip("/").endswith("/bundle/import-job"):
            body = {**json.loads(req.post_data or "{}"), "throwaway": True, "slow": 0.15}
            if first.pop("fail", False):
                body["fail_at"] = "crops"
            r = httpx.post(f"{LOCAL}/api{u}", json=body, headers=h, timeout=60)
        elif req.method == "POST":
            r = httpx.post(f"{LOCAL}/api{u}{sep}throwaway=true", headers=h, timeout=60)
        else:
            r = httpx.get(f"{LOCAL}/api{u}{sep}throwaway=true", headers=h, timeout=60)
        seen.setdefault("calls", []).append([req.method, u, r.status_code, r.text[:160]])
        route.fulfill(status=r.status_code, body=r.content, headers={"content-type": "application/json"})

    def dry(route, req):
        if json.loads(req.post_data or "{}").get("dry_run"):
            return route.fulfill(status=200, content_type="application/json", body=json.dumps(
                {"bundle": {"made_at": bundle.get("made_at")}, **{k: len(bundle.get(k) or []) for k in ("inventory", "boards", "crops", "lookalikes")}}))
        seen["real_import_blocked"] += 1
        route.abort()

    pg = login(b)
    pg.route(re.compile(r"/api/lib1/live/bundle/import-job"), proxy)
    pg.route("**/api/lib1/live/bundle/import-from-preview", dry)
    pg.goto(f"{URL}/studio/library-import")
    pg.wait_for_selector('[data-testid="library-import-dry"]', timeout=30000)
    pg.wait_for_timeout(2500)
    pg.click('[data-testid="library-import-dry"]')
    pg.wait_for_selector('[data-testid="library-import-confirm"]', timeout=20000)
    pg.fill('[data-testid="library-import-confirm"]', "IMPORT")
    pg.wait_for_selector('[data-testid="library-import-apply"]:not([disabled])', timeout=10000)
    pg.click('[data-testid="library-import-apply"]')
    st = pg.locator('[data-testid="library-import-state"]')
    shot_taken = False
    for _ in range(120):
        t = st.inner_text() if st.count() else ""
        if t.startswith("Working") and "%" in t:
            seen["pcts"].add(t.split("%")[0].split()[-1])
            seen["stages"].add(t.split("·")[-1].strip())
            if not shot_taken:
                shot(pg, "jrn1845_import_progress_1280")
                shot_taken = True
        if "Stopped" in t:
            break
        pg.wait_for_timeout(400)
    res["stopped_text"] = st.inner_text(timeout=3000)
    shot(pg, "jrn1846_import_stopped_crops_1280")
    pg.click('[data-testid="library-import-retry"]')
    try:
        pg.wait_for_selector('[data-testid="library-import-state"]:has-text("Done")', timeout=60000)
    finally:
        res["calls_tail"] = [c for c in seen.get("calls", [])][-4:]
    res["after_retry"] = st.inner_text()
    res["calls"] = [c[:3] for c in seen.get("calls", [])]
    shot(pg, "jrn1846_import_retry_done_1280")
    res["import_progress"] = {"pcts": sorted(seen["pcts"], key=int), "stages": sorted(seen["stages"]), "real_import_blocked": seen["real_import_blocked"]}
    j = cli[TW].lib1_import_jobs.find_one({}, {"_id": 0, "state": 1, "stage": 1, "done_stages": 1}, sort=[("started_at", -1)])
    res["throwaway_job"] = j
    res["app_db_jobs_by_this_run"] = db.lib1_import_jobs.count_documents({"started_at": {"$gte": res["t0"]}})
    cli.drop_database(TW)


def at_1024(b):
    pg = login(b)
    pg.set_viewport_size({"width": 1024, "height": 800})
    OVER = "() => Math.max(document.documentElement.scrollWidth - document.documentElement.clientWidth, document.body.scrollWidth - document.body.clientWidth)"
    for path, sel, name in (("/studio/live-setup", '[data-testid^="live-step-"]', "live_setup_1024"), ("/studio/missing-pictures", '[data-testid^="missing-row-"]', "missing_pictures_1024")):
        pg.goto(f"{URL}{path}")
        pg.wait_for_selector(sel, timeout=30000)
        pg.wait_for_timeout(1200)
        res[name] = {"overflow": pg.evaluate(OVER), "items": pg.locator(sel).count()}
        shot(pg, name)


def reupload_undo(b, fx):
    for a in (fx["missing"] if isinstance(fx["missing"], list) else [fx["missing"]]):
        client_for("owner@vvinterio.test").post("/live1/missing", json={"asset_id": a, "surface": "/studio/missing-pictures"})
    pg = login(b)
    pg.goto(f"{URL}/studio/missing-pictures")
    aid = fx["missing"][0] if isinstance(fx["missing"], list) else fx["missing"]  # exact-ID fixture asset only
    pg.wait_for_selector(f'[data-testid="missing-row-{aid}"] [data-testid="img-missing-file"]', state="attached", timeout=30000)
    before = db.assets.find_one({"id": aid}, {"_id": 0, "variants": 1})["variants"]
    png = "/tmp/live1_undo.png"
    __import__("PIL.Image", fromlist=["Image"]).new("RGB", (64, 64), (200, 150, 120)).save(png)
    pg.set_input_files(f'[data-testid="missing-row-{aid}"] [data-testid="img-missing-file"]', png)
    pg.wait_for_selector('[data-sonner-toast] button:has-text("Undo")', timeout=60000)
    replaced = db.assets.find_one({"id": aid}, {"_id": 0, "variants": 1})["variants"] != before
    shot(pg, "jrn1841_reupload_toast_undo_1280")
    pg.click('[data-sonner-toast] button:has-text("Undo")')
    pg.wait_for_selector('[data-sonner-toast]:has-text("Previous picture is back")', timeout=30000)
    res["jrn1841_undo"] = {"replaced": replaced, "restored": db.assets.find_one({"id": aid}, {"_id": 0, "variants": 1})["variants"] == before}


def main():
    from datetime import datetime, timezone
    res["t0"] = datetime.now(timezone.utc).isoformat()
    fx = lfx.standing()
    o = client_for("owner@vvinterio.test")
    AUTH["h"] = o.headers["Authorization"]
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=SHELL)
        for name, fn in tuple(x for x in (("jrn1842", lambda: meeting_tv_book(b, o, fx)), ("jrn1845_1846", lambda: library_import(b)), ("w1024", lambda: at_1024(b)), ("jrn1841", lambda: reupload_undo(b, fx))) if os.environ.get("ONLY", x[0]) == x[0]):
            try:
                fn()
            except Exception as e:  # report, keep going
                res[f"{name}_error"] = f"{type(e).__name__}: {str(e)[:300]}"
        b.close()
    print(json.dumps(res, default=str, indent=1))
    json.dump(res, open(f"{OUT}/results_b.json", "w"), default=str, indent=1)


if __name__ == "__main__":
    main()
