"""NOTE1 pockets 1–12 API: numbered notes per room (+ Whole home) and Remarks, stored apart from the p7 Remarks text (shown as point 1, never
written), Undo 10 s, 'changed by X' notice, the Estimator reads only, the TV never shows notes. Standing fixture restored before and after."""
import json
import os
import sys

import httpx
import pytest
from playwright.sync_api import sync_playwright

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import uitest_note1_fixture as fxm
from conftest import BASE, PW, client_for
from uitest_card1_fixture import db
SERIAL = "meet3"  # REL3: shares a live setting with other modules (see conftest.serial_shared_state)


@pytest.fixture(scope="module")
def fx():
    f = fxm.standing()
    yield f
    db.book2_options.delete_many({"family_id": {"$in": [f["vb1"]["family"], f["older"]["family"]]}})
    fxm.standing()


@pytest.fixture(scope="module")
def o():
    return client_for("owner@vvinterio.test")


def p7(fx):
    o = fx["older"]
    return ((db.projects.find_one({"id": o["family"]}, {"_id": 0, "sels": 1})["sels"]).get(o["unit"]) or {}).get("remarks")


def test_rooms_in_plan_order_plus_whole_home(o, fx):
    d = o.get(f"/note1/{fx['vb1']['session']}").json()
    names = [r["name"] for r in d["rooms"]]
    plan = [r["name"] for r in o.get(f"/roomplan/{fx['vb1']['session']}").json()["rooms"]]
    assert names == plan + ["Whole home"] and all(r["points"] == [] for r in d["rooms"]) and d["can_edit"]


def test_save_numbered_notes_undo_and_notice(o, fx):
    sid = fx["vb1"]["session"]
    room = o.get(f"/note1/{sid}").json()["rooms"][0]["id"]
    r = o.put(f"/note1/{sid}/{room}", json={"points": [" Keep the sofa wall plain ", "", "Rug under the coffee table only"], "base_rev": 0}).json()
    assert r["points"] == ["Keep the sofa wall plain", "Rug under the coffee table only"] and r["rev"] == 1 and r["notice"] is None
    fd = client_for("frontdesk@vvinterio.test")
    r2 = fd.put(f"/note1/{sid}/{room}", json={"points": ["Warm lights"], "base_rev": 0}).json()  # started before the owner's save
    assert r2["notice"] and "Changed by" in r2["notice"] and r2["rev"] == 2
    u = fd.post(f"/note1/{sid}/undo", json={"undo_id": r2["undo_id"]}).json()
    assert u["points"] == ["Keep the sofa wall plain", "Rug under the coffee table only"]
    assert o.get(f"/note1/{sid}").json()["rooms"][0]["points"] == u["points"]
    assert o.put(f"/note1/{sid}/not-a-room", json={"points": ["x"]}).status_code == 404


def test_older_family_p7_remark_is_point_1_and_never_written(o, fx):
    sid = fx["older"]["session"]
    d = o.get(f"/note1/{sid}").json()
    assert d["remarks"]["points"] == [fxm.OLD_REMARK] and d["remarks"]["legacy"] and d["has_legacy_remarks"]
    r = o.put(f"/note1/{sid}/remarks", json={"points": [fxm.OLD_REMARK, "Parents visit in March — keep the guest room ready"]}).json()
    assert len(r["points"]) == 2
    assert p7(fx) == fxm.OLD_REMARK  # the p7 field is untouched
    d = o.get(f"/note1/{sid}").json()
    assert d["remarks"]["points"][1].startswith("Parents visit") and not d["remarks"].get("legacy")


def test_estimator_reads_only(o, fx):
    e = client_for("estimator@vvinterio.test")
    sid = fx["vb1"]["session"]
    d = e.get(f"/note1/{sid}")
    assert d.status_code == 200 and d.json()["can_edit"] is False
    assert e.put(f"/note1/{sid}/whole", json={"points": ["x"]}).status_code == 403


def test_tv_never_shows_notes(o, fx):
    sid = fx["vb1"]["session"]
    o.put(f"/note1/{sid}/whole", json={"points": ["SECRET-NOTE-1"]})
    code = o.post(f"/present/{sid}/tv").json()["code"]
    tok = o.post("/public/tv/claim", json={"code": code}).json()["token"]
    try:
        for ch in ("review", "indesign", "heart"):
            o.patch(f"/present/{sid}", json={"chapter": ch})
            assert "SECRET-NOTE-1" not in json.dumps(o.get("/public/tv/state", params={"token": tok}).json())
    finally:
        o.post(f"/present/{sid}/tv/end")


def test_openapi(o):
    assert {"/api/note1/{sid}", "/api/note1/{sid}/{key}", "/api/note1/{sid}/undo"} <= set(o.get("/openapi.json").json()["paths"])


# ---- NOTE1 book (P16–P21): room block, overflow, Whole home, Remarks, options, TV, prices, versions ----
LONG = "keep the window seat low, deep and cushioned in a warm linen; the TV wall stays calm with closed storage below."


