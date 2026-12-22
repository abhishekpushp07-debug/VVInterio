"""DRM1 milestone (a) — P0 client Refs, P2 uploads (adapter, sha dedupe, limits), P4/P5 kind + caption + category preselection, P6 WoA (staff decision,
woa_lib1.upsert), P7 planner "Your upload" (newer wins, Replaces), P8 vibe → VB1 board "From our meetings" + room vibe + style look, P9 PDF → free
reader; remove + Undo (library kept); roles; 0 AI calls. Tiny local files from the uitest DRM1 fixture (restored before and after)."""
import json
import os
import sys
import time

import httpx
import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import BASE, client_for  # noqa: E402
from uitest_drm1_fixture import db, lock, standing  # noqa: E402


@pytest.fixture(scope="module")
def fx():
    held = lock()  # determinism: no browser fixture restore can remove this module's uploads mid-run
    try:
        f = standing()
        f["ai0"] = db.ai_calls.count_documents({"mock": {"$ne": True}})
        yield f
        standing()
    finally:
        held.close()


@pytest.fixture(scope="module")
def o():
    return client_for("owner@vvinterio.test")


def up(o, sid, path, kind, room, caption="uitest dream", category="", style="", tags="", mime=None):
    name = os.path.basename(path) if isinstance(path, str) else "big.jpg"
    mime = mime or ("application/pdf" if name.endswith(".pdf") else "image/png" if name.endswith(".png") else "image/jpeg")
    return o.post(f"/drm1/{sid}/upload", data={"kind": kind, "caption": caption, "tags": tags, "room_id": room, "category": category, "style_id": style},
                  files={"file": (name, open(path, "rb") if isinstance(path, str) else path, mime)})


def rooms(o, sid):
    return {r["name"]: r for r in o.get(f"/drm1/{sid}").json()["rooms"]}


def plan_room(o, sid, rid):
    return next(r for r in o.get(f"/roomplan/{sid}").json()["rooms"] if r["id"] == rid)


def test_client_ref_logged():
    r = httpx.post(f"{BASE}/client-errors", json={"ref": "AB12CD34", "url": "/drm1/x/upload", "method": "POST", "status": 502, "page": "/present/x"})
    assert r.json() == {"ok": True, "ref": "AB12CD34"}
    assert db.client_errors.find_one({"ref": "AB12CD34"})["status"] == 502
    assert httpx.post(f"{BASE}/client-errors", json={"ref": "nope"}).json() == {"ok": False}
    db.client_errors.delete_many({"ref": "AB12CD34"})


def test_panel_rooms_chips_guess(fx, o):
    p = o.get(f"/drm1/{fx['vb1']['session']}").json()
    rs = {r["name"]: r for r in p["rooms"]}
    assert "Whole home" in rs and "sofa" in rs["Living room"]["chips"] and "bed" not in rs["Living room"]["chips"] and "bed" in rs["Master bedroom"]["chips"]
    assert p["limits"] == {"image_mb": 15, "pdf_mb": 25, "per_home": 40} and p["can_edit"] is True
    g = lambda **k: o.get("/drm1/guess/category", params=k).json()["category"]  # noqa: E731
    assert g(name="sofa-grey.jpg") == "sofa" and g(name="bed-ref.jpg") == "bed" and g(name="IMG_001.jpg", caption="a wardrobe like this") == "wardrobe"


