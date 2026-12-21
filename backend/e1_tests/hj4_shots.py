"""HJ4 browser evidence → hj4/shots/ + results.json. Every /api/hj4 call of the page goes through a local proxy as a test request
(fake store, uitest rows), so nothing real is written; the Owner switch is put back as it was; all rows made here are deleted by exact id."""
import json
import os
import re
import sys
from datetime import datetime, timezone

import httpx
from playwright.sync_api import sync_playwright

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import PW, client_for  # noqa: E402
from uitest_card1_fixture import db  # noqa: E402
from vb2_shots import SHELL, URL  # noqa: E402

OUT = "/app/memory/product/hj4/shots"
F = "/app/memory/product/hj4/files"
LOCAL = "http://127.0.0.1:8001"
res = {}


KEY = {}


def tag(route, req):  # only the app's own /api/hj4 calls carry the 1-hour preview test key (fake store, uitest rows)
    route.continue_(headers={**req.headers, "x-vv-uitest-key": KEY["k"]})


def page(b, email, w, h):
    pg = b.new_context(viewport={"width": w, "height": h}).new_page()
    pg.route(re.compile(r"/api/hj4/"), tag)
    pg.goto(f"{URL}/signin")
    pg.fill('[data-testid="signin-email-input"]', email)
    pg.fill('[data-testid="signin-password-input"]', PW)
    pg.press('[data-testid="signin-password-input"]', "Enter")
    pg.wait_for_selector('[data-testid="signin-form"]', state="detached", timeout=30000)
    pg.wait_for_timeout(1500)
    pg.goto(f"{URL}/studio/home-jewels")
    pg.wait_for_selector('[data-testid="hj-page"], [data-testid="hj-no-access"]', timeout=30000)
    return pg


def shot(pg, name):
    pg.wait_for_timeout(700)
    pg.screenshot(path=f"{OUT}/{name}.jpeg", type="jpeg", quality=55, full_page=False)


def ov(pg):
    return pg.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")


def wipe(t0):
    made = [i["id"] for i in db.hj_items.find({"source": "upload", "uitest": True, "uploaded_at": {"$gte": t0}}, {"id": 1})]
    db.hj_items.delete_many({"id": {"$in": made}})
    db.hj_audit.delete_many({"item_ids": {"$in": made}})
    res.setdefault("wiped", []).append(len(made))


def guard():
    assert db.hj_items.count_documents({"source": "upload", "uitest": {"$exists": False}}) == 0, "a real upload row appeared"


def owner_flow(b, w, h):
    r = {}
    pg = page(b, "owner@vvinterio.test", w, h)
    pg.wait_for_selector('[data-testid="hj4-switch"]', timeout=15000)
    r["switch_shown"] = True
    pg.click('[data-testid="hj-tab-upload"]')
    pg.set_input_files('[data-testid="hj4-file"]', [f"{F}/brass-table-lamp.jpg", f"{F}/wall-mirror-small.jpg", f"{F}/IMG_2041.jpg", f"{F}/tiny-tray.jpg"])
    pg.wait_for_selector('[data-testid="hj4-pic-2"]', timeout=60000)
    pg.wait_for_timeout(1500)
    r["cards"] = pg.locator('[data-testid^="hj4-pic-"][data-testid$="-name"]').count()
    r["guessed"] = pg.locator('[data-testid="hj4-pic-0-category"]').input_value()
    r["small_note"] = pg.locator('[data-testid="hj4-pic-1-small"]').count() == 1
    r["save_blocked_without_category"] = pg.locator('[data-testid="hj4-save"]').is_disabled()
    pg.select_option('[data-testid="hj4-pic-2-category"]', "vases")
    pg.click('[data-testid="hj4-pic-0-tags-room-living-room"]')
    pg.click('[data-testid="hj4-pic-0-tags-style-royal"]')
    shot(pg, f"upload_cards_{w}")
    pg.click('[data-testid="hj4-save"]')
    pg.wait_for_selector('[data-testid="hj4-pic-2"] [data-testid="hj4-pic-added"], [data-testid="hj4-pic-2"] [data-testid="hj4-pic-skipped"], [data-testid="hj4-pic-error"]', timeout=90000)
    r["added"] = pg.locator('[data-testid="hj4-pic-added"]').count()
    r["pic_errors"] = [e.inner_text()[:120] for e in pg.locator('[data-testid="hj4-pic-error"]').all()]
    shot(pg, f"upload_saved_toast_{w}")
    pg.set_input_files('[data-testid="hj4-file"]', [f"{F}/brass-table-lamp.jpg"])  # the same picture again
    pg.wait_for_selector('[data-testid="hj4-pic-3-dupe"]', timeout=60000)
    r["dupe_notice"] = True
    pg.set_input_files('[data-testid="hj4-file"]', [f"{F}/decor-catalogue.pdf"])
    pg.wait_for_selector('[data-testid="hj4-pdf-0-grid"]', timeout=150000)
    r["pdf_items"] = pg.locator('[data-testid^="hj4-pdf-0-item-"][data-testid$="-tick"]').count()
    r["pdf_ticked"] = pg.evaluate("() => [...document.querySelectorAll('[data-testid^=hj4-pdf-0-item-][data-testid$=-tick]')].filter(x => x.checked).length")
    pg.locator('[data-testid="hj4-pdf-0-grid"]').scroll_into_view_if_needed()
    shot(pg, f"pdf_review_{w}")
    pg.click('[data-testid="hj4-pdf-0-add"]')
    pg.wait_for_selector('[data-testid="hj4-pdf-0-result"]', timeout=90000)
    r["pdf_result"] = pg.locator('[data-testid="hj4-pdf-0-result"]').inner_text()
    pg.set_input_files('[data-testid="hj4-file"]', [f"{F}/broken.pdf"])
    pg.wait_for_selector('[data-sonner-toast]:has-text("Couldn\'t read this PDF")', timeout=30000)
    r["broken_pdf_toast"] = pg.locator('[data-sonner-toast]:has-text("Couldn\'t read this PDF")').first.inner_text()[:120]
    pg.locator('[data-testid="hj4-my-uploads"]').scroll_into_view_if_needed()
    pg.wait_for_selector('[data-testid^="hj4-batch-"][data-testid$="-undo"]', timeout=30000)
    shot(pg, f"my_uploads_{w}")
    pg.locator('[data-testid^="hj4-batch-"][data-testid$="-undo"]').first.click()
    pg.wait_for_selector('[data-testid^="hj4-batch-"][data-testid$="-restore"]', timeout=30000)
    pg.locator('[data-testid^="hj4-batch-"][data-testid$="-restore"]').first.click()
    pg.wait_for_timeout(1500)
    r["undo_restore"] = True
    r["overflow"] = ov(pg)
    return r


