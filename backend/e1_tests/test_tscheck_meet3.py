"""MEET3 P1/P2/P5/P7 API: Confirm only freezes (no book, no PDF, no storage write), works for a VV flat with a model, a VV flat WITHOUT a model
and an older family, is idempotent; 'PDF in meeting' defaults OFF (Owner-only switch); the profile's Confirmed selections makes the PDF as a
background job from the frozen snapshot (r2…), downloads in-app, and no older version's stored PDF changes. Exact-ID fixtures (SEL1) + a
borrowed no-model flat. 0 paid calls."""
import json
import os
import sys
import time

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import client_for  # noqa: E402
from uitest_live1_fixture import db  # noqa: E402
SERIAL = "meet3"  # REL3: shares a live setting with other modules (see conftest.serial_shared_state)

PDFQ = {"area": "pdf", "key": {"$regex": "/meet3/"}}  # files Confirm used to store (REL3: only Confirm's own path — other modules render PDFs in parallel)
FX = json.load(open("/app/memory/product/sel1/fixture.json"))


@pytest.fixture(scope="module")
def o():
    return client_for("owner@vvinterio.test")


@pytest.fixture(scope="module")
def guard():
    before = {v["id"]: v.get("pdf_sha256") for v in db.pre5_versions.find({}, {"_id": 0, "id": 1, "pdf_sha256": 1})}
    ai0, files0 = db.ai_calls.count_documents({"mock": {"$ne": True}}), db.store_files.count_documents(PDFQ)
    yield files0
    assert {v["id"]: v.get("pdf_sha256") for v in db.pre5_versions.find({"id": {"$in": list(before)}}, {"_id": 0, "id": 1, "pdf_sha256": 1})} == before
    assert db.ai_calls.count_documents({"mock": {"$ne": True}}) == ai0


def confirm(o, sid):
    t = time.perf_counter()
    r = o.post(f"/card1/{sid}/confirm", json={"anyway": True}, timeout=60)
    return r, time.perf_counter() - t


@pytest.mark.parametrize("kind", ["older", "vv"])
def test_confirm_freezes_only_and_is_idempotent(o, guard, kind):
    sid = FX[kind]["session"]
    fid = db.present_sessions.find_one({"id": sid}, {"family_id": 1})["family_id"]  # REL3: counted for this family only — other modules confirm in parallel
    mine = {**PDFQ, "key": {"$regex": f"/meet3/{fid}/"}}
    files0 = db.store_files.count_documents(mine)
    r, took = confirm(o, sid)
    assert r.status_code == 200, r.text[:300]
    n = r.json()["version"]["n"]
    cnt = db.pre5_versions.count_documents({"family_id": fid})
    print(kind, f"confirm {took:.2f}s", "v", n, r.json().get("confirm_note"))
    assert took < 5 and db.store_files.count_documents(mine) == files0  # nothing stored by Confirm
    r2, _ = confirm(o, sid)
    assert r2.json()["version"]["n"] == n and r2.json()["confirm_note"].startswith("Already confirmed")
    assert db.pre5_versions.count_documents({"family_id": fid}) == cnt  # idempotent: no duplicate version
    assert o.get(f"/card1/{sid}/versions/{n}").status_code == 200  # its book is made from the frozen snapshot on view


def test_vv_flat_without_model_confirms(o, guard):
    sys.path.insert(0, "/app/backend")
    import gal2_borrow
    b = gal2_borrow.borrow(o, "meet3 nomodel", model=False)
    try:
        sid = o.post(f"/vv/customers/{b['Olive']['customer']}/present", json={"unit_id": b["Olive"]["unit"]}).json()["id"]
        h = o.get(f"/card1/{sid}/hub").json()
        assert h.get("older") is True and not h.get("no_flat")
        mine = {**PDFQ, "key": {"$regex": f"/meet3/{b['Olive']['customer']}/"}}  # REL3: this family's files only — other modules render meet3 PDFs in parallel
        files0 = db.store_files.count_documents(mine)
        r, took = confirm(o, sid)
        assert r.status_code == 200 and took < 5, r.text[:200]
        v = db.pre5_versions.find_one({"unit_id": b["Olive"]["unit"]}, {"_id": 0}, sort=[("n", -1)])
        assert v["meet3"] and v["book"] is None and v["pdf_path"] is None and db.store_files.count_documents(mine) == files0
        assert o.get(f"/card1/{sid}/versions/{v['n']}").status_code == 200  # book made from the frozen snapshot on view
        p = o.get(f"/card1/{sid}/versions/{v['n']}/pdf")
        assert p.status_code == 404 and p.json()["error"]["code"] == "no_pdf"
        profile_card_creates_pdf_in_background(o, v["family_id"])
    finally:
        gal2_borrow.give_back(b)


def test_family_link_pdf_refused_while_off(o):
    import httpx
    r = httpx.get(str(o.base_url).rstrip("/") + "/public/microsite/any-token/pdf")
    assert r.status_code == 403 and r.json()["error"]["code"] == "pdf_off"


def test_pdf_switch_default_off_owner_only(o):
    assert o.get("/meet3/settings").json()["pdf_in_meeting"] is False
    assert client_for("consultant@vvinterio.test").patch("/meet3/settings", json={"pdf_in_meeting": True}).status_code == 403