def test_product_upload_library_and_plan(fx, o):
    sid, D = fx["vb1"]["session"], fx["files"]
    liv = rooms(o, sid)["Living room"]
    t = time.perf_counter()
    r = up(o, sid, f"{D}/sofa-grey.jpg", "product", liv["id"], "uitest grey sofa they love", "sofa", tags="grey,linen")
    assert r.status_code == 200, r.text
    u = r.json()
    pr = plan_room(o, sid, liv["id"])
    assert time.perf_counter() - t < 6  # Q-1997 Must (tiny file)
    sofa = [x for x in pr["products"] if x["category"] == "sofa"]
    assert len(sofa) == 1 and sofa[0]["source"] == "upload" and sofa[0]["label"] == "Your upload" and sofa[0]["replaces"] == "Moonlight curved sofa"
    inv = db.lib1_inventory.find_one({"id": u["lib"]["inv_id"]})
    assert inv["staff"]["category"] == "sofa" and inv["category"] == "sofa" and inv["method"] == "staff" and "Meeting upload" in inv["sources"]
    w = db.woa_lib1.find_one({"inv_id": inv["id"]})
    assert w and w["family"] == "sofas" and w["source"] == "Meeting upload" and {"grey", "linen"} <= set(w["tags"]) and u["lib"]["woa"] == "live"
    a = db.assets.find_one({"id": u["asset_id"]})
    assert a["variants"]["card"]["path"].startswith(("sb://", "fake://")) and "data" not in a  # through the adapter, never Base64
    again = up(o, sid, f"{D}/sofa-grey.jpg", "product", liv["id"], "uitest same picture again", "sofa").json()
    assert again["asset_id"] == u["asset_id"]  # sha dedupe
    pr = plan_room(o, sid, liv["id"])
    sofa = [x for x in pr["products"] if x["category"] == "sofa"]
    assert len(sofa) == 1 and sofa[0]["title"].lower() == "uitest same picture again" and sofa[0]["replaces"].lower() == "uitest grey sofa they love"  # newer wins


def test_remove_undo_keeps_library(fx, o):
    sid = fx["vb1"]["session"]
    u = next(x for x in o.get(f"/drm1/{sid}").json()["uploads"] if x["caption"] == "uitest same picture again")
    r = o.post(f"/drm1/{sid}/uploads/{u['id']}/remove").json()
    assert r["library_kept"] is True
    pr = plan_room(o, sid, u["room_id"])
    assert [x["title"].lower() for x in pr["products"] if x["category"] == "sofa"] == ["uitest grey sofa they love"]
    assert db.woa_lib1.find_one({"inv_id": u["lib"]["inv_id"]})  # the published card stays
    assert o.post(f"/drm1/{sid}/undo", json={"undo_id": r["undo_id"]}).status_code == 200
    assert [x["title"].lower() for x in plan_room(o, sid, u["room_id"])["products"] if x["category"] == "sofa"] == ["uitest same picture again"]


def test_vibe_upload_board_and_room_vibe(fx, o):
    sid, D = fx["vb1"]["session"], fx["files"]
    mb = rooms(o, sid)["Master bedroom"]
    u = up(o, sid, f"{D}/calm-bedroom-mood.jpg", "vibe", mb["id"], "uitest calm bedroom mood", style="minimal-1", tags="calm").json()
    pr = plan_room(o, sid, mb["id"])
    assert pr["vibe"]["key"] == f"board:{u['lib']['board']}" and pr["vibe"]["planner"] == "vb1"
    assert {x["source"] for x in pr["products"]} == {"vibe"} and any(x["category"] == "bed" for x in pr["products"])  # the Minimal look fills the room
    b = db.boards.find_one({"code": u["lib"]["board"]})
    assert b["collection"] == "Meeting upload" and b["style_id"] == "minimal-1" and b["test_only"] is True  # a test board never shows in rows / search (VB1 rule)
    import vb1
    assert vb1._source(b) == "meeting" and vb1.family({"source": "meeting"}) == "meeting" and dict(vb1.FAMILIES)["meeting"] == "From our meetings"
    other = plan_room(o, sid, rooms(o, sid)["Bedroom 2"]["id"])
    assert other["vibe"]["title"].lower() == "uitest moonlight"  # only the room that received the upload changed


def test_pdf_free_reader_and_unreadable(fx, o):
    sid, D = fx["vb1"]["session"], fx["files"]
    liv = rooms(o, sid)["Living room"]
    u = up(o, sid, f"{D}/living-catalogue.pdf", "pdf", liv["id"], "uitest living catalogue").json()
    assert u["status"] == "reading"
    for _ in range(40):
        s = o.get(f"/drm1/{sid}/uploads/{u['id']}/status").json()
        if s["status"] != "reading":
            break
        time.sleep(2)
    assert s["status"] == "review" and s["products"] >= 1
    b = up(o, sid, f"{D}/broken.pdf", "pdf", liv["id"], "uitest broken").json()
    assert b["status"] == "unreadable"
    assert o.get(f"/drm1/{sid}/uploads/{b['id']}/status").json()["message"] == "Couldn't read this PDF — add products by hand"


