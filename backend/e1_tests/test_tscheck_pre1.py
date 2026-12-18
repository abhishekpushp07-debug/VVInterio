"""PRE1 — Welcome / Your home / InDesign shell (REQ-1800..1809). Builds 'tscheck PRE1' via the uitest fixture and drops it."""
import os
import sys
import uuid

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import httpx  # noqa: E402
from conftest import BASE, client_for  # noqa: E402
from uitest_pre1_fixture import EXTERNAL, db, drop, make  # noqa: E402

NAME = "tscheck PRE1"
PREVIEW = {"X-Forwarded-Host": "x" + (os.environ.get("EXPERIENCE_PREVIEW_HOST_SUFFIX") or ".preview.emergentagent.com")}
LIVE = {"X-Forwarded-Host": "vvinterio-live.example.com"}


@pytest.fixture(scope="module")
def fx():
    drop(NAME)
    d = make(NAME)
    yield d
    drop(NAME)


def welcome(o, sid, h=PREVIEW):
    r = o.get(f"/present2/{sid}/welcome", headers=h)
    assert r.status_code == 200, r.text
    return r.json()


def tv(sid, h=PREVIEW):
    tok = uuid.uuid4().hex
    db.tv_links.insert_one({"id": uuid.uuid4().hex[:12], "session_id": sid, "code": None, "token": tok, "revoked": False, "expires_at": "2999-01-01T00:00:00+00:00", "created_at": "2026-12-01T00:00:00+00:00"})
    r = httpx.Client(base_url=BASE, timeout=60).get(f"/public/tv/state?token={tok}", headers=h)
    assert r.status_code == 200, r.text
    return r.json()


def test_walkthrough_resolution_every_case(fx):
    o = client_for("owner@vvinterio.test")
    f = fx["families"]
    a = welcome(o, f["A"]["session"])
    assert a["project"] == NAME and a["tower"] == "Aqua"
    assert a["walkthrough"]["kind"] == "vv" and a["walkthrough"]["source"] == "model" and a["walkthrough"]["auto"] == "/experience/marine/walk?auto=1"
    b = welcome(o, f["B"]["session"])["walkthrough"]
    assert b["kind"] == "external" and b["source"] == "model" and b["auto"].startswith(EXTERNAL) and "view=walk" in b["auto"] and "auto=1" in b["auto"]
    c = welcome(o, f["C"]["session"])["walkthrough"]
    assert c["kind"] == "external" and c["source"] == "tower" and "auto=1" in c["auto"]
    d = welcome(o, f["D"]["session"])["walkthrough"]
    assert d["kind"] == "centre" and d["auto"].startswith("/experience/")
    # production: Experience is Off → no Centre walkthrough → the old welcome film stays
    assert welcome(o, f["D"]["session"], LIVE)["walkthrough"] is None
    assert welcome(o, f["A"]["session"], LIVE)["walkthrough"]["kind"] == "vv"


def test_your_home_only_this_flat_no_prices(fx):
    o = client_for("owner@vvinterio.test")
    h = o.get(f"/present2/{fx['families']['A']['session']}/home", headers=PREVIEW)
    assert h.status_code == 200
    j = h.json()
    assert j["code"] == "101" and j["tower"] == "Aqua" and j["floor"]
    assert [s["name"] for s in j["spaces"]] == ["Living room", "Master bedroom"]
    assert "14′0″ × 11′0″" in j["spaces"][0]["size"] and "4.27 × 3.35 m" in j["spaces"][0]["size"]
    assert j["walkthrough"]["gallery"] == "/experience/marine"
    low = h.text.lower()
    assert "price" not in low and "mobile" not in low and "₹" not in low
    c = o.get(f"/present2/{fx['families']['C']['session']}/home").json()
    assert c["code"] == "201" and c["spaces"] == []


def test_indesign_sub_tabs_and_tv_mirror(fx):
    o = client_for("owner@vvinterio.test")
    sid = fx["families"]["A"]["session"]
    assert o.patch(f"/present/{sid}", json={"chapter": "indesign", "sub": "colours"}).status_code == 200
    t = tv(sid)
    assert t["chapter"] == "indesign" and t["sub"] == "colours"
    for k in ("designs", "inspiration", "vibe", "rooms"):
        assert o.patch(f"/present/{sid}", json={"sub": k}).json()["sub"] == k
    assert o.patch(f"/present/{sid}", json={"sub": "nope"}).status_code in (400, 422)
    o.patch(f"/present/{sid}", json={"chapter": "welcome", "walk": "fallback"})
    t = tv(sid)
    assert t["chapter"] == "welcome" and t["walk"] == "fallback" and t["walkthrough"]["kind"] == "vv"


def test_old_colours_meetings_reopen_on_indesign_colours(fx):
    o = client_for("owner@vvinterio.test")
    f = fx["families"]["B"]
    r = o.patch(f"/present/{f['session']}", json={"chapter": "moodboards"}).json()
    assert r["chapter"] == "indesign" and r["sub"] == "colours"
    db.present_sessions.update_one({"id": f["session"]}, {"$set": {"chapter": "moodboards"}, "$unset": {"sub": ""}})
    s = o.post(f"/families/{f['family']}/present").json()
    assert s["chapter"] == "indesign" and s["sub"] == "colours"


def test_roles(fx):
    sid = fx["families"]["A"]["session"]
    assert httpx.Client(base_url=BASE, timeout=60).get(f"/present2/{sid}/welcome").status_code in (401, 403)
    assert client_for("owner@vvinterio.test").get("/present2/nosuch/welcome").status_code == 404
