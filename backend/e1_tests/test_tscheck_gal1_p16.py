"""SDET GAL1 phase-16 pass (JRN-1600..1607) on an own tscheck fixture; Kapoor + non-VV are read-only."""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import client_for  # noqa: E402
from uitest_card1_fixture import db  # noqa: E402
import gal1_fake_site as fake  # noqa: E402

NAME = "tscheck SDET GAL1 p16"
KAPOOR = "a0f506aabe10"


@pytest.fixture(scope="module")
def site():
    for port in range(8781, 8800):
        try:
            srv, base = fake.serve(port)
            break
        except OSError:
            continue
    yield base
    srv.shutdown()


@pytest.fixture(scope="module")
def fx(site):
    from uitest_gal1_fixture import drop, make
    out = make(NAME, base=site, pre="69")
    yield out
    drop(NAME)


@pytest.fixture(scope="module")
def fd():
    return client_for("frontdesk@vvinterio.test")


@pytest.fixture(scope="module")
def co():
    return client_for("consultant@vvinterio.test")


def meeting(c, fx, t):
    m = c.post(f"/vv/customers/{fx[t]['customer']}/present", json={})
    assert m.status_code == 200, m.text
    sid = m.json()["id"]
    assert c.patch(f"/present/{sid}", json={"chapter": "flat"}).status_code == 200
    return sid


def test_jrn1600_plans_inline(fx, co):
    sid = meeting(co, fx, "Olive")
    p = co.get(f"/present2/{sid}/plans")
    assert p.status_code == 200, p.text
    p = p.json()
    assert p["2d"]["kind"] == "pages" and len(p["2d"]["pages"]) >= 2
    assert all(max(x["w"], x["h"]) >= 2000 for x in p["2d"]["pages"]), p["2d"]["pages"]
    for pg in p["2d"]["pages"]:
        r = co.get(f"/media/{pg['asset_id']}/original")
        assert r.status_code == 200 and len(r.content) > 1000
    g = co.get(f"/present2/{sid}/plans/3d.glb")
    assert g.status_code == 200 and g.content[:4] == b"glTF"


@pytest.mark.parametrize("who", ["fd", "co"])
def test_jrn1601_tv_mirror_no_401(fx, who, request):
    c = request.getfixturevalue(who)
    sid = meeting(c, fx, "Olive")
    code = c.post(f"/present/{sid}/tv").json()["code"]
    tok = c.post("/public/tv/claim", json={"code": code}).json()["token"]
    try:
        c.patch(f"/present/{sid}", json={"gal": {"i": 4, "tab": "photos"}})
        g = c.get("/public/tv/state", params={"token": tok}).json()["gallery"]
        assert g["i"] == 4 and g["tab"] == "photos"
        assert c.get(f"/public/tv/media/{g['items'][4]['asset_id']}/large", params={"token": tok}).status_code == 200
        c.patch(f"/present/{sid}", json={"gal": {"i": 4, "tab": "2d", "page": 1}})
        g = c.get("/public/tv/state", params={"token": tok}).json()["gallery"]
        assert g["tab"] == "2d" and g["page"] == 1
        for pg in g["plans"]["2d"]["pages"]:
            assert c.get(f"/public/tv/media/{pg['asset_id']}/large", params={"token": tok}).status_code == 200
        assert c.get("/public/tv/plan3d", params={"token": tok}).content[:4] == b"glTF"
        # session-scoped photo route for staff in the meeting
        it = c.get(f"/present2/{sid}/gallery").json()["items"][0]
        assert c.get(f"/media/{it['asset_id']}/large").status_code == 200
    finally:
        c.post(f"/present/{sid}/tv/end")


def test_jrn1602_no_imported_photos_embed(fx, fd):
    sid = meeting(fd, fx, "Pearl")
    assert fd.get(f"/present2/{sid}/gallery").json()["items"] == []
    h = fd.get(f"/present2/{sid}/home").json()
    assert h["walkthrough"] and "gallery" in h["walkthrough"]


def test_jrn1604_same_link_twice_no_new_files(fx, site):
    o = client_for("owner@vvinterio.test")
    mid = fx["Olive"]["model"]
    shas = {i["sha256"] for i in o.get(f"/vv/models/{mid}/gallery").json()["items"]}
    before = (db.gal1_files.count_documents({}), db.assets.count_documents({"source": "gal1"}))
    r = o.post(f"/vv/models/{mid}/gallery/import", json={"url": fx["Olive"]["link"]})
    assert r.status_code == 200, r.text
    assert (db.gal1_files.count_documents({}), db.assets.count_documents({"source": "gal1"})) == before
    for s in shas:
        assert db.assets.count_documents({"sha256": s, "source": "gal1"}) == 1
    assert {i["sha256"] for i in o.get(f"/vv/models/{mid}/gallery").json()["items"]} == shas


def test_jrn1606_kapoor_version_pdf(co):
    v = co.get(f"/vv/customers/{KAPOOR}/versions")
    assert v.status_code == 200, v.text
    vs = [x for x in v.json()["versions"] if x["pdf"]]
    assert vs, v.text
    r = co.get(f"/vv/customers/{KAPOOR}/versions/{vs[0]['id']}/pdf")
    assert r.status_code == 200 and r.content[:5] == b"%PDF-" and len(r.content) > 500
    assert r.headers["content-disposition"].startswith("inline")


def test_jrn1607_non_vv_unchanged_no_prices(fx, fd):
    vv = db.projects.distinct("id", {"project_scope": {"$exists": True}})
    s = db.present_sessions.find_one({"family_id": {"$nin": vv, "$ne": None}}, {"_id": 0, "id": 1}, sort=[("started_at", -1)])
    assert fd.get(f"/present2/{s['id']}/gallery").json()["items"] == []
    assert fd.get(f"/present2/{s['id']}/plans").json() == {"2d": None, "3d": None}
    sid = meeting(fd, fx, "Olive")
    for path in ("gallery", "plans", "home"):
        t = fd.get(f"/present2/{sid}/{path}").text.lower()
        assert "price" not in t and "₹" not in t, path