def test_errors_and_limits(fx, o):
    sid, D = fx["vb1"]["session"], fx["files"]
    liv = rooms(o, sid)["Living room"]["id"]
    r = up(o, sid, f"{D}/lamp.png", "product", liv, "", "pendant")
    assert r.status_code == 400 and r.json()["error"]["message"] == "Add a caption for lamp.png" and r.json()["error"]["reference"]
    r = up(o, sid, b"\xff" * (15 * 1024 * 1024 + 10), "product", liv, "uitest big", "sofa")
    assert r.status_code == 413 and "is too large" in r.json()["error"]["message"]
    n = db.drm1_uploads.count_documents({"family_id": fx["vb1"]["family"], "removed_at": None})
    fill = [{"id": f"uitest-fill-{i}", "family_id": fx["vb1"]["family"], "unit_id": fx["vb1"]["unit"], "removed_at": None, "kind": "product", "at": "2026-12-21"} for i in range(40 - n)]
    db.drm1_uploads.insert_many(fill)
    try:
        r = up(o, sid, f"{D}/lamp.png", "product", liv, "uitest 41st", "pendant")
        assert r.status_code == 400 and r.json()["error"]["message"] == "Up to 40 dream uploads per home — remove one to add more"
    finally:
        db.drm1_uploads.delete_many({"id": {"$regex": "^uitest-fill-"}})


def test_roles(fx):
    sid, D = fx["vb1"]["session"], fx["files"]
    e = client_for("estimator@vvinterio.test")
    p = e.get(f"/drm1/{sid}").json()
    assert p["can_edit"] is False
    assert up(e, sid, f"{D}/lamp.png", "product", "whole", "uitest est", "pendant").status_code == 403
    assert client_for("publisher@vvinterio.test").get(f"/drm1/{sid}").status_code == 403


def test_no_ai_calls(fx):
    assert db.ai_calls.count_documents({"mock": {"$ne": True}}) == fx["ai0"]


def test_openapi(o):
    paths = httpx.get(f"{BASE}/openapi.json").json()["paths"]
    assert {"/api/drm1/{sid}/upload", "/api/drm1/{sid}", "/api/client-errors", "/api/drm1/{sid}/undo"} <= set(paths)


# ---- milestone (b): P10–P17 ----
def wait_review(o, sid, uid, limit=180):
    t = time.perf_counter()
    while time.perf_counter() - t < limit:
        s = o.get(f"/drm1/{sid}/uploads/{uid}/status").json()
        if s["status"] != "reading":
            return s, time.perf_counter() - t
        time.sleep(1.5)
    raise AssertionError("still reading")


