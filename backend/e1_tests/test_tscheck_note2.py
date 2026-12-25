"""NOTE2: step notes + item notes — save / limits / rooms / undo, Estimator read-only, frozen into versions (Confirm re-enabled on any note change),
the version book's Notes sections + item notes, never on the TV, profile endpoints; NOTE1 notes / remarks / other families untouched. 0 AI."""
import hashlib
import json
import os
import sys

import pytest
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".env"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import client_for  # noqa: E402
from uitest_card1_fixture import db  # noqa: E402
import uitest_sel1_fixture as fxm  # noqa: E402

FAMS = []


def snap():
    h = lambda c, q=None: hashlib.sha256(json.dumps(sorted((json.dumps(d, sort_keys=True, default=str) for d in db[c].find({**(q or {}), "family_id": {"$nin": FAMS}}, {"_id": 0}))), default=str).encode()).hexdigest()  # noqa: E731
    return {c: h(c) for c in ("sum_notes", "card1_selections", "pre5_versions", "step_notes")} | {"sels_remarks": hashlib.sha256(json.dumps(sorted(
        (p["id"], json.dumps(p.get("sels"), sort_keys=True, default=str)) for p in db.projects.find({"id": {"$nin": FAMS}, "sels": {"$exists": True}}, {"_id": 0, "id": 1, "sels": 1}))).encode()).hexdigest()}


@pytest.fixture(scope="module")
def o():
    return client_for("owner@vvinterio.test")


@pytest.fixture(scope="module")
def fx(o):
    before = snap()
    f = fxm.make(o, own="N2")
    FAMS[:] = f["vv"]["borrow"]["families"] + [f["older"]["family"]]
    s = db.present_sessions.find_one({"id": f["vv"]["session"]}, {"_id": 0, "family_id": 1, "unit_id": 1})
    f["fid"], f["uid"] = s["family_id"], s["unit_id"]
    f["rooms"] = [r for r in o.get(f"/note2/{f['vv']['session']}").json()["rooms"] if r["id"] != "whole"]
    yield f
    db.step_notes.delete_many({"family_id": {"$in": FAMS}})
    db.step_notes_audit.delete_many({"family_id": {"$in": FAMS}})
    db.share_links.delete_many({"family_id": {"$in": FAMS}})
    fxm.drop(f["vv"]["borrow"], [f["older"]["family"]])
    assert snap() == before  # 0 existing notes / remarks / hearts / versions changed


def test_step_notes_rooms_limits_and_undo(o, fx):
    sid = fx["vv"]["session"]
    r = o.put(f"/note2/{sid}/step", json={"step": "indesign", "points": ["Family wants warmer wood"]})
    assert r.status_code == 200 and r.json()["points"] == ["Family wants warmer wood"]
    a, b = fx["rooms"][0], fx["rooms"][1]
    assert o.put(f"/note2/{sid}/step", json={"step": "jewels", "room": a["id"], "points": ["Brass urli for the entry"]}).status_code == 200
    assert o.put(f"/note2/{sid}/step", json={"step": "jewels", "room": b["id"], "points": ["No glass here"]}).status_code == 200
    d = o.get(f"/note2/{sid}").json()
    assert d["steps"]["indesign|whole"]["points"] == ["Family wants warmer wood"] and d["can_edit"] is True
    assert d["steps"][f"jewels|{a['id']}"]["points"] == ["Brass urli for the entry"] and d["steps"][f"jewels|{b['id']}"]["points"] == ["No glass here"]
    assert o.put(f"/note2/{sid}/step", json={"step": "jewels", "points": ["x"] * 31}).status_code == 422
    assert o.put(f"/note2/{sid}/step", json={"step": "jewels", "points": ["x" * 501]}).status_code == 422
    assert o.put(f"/note2/{sid}/step", json={"step": "jewels", "points": ["x" * 500] * 30}).status_code == 200  # the limits themselves are fine
    assert o.put(f"/note2/{sid}/step", json={"step": "nope", "points": ["x"]}).status_code == 404
    assert o.put(f"/note2/{sid}/step", json={"step": "jewels", "room": "no-room", "points": ["x"]}).status_code == 404
    u = o.put(f"/note2/{sid}/step", json={"step": "jewels", "points": []}).json()  # empty → removed
    assert "jewels|whole" not in o.get(f"/note2/{sid}").json()["steps"]
    assert o.post(f"/note2/{sid}/undo", json={"undo_id": u["undo_id"]}).status_code == 200
    assert len(o.get(f"/note2/{sid}").json()["steps"]["jewels|whole"]["points"]) == 30  # Undo restores exactly
    o.put(f"/note2/{sid}/step", json={"step": "jewels", "points": []})


def test_item_note_and_estimator_read_only(o, fx):
    sid = fx["vv"]["session"]
    r = o.put(f"/note2/{sid}/item", json={"key": "specific:usel1-sofa", "text": "Needs 3+2, grey fabric ₹45,000", "title": "uitest Specific sofa", "step": "woa", "room": fx["vv"]["living"]})
    assert r.status_code == 200 and r.json()["text"].startswith("Needs 3+2")
    assert o.put(f"/note2/{sid}/item", json={"key": "k", "text": "x" * 501}).status_code == 422
    e = client_for("estimator@vvinterio.test")
    d = e.get(f"/note2/{sid}").json()
    assert d["can_edit"] is False and d["items"]["specific:usel1-sofa"]["text"].startswith("Needs 3+2")
    assert e.put(f"/note2/{sid}/item", json={"key": "specific:usel1-sofa", "text": "estimator edit"}).status_code == 403
    assert e.put(f"/note2/{sid}/step", json={"step": "woa", "points": ["x"]}).status_code == 403
    fam = o.get(f"/note2/families/{fx['fid']}").json()["flats"]
    assert any(i["text"].startswith("Needs 3+2") for f in fam for g in f["groups"] for c in g["rooms"] for i in c["items"])


