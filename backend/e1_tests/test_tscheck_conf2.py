"""CONF2: Confirm works for every family shape and heart shape; no flat → a plain reason + family link (200); unexpected errors → Ref; notes count as a change. 0 AI."""
import os
import sys

import pytest
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".env"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import client_for  # noqa: E402
from uitest_card1_fixture import db  # noqa: E402
import uitest_sel1_fixture as fxm  # noqa: E402

REAL = lambda: db.card1_selections.count_documents({"family_id": {"$nin": FAMS}})  # noqa: E731
FAMS = []


@pytest.fixture(scope="module")
def o():
    return client_for("owner@vvinterio.test")


@pytest.fixture(scope="module")
def fx(o):
    before = REAL()
    f = fxm.make(o, own="C2")
    FAMS[:] = f["vv"]["borrow"]["families"] + [f["older"]["family"]]
    nf = o.post("/families", json={"name": "uitest CONF2 no flat", "mobile": "6499000221", "consent": True}).json()["id"]
    FAMS.append(nf)
    f["noflat"] = {"family": nf, "session": o.post(f"/families/{nf}/present").json().get("id")}
    yield f
    fxm.drop(f["vv"]["borrow"], [f["older"]["family"], nf])
    assert REAL() == before  # snapshot: 0 selection changes outside the test fixtures


def shapes(fid, uid, sid, living):
    """Hearts as production may hold them (imported / older builds): written straight to the DB so no API validation smooths them."""
    import uuid
    jewel = db.hj_items.find_one({"status": "approved", "asset_id": {"$ne": None}}, {"_id": 0, "id": 1, "asset_id": 1})
    ai = db.pictures.find_one({"cont1": True, "status": "Approved"}, {"_id": 0, "id": 1, "asset_id": 1})
    hid = db.cont1_hides.find_one({"active": True, "key": {"$not": {"$regex": "^jewel:"}}}, {"_id": 0, "key": 1})
    base = {"family_id": fid, "unit_id": uid, "by": "uitest", "session_id": sid, "at": fxm.NOW()}
    rows = [
        {"key": f"jewel:{jewel['id']}", "kind": "jewel", "title": "uitest jewel", "asset_id": jewel["asset_id"], "room_id": living},
        {"key": f"gap:{ai['id']}", "kind": "picture", "title": "uitest AI concept", "asset_id": ai["asset_id"], "room_id": living},
        {"key": hid["key"], "kind": "picture", "title": "uitest CONT1-hidden", "room_id": living},
        {"key": "board:NOPE", "kind": "board", "title": "uitest vibe look gone", "room_id": None, "look": True},
        {"key": "item:uitest-conf2-woa", "kind": "item", "title": "uitest WoA item", "room_id": living, "category": "Coffee table"},
        {"key": "custom:uitest-conf2", "kind": "custom", "room_id": "room-that-no-longer-exists"},
        {"key": "picture:pic:uitest-no-asset", "kind": "picture", "title": None, "asset_id": None, "room_id": living},
    ]
    db.card1_selections.insert_many([{"id": uuid.uuid4().hex[:12], **base, **r} for r in rows])


def test_vv_with_model_every_heart_shape_confirms(o, fx):
    sid, living = fx["vv"]["session"], fx["vv"]["living"]
    s = db.present_sessions.find_one({"id": sid}, {"_id": 0, "family_id": 1, "unit_id": 1})
    shapes(s["family_id"], s["unit_id"], sid, living)
    hub = o.get(f"/card1/{sid}/hub")
    assert hub.status_code == 200, hub.text
    d = hub.json()
    assert not d.get("error") and not d.get("no_flat")
    r = o.post(f"/card1/{sid}/confirm", json={"anyway": True})
    assert r.status_code == 200, r.text
    n = r.json()["version"]["n"]
    d = o.get(f"/card1/{sid}/hub").json()
    assert d["version"]["n"] == n and d["version"]["changed"] is False  # UI: "Confirmed · version N · Nothing new to confirm"
    db.card1_selections.update_one({"family_id": {"$in": FAMS}, "key": "specific:usel1-sofa"}, {"$set": {"note": "uitest CONF2 note"}})
    assert o.get(f"/card1/{sid}/hub").json()["version"]["changed"] is True  # a note is a change → Confirm v(N+1)
    assert o.post(f"/card1/{sid}/confirm", json={"anyway": True}).json()["version"]["n"] == n + 1


def test_older_family_confirms(o, fx):
    sid = fx["older"]["session"]
    assert not o.get(f"/card1/{sid}/hub").json().get("error")
    r = o.post(f"/card1/{sid}/confirm", json={"anyway": True})
    assert r.status_code == 200, r.text


def test_no_flat_is_a_plain_reason_with_a_link(o, fx):
    sid = fx["noflat"]["session"]
    if not sid:
        pytest.skip("this build doesn't start a meeting without a flat")
    r = o.get(f"/card1/{sid}/hub")
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["no_flat"] is True and d["reason"] and d["family_id"] == fx["noflat"]["family"]


def test_hub_survives_book_note_failure_and_unexpected_errors_carry_ref(o, fx, monkeypatch):
    import book2
    import pre5
    from aloop import run
    from core import AppError

    async def boom(*a, **k):
        raise RuntimeError("uitest live-data shape")
    monkeypatch.setattr(book2, "leaves_out", boom)
    d = run(pre5.hub(fx["vv"]["session"], user={"role": "owner"}))
    assert d["book_leaves_out"] == [] and d["vv"]
    monkeypatch.setattr(pre5, "hub_for", boom)
    with pytest.raises(AppError) as e:
        run(pre5.hub(fx["vv"]["session"], user={"role": "owner"}))
    assert "Ref" in e.value.message


def test_older_family_customise_change_enables_confirm_again(o, fx):
    f, sid = fx["older"], fx["older"]["session"]
    o.post(f"/card1/{sid}/confirm", json={"anyway": True})
    assert o.get(f"/card1/{sid}/hub").json()["version"]["changed"] is False
    cus = o.get(f"/families/{f['family']}/customise", params={"unit_id": f["unit"]}).json()
    r = o.patch(f"/families/{f['family']}/selection", json={"unit_id": f["unit"], "version": cus.get("version"), "op": "custom_add", "room_id": f["living"], "value": "uitest CONF2 custom shelf"})
    assert r.status_code == 200, r.text
    assert o.get(f"/card1/{sid}/hub").json()["version"]["changed"] is True  # an InDesign change after Confirm → Confirm v(N+1)


def test_keep_off_after_confirm_enables_confirm_again(o, fx):
    sid, living = fx["vv"]["session"], fx["vv"]["living"]
    n = o.post(f"/card1/{sid}/confirm", json={"anyway": True}).json()["version"]["n"]
    assert o.get(f"/card1/{sid}/hub").json()["version"]["changed"] is False
    rug = {"room_id": living, "category": "rug", "item_ref": "board:USEL1C2:2"}
    assert o.post(f"/roomplan/{sid}/tick", json=rug).status_code == 200  # Keep the rug ON again
    assert o.get(f"/card1/{sid}/hub").json()["version"]["changed"] is True
    assert o.post(f"/card1/{sid}/confirm", json={"anyway": True}).json()["version"]["n"] == n + 1
    assert o.post(f"/roomplan/{sid}/skip", json=rug).status_code == 200  # Keep OFF after Confirm
    d = o.get(f"/card1/{sid}/hub").json()["version"]
    assert d["changed"] is True and d["n"] == n + 1  # → Confirm · version n+2