def test_fix1_review_sheet_edit_box_add(fx, o):
    sid, D = fx["vb1"]["session"], fx["files"]
    rs = rooms(o, sid)
    liv, din = rs["Living room"], rs["Dining"]
    t0 = time.perf_counter()
    u = up(o, sid, f"{D}/fix1-complex.pdf", "pdf", liv["id"], "uitest FIX1 complex catalogue").json()
    s, _ = wait_review(o, sid, u["id"], limit=600)
    took = time.perf_counter() - t0
    j = db.pdf_jobs.find_one({"id": db.drm1_uploads.find_one({"id": u["id"]})["pdf"]["job_id"]}, {"_id": 0, "created_at": 1, "started_at": 1})
    from datetime import datetime
    queued = (datetime.fromisoformat(j["started_at"]) - datetime.fromisoformat(j["created_at"])).total_seconds() if j.get("started_at") else 0
    print(f"FIX1 complex (8 pages) upload → review sheet: {took:.1f} s (of which {queued:.1f} s waiting behind another PDF in the shared worker)")
    assert s["status"] == "review" and took - queued < 180  # Q-1998 Must ≤ 3 min of reading (a PDF already in the one worker is not this upload's time)
    r = o.get(f"/drm1/{sid}/uploads/{u['id']}/review").json()
    items = [i for g in r["pages"] for i in g["items"]]
    assert len(r["pages"]) >= 6 and len(items) >= 20 and all(g["image"] for g in r["pages"])
    assert sum(1 for i in items if i["category"]) >= 18 and all(i["room_id"] == liv["id"] for i in items)
    assert r["ai"]["state"] is None and db.ai_calls.count_documents({"mock": {"$ne": True}}) == fx["ai0"]  # Read with AI never automatic
    a, b, c = items[0], items[1], items[2]
    assert o.patch(f"/drm1/{sid}/candidates/{a['id']}", json={"title": "uitest Aria lamp", "room_id": din["id"], "category": "table_lamp"}).json()["room_id"] == din["id"]
    assert o.patch(f"/drm1/{sid}/candidates/{b['id']}", json={"on": False}).json()["on"] is False
    assert o.patch(f"/drm1/{sid}/candidates/{a['id']}", json={"category": "nope"}).status_code == 400
    bx = o.post(f"/drm1/{sid}/candidates/{c['id']}/box", json={"box": [0.1, 0.1, 0.5, 0.4]}).json()
    assert bx["pbox"] == [0.1, 0.1, 0.5, 0.4] and bx["undo"] is True
    assert o.post(f"/drm1/{sid}/candidates/{c['id']}/box/undo").json()["pbox"] == c["pbox"]
    assert o.get(f"/drm1/candidates/{c['id']}/thumb").headers["content-type"].startswith("image/")
    add = o.post(f"/drm1/{sid}/uploads/{u['id']}/add", json={"ids": [a["id"], c["id"]]}).json()
    assert [x["title"] for x in add["added"]][0] == "uitest Aria lamp" and add["added"][0]["room"] == "Dining" and not add["refused"]
    assert o.post(f"/drm1/{sid}/uploads/{u['id']}/add", json={"ids": [a["id"]]}).json()["refused"] == [{"id": a["id"], "reason": "Already added"}]
    din_plan = plan_room(o, sid, din["id"])
    assert any(x["source"] == "upload" and x["title"].lower() == "uitest aria lamp" for x in din_plan["products"])
    inv = db.lib1_inventory.find_one({"drm1." + u["id"]: {"$exists": True}, "title": "uitest Aria lamp"})
    assert inv and inv["category"] == "table_lamp" and db.woa_lib1.find_one({"inv_id": inv["id"]})
    pages = o.get(f"/drm1/{sid}/uploads/{u['id']}/pages").json()["pages"]  # P16: the in-app viewer / TV mirror get page pictures
    assert len(pages) == len(r["pages"]) and all(p["asset_id"] and "· p." in p["title"] for p in pages)


def test_studio_from_meetings_recategorise_hide_undo(fx, o):
    sid, D = fx["vb1"]["session"], fx["files"]
    u = up(o, sid, f"{D}/lamp.png", "product", rooms(o, sid)["Living room"]["id"], "uitest brass lamp", "table_lamp").json()
    iid = u["lib"]["inv_id"]
    assert client_for("consultant@vvinterio.test").get("/drm1/studio/items").status_code == 403
    it = next(x for x in o.get("/drm1/studio/items").json()["items"] if x["id"] == iid)
    assert it["category"] == "table_lamp" and it["woa"] is True and it["from"] == "uitest brass lamp"
    r = o.post(f"/drm1/studio/items/{iid}", json={"category": "floor_lamp", "title": "uitest brass floor lamp"}).json()
    w = db.woa_lib1.find_one({"inv_id": iid}) or db.woa_lib1_waiting.find_one({"inv_id": iid})
    import woa_lib1
    assert w["family"] == woa_lib1.family_of("floor_lamp")[0] and w["title"].lower() == "uitest brass floor lamp"
    h = o.post(f"/drm1/studio/items/{iid}", json={"hidden": True}).json()
    assert not db.woa_lib1.find_one({"inv_id": iid}) and not db.woa_lib1_waiting.find_one({"inv_id": iid})
    o.post("/drm1/studio/changes/undo", json={"undo_id": h["undo_id"]})
    assert db.woa_lib1.find_one({"inv_id": iid}) or db.woa_lib1_waiting.find_one({"inv_id": iid})
    o.post("/drm1/studio/changes/undo", json={"undo_id": r["undo_id"]})
    assert db.lib1_inventory.find_one({"id": iid})["category"] == "table_lamp"
    assert o.post("/drm1/studio/changes/undo", json={"undo_id": r["undo_id"]}).status_code == 404


