"""HJ4 API: Home Jewels upload behind the Owner switch (default OFF). Pictures: guess + palette, quality gate, exact / near duplicates, Owner → approved
(in the meeting chapter at once), Designer → ready; PDFs through the shared free reader (text + OCR of a scanned page) → review → Add N; broken PDF;
My uploads edit, Undo / Restore; roles. Local test requests → fake store + uitest rows; everything made here is deleted by exact id. 0 paid calls."""
import json
import os
import sys
import time
import uuid

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import client_for  # noqa: E402
import uitest_vb1_fixture as fxm  # noqa: E402
from uitest_card1_fixture import db  # noqa: E402

D = "/app/memory/product/hj4/files"
MIME = {".jpg": "image/jpeg", ".png": "image/png", ".heic": "image/heic", ".pdf": "application/pdf"}
MADE = {"batches": set(), "jobs": set(), "items": set()}


def f(name):
    return {"file": (name, open(f"{D}/{name}", "rb"), MIME[os.path.splitext(name)[1]])}


@pytest.fixture(scope="module")
def o():
    os.system(f"cd {os.path.dirname(os.path.abspath(__file__))} && python3 hj4_files.py > /dev/null 2>&1")
    was = db.settings.find_one({"id": "hj4"}, {"_id": 0})
    paid0 = db.ai_calls.count_documents({"mock": {"$ne": True}})
    c = client_for("owner@vvinterio.test")
    switch(c, True)
    yield c
    assert db.ai_calls.count_documents({"mock": {"$ne": True}}) == paid0  # Q-2623: 0 paid AI calls
    ids = list(MADE["items"]) + [i["id"] for i in db.hj_items.find({"source": "upload", "batch": {"$in": list(MADE["batches"])}}, {"id": 1})]
    db.hj_items.delete_many({"id": {"$in": ids}, "source": "upload", "uitest": True})
    db.hj_audit.delete_many({"item_ids": {"$in": ids}})
    db.hj_undo.delete_many({"before.id": {"$in": ids}})
    db.pdf_candidates.delete_many({"job_id": {"$in": list(MADE["jobs"])}})
    db.pdf2_pages.delete_many({"job_id": {"$in": list(MADE["jobs"])}})
    db.pdf_jobs.delete_many({"id": {"$in": list(MADE["jobs"])}, "place_kind": "hj"})
    db.settings.delete_one({"id": "hj4"}) if was is None else db.settings.replace_one({"id": "hj4"}, was)


def batch():
    b = f"uitest-hj4-{uuid.uuid4().hex[:8]}"
    MADE["batches"].add(b)
    return b


def save(c, name, b, category="", tags=None, **kw):
    r = c.post("/hj4/pictures", files=f(name), data={"category": category, "tags": json.dumps(tags or {}), "batch": b, **{k: str(v).lower() if isinstance(v, bool) else v for k, v in kw.items()}})
    if r.status_code == 200 and r.json().get("added"):
        MADE["items"].add(r.json()["added"]["id"])
    return r


def switch(c, on):
    assert c.put("/hj4/settings", json={"upload": on}).status_code == 200


def test_switch_off_refuses_writes_and_roles(o):
    switch(o, False)
    assert o.get("/hj4/settings").json() == {"upload": False}
    r = o.post("/hj4/check", files=f("brass-table-lamp.jpg"))
    assert r.status_code == 403 and r.json()["error"]["code"] == "hj4_off"  # REQ-2631
    assert save(o, "brass-table-lamp.jpg", batch(), "lamps").status_code == 403
    switch(o, True)
    fd = client_for("frontdesk@vvinterio.test")
    assert fd.get("/hj4/settings").status_code == 403 and fd.post("/hj4/check", files=f("brass-table-lamp.jpg")).status_code == 403
    assert client_for("designer@vvinterio.test").put("/hj4/settings", json={"upload": False}).status_code == 403  # only the Owner flips it


def test_check_guess_palette_quality(o):
    r = o.post("/hj4/check", files=f("brass-table-lamp.jpg")).json()
    assert r["ok"] and r["category"] == "lamps" and r["confident"] and r["title"] == "Brass table lamp" and not r["small"] and 3 <= len(r["palette"]) <= 6  # REQ-2620
    assert o.post("/hj4/check", files=f("wall-mirror-small.jpg")).json()["small"] is True
    t = o.post("/hj4/check", files=f("tiny-tray.jpg")).json()
    assert not t["ok"] and "short side must be at least 600" in t["refused"]  # REQ-2624
    assert not o.post("/hj4/check", files=f("not-a-picture.jpg")).json()["ok"]
    cam = o.post("/hj4/check", files=f("IMG_2041.jpg")).json()
    assert cam["category"] is None and cam["title"] == ""
    h = o.post("/hj4/check", files=f("wall-sconce.heic")).json()
    assert h["ok"] and h["category"] == "sconces"