def pdf_text(data):
    import fitz
    return " ".join(" ".join(p.get_text() for p in fitz.open(stream=data, filetype="pdf")).split())


def vv_book(o, sid):
    r = o.get(f"/book2/{sid}/book")
    assert r.status_code == 200, r.text
    return r.json()["pages"]


def test_no_notes_same_book(fx, o):
    fxm.standing()
    pages = vv_book(o, fx["vb1"]["session"])
    assert not [p for p in pages if p["kind"] in ("notes", "remarks") or p.get("notes")]


def test_room_block_overflow_whole_remarks(fx, o):
    sid = fx["vb1"]["session"]
    rooms = o.get(f"/note1/{sid}").json()["rooms"]
    liv, din = rooms[0], rooms[1]
    pts = [f"Living note {i}: {LONG}" for i in range(1, 23)]
    for key, body in ((liv["id"], pts), (din["id"], ["Six seats, round table", "Pendant 750 mm above the top"]), ("whole", ["Warm 2700K everywhere"]),
                      ("remarks", ["Deliver the kitchen first", "Parents visit in March"])):
        assert o.put(f"/note1/{sid}/{key}", json={"points": body}).status_code == 200
    pages = vv_book(o, sid)
    first = next(p for p in pages if p["kind"] == "selections" and p["title"] == liv["name"])
    assert first["notes"] == pts[:len(first["notes"])] and first["notes_more"] is True
    over = [p for p in pages if p["kind"] == "notes" and p["title"].startswith(f"Notes · {liv['name']}")]
    assert over and over[0]["start"] == len(first["notes"]) + 1
    assert sum(len(p["points"]) for p in over) + len(first["notes"]) == 22  # every point printed once, whole
    assert pages.index(over[0]) == pages.index(first) + 1
    dn = next(p for p in pages if p["kind"] == "selections" and p["title"] == din["name"])
    assert dn["notes"] == ["Six seats, round table", "Pendant 750 mm above the top"] and not dn.get("notes_more")
    assert [p["points"] for p in pages if p["title"] == "Notes · Whole home"] == [["Warm 2700K everywhere"]]
    rem = [p for p in pages if p["kind"] == "remarks"]
    assert rem and rem[0]["points"] == ["Deliver the kitchen first", "Parents visit in March"] and pages[-1]["kind"] == "closing"
    r = o.get(f"/book2/{sid}/draft.pdf")
    t = pdf_text(r.content)
    assert "Notes · Living room" in t and "Living note 22" in t and "Remarks" in t and "Parents visit in March" in t
    assert "₹" not in t


def test_options_toggle(fx, o):
    fid, uid, sid = fx["vb1"]["family"], fx["vb1"]["unit"], fx["vb1"]["session"]
    opt = o.get(f"/book2/options/{fid}", params={"unit_id": uid}).json()
    assert opt["chapters"]["notes"] is True and opt["chapters"]["remarks"] is True
    assert o.put(f"/book2/options/{fid}", json={"unit_id": uid, "chapters": {"notes": False, "remarks": False}}).status_code == 200
    pages = vv_book(o, sid)
    assert not [p for p in pages if p["kind"] in ("notes", "remarks") or p.get("notes")]
    o.put(f"/book2/options/{fid}", json={"unit_id": uid, "chapters": {}})
    assert [p for p in vv_book(o, sid) if p["kind"] == "remarks"]


@pytest.mark.usefixtures("pdf_in_meeting_on")
@pytest.mark.usefixtures("pdf_in_meeting_on")
def test_tv_book_never_shows_notes(fx, o):
    sid = fx["vb1"]["session"]
    pages = vv_book(o, sid)
    n_notes = next(p["n"] for p in pages if p["kind"] == "notes")
    n_room = next(p["n"] for p in pages if p.get("notes"))
    code = o.post(f"/present/{sid}/tv").json()["code"]
    tok = httpx.post(f"{BASE}/public/tv/claim", json={"code": code}).json()["token"]
    try:
        for n in (n_room, n_notes, pages[-2]["n"]):
            db.present_sessions.update_one({"id": sid}, {"$set": {"chapter": "review", "focus": {"book_page": n, "book_draft": True}}})
            b = httpx.get(f"{BASE}/public/tv/state", params={"token": tok}).json()
            s = json.dumps(b)
            assert "Living note" not in s and "Parents visit" not in s and "Warm 2700K" not in s, n
            assert b["book"]["kind"] not in ("notes", "remarks")
    finally:
        o.post(f"/present/{sid}/tv/end")
        db.present_sessions.update_one({"id": sid}, {"$unset": {"focus": ""}})


