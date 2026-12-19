"""SDET PRE1 acceptance tests (own fixture 'tscheck-pre1-sdet')."""
import os
import sys
import uuid

import httpx
import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import BASE, client_for  # noqa: E402
from uitest_pre1_fixture import db, drop, make  # noqa: E402

NAME = "tscheck-pre1-sdet"
PREVIEW = {"X-Forwarded-Host": "x" + (os.environ.get("EXPERIENCE_PREVIEW_HOST_SUFFIX") or ".preview.emergentagent.com")}


@pytest.fixture(scope="module")
def fx():
    drop(NAME)
    d = make(NAME)
    yield d
    drop(NAME)


@pytest.fixture(scope="module")
def o():
    return client_for("owner@vvinterio.test")


def tv_state(sid):
    tok = uuid.uuid4().hex
    db.tv_links.insert_one({"id": "tscheck-" + uuid.uuid4().hex[:8], "session_id": sid, "code": None, "token": tok, "revoked": False,
                            "expires_at": "2999-01-01T00:00:00+00:00", "created_at": "2026-12-01T00:00:00+00:00"})
    r = httpx.get(f"{BASE}/public/tv/state?token={tok}", headers=PREVIEW, timeout=60)
    assert r.status_code == 200, r.text
    return r


def test_welcome_walkthrough_resolution(fx, o):
    f = fx["families"]
    w = {k: o.get(f"/present2/{f[k]['session']}/welcome", headers=PREVIEW) for k in "ABCD"}
    assert all(r.status_code == 200 for r in w.values())
    a = w["A"].json()
    assert a["project"] == NAME and a["tower"]
    assert a["walkthrough"]["kind"] == "vv" and a["walkthrough"]["auto"] == "/experience/marine/walk?auto=1"
    b = w["B"].json()["walkthrough"]
    assert b["kind"] == "external" and "view=walk" in b["auto"] and "auto=1" in b["auto"]
    c = w["C"].json()["walkthrough"]
    assert c["source"] == "tower"
    assert w["D"].json()["walkthrough"]["kind"] == "centre"
    assert httpx.get(f"{BASE}/present2/{f['A']['session']}/welcome", timeout=30).status_code in (401, 403)


def test_your_home_only_own_flat(fx, o):
    f = fx["families"]
    for k in "ABCD":
        r = o.get(f"/present2/{f[k]['session']}/home", headers=PREVIEW)
        assert r.status_code == 200
        j = r.json()
        assert j["code"] == f[k]["flat"]
        others = [f[x]["flat"] for x in "ABCD" if x != k]
        assert not any(f'"{c}"' in r.text for c in others)
        assert "₹" not in r.text and "price" not in r.text.lower()
    a = o.get(f"/present2/{f['A']['session']}/home", headers=PREVIEW).json()
    assert " m" in a["spaces"][0]["size"] and "′" in a["spaces"][0]["size"]
    assert a["walkthrough"]["gallery"]


def test_indesign_subtabs_and_old_colours(fx, o):
    f = fx["families"]["C"]
    for k in ("designs", "inspiration", "vibe", "rooms", "colours"):
        r = o.patch(f"/present/{f['session']}", json={"chapter": "indesign", "sub": k})
        assert r.status_code == 200 and r.json()["sub"] == k
    assert o.patch(f"/present/{f['session']}", json={"sub": "bogus"}).status_code in (400, 422)
    db.present_sessions.update_one({"id": f["session"]}, {"$set": {"chapter": "moodboards"}, "$unset": {"sub": ""}})
    s = o.post(f"/families/{f['family']}/present").json()
    assert s["chapter"] == "indesign" and s["sub"] == "colours", s


def test_tv_mirror_follows_no_prices(fx, o):
    sid = fx["families"]["A"]["session"]
    o.patch(f"/present/{sid}", json={"chapter": "indesign", "sub": "vibe"})
    r = tv_state(sid)
    j = r.json()
    assert j["chapter"] == "indesign" and j["sub"] == "vibe"
    o.patch(f"/present/{sid}", json={"chapter": "welcome", "walk": "fallback"})
    j = tv_state(sid).json()
    assert j["chapter"] == "welcome" and j["walk"] == "fallback"
    assert "₹" not in r.text and "price" not in r.text.lower()


def test_source_url_edit_validation(o):
    srcs = o.get("/sync/sources").json()["sources"]
    assert srcs
    s = srcs[0]
    r = o.patch(f"/sync/sources/{s['id']}", json={"manifest_url": "http://example.com/manifest.json"})
    assert r.status_code == 400 and "https" in r.text
    r = o.patch(f"/sync/sources/{s['id']}", json={"manifest_url": "https://tscheck-nohost.invalid/manifest.json"})
    assert r.status_code == 400 and "manifest" in r.text.lower()
    after = [x for x in o.get("/sync/sources").json()["sources"] if x["id"] == s["id"]][0]
    assert after["manifest_url"] == s["manifest_url"]
    c = client_for("consultant@vvinterio.test")
    assert c.patch(f"/sync/sources/{s['id']}", json={"manifest_url": "https://x.example.com/m.json"}).status_code == 403


def test_regression_share_book(fx, o):
    tok = None  # TST1: a share made on this run's own fixture (the hardcoded token expired); flats without a type cannot share
    for f in fx["families"].values():
        unit = db.present_sessions.find_one({"id": f["session"]}, {"_id": 0, "unit_id": 1})["unit_id"]
        r = o.post(f"/families/{f['family']}/shares", json={"unit_id": unit})
        if r.status_code == 200:
            tok = r.json()["token"]
            break
    assert tok
    for p in (f"/public/share/{tok}", f"/public/share/{tok}/book"):
        r = httpx.get(BASE + p, timeout=60)
        assert r.status_code == 200, (p, r.status_code)
        assert "₹" not in r.text