def test_vibe_cache_invalidates_on_any_boards_write(fx, o):
    """A board written / removed in ANOTHER process (here: this test's pymongo) opens or says 'This vibe was removed' at once — no 2-minute timer."""
    codes = [b["code"] for s in o.get("/vb1/boards").json()["sections"] for b in s["boards"]]  # warms the cache too
    src = next(b for b in db.boards.find({"code": {"$in": codes}, "collection": "Board library"}, {"_id": 0}).sort("code", 1))
    code = "DRMCACHE1"
    own = [{"role": "Base", "name": "Cache grey", "hex": "#0A0B0C"}]  # its own title + colours: never merged / collapsed into the source vibe (that was order-dependent)
    db.boards.delete_many({"id": "drm1-cache-check"})
    db.boards.insert_one({**src, "id": "drm1-cache-check", "code": code, "name": "Cache check vibe", "style": "Cache check vibe", "roles": own, "mb23_palette": own,
                          "collection": "Meeting upload", "source": "Meeting upload"})
    try:
        assert o.get(f"/vb1/boards/{code}").status_code == 200
    finally:
        db.boards.delete_many({"id": "drm1-cache-check"})
    r = o.get(f"/vb1/boards/{code}")
    assert r.status_code == 404 and r.json()["error"]["code"] == "vibe_removed" and r.json()["error"]["message"] == "This vibe was removed"


def test_tv_mirrors_opened_upload_masked(fx, o):
    sid, D = fx["vb1"]["session"], fx["files"]
    u = up(o, sid, f"{D}/bed-ref.jpg", "product", rooms(o, sid)["Master bedroom"]["id"], "uitest bed like this, budget ₹45,000", "bed").json()
    code = o.post(f"/present/{sid}/tv").json()["code"]
    tok = httpx.post(f"{BASE}/public/tv/claim", json={"code": code}).json()["token"]
    try:
        t = time.perf_counter()
        o.patch(f"/present/{sid}", json={"viewer": {"asset_id": u["asset_id"], "caption": u["caption"], "key": f"drm1:{u['id']}"}})
        while True:
            s = httpx.get(f"{BASE}/public/tv/state", params={"token": tok}).json()
            if (s.get("viewer") or {}).get("asset_id") == u["asset_id"] or time.perf_counter() - t > 5:
                break
            time.sleep(0.2)
        took = time.perf_counter() - t
        print(f"TV mirror of an opened upload: {took:.2f} s")
        assert s["viewer"]["asset_id"] == u["asset_id"] and took <= 2  # REQ-2420
        assert "45,000" not in json.dumps(s) and "₹" not in json.dumps(s) and "(amount discussed)" in s["viewer"]["caption"]
        assert httpx.get(f"{BASE}/public/tv/media/{u['asset_id']}/large", params={"token": tok}).status_code in (200, 404)
    finally:
        o.patch(f"/present/{sid}", json={"viewer": {}})
        o.post(f"/present/{sid}/tv/end")