def designer(b):
    dz = page(b, "designer@vvinterio.test", 1280, 900)
    dz.click('[data-testid="hj-tab-upload"]')
    dz.set_input_files('[data-testid="hj4-file"]', [f"{F}/ceramic-vase.png"])
    try:
        dz.wait_for_selector('[data-testid="hj4-pic-0"]', timeout=40000)
    except Exception:
        shot(dz, "designer_err")
        return {"toast": [t.inner_text()[:160] for t in dz.locator("[data-sonner-toast]").all()]}
    dz.click('[data-testid="hj4-save"]')
    dz.wait_for_selector('[data-testid="hj4-pic-added"]', timeout=60000)
    shot(dz, "designer_added_1280")
    return {"switch_hidden": dz.locator('[data-testid="hj4-switch"]').count() == 0, "added": dz.locator('[data-testid="hj4-pic-added"]').inner_text()}


def main():
    os.makedirs(OUT, exist_ok=True)
    t0 = datetime.now(timezone.utc).isoformat()
    import secrets
    from datetime import timedelta
    KEY["k"] = secrets.token_urlsafe(24)
    KEY["id"] = f"uitest_key:{KEY['k'][:8]}"
    db.settings.replace_one({"id": KEY["id"]}, {"id": KEY["id"], "key": KEY["k"], "expires_at": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(), "by": "hj4_shots"}, upsert=True)
    was = db.settings.find_one({"id": "hj4"}, {"_id": 0})
    o = client_for("owner@vvinterio.test")
    o.put("/hj4/settings", json={"upload": True})
    paid0 = db.ai_calls.count_documents({})
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(executable_path=SHELL)
            for w, h in ((1280, 900), (1024, 800), (390, 844)):
                try:
                    res[f"owner_{w}"] = owner_flow(b, w, h)
                    guard()
                    wipe(t0)  # each width starts clean, so its pictures are new again
                except Exception as e:  # noqa: BLE001
                    res[f"owner_{w}_error"] = f"{type(e).__name__}: {str(e)[:300]}"
            try:
                res["designer"] = designer(b)
            except Exception as e:  # noqa: BLE001
                res["designer_error"] = f"{type(e).__name__}: {str(e)[:200]}"
            fd = page(b, "frontdesk@vvinterio.test", 1280, 900)
            fd.wait_for_timeout(2500)
            shot(fd, "frontdesk_1280")
            res["frontdesk"] = {"no_access": fd.locator('[data-testid="hj-no-access"]').count() == 1, "upload_tab": fd.locator('[data-testid="hj-tab-upload"]').count()}
            o.put("/hj4/settings", json={"upload": False})
            off = page(b, "owner@vvinterio.test", 1280, 900)
            off.wait_for_selector('[data-testid="hj4-switch"]', timeout=15000)
            shot(off, "switch_off_1280")
            res["switch_off"] = {"upload_tab": off.locator('[data-testid="hj-tab-upload"]').count(), "switch_card": off.locator('[data-testid="hj4-switch"]').count()}
            shot(off, "switch_off_1280")
            b.close()
    finally:
        made = [i["id"] for i in db.hj_items.find({"source": "upload", "uitest": True, "uploaded_at": {"$gte": t0}}, {"id": 1})]
        jobs = [j["id"] for j in db.pdf_jobs.find({"place_kind": "hj", "uitest": True, "created_at": {"$gte": t0}}, {"id": 1})]
        db.hj_items.delete_many({"id": {"$in": made}})
        db.hj_audit.delete_many({"item_ids": {"$in": made}})
        db.hj_undo.delete_many({"before.id": {"$in": made}})
        db.pdf_candidates.delete_many({"job_id": {"$in": jobs}})
        db.pdf2_pages.delete_many({"job_id": {"$in": jobs}})
        db.pdf_jobs.delete_many({"id": {"$in": jobs}})
        db.settings.delete_one({"id": KEY["id"]})
        db.settings.delete_one({"id": "hj4"}) if was is None else db.settings.replace_one({"id": "hj4"}, was)
        res["cleanup"] = {"items": len(made), "pdf_jobs": len(jobs), "real_upload_rows": db.hj_items.count_documents({"source": "upload", "uitest": {"$exists": False}})}
        res["paid_ai_calls"] = db.ai_calls.count_documents({}) - paid0
    print(json.dumps(res, indent=1))
    json.dump(res, open(f"{OUT}/results.json", "w"), indent=1)


if __name__ == "__main__":
    main()
