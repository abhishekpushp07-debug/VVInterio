"""QA iteration (phase 20 BOOK2): completeness, no-leak, confirm prompt, older-unchanged. Uses its own fixture copy."""
import hashlib
import json
import os
import sys
import time

import pytest
from hj3_lock import hj3_serial  # noqa: F401,E402  (HJ3 tests heart the older family briefly)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import client_for  # noqa: E402
from uitest_book2_fixture import drop, make  # noqa: E402
from uitest_card1_fixture import db  # noqa: E402
from book2_snapshot import sha_live  # noqa: E402,F401  (kept for other BOOK2 checks)
SERIAL = "meet3"  # REL3: shares a live setting with other modules (see conftest.serial_shared_state)

NAME = "tscheck-book2-qa"


@pytest.fixture(scope="module")
def fx():
    d = make(NAME)
    yield {"o": client_for("owner@vvinterio.test"), "d": d}
    drop(NAME)


def hearts(h):
    out = []
    for r in h["rooms"]:
        for k in ("looks", "patterns", "products", "picks", "jewels"):
            for x in r.get(k) or []:
                if isinstance(x, dict) and x.get("state") == "picked" and x.get("asset_id"):
                    out.append((r["name"], x["asset_id"], x.get("title")))
    return out


def test_complete_every_heart_in_room_section(fx):
    o, sid = fx["o"], fx["d"]["vv_a"]["session"]
    h = o.get(f"/hrt1/{sid}/heart").json()
    b = o.get(f"/book2/{sid}/book").json()
    hs = hearts(h)
    assert len(hs) >= 20, len(hs)
    missing = []
    for room, aid, title in hs:
        ids = {i.get("asset_id") for p in b["pages"] if room in p.get("title", "")
               for i in (p.get("items") or []) + (p.get("hearts") or [])}
        if aid not in ids:
            missing.append((room, title))
    assert not missing, missing


def test_draft_no_leak_and_not_versioned(fx):
    o, sid, fid = fx["o"], fx["d"]["vv_a"]["session"], fx["d"]["vv_a"]["family"]
    nv = db.pre5_versions.count_documents({"family_id": fid})
    t = time.time()
    r = o.get(f"/book2/{sid}/draft.pdf", timeout=120)
    assert r.status_code == 200 and r.content[:4] == b"%PDF" and time.time() - t <= 30
    o.get(f"/book2/{sid}/book")
    assert db.pre5_versions.count_documents({"family_id": fid}) == nv
    s = o.post(f"/families/{fid}/shares", json={})
    if s.status_code in (200, 201):
        tok = s.json().get("token") or (s.json().get("share") or {}).get("token")
        if tok:
            pb = o.get(f"/public/share/{tok}/book")
            assert "Draft ·" not in pb.text, pb.text[:300]


def test_confirm_prompt_then_rich_version_sha(fx):
    o, sid, fid = fx["o"], fx["d"]["vv_a"]["session"], fx["d"]["vv_a"]["family"]
    r0 = o.post(f"/card1/{sid}/confirm", json={})
    print("no-anyway:", r0.status_code, r0.text[:300])
    r = o.post(f"/card1/{sid}/confirm", json={"anyway": True})
    assert r.status_code == 200, r.text
    n = r.json()["version"]["n"]
    v = o.get(f"/card1/{sid}/versions/{n}").json()
    assert "Draft ·" not in json.dumps(v) and v["pages"][1]["kind"] == "home"
    doc = db.pre5_versions.find_one({"family_id": fid, "n": n})
    if doc.get("meet3"):  # MEET3: Confirm stores no PDF; the profile's Confirmed selections makes it from the frozen version
        assert doc["pdf_path"] is None and o.get(f"/card1/{sid}/versions/{n}/pdf").status_code == 404
        return
    pdf = o.get(f"/card1/{sid}/versions/{n}/pdf").content
    assert pdf[:4] == b"%PDF" and hashlib.sha256(pdf).hexdigest() == doc["pdf_sha256"]


SNAP_DATE = "20 December 2026"  # the cover date printed when sha_before.json was taken (20 Dec 2026, 03:11 UTC = 08:41 IST)