def test_p0_browser_ref_on_envelope_less_502(fx):
    """P0 in the browser: the panel's request is routed to a bare 502 (no {error:{reference}}) → the message carries a client Ref, logged with URL + status."""
    import glob
    from conftest import PW
    from playwright.sync_api import sync_playwright
    url = __import__("dotenv").dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"]
    shell = sorted(glob.glob("/pw-browsers/chromium_headless_shell-*/chrome-headless-shell-linux-*/chrome-headless-shell"))[-1]
    sid = fx["vb1"]["session"]
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=shell)
        pg = b.new_page(viewport={"width": 1280, "height": 900})
        pg.goto(f"{url}/present/{sid}")
        pg.fill('[data-testid="signin-email-input"]', "owner@vvinterio.test")
        pg.fill('[data-testid="signin-password-input"]', PW)
        pg.press('[data-testid="signin-password-input"]', "Enter")
        pg.wait_for_selector('[data-testid="signin-form"]', state="detached", timeout=30000)
        pg.route(f"**/api/drm1/{sid}", lambda r: r.fulfill(status=502, content_type="text/html", body="<html>502 Bad Gateway</html>"))
        pg.goto(f"{url}/present/{sid}")
        pg.wait_for_selector('[data-testid="present-chapters"]', timeout=30000)
        pg.click('[data-testid="present-chapters-customise"]')
        el = pg.wait_for_selector('[data-testid="drm1-load-error"]', timeout=30000)
        msg = el.inner_text()
        el.scroll_into_view_if_needed()
        pg.screenshot(path="/app/memory/product/drm1/shots/b_p0_client_ref_502.jpeg", type="jpeg", quality=55)
        b.close()
    import re
    ref = re.search(r"Ref ([0-9A-F]{8})", msg)
    assert ref and "(502)" in msg, msg
    for _ in range(20):
        row = db.client_errors.find_one({"ref": ref.group(1)})
        if row:
            break
        time.sleep(0.25)
    assert row and row["status"] == 502 and row["url"] == f"/drm1/{sid}" and row["method"] == "GET" and row["page"].endswith(sid)
    db.client_errors.delete_many({"ref": ref.group(1)})


def test_storage_fault_message(fx, monkeypatch):
    """P20: a storage fault → "Couldn't upload <name> — try again" (the API envelope adds the Ref); nothing half-made."""
    import asyncio
    import io as _io
    import drm1
    import media
    from core import AppError
    from starlette.datastructures import Headers, UploadFile

    def boom(*a, **k):
        raise RuntimeError("Supabase is not answering")
    monkeypatch.setattr(media, "make_asset", boom)
    data = open(f"{fx['files']}/lamp.png", "rb").read() + b"x"  # a new sha, so no dedupe hit
    f = UploadFile(_io.BytesIO(data), filename="lamp-new.png", headers=Headers({"content-type": "image/png"}))
    rid = next(r["id"] for r in asyncio.run(drm1.rooms_of(fx["vb1"]["family"], fx["vb1"]["unit"])) if r["name"] == "Living room")
    n0 = db.card1_selections.count_documents({"family_id": fx["vb1"]["family"], "drm1": {"$exists": True}})
    with pytest.raises(AppError) as e:
        asyncio.run(drm1.upload(fx["vb1"]["session"], f, "product", "uitest lamp", "", rid, "table_lamp", "", {"name": "Owner test", "role": "Owner"}))
    assert e.value.status == 502 and e.value.message == "Couldn't upload lamp-new.png — try again"
    assert db.card1_selections.count_documents({"family_id": fx["vb1"]["family"], "drm1": {"$exists": True}}) == n0