def test_owner_save_approved_in_meeting_dupes_and_designer_ready(o):
    b = batch()
    r = save(o, "brass-table-lamp.jpg", b)
    assert r.status_code == 422 and r.json()["error"]["message"] == "Choose a category"  # REQ-2621
    assert save(o, "brass-table-lamp.jpg", b, "lamps", {"room": ["Moon room"]}).status_code == 422  # tags only from the HJ lists
    r = save(o, "brass-table-lamp.jpg", b, "lamps", {"room": ["Living room", "Study"], "style": "Royal", "material": ["Brass"]}, brand="VV studio")
    a = r.json()["added"]
    it = db.hj_items.find_one({"id": a["id"]}, {"_id": 0})
    assert it["status"] == "approved" and it["source"] == "upload" and it["uitest"] and it["licence"]["label"] == "Own" and it["author"] == "VV Interio"  # REQ-2622
    assert it["tags"]["room"] == ["Living room", "Study"] and it["tags"]["style"] == "Royal" and it["tags"]["palette"] and it["brand"] == "VV studio" and it["uploaded_by"]
    fx = fxm.flat(o, "HJ4 meeting")
    try:
        txt = o.get(f"/hj3/{fx['session']}/store", params={"room": fx["rooms"]["Living room"]}).text
        assert a["id"] in txt and "₹" not in txt  # in the meeting chapter straight away (cache busted), no prices
    finally:
        from gal2_borrow import give_back
        give_back(fx["borrow"])
    d = save(o, "brass-table-lamp.jpg", b, "lamps").json()
    assert d["skipped"] == "Already in Home Jewels" and d["open"] == a["id"] and d["item"]["card"]  # REQ-2625
    n = save(o, "near-brass-table-lamp.jpg", b, "lamps").json()
    assert n["near"] == a["id"] and "Keep anyway" in n["message"]
    k = save(o, "near-brass-table-lamp.jpg", b, "lamps", keep_near=True).json()
    assert k["added"]["id"]
    s = save(o, "wall-mirror-small.jpg", b, "mirrors").json()
    assert s["small"] is True
    dz = client_for("designer@vvinterio.test")
    db2 = batch()
    r = dz.post("/hj4/pictures", files=f("ceramic-vase.png"), data={"category": "vases", "tags": "{}", "batch": db2})
    MADE["items"].add(r.json()["added"]["id"])
    assert db.hj_items.find_one({"id": r.json()["added"]["id"]})["status"] == "ready"  # REQ-2623


def test_my_uploads_edit_undo_restore(o):
    b = batch()
    a = save(o, "IMG_2041.jpg", b, "vases", title="Ceramic pot speckled").json()
    iid = a["added"]["id"]
    lst = o.get("/hj4/uploads", params={"q": "speckled"}).json()
    assert any(i["id"] == iid for i in lst["items"]) and lst["batches"]
    e = o.patch(f"/hj4/items/{iid}", json={"category": "trays", "tags": {"room": ["Dining"], "size": "small"}}).json()
    assert e["item"]["category"] == "trays" and e["item"]["tags"]["room"] == ["Dining"]  # REQ-2630
    bid = db.hj_items.find_one({"id": iid})["batch"]
    MADE["batches"].add(bid)
    u = o.post(f"/hj4/batches/{bid}/undo").json()
    row = db.hj_items.find_one({"id": iid})
    assert u["hidden"] >= 1 and row["status"] == "rejected" and row["reason_label"] == "undone" and row["asset_id"]  # REQ-2629: hidden, file kept
    assert db.assets.find_one({"id": row["asset_id"]})
    r = o.post(f"/hj4/batches/{bid}/restore").json()
    assert r["restored"] >= 1 and db.hj_items.find_one({"id": iid})["status"] == "approved"
    other = client_for("designer@vvinterio.test").post(f"/hj4/batches/{bid}/undo")
    assert other.status_code == 403  # a Designer can't undo the Owner's upload


def _wait(o, jid, limit=180):
    t = time.time()
    while time.time() - t < limit:
        s = o.get(f"/hj4/pdfs/{jid}").json()
        if s["status"] != "reading":
            return s, time.time() - t
        time.sleep(2)
    raise AssertionError("PDF still reading")


def test_pdf_free_reader_review_add(o):
    b = batch()
    r = o.post("/hj4/pdfs", files=f("decor-catalogue.pdf"), data={"batch": b}).json()
    MADE["jobs"].add(r["job_id"])
    s, took = _wait(o, r["job_id"])
    print(f"HJ4 PDF upload → review grid: {took:.1f} s")
    assert s["status"] == "review" and took <= 120, s  # Q-2621 Must ≤ 120 s
    items = s["items"]
    open("/tmp/hj4_items.json", "w").write(json.dumps(items))  # for a failing run
    assert len(items) >= 4, [(i["page"], i["title"]) for i in items]
    assert {i["page"] for i in items} == {1, 2}  # the scanned page 2 was read too (OCR)
    lamp = next((i for i in items if i["category"] == "lamps"), None)
    assert lamp, items
    assert lamp["on"] and lamp["confident"]
    picks = [{"id": i["id"], "category": i["category"] or "vases", "tags": {"room": ["Living room"]}, "title": i["title"]} for i in items if not i["small"]][:3]
    a = o.post(f"/hj4/pdfs/{r['job_id']}/add", json={"items": picks}).json()
    for x in a["added"]:
        MADE["items"].add(x["id"])
    assert len(a["added"]) + len(a["refused"]) == len(picks) and a["added"], a  # REQ-2627
    again = o.post(f"/hj4/pdfs/{r['job_id']}/add", json={"items": picks[:1]}).json()
    assert again["refused"][0]["reason"] == "Already added"
    bad = o.post("/hj4/pdfs", files=f("broken.pdf"), data={"batch": b})
    assert bad.status_code == 422 and bad.json()["error"]["message"].startswith("Couldn't read this PDF") and bad.json()["error"]["reference"]  # REQ-2628