def test_amounts_saved_as_typed_masked_in_book(fx, o):
    sid, typed = fx["vb1"]["session"], ["Budget for kitchen ₹2L", "Sofa 45,000/-", "Low-cost tiles are fine"]
    r = o.put(f"/note1/{sid}/remarks", json={"points": typed})
    assert r.status_code == 200 and r.json()["points"] == typed  # never refused
    assert db.sum_notes.find_one({"family_id": fx["vb1"]["family"], "key": "remarks"})["points"] == typed  # stored exactly as typed
    assert o.get(f"/note1/{sid}").json()["remarks"]["points"] == typed  # the editor shows what was typed
    rem = [p for p in vv_book(o, sid) if p["kind"] == "remarks"][0]["points"]
    assert rem == ["Budget for kitchen (amount discussed)", "Sofa (amount discussed)", "Low-cost tiles are fine"]
    t = pdf_text(o.get(f"/book2/{sid}/draft.pdf").content)
    assert "Budget for kitchen (amount discussed)" in t and "₹" not in t and "45,000" not in t and "Low-cost tiles are fine" in t


def test_older_book(fx, o):
    od = fx["older"]
    assert o.put(f"/note1/{od['session']}/remarks", json={"points": []}).status_code == 200
    db.sum_notes.delete_many({"family_id": od["family"], "unit_id": od["unit"]})
    b = o.get(f"/book/families/{od['family']}", params={"unit_id": od["unit"]}).json()["pages"]
    assert [p["points"] for p in b if p["kind"] == "remarks"] == [[fx["old_remark"]]]  # the p7 text is point 1
    rooms = o.get(f"/note1/{od['session']}").json()["rooms"]
    wash = next(r for r in rooms if "washroom" in r["name"].lower())
    assert o.put(f"/note1/{od['session']}/{wash['id']}", json={"points": ["Matte black fittings"]}).status_code == 200
    b = o.get(f"/book/families/{od['family']}", params={"unit_id": od["unit"]}).json()["pages"]
    assert next(p for p in b if p["kind"] == "room" and p["title"] == wash["name"])["notes"] == ["Matte black fittings"]
    assert db.projects.find_one({"id": od["family"]})["sels"][od["unit"]]["remarks"] == fx["old_remark"]  # never written
    t = pdf_text(o.get(f"/book/families/{od['family']}/pdf", params={"unit_id": od["unit"]}).content)
    assert "Matte black fittings" in t and "parents visit in March" in t


def test_versions_untouched(fx):
    snap = json.load(open("/app/memory/product/note1/snap_p1.json"))["versions"]  # pocket-1 snapshot: every confirmed version's PDF sha
    now = {v["id"]: v.get("pdf_sha256") for v in db.pre5_versions.find({"id": {"$in": list(snap)}}, {"_id": 0, "id": 1, "pdf_sha256": 1})}
    gone = set(snap) - set(now)
    assert all(g.startswith("vvc1v") for g in gone), gone  # REL3: only VVC1 test-fixture versions may be gone (dropped with their fixture)
    assert now == {k: v for k, v in snap.items() if k not in gone}  # every remaining version's PDF is byte-identical


# ---- NOTE1 P9: a chapter switch never loses typed notes (browser) ----
SHELL = next(iter(sorted(__import__("glob").glob("/pw-browsers/chromium_headless_shell-*/chrome-headless-shell-linux-*/chrome-headless-shell"))), None)  # the installed browser; no download
URL = __import__("dotenv").dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"]
TEXT = "uitest draft: keep the window seat"


def test_chapter_switch_keeps_draft(fx):
    fxm.standing()
    sid = fx["vb1"]["session"]
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=SHELL)
        pg = b.new_page(viewport={"width": 1280, "height": 900})
        pg.goto(f"{URL}/present/{sid}")
        pg.fill('[data-testid="signin-email-input"]', "owner@vvinterio.test")
        pg.fill('[data-testid="signin-password-input"]', PW)
        pg.press('[data-testid="signin-password-input"]', "Enter")
        pg.wait_for_selector('[data-testid="signin-form"]', state="detached", timeout=30000)
        pg.goto(f"{URL}/present/{sid}")
        pg.wait_for_selector('[data-testid="note1-summary"]', timeout=30000)
        room = pg.locator('[data-testid^="note1-room-toggle-"]').first.get_attribute("data-testid").replace("note1-room-toggle-", "")
        box = pg.locator(f'[data-testid="note1-list-{room}-input-1"]')
        box.fill(TEXT)
        pg.wait_for_selector(f'[data-testid="note1-room-dirty-{room}"]')
        pg.click('[data-testid="present-chapters-flat"]')
        toast = pg.get_by_text("notes?", exact=False)
        toast.wait_for(timeout=10000)
        pg.wait_for_timeout(13000)  # longer than the old 12 s toast: it must still be there
        assert toast.is_visible()
        assert pg.get_by_role("button", name="Save").first.is_visible()
        pg.click('[data-testid="present-chapters-review"]')
        pg.wait_for_selector('[data-testid="note1-summary"]', timeout=30000)
        assert pg.locator(f'[data-testid="note1-list-{room}-input-1"]').input_value() == TEXT
        assert pg.locator(f'[data-testid="note1-room-dirty-{room}"]').is_visible()
        b.close()
