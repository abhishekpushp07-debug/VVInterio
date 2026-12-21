"""PRE5 — Choose items hub, Confirm (immutable versions), book "Your selections", share link, TV, older families untouched, PRE4 carry-overs."""
import hashlib
import json
import os
import re
import sys
import time

import httpx
import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import BASE, client_for  # noqa: E402
from uitest_card1_fixture import db  # noqa: E402
from uitest_pre5_fixture import drop, make  # noqa: E402

NAME = "tscheck PRE5"


@pytest.fixture(scope="module")
def fx():
    drop(NAME)
    d = make(NAME)
    yield {"o": client_for("owner@vvinterio.test"), **d}
    drop(NAME)


def hub(fx, who="A"):
    r = fx["o"].get(f"/card1/{fx[who]['session']}/hub")
    assert r.status_code == 200, r.text
    assert "price" not in r.text.lower() and "₹" not in r.text
    return r.json()


def pdf_sha(fx, n):
    r = fx["o"].get(f"/card1/{fx['A']['session']}/versions/{n}/pdf")
    if r.status_code == 404:  # MEET3: Confirm only freezes — the PDF is made from the profile's Confirmed selections (background job)
        v = db.pre5_versions.find_one({"family_id": fx["A"]["family"], "n": n}, {"_id": 0, "id": 1})
        assert fx["o"].post(f"/meet3/families/{fx['A']['family']}/versions/{v['id']}/pdf").status_code == 200
        t = time.time()
        while time.time() - t < 150 and db.meet3_pdf_jobs.find_one({"version_id": v["id"], "state": "running"}):
            time.sleep(1)
        r = fx["o"].get(f"/card1/{fx['A']['session']}/versions/{n}/pdf")
    assert r.status_code == 200 and r.content[:4] == b"%PDF"
    return hashlib.sha256(r.content).hexdigest(), r.content


def test_hub_spaces_states_sources_whole_and_missing(fx):
    h = hub(fx)
    assert [s["name"] for s in h["spaces"]] == ["Living room", "Dining", "Kitchen", "Master bedroom", "Bedroom 2", "Kids room", "Study", "Balcony"]
    liv = h["spaces"][0]
    assert liv["pattern"]["state"] == "picked"
    sofa = next(c for c in liv["categories"] if c["name"] == "Sofa")
    assert sofa["state"] == "picked" and sofa["items"][0]["title"] == "Pearl sofa" and sofa["items"][0]["label"] == "From Pearl · Model P"
    assert sofa["items"][0]["details"] == "7′3″ × 3′1″ × 2′8″ · 2.20 × 0.95 × 0.82 m · Boucle · Ivory" or "Boucle · Ivory" in sofa["items"][0]["details"]
    assert next(c for c in liv["categories"] if c["name"] == "Cushions")["state"] == "picked"
    assert h["spaces"][1]["pattern"]["state"] == "default" and h["spaces"][1]["pattern"]["label"] == "Default"
    assert [m["category"] for m in h["missing"]] == ["Hob", "Wardrobe"] and h["n_missing"] == 2
    b2 = h["spaces"][4]
    assert b2["looks"] and b2["looks"][0]["label"] == "Look"
    assert len(h["whole"]) == 1 and h["whole"][0]["label"] == "Whole home look"
    study = h["spaces"][6]
    assert study["extras"] and study["extras"][0]["label"] == "Pool"
    saved = fx["o"].get(f"/card1/{fx['A']['session']}/selections").json()["selections"]
    shown = {i["key"] for s in h["spaces"] for i in s["looks"] + [s["pattern"]] + [x for c in s["categories"] for x in c["items"]] + s["extras"]} | {i["key"] for i in h["whole"]}
    assert {r["key"] for r in saved} <= shown  # Q-1862: nothing saved is missing from the hub
    assert h["version"] is None