def profile_card_creates_pdf_in_background(o, fid):
    d = o.get(f"/meet3/families/{fid}/confirmed").json()
    row = next(r for r in d["rows"] if r["kind"] == "meeting" and r["pdf"] == "to_make")
    assert d["can_make"] and d["to_make"] >= 1 and o.get("/meet3/to-make").json().get(fid, 0) >= 1
    assert client_for("estimator@vvinterio.test").post(f"/meet3/families/{fid}/versions/{row['id']}/pdf").status_code == 403
    assert o.post(f"/meet3/families/{fid}/versions/{row['id']}/pdf").status_code == 200
    t = time.time()
    while time.time() - t < 150:
        row2 = next(r for r in o.get(f"/meet3/families/{fid}/confirmed").json()["rows"] if r["id"] == row["id"])
        if row2["pdf"] in ("ready", "failed"):
            break
        time.sleep(1)
    assert row2["pdf"] == "ready", row2
    rev = row2["revisions"][-1]["rev"]
    f = o.get(f"/meet3/families/{fid}/versions/{row['id']}/pdf/{rev}")
    assert f.status_code == 200 and f.content[:4] == b"%PDF"
    assert o.post(f"/meet3/families/{fid}/versions/{row['id']}/pdf").status_code == 200  # Make again → r+1, the old one kept
    t = time.time()
    while time.time() - t < 150 and next(r for r in o.get(f"/meet3/families/{fid}/confirmed").json()["rows"] if r["id"] == row["id"])["pdf"] == "making":
        time.sleep(1)
    revs = next(r for r in o.get(f"/meet3/families/{fid}/confirmed").json()["rows"] if r["id"] == row["id"])["revisions"]
    assert [x["rev"] for x in revs][-2:] == [rev, rev + 1]


def _text(pdf):
    import fitz
    return " ".join(pg.get_text() for pg in fitz.open(stream=pdf, filetype="pdf"))


def _wait_pdf(o, fid, vid):
    assert o.post(f"/meet3/families/{fid}/versions/{vid}/pdf").status_code == 200
    t = time.time()
    while time.time() - t < 150:
        row = next(r for r in o.get(f"/meet3/families/{fid}/confirmed").json()["rows"] if r["id"] == vid)
        if row["pdf"] != "making":
            break
        time.sleep(1)
    assert row["pdf"] == "ready", row
    return o.get(f"/meet3/families/{fid}/versions/{vid}/pdf/{row['revisions'][-1]['rev']}").content


def test_vv_pdf_is_built_from_the_frozen_version(o):
    """REQ-2513 / JRN-1868: confirm → change a heart and a Keep toggle → Create PDF → the PDF shows the confirmed state."""
    sid = FX["vv"]["session"]
    plan = o.get(f"/roomplan/{sid}").json()
    liv = next(r for r in plan["rooms"] if any(p["source"] in ("vibe", "skipped") for p in r["products"]))
    keep = next(p for p in liv["products"] if p["source"] == "vibe")
    body = {"room_id": liv["id"], "category": keep["category"], "item_ref": keep.get("item_ref") or ""}
    sofa = next(i for sp in o.get(f"/hrt1/{sid}/heart").json()["rooms"] for i in sp["products"] + sp["picks"] + sp["looks"] if "sofa" in (i.get("title") or "").lower())
    undo = None
    try:
        o.post(f"/roomplan/{sid}/skip", json=body)  # make the plan differ from any earlier version so Confirm freezes a new one
        o.post(f"/roomplan/{sid}/tick", json=body)
        o.post(f"/roomplan/{sid}/skip", json=body)
        r = o.post(f"/card1/{sid}/confirm", json={"anyway": True})
        assert r.status_code == 200, r.text[:200]
        o.post(f"/roomplan/{sid}/tick", json=body)
        r = o.post(f"/card1/{sid}/confirm", json={"anyway": True})  # confirmed: the kept vibe product + the hearted sofa
        v = db.pre5_versions.find_one({"family_id": r.json().get("family_id") or db.present_sessions.find_one({"id": sid})["family_id"], "unit_id": FX["vv"]["unit"]},
                                      {"_id": 0}, sort=[("n", -1)])
        assert v["rich"] and v["meet3"]
        fid = v["family_id"]
        # after Confirm: the vibe product is Rejected and the sofa heart removed
        assert o.post(f"/roomplan/{sid}/skip", json=body).status_code == 200
        rm = o.post(f"/hrt1/{sid}/remove", json={"id": sofa["id"]})
        assert rm.status_code == 200, rm.text[:200]
        undo = rm.json()["undo_id"]
        live = " ".join(i["title"] for r in o.get(f"/roomplan/{sid}").json()["rooms"] for i in r["products"] if i["source"] not in ("off", "skipped"))
        assert keep["title"] not in live
        txt = _text(_wait_pdf(o, fid, v["id"]))
        assert keep["title"] in txt and sofa["title"] in txt and "Built from current choices" not in txt
    finally:
        o.post(f"/roomplan/{sid}/skip", json={**body, "category": next((p["category"] for p in liv["products"] if p["source"] == "skipped"), body["category"])})
        o.post(f"/roomplan/{sid}/tick", json=body)
        if undo:
            o.post(f"/hrt1/{sid}/undo", json={"undo_id": undo})


def test_pre_meet3_rich_less_version_is_labelled(o):
    v = db.pre5_versions.find_one({"meet3": True, "older": False, "rich": {"$exists": False}}, {"_id": 0, "id": 1, "family_id": 1})
    if not v:
        pytest.skip("no VV version frozen between MEET3 and the frozen-choices fix")
    assert "Built from current choices" in _text(_wait_pdf(o, v["family_id"], v["id"]))
