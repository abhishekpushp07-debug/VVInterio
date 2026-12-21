"""NOTE1 pockets 1–12 API: numbered notes per room (+ Whole home) and Remarks, stored apart from the p7 Remarks text (shown as point 1, never
written), Undo 10 s, 'changed by X' notice, the Estimator reads only, the TV never shows notes. Standing fixture restored before and after."""
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import client_for  # noqa: E402
import uitest_note1_fixture as fxm  # noqa: E402
from uitest_card1_fixture import db  # noqa: E402


@pytest.fixture(scope="module")
def fx():
    f = fxm.standing()
    yield f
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