def test_book_room_pages_vibe_and_from_your_pdf(fx, o):
    """P18/P19: uploads print on their room page in their category with picture, title and caption (amounts masked); the uploaded vibe is the room's vibe
    picture; each PDF gets a "From your PDF" note (title · room · category · page); raw PDF pages never print; stored versions untouched."""
    import fitz
    standing()
    sid, D = fx["vb1"]["session"], fx["files"]
    rs = rooms(o, sid)
    up(o, sid, f"{D}/lamp.png", "product", rs["Dining"]["id"], "uitest brass lamp from their old flat, about ₹12,000", "table_lamp")
    up(o, sid, f"{D}/calm-bedroom-mood.jpg", "vibe", rs["Master bedroom"]["id"], "uitest calm bedroom mood", style="minimal-1")
    u = up(o, sid, f"{D}/living-catalogue.pdf", "pdf", rs["Living room"]["id"], "uitest living catalogue").json()
    wait_review(o, sid, u["id"])
    r = o.get(f"/drm1/{sid}/uploads/{u['id']}/review").json()
    o.post(f"/drm1/{sid}/uploads/{u['id']}/add", json={"ids": [i["id"] for g in r["pages"] for i in g["items"] if i["category"]]})
    pages = o.get(f"/book2/{sid}/book").json()["pages"]
    din = next(p for p in pages if p["kind"] == "selections" and p["title"] == "Dining")
    lamp = next(i for i in din["items"] if "brass lamp" in i["title"].lower())
    assert lamp["asset_id"] and "Your upload" in lamp["label"] and lamp["details"] == "uitest brass lamp from their old flat, about (amount discussed)"
    vibe = next(p for p in pages if p["kind"] == "loved" and p["title"].endswith("Master bedroom"))
    assert "calm bedroom mood" in json.dumps(vibe).lower()
    liv = next(p for p in pages if p["kind"] == "selections" and p["title"] == "Living room")
    assert any((i.get("details") or "").startswith("From your PDF “uitest living catalogue” · p.") for i in liv["items"])
    note = next(p for p in pages if p["kind"] == "notes" and p["title"].startswith("From your PDF"))
    assert note["points"] and all(" · p." in x for x in note["points"])
    t = " ".join(" ".join(p.get_text() for p in fitz.open(stream=o.get(f"/book2/{sid}/draft.pdf").content, filetype="pdf")).split())
    assert "From your PDF" in t and "(amount discussed)" in t and "₹" not in t and "12,000" not in t and "Living collection" not in t  # raw page text never reprinted
    snap = json.load(open("/app/memory/product/drm1/snap_p1.json"))["versions"]
    now = {v["id"]: v.get("pdf_sha256") for v in db.pre5_versions.find({"id": {"$in": list(snap)}}, {"_id": 0, "id": 1, "pdf_sha256": 1})}
    gone = set(snap) - set(now)
    assert all(g.startswith("vvc1v") for g in gone), gone  # REL3: only VVC1 test-fixture versions may be gone (dropped with their fixture)
    assert now == {k: v for k, v in snap.items() if k not in gone}


def test_fresh_start_group_a_clears_uploads_keeps_library():
    import fresh1
    a = dict(fresh1.GROUP["customers"][4])
    assert "drm1_uploads" in a and "drm1_undo" in a and "drm1_uploads" in fresh1.FAMILY_COLLS and "drm1_uploads" in fresh1.UNIT_COLLS
    assert not any(c in ("lib1_inventory", "woa_lib1", "boards") for g in fresh1.GROUPS if g[0] == "customers" for c, _ in g[4])  # library content stays


def test_browser_viewer_shows_caption_and_tags(fx, o):
    """Retest iteration_146 DRM1-VIEWER-CAPTION: a saved upload opens in card-viewer with its caption (amounts masked) and "Your upload · tags"; the TV caption matches."""
    import glob
    from conftest import PW
    from playwright.sync_api import sync_playwright
    standing()
    sid, D = fx["vb1"]["session"], fx["files"]
    up(o, sid, f"{D}/sofa-grey.jpg", "product", rooms(o, sid)["Living room"]["id"], "uitest grey sofa, budget ₹45,000", "sofa", tags="grey,linen")
    url = __import__("dotenv").dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"]
    shell = sorted(glob.glob("/pw-browsers/chromium_headless_shell-*/chrome-headless-shell-linux-*/chrome-headless-shell"))[-1]
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=shell)
        pg = b.new_page(viewport={"width": 1280, "height": 900})
        pg.goto(f"{url}/present/{sid}")
        pg.fill('[data-testid="signin-email-input"]', "owner@vvinterio.test")
        pg.fill('[data-testid="signin-password-input"]', PW)
        pg.press('[data-testid="signin-password-input"]', "Enter")
        pg.wait_for_selector('[data-testid="signin-form"]', state="detached", timeout=30000)
        pg.goto(f"{url}/present/{sid}")
        pg.wait_for_selector('[data-testid="present-chapters"]', timeout=30000)
        pg.click('[data-testid="present-chapters-customise"]')
        pg.click('[data-testid^="drm1-upload-open-"]', timeout=30000)
        pg.wait_for_selector('[data-testid="card-viewer-text"]', timeout=10000)
        desc, credit, title = (pg.inner_text(f'[data-testid="card-viewer-{k}"]') for k in ("description", "credit", "title"))
        pg.screenshot(path="/app/memory/product/drm1/shots/r146_viewer_caption.jpeg", type="jpeg", quality=55)
        b.close()
    assert desc == "uitest grey sofa, budget (amount discussed)" and credit == "Your upload · grey · linen" and title == "Sofa · Living room"
    tv = db.present_sessions.find_one({"id": sid}, {"_id": 0, "viewer": 1})["viewer"]
    assert tv["caption"] == desc  # the TV shows the same caption
    o.patch(f"/present/{sid}", json={"viewer": {}})