def test_confirm_rules_and_access(fx):
    sa = fx["A"]["session"]
    r = fx["o"].post(f"/card1/{sa}/confirm", json={})
    assert r.status_code == 409 and r.json()["error"]["fields"] == ["Kitchen · Hob", "Master bedroom · Wardrobe"]
    assert httpx.post(f"{BASE}/card1/{sa}/confirm", json={"anyway": True}).status_code == 401  # signed out / the TV (token only)
    assert client_for("estimator@vvinterio.test").post(f"/card1/{sa}/confirm", json={"anyway": True}).status_code == 403
    assert db.pre5_versions.count_documents({"family_id": fx["A"]["family"]}) == 0


def test_v1_frozen_changed_v2_share_and_audit(fx):
    o, sa = fx["o"], fx["A"]["session"]
    t0 = time.time()
    r = o.post(f"/card1/{sa}/confirm", json={"anyway": True})
    assert r.status_code == 200 and r.json()["version"] == {"n": 1, "at": r.json()["version"]["at"], "changed": False} and time.time() - t0 < 60
    v1 = db.pre5_versions.find_one({"family_id": fx["A"]["family"], "n": 1}, {"_id": 0})
    assert v1["pdf_path"] is None and v1["book"] is None  # MEET3: Confirm stores no PDF
    sha1, data = pdf_sha(fx, 1)
    v1 = db.pre5_versions.find_one({"family_id": fx["A"]["family"], "n": 1}, {"_id": 0})
    assert sha1 == v1["pdfs"][-1]["sha256"]
    snap1 = hashlib.sha256(json.dumps(v1, sort_keys=True, default=str).encode()).hexdigest()
    b = o.get(f"/card1/{sa}/versions/1").json()
    kinds = [p["kind"] for p in b["pages"]]
    assert kinds[:2] == ["cover", "home"] and kinds[-1] == "closing" and kinds.count("selections") >= 8  # BOOK2: whole-home looks live in InDesign · Whole home
    assert b["pages"][0]["title_hi"] == "आपका सुंदर घर, जैसा सोचा"
    import fitz  # the words on the pages, not the image bytes (a compressed picture can hold the bytes of "₹" by chance)
    txt = " ".join(pg.get_text() for pg in fitz.open(stream=data, filetype="pdf"))
    assert "price" not in txt.lower() and "₹" not in txt
    log = o.get(f"/card1/{sa}/audit").json()["entries"]
    assert log[0]["action"] == "confirm" and log[0]["key"] == "v1" and "picked" in log[0]["rooms"][0]
    # a later change → Changed since v1; v1 untouched (sha256)
    liv = fx["spaces_A"]["Living room"]
    pat = o.get(f"/card1/{sa}/inspo", params={"space": liv}).json()["space"]["patterns"][2]
    o.post(f"/card1/{sa}/heart", json={"key": pat["key"], "kind": "pattern", "title": pat["title"], "asset_id": pat["asset_id"], "rooms": [liv]})
    h = hub(fx)
    assert h["version"]["changed"] is True
    r = o.post(f"/card1/{sa}/confirm", json={"anyway": True})
    assert r.json()["version"]["n"] == 2 and not r.json()["version"]["changed"]
    assert hashlib.sha256(json.dumps(db.pre5_versions.find_one({"family_id": fx["A"]["family"], "n": 1}, {"_id": 0}), sort_keys=True, default=str).encode()).hexdigest() == snap1
    assert pdf_sha(fx, 1)[0] == sha1 and pdf_sha(fx, 2)[0] != sha1
    # share link → latest version (v2); family B → the calm note
    tok = o.post(f"/families/{fx['A']['family']}/shares", json={"unit_id": db.present_sessions.find_one({"id": sa})["unit_id"]}).json()["token"]
    sb = httpx.get(f"{BASE}/public/share/{tok}/book").json()
    assert sb["version"] == 2 and "price" not in json.dumps(sb).lower()
    img = next(i["asset_id"] for p in sb["pages"] if p["kind"] == "selections" for i in p["items"] if i.get("asset_id"))
    assert httpx.get(f"{BASE}/public/share/{tok}/media/{img}", params={"variant": "large"}).status_code == 200
    assert httpx.get(f"{BASE}/public/share/{tok}").status_code == 200
    tb = o.post(f"/families/{fx['B']['family']}/shares", json={}).json()["token"]
    pb = httpx.get(f"{BASE}/public/share/{tb}/book").json()
    assert pb["pending"] == "Your selections will appear here after confirmation" and pb["pages"][0]["kind"] == "pending"


