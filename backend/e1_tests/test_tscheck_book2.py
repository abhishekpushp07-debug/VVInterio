"""BOOK2: Draft book any time (never stored / versioned / shared), Book options (VV + older), Confirm makes the richer version, TV draft page, no prices, isolation."""
import os
import re
import sys
import time

import httpx
import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import BASE, client_for  # noqa: E402
from uitest_book2_fixture import drop, make  # noqa: E402
from uitest_card1_fixture import db  # noqa: E402
SERIAL = "meet3"  # REL3: shares a live setting with other modules (see conftest.serial_shared_state)

NAME = "tscheck BOOK2"
PRICE = re.compile(r"₹|\bprice|\bmrp\b", re.I)


@pytest.fixture(scope="module")
def fx():
    d = make(NAME)
    yield {"o": client_for("owner@vvinterio.test"), "d": d}
    drop(NAME)


def texts(b):
    return " ".join(str(v) for p in b["pages"] for v in p.values() if isinstance(v, str)) + " " + " ".join(
        str(i.get(k) or "") for p in b["pages"] for i in (p.get("items") or []) + (p.get("hearts") or []) for k in ("title", "details", "label"))


def test_draft_book_every_chapter_no_prices_not_stored(fx):
    o, sid, fid = fx["o"], fx["d"]["vv_a"]["session"], fx["d"]["vv_a"]["family"]
    nv, ns = db.pre5_versions.count_documents({"family_id": fid}), db.shares.count_documents({"family_id": fid}) if "shares" in db.list_collection_names() else 0
    b = o.get(f"/book2/{sid}/book").json()
    kinds = [p["kind"] for p in b["pages"]]
    assert b["draft"] and kinds[0] == "cover" and kinds[1] == "home" and kinds[-1] == "closing"
    assert b["pages"][0]["hero"] and b["pages"][1]["plan"] and len(b["pages"][1]["rooms"]) == 8
    titles = [p["title"] for p in b["pages"]]
    assert any(t.startswith("InDesign · ") for t in titles) and any(t.startswith("Inspiration · ") for t in titles)
    assert all(p.get("eyebrow", "Draft").startswith("Draft") for p in b["pages"] if p["kind"] == "selections")
    assert not PRICE.search(texts(b))
    assert all(len(h["title"]) <= 70 for p in b["pages"] for h in p.get("hearts") or [])
    t = time.time()
    r = o.get(f"/book2/{sid}/draft.pdf", timeout=120)
    took = time.time() - t
    assert r.status_code == 200 and r.content[:4] == b"%PDF" and took <= 20, took
    assert len(re.findall(rb"/Type\s*/Page[^s]", r.content)) == b["total"]
    assert db.pre5_versions.count_documents({"family_id": fid}) == nv, "a draft is never a version"
    assert (db.shares.count_documents({"family_id": fid}) if "shares" in db.list_collection_names() else 0) == ns


def test_isolation_same_model(fx):
    o = fx["o"]
    a = texts(o.get(f"/book2/{fx['d']['vv_a']['session']}/book").json())
    b = texts(o.get(f"/book2/{fx['d']['vv_b']['session']}/book").json())
    assert "Only family B's picture" in b and "Only family B's picture" not in a and "Sheesham" not in b


def test_vv_options_toggle_and_cover(fx):
    o, sid, fid, uid = fx["o"], fx["d"]["vv_a"]["session"], fx["d"]["vv_a"]["family"], fx["d"]["vv_a"]["unit"]
    op = o.get(f"/book2/options/{fid}", params={"unit_id": uid}).json()
    assert list(op["chapters"]) == ["home", "indesign", "rooms", "inspiration", "jewels", "notes", "remarks", "closing"] and len(op["covers"]) >= 8
    pick = op["covers"][3]["asset_id"]
    assert o.put(f"/book2/options/{fid}", json={"unit_id": uid, "chapters": {"indesign": False}, "cover": pick}).status_code == 200
    b = o.get(f"/book2/{sid}/book").json()
    assert not any(p["title"].startswith("InDesign · ") for p in b["pages"]) and b["pages"][0]["hero"] == pick
    assert o.put(f"/book2/options/{fid}", json={"unit_id": uid, "chapters": {"nope": False}}).status_code == 400
    o.put(f"/book2/options/{fid}", json={"unit_id": uid, "chapters": {}})
    assert not db.book2_options.find_one({"family_id": fid}), "all on = defaults, nothing stored"


def test_older_options_defaults_identical(fx):
    o, old = fx["o"], fx["d"]["older"]
    fid, uid = old["family"], old["unit"]
    b0 = o.get(f"/book/families/{fid}", params={"unit_id": uid}).json()
    op = o.get(f"/book2/options/{fid}", params={"unit_id": uid}).json()
    assert op["vv"] is False and "colours" in op["chapters"]
    o.put(f"/book2/options/{fid}", json={"unit_id": uid, "chapters": {"colours": False, "home": False}})
    b1 = o.get(f"/book/families/{fid}", params={"unit_id": uid}).json()
    assert not {"palette", "home"} & {p["kind"] for p in b1["pages"]} and b1["total"] == len(b1["pages"])
    o.put(f"/book2/options/{fid}", json={"unit_id": uid, "chapters": {}})
    b2 = o.get(f"/book/families/{fid}", params={"unit_id": uid}).json()
    assert [p["kind"] for p in b2["pages"]] == [p["kind"] for p in b0["pages"]]


def test_confirm_version_is_rich_and_not_draft(fx):
    o, sid, fid = fx["o"], fx["d"]["vv_b"]["session"], fx["d"]["vv_b"]["family"]
    r = o.post(f"/card1/{sid}/confirm", json={"anyway": True})
    assert r.status_code == 200, r.text
    n = r.json()["version"]["n"]
    v = o.get(f"/card1/{sid}/versions/{n}").json()
    assert "draft" not in v and v["pages"][1]["kind"] == "home" and v["pages"][0]["style"].startswith("Your selections · v")
    doc = db.pre5_versions.find_one({"family_id": fid, "n": n})
    assert doc.get("pdf_path") is None and doc.get("book") is None  # MEET3: Confirm only freezes; the book is made from the frozen snapshot on view


def test_tv_mirrors_draft_page(fx):
    o, sid = fx["o"], fx["d"]["vv_a"]["session"]
    o.patch(f"/present/{sid}", json={"chapter": "review", "focus": {"book_page": 3, "book_draft": True}})
    code = o.post(f"/present/{sid}/tv").json()["code"]
    t = httpx.post(f"{BASE}/public/tv/claim", json={"code": code}, timeout=30).json()["token"]
    was = o.get("/meet3/settings").json()["pdf_in_meeting"]
    try:
        o.patch("/meet3/settings", json={"pdf_in_meeting": False})
        assert "book" not in httpx.get(f"{BASE}/public/tv/state?token={t}", timeout=60).json()  # MEET3: no book on the TV while "PDF in meeting" is off
        o.patch("/meet3/settings", json={"pdf_in_meeting": True})
        st = httpx.get(f"{BASE}/public/tv/state?token={t}", timeout=60).json()
        assert st["book"]["n"] == 3 and st["book"]["draft"]
    finally:
        o.patch("/meet3/settings", json={"pdf_in_meeting": was})


def test_health():
    o = client_for("owner@vvinterio.test")
    assert o.get("/health").status_code == 200 and o.get("/openapi.json").status_code == 200