def test_woa_loads_for_a_flat_without_type(o, fx):
    """Retest iteration_146: /woa/items for a family whose flat has no flat type → 200 with all rooms and a quiet note (never a 400 / endless spinner)."""
    r = o.get("/woa/items", params={"family_id": fx["vb1"]["family"], "limit": 3})
    assert r.status_code == 200 and r.json()["count"] > 0 and r.json()["note"] == "This flat has no type yet — showing all rooms"
    k = r.json()["items"][0]["key"]
    assert o.get(f"/woa/items/{k}", params={"family_id": fx["vb1"]["family"]}).status_code == 200


def test_upload_of_a_file_once_in_the_fake_store_gets_a_working_picture(fx, o):
    """root iteration_147: SHA dedupe never reuses an asset whose files are swept fake:// test files — the upload is stored fresh (same id, repaired)."""
    sid, D = fx["vb1"]["session"], fx["files"]
    liv = rooms(o, sid)["Living room"]
    a = up(o, sid, f"{D}/lamp.png", "product", liv["id"], "uitest lamp once in the fake store", "table_lamp").json()
    aid = a["asset_id"]
    swept = {k: {"path": f"fake://supabase/tscheck/swept/{aid}/{k}.webp", "w": 10, "h": 10} for k in ("original", "card", "thumb", "large")}
    db.assets.update_one({"id": aid}, {"$set": {"variants": swept}})  # its blobs were swept
    b = up(o, sid, f"{D}/lamp.png", "product", liv["id"], "uitest lamp uploaded again", "table_lamp").json()
    assert b["asset_id"] == aid
    v = db.assets.find_one({"id": aid}, {"_id": 0, "variants": 1})["variants"]
    assert "swept" not in json.dumps(v)
    assert o.get(f"/media/{aid}/original").status_code == 200
    t = time.perf_counter()
    while o.get(f"/media/{aid}/card").status_code != 200 and time.perf_counter() - t < 15:  # card follows in the background
        time.sleep(0.3)
    assert o.get(f"/media/{aid}/card").status_code == 200


def test_fake_sweep_repoints_or_marks_gone_in_a_throwaway_db():
    import fakesweep
    from pymongo import MongoClient
    cli = MongoClient(os.environ["MONGO_URL"])
    t = cli["vvtest_fakesweep"]
    cli.drop_database("vvtest_fakesweep")
    try:
        f = {k: {"path": f"fake://supabase/tscheck/swept/x/{k}.webp"} for k in ("card", "thumb")}
        t.assets.insert_many([{"id": "a-fake", "sha256": "s1", "variants": f}, {"id": "a-real", "sha256": "s1", "variants": {"card": {"path": "sb://vv-assets/x/card.webp"}}},
                              {"id": "b-fake", "sha256": "s2", "variants": f}])
        t.lib1_inventory.insert_many([{"id": "s2", "assets": ["b-fake"], "path": f["card"]["path"], "owned": True}])
        t.family_docs.insert_one({"id": "d1", "file": {"path": "fake://supabase/tscheck/swept/doc.pdf"}})
        t.store_files.insert_one({"path": "fake://supabase/tscheck/swept/doc.pdf"})
        rep = fakesweep.neutralise(t)
        assert rep["assets_repointed"] == 1 and rep["assets_gone"] == 1 and rep["inventory_hidden"] == 1 and rep["store_files_deleted"] == 1
        assert t.assets.find_one({"id": "a-fake"})["variants"]["card"]["path"].startswith("sb://")
        assert t.assets.find_one({"id": "b-fake"})["gone"] is True and t.lib1_inventory.find_one({"id": "s2"})["owned"] is False
        assert t.family_docs.find_one({"id": "d1"})["file"]["path"] is None
        assert fakesweep.remaining(t) == {}
    finally:
        cli.drop_database("vvtest_fakesweep")