def test_older_books_unchanged_vs_sha_before(fx):
    """Older books are rebuilt on request and their cover carries the build date (IST); compared with the cover date pinned to the snapshot's."""
    import subprocess
    sb = json.load(open("/app/memory/product/book2/sha_before_rel3.json"))["older_books"]  # REL3: re-based after LIVE1 jewel pages + LIVE2 logo (rebuilt on request, not frozen)
    fids = [fid for fid, want in list(sb.items())[:15] if isinstance(want, str)]
    run = [sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "book2_pinned.py"), SNAP_DATE, ",".join(fids)]
    got = json.loads(subprocess.run(run + ["no-note1"], capture_output=True, text=True, timeout=280).stdout.strip().splitlines()[-1])  # REL2: a rebuilt uitest family is absent
    bad = [(fid, got[fid]) for fid in got if got[fid] != sb[fid]]
    print("checked", len(got))
    assert got and not bad, bad  # NOTE1 left out → every older book byte-identical
    on = json.loads(subprocess.run(run, capture_output=True, text=True, timeout=280).stdout.strip().splitlines()[-1])
    p7 = {fid for fid in on if any((v or {}).get("remarks") for v in ((db.projects.find_one({"id": fid}, {"sels": 1}) or {}).get("sels") or {}).values())}
    assert {fid for fid in on if on[fid] != sb[fid]} <= p7  # NOTE1 on: only books with a p7 Remarks text change (they gain the Remarks page)


def test_cover_date_is_today_in_ist():
    import book1
    from datetime import datetime as real, timezone

    class At(real):
        t = None

        @classmethod
        def now(cls, tz=None):
            return cls.t.astimezone(tz) if tz else cls.t

    was = book1.datetime
    book1.datetime = At
    try:
        At.t = real(2026, 12, 20, 20, 0, tzinfo=timezone.utc)  # 01:30 IST on 21 Dec — the UTC date is still the 20th
        assert book1.today() == "21 December 2026"
        At.t = real(2026, 12, 20, 18, 0, tzinfo=timezone.utc)  # 23:30 IST on 20 Dec
        assert book1.today() == "20 December 2026"
    finally:
        book1.datetime = was


def test_draft_pdf_content_and_speed(fx):
    import fitz
    o, sid = fx["o"], fx["d"]["vv_a"]["session"]
    t = time.time()
    r = o.get(f"/book2/{sid}/draft.pdf", timeout=120)
    took = time.time() - t
    assert r.status_code == 200 and took <= 20, took
    d = fitz.open(stream=r.content, filetype="pdf")
    tx = [p.get_text() for p in d]
    assert all("draft" in x.lower() for x in tx)
    assert "आपका सुंदर घर" in tx[0] and "VV A FAMILY" in tx[0].upper() and d[0].get_images()
    assert "Your home" in tx[1] and "Flat 103" in tx[1] and "Floor" in tx[1] and "×" in tx[1] and d[1].get_images()


def test_tv_on_version_never_draft(fx):
    import httpx
    from conftest import BASE
    o, sid = fx["o"], fx["d"]["vv_b"]["session"]
    assert o.post(f"/card1/{sid}/confirm", json={"anyway": True}).status_code == 200
    o.patch(f"/present/{sid}", json={"chapter": "review", "focus": {"book_page": 2}})
    code = o.post(f"/present/{sid}/tv").json()["code"]
    t = httpx.post(f"{BASE}/public/tv/claim", json={"code": code}, timeout=30).json()["token"]
    was = o.get("/meet3/settings").json()["pdf_in_meeting"]
    try:
        o.patch("/meet3/settings", json={"pdf_in_meeting": True})  # MEET3: the TV shows the book only while "PDF in meeting" is on
        st = httpx.get(f"{BASE}/public/tv/state?token={t}", timeout=60).json()
        assert st.get("book") and not st["book"].get("draft"), st.get("book")
        assert "Draft ·" not in json.dumps(st)
    finally:
        o.patch("/meet3/settings", json={"pdf_in_meeting": was})