def test_confirm_freezes_notes_and_any_note_change_reenables(o, fx):
    sid = fx["vv"]["session"]
    v1 = o.post(f"/card1/{sid}/confirm", json={"anyway": True}).json()["version"]["n"]
    assert o.get(f"/card1/{sid}/hub").json()["version"]["changed"] is False
    o.put(f"/note2/{sid}/step", json={"step": "indesign", "points": ["Family wants warmer wood — walnut"]})
    assert o.get(f"/card1/{sid}/hub").json()["version"]["changed"] is True  # → Confirm · version N+1
    v2 = o.post(f"/card1/{sid}/confirm", json={"anyway": True}).json()["version"]["n"]
    assert v2 == v1 + 1
    vs = {v["n"]: v for v in db.pre5_versions.find({"family_id": fx["fid"], "unit_id": fx["uid"]}, {"_id": 0})}
    pts = lambda v: next(c["points"] for g in v["notes2"] if g["step"] == "indesign" for c in g["rooms"])  # noqa: E731
    assert pts(vs[v1]) == ["Family wants warmer wood"] and pts(vs[v2]) == ["Family wants warmer wood — walnut"]
    o.put(f"/note2/{sid}/item", json={"key": "specific:usel1-sofa", "text": "Needs 3+2, grey fabric — two-seater only"})
    assert o.get(f"/card1/{sid}/hub").json()["version"]["changed"] is True  # an item note edit counts too
    rows = o.get(f"/meet3/families/{fx['fid']}/confirmed").json()["rows"]
    assert any(r.get("notes2") for r in rows if r["kind"] == "meeting")


def test_version_book_prints_notes_masked_and_tv_never_shows_them(o, fx):
    import book2  # noqa: F401
    import note1
    import note2
    import pre5
    from aloop import run
    v = db.pre5_versions.find_one({"family_id": fx["fid"], "unit_id": fx["uid"]}, {"_id": 0}, sort=[("n", -1)])
    b = run(pre5.book_of(v))
    titles = [p["title"] for p in b["pages"]]
    assert any(t.startswith("Notes · InDesign") for t in titles), titles
    allp = json.dumps(b["pages"])
    assert "₹45,000" not in allp and "(amount discussed)" in allp  # no prices in the book
    nb = run(note2.for_book(fx["fid"], fx["uid"]))
    assert nb["items"]["specific:usel1-sofa"].startswith("Needs 3+2")
    page = {"kind": "selections", "items": [{"key": "a", "title": "Sofa", "note2": "secret"}], "notes": ["x"]}
    pg, _ = note1.tv_safe({"pages": [page]}, 1)
    assert "note2" not in json.dumps(pg) and "notes" not in pg


def test_no_flat_meeting_answers_plainly(o, fx):
    nf = o.post("/families", json={"name": "uitest NOTE2 no flat", "mobile": "6499000331", "consent": True}).json()["id"]
    FAMS.append(nf)
    sid = o.post(f"/families/{nf}/present").json()["id"]
    try:
        d = o.get(f"/note2/{sid}").json()
        assert d["no_flat"] is True and d["steps"] == {}
    finally:
        db.present_sessions.delete_many({"family_id": nf})
        db.projects.delete_many({"id": nf})


def test_share_link_book_and_media_never_carry_notes(o, fx):
    import httpx
    from conftest import BASE
    import pre5
    from aloop import run
    o.put(f"/note2/{fx['vv']['session']}/step", json={"step": "jewels", "points": ["uitest PRIVATE jewels note"]})
    o.post(f"/card1/{fx['vv']['session']}/confirm", json={"anyway": True})
    v = db.pre5_versions.find_one({"family_id": fx["fid"], "unit_id": fx["uid"]}, {"_id": 0}, sort=[("n", -1)])
    staff = json.dumps(run(pre5.book_of(v)))
    assert "uitest PRIVATE jewels note" in staff and "Needs 3+2" in staff  # the staff version book keeps them
    tok = o.post(f"/families/{fx['fid']}/shares", json={"unit_id": fx["uid"]}).json()["token"]
    sb = httpx.get(f"{BASE}/public/share/{tok}/book", timeout=60).json()
    txt = json.dumps(sb)
    assert sb["version"] == v["n"] and "uitest PRIVATE" not in txt and "Needs 3+2" not in txt and '"note2"' not in txt
    assert not any(p.get("note2") for p in sb["pages"]) and [p["n"] for p in sb["pages"]] == list(range(1, sb["total"] + 1))
    assert "uitest PRIVATE" not in httpx.get(f"{BASE}/public/share/{tok}", timeout=60).text
    older = fx["older"]
    o.put(f"/note2/{older['session']}/step", json={"step": "summary", "points": ["uitest PRIVATE older note"]})
    tok2 = o.post(f"/families/{older['family']}/shares", json={"unit_id": older["unit"]}).json()["token"]
    assert "uitest PRIVATE" not in httpx.get(f"{BASE}/public/share/{tok2}/book", timeout=60).text  # older families' share book too
