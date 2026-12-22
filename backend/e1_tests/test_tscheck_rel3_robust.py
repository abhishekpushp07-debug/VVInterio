"""REL3 fixes: /auth/session (200 + null when signed out), and one odd row (a flat without tower / number, a board without colour roles)
never 500s the society matrix, the public sitemap or the mood-board gallery. Exact-id rows, removed after."""
import os
import sys

import httpx
import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import BASE, client_for  # noqa: E402
from uitest_card1_fixture import db  # noqa: E402

UNIT, BOARD = "rel3-odd-unit", "REL3ODD"


@pytest.fixture
def odd():
    site = db.sites.find_one({"id": "5c38b20e89f9"}, {"_id": 0, "id": 1}) or db.sites.find_one({}, {"_id": 0, "id": 1})
    lay = db.layouts.find_one({"site_id": site["id"]}, {"_id": 0, "id": 1})
    db.units.insert_one({"id": UNIT, "site_id": site["id"], "layout_id": lay and lay["id"], "label": "rel3 odd", "test_only": True})
    db.boards.insert_one({"id": BOARD, "code": BOARD, "name": "rel3 odd board", "hidden": False, "approved_levels": [], "status": "approved", "test_only": True})
    yield site["id"]
    db.units.delete_one({"id": UNIT})
    db.boards.delete_one({"id": BOARD})


def test_session_signed_out_is_200_null():
    r = httpx.get(f"{BASE}/auth/session", timeout=30)
    assert r.status_code == 200 and r.json() == {"user": None, "studio": None}
    c = client_for("owner@vvinterio.test")
    j = c.get("/auth/session").json()
    assert j["user"]["email"] == "owner@vvinterio.test" and j["studio"]["name"]


def test_odd_rows_never_500(odd):
    c = client_for("owner@vvinterio.test")
    assert c.get(f"/societies/{odd}/matrix").status_code == 200
    assert c.get("/moodboards").status_code == 200 and BOARD not in {b["code"] for b in c.get("/moodboards").json()["boards"]}
    assert httpx.get(f"{BASE}/public/sitemap.xml", timeout=60).status_code == 200
    tw = db.towers.find_one({"site_id": odd}, {"_id": 0, "id": 1})
    if tw:
        assert c.get(f"/sim/flats-like/{tw['id']}").status_code == 200


def test_live_setup_hj_target_reads_the_bundle_pointer(monkeypatch):
    import asyncio
    import json
    import live1
    import supa1
    monkeypatch.setattr(supa1, "read", lambda path, *a: (json.dumps({"jewels": 1234}).encode(), "application/json"))
    live1._HJN.update(at=0.0, n=None)
    run = asyncio.new_event_loop().run_until_complete
    assert run(live1.hj_target(True, 999)) == 1234 and run(live1.hj_target(False, 385)) == 385
    live1._HJN.update(at=0.0, n=None)


def test_missing_file_is_404_outage_is_502():
    import media
    import supa1
    assert media._store_error(supa1.NotStored("gone")).status == 404
    assert media._store_error(RuntimeError("Supabase read failed and no Emergent copy exists")).status == 502
    assert issubclass(supa1.NotStored, RuntimeError)  # every older `except RuntimeError` still catches it


def test_safeimg_reupload_is_not_a_nested_button():
    src = open("/app/frontend/src/components/SafeImg.jsx").read()
    i = src.index('data-testid="img-missing-reupload"')
    assert '<span role="button"' in src[i - 900:i] and "<button" not in src[i - 900:i]


def test_deleted_family_is_not_a_package_project():
    fid = "rel3-deleted-fam"
    db.projects.insert_one({"id": fid, "kind": "family_deleted", "name": "rel3 deleted family", "created_at": "2026-12-22T00:00:00+00:00", "test_only": True})
    try:
        c = client_for("owner@vvinterio.test")
        assert c.get(f"/projects/{fid}").status_code == 404
        assert fid not in {p["id"] for p in c.get("/projects").json()["projects"]}
    finally:
        db.projects.delete_one({"id": fid})
