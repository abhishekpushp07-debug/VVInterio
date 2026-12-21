"""LIVE1 phase 38 API: Live setup has the Import library / Home Jewels / Vibe boards steps and the 504 / 372 checks, each ticked from the site's
real state; the profile Create PDF's Home Jewels page shows only hearted jewels with photo, name, credit and room (no price), and is left out
when no jewel is hearted. Borrowed flats (exact ids, dropped after); 0 paid calls."""
import os
import sys
import time

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import client_for  # noqa: E402
import uitest_vb1_fixture as fxm  # noqa: E402
from uitest_card1_fixture import db  # noqa: E402


@pytest.fixture(scope="module")
def o():
    return client_for("owner@vvinterio.test")


def test_live_setup_steps_tick_from_state(o):
    d = o.get("/live1/setup").json()
    st = {s["id"]: s for s in d["steps"]}
    for k in ("import", "hj_import", "vibe_import", "vibe_504", "hj_count"):
        assert k in st, list(st)
    assert st["vibe_504"]["done"] is (st["vibe_504"]["detail"]["vibes"] == 504) and st["vibe_504"]["detail"]["vibes"] == 504
    hjc = st["hj_count"]  # REL3/HJ5: "Home Jewels shows N" — N is the published bundle on live, the bundle rule's count on preview
    n = __import__("uitest_card1_fixture").db.hj_items.count_documents({"status": "approved", "uitest": {"$exists": False}, "fixture": {"$exists": False}})
    assert hjc["done"] is True and hjc["detail"] == {"jewels": n, "bundle": n} and hjc["label"] == f"Home Jewels shows {n}" and st["hj_import"]["done"] and st["vibe_import"]["done"]
    assert client_for("designer@vvinterio.test").get("/live1/setup").status_code == 403


def _pdf_text(o, f):
    r = o.post(f"/card1/{f['session']}/confirm", json={"anyway": True})
    assert r.status_code == 200, r.text[:200]
    v = db.pre5_versions.find_one({"family_id": f["family"]}, {"_id": 0, "id": 1}, sort=[("n", -1)])
    assert o.post(f"/meet3/families/{f['family']}/versions/{v['id']}/pdf").status_code == 200
    t = time.time()
    while time.time() - t < 150:
        row = next(x for x in o.get(f"/meet3/families/{f['family']}/confirmed").json()["rows"] if x["id"] == v["id"])
        if row["pdf"] != "making":
            break
        time.sleep(1)
    assert row["pdf"] == "ready", row
    import fitz
    pdf = o.get(f"/meet3/families/{f['family']}/versions/{v['id']}/pdf/{row['revisions'][-1]['rev']}").content
    return " ".join(p.get_text() for p in fitz.open(stream=pdf, filetype="pdf")).replace("\n", " ")


def _drop(f):
    from gal2_borrow import give_back
    for c in ("card1_selections", "card1_vibe_skips", "card1_undo", "card1_audit", "roomplan_edits", "pre5_versions", "meet3_pdf_jobs"):
        db[c].delete_many({"family_id": f["family"]})
    give_back(f["borrow"])


def test_home_jewels_page_hearted_only_with_credit(o):
    f = fxm.flat(o, "LIVE1 jewels")
    try:
        j = db.hj_items.find_one({"status": "approved", "uitest": {"$exists": False}, "fixture": {"$exists": False}, "author": {"$nin": [None, ""]}}, {"_id": 0})
        other = db.hj_items.find_one({"status": "approved", "uitest": {"$exists": False}, "fixture": {"$exists": False}, "id": {"$ne": j["id"]}, "jewel_title": {"$nin": [None, ""]}}, {"_id": 0})
        title = j.get("jewel_title") or "Home Jewel"
        r = o.post(f"/card1/{f['session']}/heart", json={"key": f"jewel:{j['id']}", "kind": "jewel", "title": title, "asset_id": j["asset_id"], "source": "Home Jewels", "rooms": [f["rooms"]["Living room"]]})
        assert r.status_code == 200, r.text[:200]
        txt = _pdf_text(o, f)
        open("/tmp/live1_jewels.txt", "w").write(txt)
        assert "Home Jewels" in txt and title in txt and f"Photo: {j['author']}" in txt and "Living room" in txt
        assert "₹" not in txt and "Rs." not in txt and (not other.get("jewel_title") or other["jewel_title"] == title or other["jewel_title"] not in txt)
    finally:
        _drop(f)


def test_no_jewels_no_page(o):
    f = fxm.flat(o, "LIVE1 nojewels")
    try:
        o.post(f"/card1/{f['session']}/heart", json={"key": "specific:uitest-live1-sofa", "kind": "specific", "title": "uitest sofa", "rooms": [f["rooms"]["Living room"]], "category_name": "Sofa"})
        assert "Home Jewels" not in _pdf_text(o, f)
    finally:
        _drop(f)
