"""QA iteration (phase 20 BOOK2): completeness, no-leak, confirm prompt, older-unchanged. Uses its own fixture copy."""
import hashlib
import json
import os
import re
import sys
import time

import pytest
from hj3_lock import hj3_serial  # noqa: F401,E402  (HJ3 tests heart the older family briefly)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import client_for  # noqa: E402
from uitest_book2_fixture import drop, make  # noqa: E402
from uitest_card1_fixture import db  # noqa: E402
from book2_snapshot import sha_live  # noqa: E402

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
    pdf = o.get(f"/card1/{sid}/versions/{n}/pdf").content
    assert pdf[:4] == b"%PDF" and hashlib.sha256(pdf).hexdigest() == doc["pdf_sha256"]


def test_older_books_unchanged_vs_sha_before(fx):
    o = fx["o"]
    sb = json.load(open("/app/memory/product/book2/sha_before.json"))["older_books"]
    norm = lambda b: re.sub(rb"/CreationDate \(.*?\)|/ModDate \(.*?\)|/ID\s*\[.*?\]", b"", b, flags=re.S)
    bad, checked = [], 0
    for fid, want in list(sb.items())[:15]:
        if not isinstance(want, str):
            continue
        f = db.projects.find_one({"id": fid}, {"flats": 1})
        if not f:  # REL2: a uitest family rebuilt since the snapshot (new id) — nothing to compare
            continue
        uid = ((f.get("flats") or [{}])[0]).get("unit_id")
        r = o.get(f"/book/families/{fid}/pdf", params={"unit_id": uid}, timeout=120)
        if r.status_code != 200:
            bad.append((fid, r.status_code)); continue
        checked += 1
        got = (sha_live(r.content),)
        if want not in got:
            bad.append((fid, "sha"))
    print("checked", checked)
    assert checked and not bad, bad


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
    st = httpx.get(f"{BASE}/public/tv/state?token={t}", timeout=60).json()
    assert st.get("book") and not st["book"].get("draft"), st.get("book")
    assert "Draft ·" not in json.dumps(st)