def test_isolation_family_b(fx):
    hb = hub(fx, "B")
    assert hb["version"] is None and not hb["versions"] and not hb["whole"]
    assert fx["o"].get(f"/card1/{fx['B']['session']}/versions/1").status_code == 404


def test_tv_mirrors_hub(fx):
    o, sa = fx["o"], fx["A"]["session"]
    tok = httpx.post(f"{BASE}/public/tv/claim", json={"code": o.post(f"/present/{sa}/tv").json()["code"]}).json()["token"]
    t0 = time.time()
    o.patch(f"/present/{sa}", json={"chapter": "customise"})
    tv = httpx.get(f"{BASE}/public/tv/state", params={"token": tok}).json()
    assert time.time() - t0 < 2 and tv["hub"]["spaces"][0]["name"] == "Whole home" and tv["hub"]["badge"] in ("v2 confirmed", None) or tv["hub"]["badge"].startswith("v")
    chips = {i["chip"] for sp in tv["hub"]["spaces"] for i in sp["items"]}
    assert {"♥", "Default"} <= chips
    t = json.dumps(tv["hub"]).lower()
    assert "price" not in t and "options" not in t and "confirm" not in t.replace("confirmed", "")
    a = next(i["asset_id"] for sp in tv["hub"]["spaces"] for i in sp["items"] if i.get("asset_id"))
    assert httpx.get(f"{BASE}/public/tv/media/{a}/card", params={"token": tok}).status_code == 200
    o.post(f"/present/{sa}/tv/end")


def test_older_family_unchanged_and_no_vv_hub(fx):
    o = fx["o"]
    f = o.get(f"/families/{fx['older']}").json()
    u = f["flats"][0]["unit_id"]
    b = o.get(f"/book/families/{fx['older']}", params={"unit_id": u}).json()
    assert "selections" not in [p["kind"] for p in b["pages"]]  # no CARD1 selections → no new chapter
    pdf = o.get(f"/book/families/{fx['older']}/pdf", params={"unit_id": u}).content
    assert len(re.findall(rb"/Type\s*/Page[^s]", pdf)) == b["total"]


def test_older_family_with_card1_selections_gains_chapter(fx):
    o = fx["o"]
    u = o.get(f"/families/{fx['older']}").json()["flats"][0]["unit_id"]
    before = o.get(f"/book/families/{fx['older']}", params={"unit_id": u}).json()
    a = db.vv_items.find_one({"asset_id": {"$ne": None}})["asset_id"]
    row = {"id": "tscheck-pre5-older", "family_id": fx["older"], "unit_id": u, "key": "design:tscheck-pre5", "kind": "design", "title": "A loved design", "asset_id": a,
           "room_id": None, "room": None, "at": "2026-01-01T00:00:00+00:00", "by": "tscheck"}
    db.card1_selections.insert_one(dict(row))
    try:
        after = o.get(f"/book/families/{fx['older']}", params={"unit_id": u}).json()
        ks = [p["kind"] for p in after["pages"]]
        assert ks.count("selections") == 1 and after["total"] == before["total"] + 1 and ks[-1] == "closing"
        strip = lambda b: [{k: v for k, v in p.items() if k not in ("n", "date")} for p in b["pages"] if p["kind"] != "selections"]  # noqa: E731
        assert strip(after) == strip(before)  # everything else unchanged
    finally:
        db.card1_selections.delete_one({"id": row["id"]})
